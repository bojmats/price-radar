"""
Checks every shop of every product, saves the price for the website, and
pings your phone (ntfy.sh) when a shop hits your target price.
"""

import os

import requests

from datetime import datetime, timedelta, timezone

import flights
from data import load, record_price, save
from shop_reader import fetch

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
SITE_URL = os.environ.get("SITE_URL", "")


def notify(product, source):
    send(f"Prijsalert: {product['name']}",
         f"€ {source['price']:.2f} bij {source['shop']} (je doelprijs: € {product['target_price']:.2f})",
         source["url"])


def send(title, message, link):
    print(f"  >> {message}")
    if NTFY_TOPIC:
        # Sent as JSON so product names with any characters work.
        requests.post(
            "https://ntfy.sh/",
            json={"topic": NTFY_TOPIC, "title": title, "message": message,
                  "click": link, "tags": ["moneybag"]},
            timeout=30,
        )


def main():
    data = load()
    for product in data["products"]:
        print(product["name"])
        for source in product["sources"]:
            try:
                price = fetch(source["url"], source.get("selector"))["price"]
            except Exception as error:
                print(f"  {source['shop']}: failed ({error})")
                source["error"] = str(error)[:200]
                continue
            if not price:
                print(f"  {source['shop']}: no price found")
                source["error"] = "No price found on the page"
                continue
            source.pop("error", None)
            record_price(source, price)
            print(f"  {source['shop']}: EUR {price:.2f}")

            target = product.get("target_price")
            if target and price <= target and source.get("alerted_at") != price:
                notify(product, source)
                source["alerted_at"] = price
            elif target and price > target:
                source.pop("alerted_at", None)
    check_flights(data)
    save(data)


def check_flights(data):
    """Each flight once a day, to stay inside SerpApi's free 250 searches a month."""
    if not flights.SERPAPI_KEY:
        return
    for flight in data.get("flights", []):
        if flights.is_past(flight):
            continue
        last = flight.get("checked")
        if last and datetime.now(timezone.utc) - datetime.strptime(last, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc) < timedelta(hours=20):
            continue
        name = f"{flight['from']} → {flight['to']} {flight['depart']}"
        try:
            price = flights.update(flight, flights.search(flight))
        except Exception as error:
            print(f"{name}: mislukt ({error})")
            flight["error"] = str(error)[:200]
            continue
        flight.pop("error", None)
        if not price:
            print(f"{name}: geen vluchten gevonden")
            continue
        record_price(flight, price)
        print(f"{name}: EUR {price:.2f}")
        target = flight.get("target_price")
        if target and price <= target and flight.get("alerted_at") != price:
            send(f"Vluchtalert: {name}",
                 f"€ {price:.2f} met {flight['cheapest']['airline']} (je doelprijs: € {target:.2f})",
                 flight.get("link") or "https://www.google.com/travel/flights")
            flight["alerted_at"] = price
        elif target and price > target:
            flight.pop("alerted_at", None)


if __name__ == "__main__":
    main()

"""
Checks every shop of every product, saves the price for the website, and
pings your phone (ntfy.sh) when a shop hits your target price.
"""

import os

import requests

from data import load, record_price, save
from shop_reader import fetch

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
SITE_URL = os.environ.get("SITE_URL", "")


def notify(product, source):
    title = f"Prijsalert: {product['name']}"
    message = f"€ {source['price']:.2f} bij {source['shop']} (je doelprijs: € {product['target_price']:.2f})"
    print(f"  >> {message}")
    if NTFY_TOPIC:
        # Sent as JSON so product names with any characters work.
        requests.post(
            "https://ntfy.sh/",
            json={"topic": NTFY_TOPIC, "title": title, "message": message,
                  "click": source["url"], "tags": ["moneybag"]},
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
    save(data)


if __name__ == "__main__":
    main()

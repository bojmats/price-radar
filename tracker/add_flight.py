"""
Adds a flight to watch.
Usage: python tracker/add_flight.py "AMS BCN 2027-03-10 2027-03-17 doel 150"
(van, naar, heen, optioneel terug, optioneel doelprijs)
"""

import re
import sys
import uuid

from data import load, now, record_price, save
from flights import google_history, search, update
from shop_reader import to_number


def main(text):
    airports = re.findall(r"\b[A-Z]{3}\b", text.upper().replace("VLUCHT", ""))
    dates = re.findall(r"\d{4}-\d{2}-\d{2}", text)
    if len(airports) < 2 or not dates:
        sys.exit("Geef twee vliegvelden (bijv. AMS BCN) en een vertrekdatum (2027-03-10).")
    rest = re.sub(r"\d{4}-\d{2}-\d{2}", " ", text)
    target = re.search(r"(?:doel\w*|target|€)\D{0,5}(\d[\d.,]*)", rest, re.I)
    adults = re.search(r"(\d+)\s*(?:pers|volw|adult)", rest, re.I)

    flight = {
        "id": uuid.uuid4().hex[:8],
        "from": airports[0], "to": airports[1],
        "depart": dates[0], "return": dates[1] if len(dates) > 1 else None,
        "adults": int(adults.group(1)) if adults else 1,
        "target_price": to_number(target.group(1)) if target else None,
        "added": now(),
    }
    data = load()
    print(f"Zoeken: {flight['from']} -> {flight['to']} op {flight['depart']}" + (f", terug {flight['return']}" if flight["return"] else ""))
    result = search(flight)
    price = update(flight, result)
    flight["history"] = google_history(result)
    if price:
        record_price(flight, price)
        print(f"Goedkoopste nu: EUR {price:.2f} ({flight['cheapest']['airline']})")
    else:
        print("Nog geen vluchten gevonden voor deze datum.")
    data.setdefault("flights", []).append(flight)
    save(data)


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]))

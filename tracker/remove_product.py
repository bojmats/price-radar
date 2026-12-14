"""Stops tracking a product or flight. Usage: python tracker/remove_product.py <id>"""

import sys

from data import load, save

data = load()
wanted = sys.argv[1].strip()
before = len(data["products"]) + len(data.get("flights", []))
data["products"] = [p for p in data["products"] if p["id"] != wanted]
data["flights"] = [f for f in data.get("flights", []) if f["id"] != wanted]
save(data)
after = len(data["products"]) + len(data["flights"])
print("Verwijderd." if after < before else "Niets gevonden met dat id.")

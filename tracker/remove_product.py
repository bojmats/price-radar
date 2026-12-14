"""Stops tracking a product. Usage: python tracker/remove_product.py <product id>"""

import sys

from data import load, save

data = load()
before = len(data["products"])
data["products"] = [p for p in data["products"] if p["id"] != sys.argv[1].strip()]
save(data)
print("Removed." if len(data["products"]) < before else "No product with that id.")

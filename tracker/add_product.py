"""
Adds a product: reads the page you pasted, finds the same product at other
shops, checks every price once and saves it all for the website.

Usage: python tracker/add_product.py <product link> [target price]
"""

import re
import sys
import uuid

from data import load, now, record_price, save
from find_shops import find_shops
from shop_reader import fetch, shop_name, to_number


def same_product(original, found):
    """Trust the barcode when both pages have one. Otherwise trust Claude's match."""
    if original["ean"] and found["ean"]:
        return original["ean"] == found["ean"]
    return True


def main(url, target):
    data = load()
    if any(s["url"] == url for p in data["products"] for s in p["sources"]):
        print("This product is already tracked.")
        return

    print(f"Reading {url}")
    info = fetch(url)
    if not info["name"]:
        sys.exit("Could not read a product on that page.")
    print(f"Found: {info['name']} | EAN {info['ean']} | EUR {info['price']}")

    first = {"shop": shop_name(url), "url": url}
    record_price(first, info["price"])
    sources = [first]

    print("Asking Claude to find other shops...")
    for candidate in find_shops({**info, "url": url}):
        link = candidate["url"]
        if any(shop_name(link) == s["shop"] for s in sources):
            continue
        try:
            found = fetch(link)
        except Exception as error:  # a shop that blocks us is simply skipped
            print(f"  skip {link}: {error}")
            continue
        if not found["price"] or not same_product(info, found):
            print(f"  skip {link}: no price or a different product")
            continue
        source = {"shop": shop_name(link), "url": link}
        record_price(source, found["price"])
        sources.append(source)
        print(f"  + {source['shop']}: EUR {found['price']}")

    data["products"].append({
        "id": uuid.uuid4().hex[:8],
        "name": info["name"],
        "brand": info["brand"],
        "ean": info["ean"],
        "image": info["image"],
        "target_price": target,
        "added": now(),
        "sources": sources,
    })
    save(data)
    print(f"Tracking {len(sources)} shops.")


if __name__ == "__main__":
    text = " ".join(sys.argv[1:])
    link = re.search(r"https?://\S+", text)
    if not link:
        sys.exit("Paste a product link.")
    rest = text.replace(link.group(0), " ")
    target_match = re.search(r"\d[\d.,]*", rest)
    main(link.group(0).rstrip(").,"), to_number(target_match.group(0)) if target_match else None)

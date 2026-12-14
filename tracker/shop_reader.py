"""Reads a product page from (almost) any webshop: name, image, barcode and price."""

import json
import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.8",
}


def to_number(text):
    """Turn '€ 1.299,99', '1,299.99' or '49,-' into a number."""
    if text is None:
        return None
    s = re.sub(r"[^\d.,]", "", str(text))
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        head, _, tail = s.rpartition(",")
        s = f"{head.replace(',', '')}.{tail}" if len(tail) <= 2 else s.replace(",", "")
    elif s.count(".") > 1 or re.search(r"\.\d{3}$", s):
        s = s.replace(".", "")
    s = s.rstrip(".")
    try:
        return float(s) or None
    except ValueError:
        return None


def shop_name(url):
    host = urlparse(url).netloc.lower().removeprefix("www.")
    return host


def _products_in_json_ld(soup):
    """Yield every schema.org Product block hidden in the page."""
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                kind = item.get("@type")
                kinds = kind if isinstance(kind, list) else [kind]
                if "Product" in kinds or "ProductGroup" in kinds:
                    yield item
                stack.extend(v for k, v in item.items() if k != "offers" and isinstance(v, (dict, list)))


def _offer_price(offers):
    for offer in offers if isinstance(offers, list) else [offers]:
        if not isinstance(offer, dict):
            continue
        for key in ("price", "lowPrice"):
            value = to_number(offer.get(key))
            if value:
                return value
        spec = offer.get("priceSpecification")
        if isinstance(spec, dict):
            value = to_number(spec.get("price"))
            if value:
                return value
    return None


def _first(value):
    if isinstance(value, list):
        value = value[0] if value else None
    if isinstance(value, dict):
        value = value.get("url") or value.get("name")
    return value


def read_page(html, selector=None):
    """Return {name, brand, ean, mpn, image, price} from a product page's HTML."""
    soup = BeautifulSoup(html, "html.parser")
    info = {"name": None, "brand": None, "ean": None, "mpn": None, "image": None, "price": None}

    for product in _products_in_json_ld(soup):
        info["name"] = info["name"] or product.get("name")
        info["brand"] = info["brand"] or _first(product.get("brand"))
        info["image"] = info["image"] or _first(product.get("image"))
        info["mpn"] = info["mpn"] or product.get("mpn")
        for key in ("gtin13", "gtin", "gtin14", "gtin12", "gtin8", "ean"):
            if product.get(key):
                info["ean"] = info["ean"] or str(product[key]).strip().lstrip("0")
        if product.get("offers") and not info["price"]:
            info["price"] = _offer_price(product["offers"])

    def meta(*names):
        for name in names:
            tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
            if tag and tag.get("content"):
                return tag["content"]
        return None

    info["name"] = info["name"] or meta("og:title") or (soup.title.string.strip() if soup.title and soup.title.string else None)
    info["image"] = info["image"] or meta("og:image")
    if not info["price"]:
        info["price"] = to_number(meta("product:price:amount", "og:price:amount"))
    if not info["price"]:
        tag = soup.find(attrs={"itemprop": "price"})
        if tag:
            info["price"] = to_number(tag.get("content") or tag.get_text())
    if selector:
        tag = soup.select_one(selector)
        if tag:
            info["price"] = to_number(tag.get("content") or tag.get_text())
    return info


def fetch(url, selector=None):
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return read_page(response.text, selector)

"""Loads and saves docs/data.json, the one file the website reads."""

import json
from datetime import datetime, timezone
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "docs" / "data.json"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def load():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {"updated": None, "products": []}


def save(data):
    data["updated"] = now()
    DATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def record_price(source, price):
    """Store a price on a shop, keeping one entry per check."""
    source["price"] = price
    source["checked"] = now()
    source.setdefault("history", []).append([source["checked"], price])

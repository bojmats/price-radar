"""
Flight prices via SerpApi, which reads Google Flights for us.
Airline sites block normal scripts, so we use this service instead.
Free plan: 250 searches a month. We check each flight once a day.
"""

import os
from datetime import date, datetime, timezone

import requests

SERPAPI_KEY = os.environ.get("SERPAPI_KEY", "")


def search(flight):
    params = {
        "engine": "google_flights",
        "api_key": SERPAPI_KEY,
        "departure_id": flight["from"],
        "arrival_id": flight["to"],
        "outbound_date": flight["depart"],
        "type": "1" if flight.get("return") else "2",
        "currency": "EUR",
        "hl": "nl",
        "gl": "nl",
        "adults": flight.get("adults", 1),
    }
    if flight.get("return"):
        params["return_date"] = flight["return"]
    response = requests.get("https://serpapi.com/search", params=params, timeout=60)
    response.raise_for_status()
    result = response.json()
    if result.get("error"):
        raise RuntimeError(result["error"])
    return result


def cheapest_option(result):
    options = [o for o in result.get("best_flights", []) + result.get("other_flights", []) if o.get("price")]
    if not options:
        return None
    best = min(options, key=lambda o: o["price"])
    legs = best.get("flights", [])
    return {
        "price": float(best["price"]),
        "airline": ", ".join(dict.fromkeys(leg.get("airline", "") for leg in legs if leg.get("airline"))),
        "departs": legs[0]["departure_airport"].get("time") if legs else None,
        "arrives": legs[-1]["arrival_airport"].get("time") if legs else None,
        "stops": max(len(legs) - 1, 0),
        "minutes": best.get("total_duration"),
    }


def is_past(flight):
    return date.fromisoformat(flight["depart"]) < date.today()


def google_history(result):
    """Google Flights shows how this price moved over the last weeks. Use it as a head start."""
    history = []
    for entry in result.get("price_insights", {}).get("price_history", []):
        if len(entry) >= 2 and entry[1]:
            stamp = datetime.fromtimestamp(entry[0], tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
            if not history or history[-1][1] != entry[1]:
                history.append([stamp, float(entry[1])])
    return history


def update(flight, result):
    """Copy the useful parts of a search result onto the flight."""
    insights = result.get("price_insights", {})
    flight["price_level"] = insights.get("price_level")
    flight["typical_range"] = insights.get("typical_price_range")
    flight["link"] = result.get("search_metadata", {}).get("google_flights_url")
    flight["cheapest"] = cheapest_option(result)
    return flight["cheapest"]["price"] if flight["cheapest"] else None

"""Asks Claude to search the web for other shops that sell the exact same product."""

import anthropic
from pydantic import BaseModel


class Shop(BaseModel):
    shop: str
    url: str


class ShopList(BaseModel):
    shops: list[Shop]


PROMPT = """Find webshops that sell this exact product, so I can compare prices.

Product: {name}
Brand: {brand}
EAN / barcode: {ean}
Model number: {mpn}
Already known shop: {url}

Rules:
- Search with the EAN and with the exact product name and model number.
- Only shops in {country} that deliver there and sell in euros.
- Only the exact same product (same model, size, colour and storage). No accessories, bundles, refurbished or second-hand listings, and no price comparison sites.
- Give the direct link to the product page itself, not a search or category page.
- At most {limit} shops. Leave out the already known shop.
"""


def find_shops(product, country="the Netherlands", limit=8):
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    messages = [{"role": "user", "content": PROMPT.format(country=country, limit=limit, **product)}]
    tools = [{
        "type": "web_search_20260318",
        "name": "web_search",
        "max_uses": 8,
        "user_location": {"type": "approximate", "country": "NL"},
    }]

    for _ in range(4):  # long searches can pause; we let them continue a few times
        response = client.beta.messages.parse(
            model="claude-opus-5-5",
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "medium"},
            tools=tools,
            messages=messages,
            output_format=ShopList,
        )
        if response.stop_reason == "pause_turn":
            messages = [*messages, {"role": "assistant", "content": response.content}]
            continue
        if response.stop_reason == "refusal" or response.parsed_output is None:
            return []
        return [s.model_dump() for s in response.parsed_output.shops]
    return []

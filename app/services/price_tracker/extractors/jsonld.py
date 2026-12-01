import json
from decimal import Decimal
from typing import Any, Iterator, Optional, Tuple

from bs4 import BeautifulSoup

from app.services.price_tracker.pricing import parse_price

_OUT_OF_STOCK_MARKERS = ("OutOfStock", "SoldOut", "Discontinued")


def _walk(node: Any) -> Iterator[dict]:
    if isinstance(node, list):
        for item in node:
            yield from _walk(item)
    elif isinstance(node, dict):
        yield node
        if "@graph" in node:
            yield from _walk(node["@graph"])


def _is_product(node: dict) -> bool:
    node_type = node.get("@type")
    if isinstance(node_type, list):
        return "Product" in node_type
    return node_type == "Product"


def find_product(soup: BeautifulSoup) -> Optional[dict]:
    """Return the first schema.org Product object embedded as JSON-LD, if any."""
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = tag.string or tag.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            continue
        for node in _walk(data):
            if _is_product(node):
                return node
    return None


def offer_details(product: dict) -> Tuple[Optional[Decimal], Optional[str], Optional[bool]]:
    """Return (price, currency, in_stock) from a Product's offers; any may be None."""
    offers = product.get("offers")
    if isinstance(offers, list):
        offers = offers[0] if offers else None
    if not isinstance(offers, dict):
        return None, None, None

    price = parse_price(offers.get("price"))
    if price is None:
        price = parse_price(offers.get("lowPrice"))

    currency = offers.get("priceCurrency")
    availability = str(offers.get("availability") or "")
    in_stock = None
    if availability:
        in_stock = not any(marker in availability for marker in _OUT_OF_STOCK_MARKERS)
    return price, currency, in_stock

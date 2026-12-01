import re
from decimal import Decimal
from typing import Optional

from bs4 import BeautifulSoup

from app.services.price_tracker.extractors.jsonld import find_product, offer_details
from app.services.price_tracker.models import BlockedError, ExtractionError, ScrapeResult
from app.services.price_tracker.pricing import parse_price
from app.services.price_tracker.urls import Store

# Flipkart's class names are generated and change every few months; JSON-LD is the
# primary source and these are only a fallback.
_PRICE_SELECTORS = (
    "div.Nx9bqj.CxhGGd",
    "div._30jeq3._16Jk6d",
    "div.Nx9bqj",
)
_TITLE_SELECTORS = ("h1 span.VU-ZEz", "span.B_NuCI", "h1")
_SOLD_OUT_RE = re.compile(r"^\s*(sold out|currently unavailable|coming soon|notify me)\b", re.IGNORECASE)


def _is_bot_check(html: str, soup: BeautifulSoup) -> bool:
    if "Are you a human?" in html:
        return True
    title = soup.title.get_text(strip=True).lower() if soup.title else ""
    return "captcha" in title or "access denied" in title


def _fallback_price(soup: BeautifulSoup) -> Optional[Decimal]:
    for selector in _PRICE_SELECTORS:
        el = soup.select_one(selector)
        if el:
            price = parse_price(el.get_text(strip=True))
            if price:
                return price
    return None


def _fallback_title(soup: BeautifulSoup) -> Optional[str]:
    for selector in _TITLE_SELECTORS:
        el = soup.select_one(selector)
        if el and el.get_text(strip=True):
            return " ".join(el.get_text().split())
    og = soup.find("meta", attrs={"property": "og:title"})
    if og and og.get("content"):
        return og["content"].strip()
    return None


def extract(html: str, url: str) -> ScrapeResult:
    soup = BeautifulSoup(html, "lxml")
    if _is_bot_check(html, soup):
        raise BlockedError("Flipkart showed a bot check instead of the product page")

    product = find_product(soup)
    price, currency, in_stock = offer_details(product) if product else (None, None, None)
    title = (product or {}).get("name") or _fallback_title(soup)
    if not title:
        raise ExtractionError("this doesn't look like a Flipkart product page")

    if in_stock is None:
        in_stock = soup.find(string=_SOLD_OUT_RE) is None
    if price is None:
        price = _fallback_price(soup)
    if price is None and in_stock:
        raise ExtractionError("couldn't find the price on the Flipkart page")

    return ScrapeResult(
        store=Store.FLIPKART,
        url=url,
        title=" ".join(str(title).split())[:500],
        price=price,
        currency=currency or "INR",
        in_stock=in_stock,
    )

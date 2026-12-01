from decimal import Decimal
from typing import Optional

from bs4 import BeautifulSoup, Tag

from app.services.price_tracker.models import BlockedError, ExtractionError, ScrapeResult
from app.services.price_tracker.pricing import parse_price
from app.services.price_tracker.urls import Store, amazon_currency

# Containers that hold the buy-box price, most specific first. The page also has
# many prices for related products, so we never search the whole document.
# `.a-text-price` is the struck-through MRP, which we skip.
_PRICE_CONTAINERS = (
    "#corePriceDisplay_desktop_feature_div",
    "#corePrice_desktop",
    "#corePrice_feature_div",
    "#apex_desktop",
    "#apex_offerDisplay_desktop",
    "#booksHeaderSection",
    "#tmmSwatches .a-button-selected",
)
_LEGACY_PRICE_SELECTORS = (
    "#priceblock_dealprice",
    "#priceblock_ourprice",
    "#priceblock_saleprice",
    "#price_inside_buybox",
    "#newBuyBoxPrice",
    "#kindle-price",
)
_PRICE_INPUTS = (
    "#twister-plus-price-data-price",
    "#attach-base-product-price",
)
_UNAVAILABLE_PHRASES = ("currently unavailable", "out of stock", "unavailable")


def _is_captcha(html: str) -> bool:
    return "validateCaptcha" in html or "Type the characters you see in this image" in html


def _a_price_value(el: Tag) -> Optional[Decimal]:
    offscreen = el.select_one(".a-offscreen")
    if offscreen and offscreen.get_text(strip=True):
        return parse_price(offscreen.get_text(strip=True))
    whole = el.select_one(".a-price-whole")
    if whole:
        fraction = el.select_one(".a-price-fraction")
        whole_text = whole.get_text(strip=True).rstrip(".")
        fraction_text = fraction.get_text(strip=True) if fraction else "00"
        return parse_price(f"{whole_text}.{fraction_text}")
    return None


def _find_price(soup: BeautifulSoup) -> Optional[Decimal]:
    for container in _PRICE_CONTAINERS:
        for selector in (
            f"{container} .priceToPay",
            f"{container} .a-price:not(.a-text-price)",
        ):
            for el in soup.select(selector):
                price = _a_price_value(el)
                if price:
                    return price

    for selector in _LEGACY_PRICE_SELECTORS:
        el = soup.select_one(selector)
        if el:
            price = parse_price(el.get_text(strip=True))
            if price:
                return price

    for selector in _PRICE_INPUTS:
        el = soup.select_one(selector)
        if el and el.get("value"):
            price = parse_price(el["value"])
            if price:
                return price
    return None


def _find_title(soup: BeautifulSoup) -> Optional[str]:
    el = soup.select_one("#productTitle") or soup.select_one("#ebooksProductTitle")
    if el and el.get_text(strip=True):
        return " ".join(el.get_text().split())
    og = soup.find("meta", attrs={"property": "og:title"}) or soup.find("meta", attrs={"name": "title"})
    if og and og.get("content"):
        return og["content"].strip()
    return None


def _in_stock(soup: BeautifulSoup) -> bool:
    if soup.select_one("#outOfStock"):
        return False
    availability = soup.select_one("#availability")
    if availability:
        text = availability.get_text(" ", strip=True).lower()
        if any(phrase in text for phrase in _UNAVAILABLE_PHRASES):
            return False
    return True


def extract(html: str, url: str) -> ScrapeResult:
    if _is_captcha(html):
        raise BlockedError("Amazon showed a bot check instead of the product page")

    soup = BeautifulSoup(html, "lxml")
    title = _find_title(soup)
    if not title:
        raise ExtractionError("this doesn't look like an Amazon product page")

    in_stock = _in_stock(soup)
    price = _find_price(soup)
    if price is None and in_stock:
        raise ExtractionError("couldn't find the price on the Amazon page")

    return ScrapeResult(
        store=Store.AMAZON,
        url=url,
        title=title[:500],
        price=price,
        currency=amazon_currency(url) or "INR",
        in_stock=in_stock,
    )

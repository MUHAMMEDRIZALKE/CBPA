"""Unit tests for the price tracker scraper. No network or database needed."""
import json
from decimal import Decimal

import pytest

from app.services.price_tracker import (
    BlockedError,
    ExtractionError,
    Store,
    describe_change,
    detect_store,
    extract_urls,
    format_price,
    normalize_url,
    parse_price,
)
from app.services.price_tracker.extractors import amazon, flipkart


# --- URLs -------------------------------------------------------------------

@pytest.mark.parametrize(
    "url, store",
    [
        ("https://www.amazon.in/dp/B0FC2W8WJM", Store.AMAZON),
        ("https://amazon.com/gp/product/B000000000", Store.AMAZON),
        ("https://www.amazon.co.uk/dp/B000000000", Store.AMAZON),
        ("https://amzn.in/d/abc123", Store.AMAZON),
        ("https://www.flipkart.com/x/p/itm123?pid=ABC", Store.FLIPKART),
        ("https://dl.flipkart.com/dl/x/p/itm123?pid=ABC", Store.FLIPKART),
        ("https://fkrt.it/abc", Store.FLIPKART),
        ("https://www.myntra.com/123", None),
        ("https://notamazon.in.evil.com/dp/B000000000", None),
        ("not a url", None),
    ],
)
def test_detect_store(url, store):
    assert detect_store(url) == store


@pytest.mark.parametrize(
    "url, expected",
    [
        (
            "https://www.amazon.in/boAt-Rockerz/dp/B0FC2W8WJM/ref=sr_1_3?keywords=x&tag=aff-21",
            "https://www.amazon.in/dp/B0FC2W8WJM",
        ),
        ("https://amazon.in/gp/product/b0fc2w8wjm?th=1", "https://www.amazon.in/dp/B0FC2W8WJM"),
        ("https://m.amazon.com/gp/aw/d/B000000000", "https://www.amazon.com/dp/B000000000"),
        (
            "https://www.flipkart.com/some-phone/p/itmabc123?pid=MOBX123&lid=LST&marketplace=FLIPKART&cmpid=x",
            "https://www.flipkart.com/some-phone/p/itmabc123?pid=MOBX123",
        ),
        (
            "https://dl.flipkart.com/dl/some-phone/p/itmabc123?pid=MOBX123&affid=x",
            "https://www.flipkart.com/some-phone/p/itmabc123?pid=MOBX123",
        ),
        # Share links can't be normalised without following the redirect.
        ("https://amzn.in/d/abc123", "https://amzn.in/d/abc123"),
    ],
)
def test_normalize_url(url, expected):
    assert normalize_url(url) == expected


def test_extract_urls_strips_trailing_punctuation():
    text = "track this (https://www.amazon.in/dp/B0FC2W8WJM). thanks!"
    assert extract_urls(text) == ["https://www.amazon.in/dp/B0FC2W8WJM"]


# --- Prices -----------------------------------------------------------------

@pytest.mark.parametrize(
    "raw, expected",
    [
        ("₹1,199.00", "1199.00"),
        ("₹1,199", "1199.00"),
        ("Rs. 1,00,000", "100000.00"),
        ("$24.99", "24.99"),
        ("1.299,00 €", "1299.00"),
        ("12,50 €", "12.50"),
        (699, "699.00"),
        (699.5, "699.50"),
        ("", None),
        (None, None),
        ("free", None),
    ],
)
def test_parse_price(raw, expected):
    result = parse_price(raw)
    assert result == (Decimal(expected) if expected else None)


def test_format_price():
    assert format_price(Decimal("24990.00"), "INR") == "₹24,990"
    assert format_price(Decimal("24.99"), "USD") == "$24.99"
    assert format_price(Decimal("10.00"), "AED") == "10 AED"
    assert format_price(None, "INR") == "n/a"


# --- Change detection -------------------------------------------------------

def test_describe_change_price_drop():
    msg = describe_change(Decimal("1000"), Decimal("900"), True, True, "INR")
    assert "dropped" in msg and "₹1,000 → ₹900" in msg and "-10.0%" in msg


def test_describe_change_price_rise():
    msg = describe_change(Decimal("900"), Decimal("1000"), True, True, "INR")
    assert "went up" in msg and "+11.1%" in msg


def test_describe_change_nothing_changed():
    assert describe_change(Decimal("900"), Decimal("900"), True, True, "INR") is None


def test_describe_change_out_of_stock_without_price():
    msg = describe_change(Decimal("900"), None, True, False, "INR")
    assert msg == "🚫 Now out of stock"


def test_describe_change_back_in_stock_at_new_price():
    msg = describe_change(Decimal("900"), Decimal("850"), False, True, "INR")
    assert "Back in stock at ₹850" in msg
    assert "dropped" in msg


def test_describe_change_still_out_of_stock():
    assert describe_change(Decimal("900"), None, False, False, "INR") is None


# --- Amazon extractor -------------------------------------------------------

AMAZON_URL = "https://www.amazon.in/dp/B0FC2W8WJM"

AMAZON_HTML = """
<html><body>
  <span id="productTitle">  boAt Rockerz 411
      Bluetooth Headphones </span>
  <div id="corePriceDisplay_desktop_feature_div">
    <span class="a-price a-text-price"><span class="a-offscreen">₹3,990</span></span>
    <span class="a-price priceToPay"><span class="a-offscreen">₹1,199</span></span>
  </div>
  <div id="availability"><span>In stock</span></div>
  <div id="similar"><span class="a-price"><span class="a-offscreen">₹99</span></span></div>
</body></html>
"""


def test_amazon_extract():
    result = amazon.extract(AMAZON_HTML, AMAZON_URL)
    assert result.title == "boAt Rockerz 411 Bluetooth Headphones"
    assert result.price == Decimal("1199.00")  # not the struck-through MRP or a related item
    assert result.currency == "INR"
    assert result.in_stock is True
    assert result.store == Store.AMAZON


def test_amazon_extract_whole_and_fraction():
    html = """
    <span id="productTitle">Thing</span>
    <div id="corePrice_feature_div"><span class="a-price">
      <span class="a-offscreen"></span>
      <span class="a-price-whole">2,499.</span><span class="a-price-fraction">50</span>
    </span></div>
    """
    assert amazon.extract(html, "https://www.amazon.com/dp/B000000000").price == Decimal("2499.50")


def test_amazon_extract_out_of_stock_without_price():
    html = """
    <span id="productTitle">Thing</span>
    <div id="availability"><span>Currently unavailable.</span></div>
    """
    result = amazon.extract(html, AMAZON_URL)
    assert result.in_stock is False
    assert result.price is None


def test_amazon_extract_captcha():
    html = '<form action="/errors/validateCaptcha"></form>'
    with pytest.raises(BlockedError):
        amazon.extract(html, AMAZON_URL)


def test_amazon_extract_missing_price():
    with pytest.raises(ExtractionError):
        amazon.extract('<span id="productTitle">Thing</span>', AMAZON_URL)


# --- Flipkart extractor -----------------------------------------------------

FLIPKART_URL = "https://www.flipkart.com/x/p/itm123?pid=ABC"


def _flipkart_html(offer: dict) -> str:
    data = [
        {
            "@context": "http://schema.org",
            "@type": "Product",
            "name": "TRIGGR Trinity 1 Gen 2",
            "offers": offer,
        },
        {"@type": "BreadcrumbList"},
    ]
    return f'<html><script id="jsonLD" type="application/ld+json">{json.dumps(data)}</script></html>'


def test_flipkart_extract_jsonld():
    html = _flipkart_html(
        {"@type": "Offer", "price": 699, "priceCurrency": "INR", "availability": "http://schema.org/InStock"}
    )
    result = flipkart.extract(html, FLIPKART_URL)
    assert result.title == "TRIGGR Trinity 1 Gen 2"
    assert result.price == Decimal("699.00")
    assert result.currency == "INR"
    assert result.in_stock is True


def test_flipkart_extract_out_of_stock():
    html = _flipkart_html(
        {"@type": "Offer", "price": 699, "priceCurrency": "INR", "availability": "http://schema.org/OutOfStock"}
    )
    assert flipkart.extract(html, FLIPKART_URL).in_stock is False


@pytest.mark.parametrize("button", ["Notify Me", "Sold Out", "Coming Soon"])
def test_flipkart_fallback_detects_out_of_stock(button):
    # No JSON-LD: stock status comes from the page text.
    html = f"""
    <html><body>
      <h1><span class="VU-ZEz">Google Fitbit Air</span></h1>
      <div class="Nx9bqj CxhGGd">₹13,999</div>
      <button>{button}</button>
    </body></html>
    """
    result = flipkart.extract(html, FLIPKART_URL)
    assert result.in_stock is False
    assert result.price == Decimal("13999.00")


def test_flipkart_fallback_in_stock():
    html = """
    <html><body>
      <h1><span class="VU-ZEz">Google Fitbit Air</span></h1>
      <div class="Nx9bqj CxhGGd">₹13,999</div>
      <button>Buy Now</button>
    </body></html>
    """
    assert flipkart.extract(html, FLIPKART_URL).in_stock is True


def test_flipkart_extract_bot_check():
    with pytest.raises(BlockedError):
        flipkart.extract("<html><title>Captcha</title></html>", FLIPKART_URL)


def test_flipkart_extract_not_a_product():
    with pytest.raises(ExtractionError):
        flipkart.extract("<html><body>hello</body></html>", FLIPKART_URL)

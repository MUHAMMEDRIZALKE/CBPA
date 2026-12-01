import re
from enum import StrEnum
from typing import List, Optional
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit


class Store(StrEnum):
    AMAZON = "amazon"
    FLIPKART = "flipkart"


# Share links that redirect to the real product page.
AMAZON_SHORT_HOSTS = {"amzn.in", "amzn.to", "amzn.eu", "amzn.com", "a.co"}
FLIPKART_SHORT_HOSTS = {"fkrt.it", "fkrt.cc", "fkrt.co"}

_AMAZON_HOST_RE = re.compile(r"^(?:[a-z0-9-]+\.)?amazon\.(?:[a-z]{2,3})(?:\.[a-z]{2})?$")
_ASIN_RE = re.compile(
    r"/(?:dp|gp/product|gp/aw/d|exec/obidos/asin|o/ASIN)/([A-Z0-9]{10})(?=[/?]|$)",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

AMAZON_CURRENCY_BY_TLD = {
    "in": "INR",
    "com": "USD",
    "co.uk": "GBP",
    "de": "EUR",
    "fr": "EUR",
    "it": "EUR",
    "es": "EUR",
    "nl": "EUR",
    "ca": "CAD",
    "com.au": "AUD",
    "co.jp": "JPY",
    "ae": "AED",
    "sa": "SAR",
    "sg": "SGD",
}


def extract_urls(text: str) -> List[str]:
    """Return every http(s) URL in a chat message, without trailing punctuation."""
    if not text:
        return []
    return [m.group(0).rstrip(".,;:!?)]}") for m in _URL_RE.finditer(text)]


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def detect_store(url: str) -> Optional[Store]:
    host = _host(url)
    if not host:
        return None
    if host in AMAZON_SHORT_HOSTS or _AMAZON_HOST_RE.match(host):
        return Store.AMAZON
    if host in FLIPKART_SHORT_HOSTS or host == "flipkart.com" or host.endswith(".flipkart.com"):
        return Store.FLIPKART
    return None


def amazon_currency(url: str) -> Optional[str]:
    host = _host(url)
    match = re.search(r"amazon\.(.+)$", host)
    return AMAZON_CURRENCY_BY_TLD.get(match.group(1)) if match else None


def normalize_url(url: str) -> str:
    """
    Reduce a product link to one canonical form so the same product is not
    tracked twice and tracking parameters (ref, tag, utm_*, ...) are dropped.
    Short/share links are returned unchanged; they are resolved by fetching.
    """
    url = url.strip()
    store = detect_store(url)
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()

    if store == Store.AMAZON and host not in AMAZON_SHORT_HOSTS:
        match = _ASIN_RE.search(parts.path)
        if match:
            domain = re.sub(r"^(?:www|m|smile)\.", "", host)
            return f"https://www.{domain}/dp/{match.group(1).upper()}"

    if store == Store.FLIPKART and host not in FLIPKART_SHORT_HOSTS:
        path = parts.path
        # dl.flipkart.com/dl/<slug>/p/<id> is the app deep-link form of the same page.
        if path.startswith("/dl/"):
            path = path[3:]
        if "/p/" in path:
            pid = parse_qs(parts.query).get("pid", [None])[0]
            query = urlencode({"pid": pid}) if pid else ""
            return urlunsplit(("https", "www.flipkart.com", path, query, ""))

    return url

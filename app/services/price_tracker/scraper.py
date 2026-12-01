from typing import Optional, Tuple

import httpx

from app.services.price_tracker.extractors import EXTRACTORS
from app.services.price_tracker.models import (
    BlockedError,
    FetchError,
    ScrapeResult,
    UnsupportedStoreError,
)
from app.services.price_tracker.urls import detect_store, normalize_url

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
}
_BLOCKED_STATUSES = {403, 429, 503, 529}


def make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers=_HEADERS,
        follow_redirects=True,
        timeout=httpx.Timeout(20.0, connect=10.0),
    )


async def fetch_html(url: str, client: httpx.AsyncClient) -> Tuple[str, str]:
    """Download a page; return (final URL after redirects, HTML)."""
    try:
        response = await client.get(url)
    except httpx.HTTPError as e:
        raise FetchError(f"couldn't reach the page ({e.__class__.__name__})") from e

    if response.status_code in _BLOCKED_STATUSES:
        raise BlockedError(f"the store refused the request (HTTP {response.status_code})")
    if response.status_code == 404:
        raise FetchError("the product page was not found (HTTP 404)")
    if response.status_code >= 400:
        raise FetchError(f"the store returned HTTP {response.status_code}")
    return str(response.url), response.text


async def scrape_product(url: str, client: Optional[httpx.AsyncClient] = None) -> ScrapeResult:
    """Fetch a supported product page and read its title, price and stock status."""
    store = detect_store(url)
    if store is None:
        raise UnsupportedStoreError("only Amazon and Flipkart links are supported")

    owns_client = client is None
    client = client or make_client()
    try:
        final_url, html = await fetch_html(normalize_url(url), client)
    finally:
        if owns_client:
            await client.aclose()

    # Share links (amzn.in, fkrt.it, ...) resolve to the real page via redirects.
    canonical = normalize_url(final_url) if detect_store(final_url) == store else normalize_url(url)
    return EXTRACTORS[store](html, canonical)

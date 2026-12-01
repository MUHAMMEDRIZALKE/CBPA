from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


class ScrapeError(Exception):
    """Base error for anything that stops us reading a product's price."""


class UnsupportedStoreError(ScrapeError):
    """The URL does not belong to a store we know how to read."""


class FetchError(ScrapeError):
    """The page could not be downloaded."""


class BlockedError(FetchError):
    """The store answered with a bot check / captcha instead of the product page."""


class ExtractionError(ScrapeError):
    """The page was downloaded but the price could not be found in it."""


@dataclass(frozen=True)
class ScrapeResult:
    store: str
    url: str  # canonical product URL
    title: str
    price: Optional[Decimal]  # None only when the product is out of stock and no price is shown
    currency: str
    in_stock: bool

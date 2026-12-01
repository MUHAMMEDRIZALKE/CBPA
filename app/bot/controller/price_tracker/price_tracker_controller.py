from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from app.core.config import settings
from app.crud.price_tracker import tracked_product_crud
from app.db.session import SessionLocal
from app.models.price_tracker import TrackedProduct
from app.services.price_tracker import (
    BlockedError,
    ScrapeError,
    detect_store,
    extract_urls,
    format_price,
    normalize_url,
    scrape_product,
)

UNSUPPORTED_STORE_MESSAGE = "I can only track Amazon and Flipkart product links for now."


def _short_id(product: TrackedProduct) -> str:
    return str(product.id)[:8]


def _check_interval_text() -> str:
    minutes = settings.PRICE_CHECK_INTERVAL_MINUTES
    if minutes % 60 == 0:
        hours = minutes // 60
        return "hour" if hours == 1 else f"{hours} hours"
    return f"{minutes} minutes"


def _price_line(product: TrackedProduct) -> str:
    if not product.in_stock:
        return f"out of stock (last price {format_price(product.current_price, product.currency_code)})"
    return format_price(product.current_price, product.currency_code)


class PriceTrackerController:
    def __init__(self, user_id: UUID | str):
        self.db = SessionLocal()
        self.user_id = UUID(str(user_id))

    async def track_product(self, url: Optional[str]) -> str:
        urls = extract_urls(url or "")
        url = urls[0] if urls else (url or "").strip()
        if not url:
            return "Please send me the Amazon or Flipkart product link you want to track."
        if not detect_store(url):
            return UNSUPPORTED_STORE_MESSAGE

        # Avoid a network round-trip when the link is already tracked and active.
        existing = tracked_product_crud.get_by_user_and_url(
            self.db, user_id=self.user_id, url=normalize_url(url)
        )
        if existing and not existing.is_deleted and existing.is_active:
            return self._already_tracking(existing)

        try:
            result = await scrape_product(url)
        except BlockedError:
            return (
                "The store blocked my request with a bot check. "
                "Please try again in a few minutes."
            )
        except ScrapeError as e:
            return f"I couldn't read the price from that page: {e}."

        # Share links only reveal their canonical URL after fetching.
        existing = tracked_product_crud.get_by_user_and_url(
            self.db, user_id=self.user_id, url=result.url
        )
        if existing and not existing.is_deleted and existing.is_active:
            return self._already_tracking(existing)

        if tracked_product_crud.count_active_for_user(self.db, user_id=self.user_id) >= settings.PRICE_TRACK_LIMIT_PER_USER:
            return (
                f"You're already tracking {settings.PRICE_TRACK_LIMIT_PER_USER} products, "
                "the maximum. Stop tracking one first."
            )

        product = tracked_product_crud.start_tracking(
            self.db,
            user_id=self.user_id,
            result=result,
            now=datetime.now(timezone.utc),
            existing=existing,
        )
        return (
            f"Tracking: {product.title}\n"
            f"Current price: {_price_line(product)}\n"
            f"I'll check every {_check_interval_text()} and message you when the price changes.\n"
            f"id: {_short_id(product)}"
        )

    def _already_tracking(self, product: TrackedProduct) -> str:
        return (
            f"You're already tracking this: {product.title}\n"
            f"Last price: {_price_line(product)} (id: {_short_id(product)})"
        )

    def list_products(self) -> str:
        products = tracked_product_crud.list_for_user(self.db, user_id=self.user_id)
        if not products:
            return "You're not tracking any products. Send me an Amazon or Flipkart link to start."

        lines = ["Products you're tracking:"]
        for idx, product in enumerate(products, start=1):
            status = "" if product.is_active else " ⏸ paused (send the link again to resume)"
            lines.append(
                f"{idx}. {product.title}\n"
                f"   {_price_line(product)} | {product.store} | id: {_short_id(product)}{status}\n"
                f"   {product.url}"
            )
        return "\n".join(lines)

    def untrack_product(self, product_id: Optional[str]) -> str:
        prefix = (product_id or "").strip()
        if not prefix:
            return "Please tell me the id of the product to stop tracking (see your tracked list)."

        matches = tracked_product_crud.find_by_id_prefix(
            self.db, user_id=self.user_id, prefix=prefix
        )
        if not matches:
            return "No tracked product with that id."
        if len(matches) > 1:
            lines = ["Several products match that id. Please send more characters:"]
            lines += [f"- {p.id} | {p.title}" for p in matches[:5]]
            return "\n".join(lines)

        product = tracked_product_crud.soft_delete(self.db, product=matches[0])
        return f"Stopped tracking: {product.title}"

    def __del__(self):
        if self.db:
            self.db.close()

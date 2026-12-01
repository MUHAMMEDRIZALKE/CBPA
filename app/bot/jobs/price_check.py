import asyncio
import logging
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from uuid import UUID

from telegram.error import TelegramError
from telegram.ext import ContextTypes

from app.core.config import settings
from app.crud.price_tracker import tracked_product_crud
from app.db.session import SessionLocal
from app.services.price_tracker import (
    ScrapeError,
    ScrapeResult,
    describe_change,
    make_client,
    scrape_product,
)

logger = logging.getLogger(__name__)

# How often the scheduler wakes up to look for products that are due.
# Each product is still only checked once per PRICE_CHECK_INTERVAL_MINUTES.
TICK_SECONDS = 15 * 60


@dataclass
class _Target:
    id: UUID
    url: str


@dataclass
class _Notification:
    chat_ids: List[str]
    text: str


def _load_due_targets() -> List[_Target]:
    # Small slack so a product checked just under one interval ago isn't skipped
    # until the following tick.
    cutoff = (
        datetime.now(timezone.utc)
        - timedelta(minutes=settings.PRICE_CHECK_INTERVAL_MINUTES)
        + timedelta(seconds=TICK_SECONDS / 2)
    )
    with SessionLocal() as db:
        products = tracked_product_crud.list_due_for_check(
            db, checked_before=cutoff, limit=settings.PRICE_CHECK_BATCH_SIZE
        )
        return [_Target(id=p.id, url=p.url) for p in products]


def _apply_result(
    product_id: UUID, result: Optional[ScrapeResult], error: Optional[Exception]
) -> Optional[_Notification]:
    """Persist one check and return the message to send, if any."""
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        product = tracked_product_crud.get(db, product_id)
        # The user may have untracked it while we were fetching.
        if product is None or product.is_deleted or not product.is_active:
            return None

        chat_ids = tracked_product_crud.chat_ids_for_user(db, user_id=product.user_id)

        if error is not None:
            paused = tracked_product_crud.record_failure(
                db,
                product=product,
                error=str(error) or error.__class__.__name__,
                now=now,
                max_failures=settings.PRICE_MAX_FAILURES,
            )
            if not paused:
                return None
            return _Notification(
                chat_ids,
                f"⚠️ I couldn't check the price of {product.title} for the last "
                f"{settings.PRICE_MAX_FAILURES} attempts ({error}), so I've paused tracking it.\n"
                f"Send me the link again to resume: {product.url}",
            )

        change = describe_change(
            old_price=product.current_price,
            new_price=result.price,
            was_in_stock=product.in_stock,
            in_stock=result.in_stock,
            currency=product.currency_code,
        )
        tracked_product_crud.record_check(
            db, product=product, result=result, now=now, changed=change is not None
        )
        if change is None:
            return None
        return _Notification(chat_ids, f"{change}\n{product.title}\n{product.url}")


async def check_prices(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Scheduler job: re-check every product that is due and notify on changes."""
    targets = await asyncio.to_thread(_load_due_targets)
    if not targets:
        return
    logger.info("Checking prices for %d product(s)", len(targets))

    semaphore = asyncio.Semaphore(settings.PRICE_CHECK_CONCURRENCY)

    async with make_client() as client:

        async def check(target: _Target):
            async with semaphore:
                # Spread requests out so we look less like a bot.
                await asyncio.sleep(random.uniform(1.0, 4.0))
                try:
                    return target, await scrape_product(target.url, client), None
                except ScrapeError as e:
                    logger.warning("Price check failed for %s: %s", target.url, e)
                    return target, None, e
                except Exception as e:  # keep one bad page from killing the batch
                    logger.exception("Unexpected error checking %s", target.url)
                    return target, None, e

        results = await asyncio.gather(*(check(t) for t in targets))

    for target, result, error in results:
        try:
            notification = await asyncio.to_thread(_apply_result, target.id, result, error)
        except Exception:
            logger.exception("Failed to save price check for %s", target.id)
            continue
        if notification is None:
            continue
        for chat_id in notification.chat_ids:
            try:
                await context.bot.send_message(chat_id=chat_id, text=notification.text)
            except TelegramError as e:
                logger.warning("Could not notify chat %s: %s", chat_id, e)

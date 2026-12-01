from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.price_tracker import PriceHistory, TrackedProduct
from app.models.user import TelegramUser
from app.services.price_tracker import ScrapeResult


class CRUDTrackedProduct(CRUDBase[TrackedProduct, BaseModel, BaseModel]):
    def get_by_user_and_url(
        self, db: Session, *, user_id: UUID, url: str
    ) -> Optional[TrackedProduct]:
        """Includes soft-deleted rows so re-tracking a product revives it."""
        return (
            db.query(TrackedProduct)
            .filter(TrackedProduct.user_id == user_id, TrackedProduct.url == url)
            .first()
        )

    def count_active_for_user(self, db: Session, *, user_id: UUID) -> int:
        return (
            db.query(TrackedProduct)
            .filter(
                TrackedProduct.user_id == user_id,
                TrackedProduct.is_deleted.is_(False),
                TrackedProduct.is_active.is_(True),
            )
            .count()
        )

    def list_for_user(self, db: Session, *, user_id: UUID) -> List[TrackedProduct]:
        return (
            db.query(TrackedProduct)
            .filter(
                TrackedProduct.user_id == user_id,
                TrackedProduct.is_deleted.is_(False),
            )
            .order_by(TrackedProduct.created_at)
            .all()
        )

    def find_by_id_prefix(
        self, db: Session, *, user_id: UUID, prefix: str
    ) -> List[TrackedProduct]:
        return (
            db.query(TrackedProduct)
            .filter(
                TrackedProduct.user_id == user_id,
                TrackedProduct.is_deleted.is_(False),
                cast(TrackedProduct.id, String).like(f"{prefix}%"),
            )
            .all()
        )

    def list_due_for_check(
        self, db: Session, *, checked_before: datetime, limit: int
    ) -> List[TrackedProduct]:
        return (
            db.query(TrackedProduct)
            .filter(
                TrackedProduct.is_deleted.is_(False),
                TrackedProduct.is_active.is_(True),
                or_(
                    TrackedProduct.last_checked_at.is_(None),
                    TrackedProduct.last_checked_at < checked_before,
                ),
            )
            .order_by(TrackedProduct.last_checked_at.asc().nullsfirst())
            .limit(limit)
            .all()
        )

    def start_tracking(
        self,
        db: Session,
        *,
        user_id: UUID,
        result: ScrapeResult,
        now: datetime,
        existing: Optional[TrackedProduct] = None,
    ) -> TrackedProduct:
        """Create a tracked product (or revive a deleted/paused one) from a fresh scrape."""
        product = existing or TrackedProduct(user_id=user_id, url=result.url)
        product.store = result.store
        product.title = result.title
        product.currency_code = result.currency
        product.current_price = result.price
        product.in_stock = result.in_stock
        product.last_checked_at = now
        product.last_error = None
        product.consecutive_failures = 0
        product.is_active = True
        product.is_deleted = False
        product.price_history.append(
            PriceHistory(price=result.price, in_stock=result.in_stock, checked_at=now)
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product

    def record_check(
        self,
        db: Session,
        *,
        product: TrackedProduct,
        result: ScrapeResult,
        now: datetime,
        changed: bool,
    ) -> TrackedProduct:
        """Store a successful check. A history row is written only when something changed."""
        if result.price is not None:
            product.current_price = result.price
        product.in_stock = result.in_stock
        product.title = result.title
        product.last_checked_at = now
        product.last_error = None
        product.consecutive_failures = 0
        if changed:
            product.price_history.append(
                PriceHistory(price=result.price, in_stock=result.in_stock, checked_at=now)
            )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product

    def record_failure(
        self,
        db: Session,
        *,
        product: TrackedProduct,
        error: str,
        now: datetime,
        max_failures: int,
    ) -> bool:
        """Store a failed check. Returns True if this failure paused the product."""
        product.last_checked_at = now
        product.last_error = error[:255]
        product.consecutive_failures = (product.consecutive_failures or 0) + 1
        paused = product.consecutive_failures >= max_failures
        if paused:
            product.is_active = False
        db.add(product)
        db.commit()
        return paused

    def soft_delete(self, db: Session, *, product: TrackedProduct) -> TrackedProduct:
        product.is_deleted = True
        product.is_active = False
        db.add(product)
        db.commit()
        db.refresh(product)
        return product

    def chat_ids_for_user(self, db: Session, *, user_id: UUID) -> List[str]:
        """Telegram chat ids to notify; in private chats the chat id equals the user id."""
        rows = (
            db.query(TelegramUser.telegram_id)
            .filter(
                TelegramUser.user_id == user_id,
                TelegramUser.is_deleted.is_not(True),
            )
            .all()
        )
        return [row[0] for row in rows]


tracked_product_crud = CRUDTrackedProduct(TrackedProduct)

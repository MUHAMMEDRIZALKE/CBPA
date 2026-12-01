import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class TrackedProduct(Base, TimestampMixin):
    __tablename__ = "tracked_products"
    __table_args__ = (
        UniqueConstraint("user_id", "url", name="uq_tracked_products_user_url"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    store = Column(String(20), nullable=False)
    url = Column(String(1000), nullable=False)
    title = Column(String(500), nullable=False)
    currency_code = Column(String(3), nullable=False)
    current_price = Column(Numeric(12, 2), nullable=True)
    in_stock = Column(Boolean, nullable=False, default=True)
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(String(255), nullable=True)
    consecutive_failures = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    is_deleted = Column(Boolean, nullable=False, default=False)

    user = relationship("User")
    price_history = relationship(
        "PriceHistory",
        back_populates="product",
        order_by="PriceHistory.checked_at",
        cascade="all, delete-orphan",
    )


class PriceHistory(Base):
    __tablename__ = "price_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tracked_products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    price = Column(Numeric(12, 2), nullable=True)
    in_stock = Column(Boolean, nullable=False)
    checked_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    product = relationship("TrackedProduct", back_populates="price_history")

from decimal import Decimal
from typing import Optional

from app.services.price_tracker.pricing import format_price


def describe_change(
    old_price: Optional[Decimal],
    new_price: Optional[Decimal],
    was_in_stock: bool,
    in_stock: bool,
    currency: str,
) -> Optional[str]:
    """
    Return a human-readable summary of what changed between two checks,
    or None if nothing the user cares about changed.
    """
    lines = []

    if was_in_stock and not in_stock:
        lines.append("🚫 Now out of stock")
    elif not was_in_stock and in_stock:
        lines.append(f"✅ Back in stock at {format_price(new_price, currency)}")

    if new_price is not None and old_price is not None and new_price != old_price:
        diff = new_price - old_price
        pct = diff / old_price * 100 if old_price else Decimal(0)
        icon, verb = ("📉", "dropped") if diff < 0 else ("📈", "went up")
        lines.append(
            f"{icon} Price {verb}: {format_price(old_price, currency)} → "
            f"{format_price(new_price, currency)} ({pct:+.1f}%)"
        )
    elif new_price is not None and old_price is None and in_stock and was_in_stock:
        lines.append(f"💰 Price now shown: {format_price(new_price, currency)}")

    return "\n".join(lines) if lines else None

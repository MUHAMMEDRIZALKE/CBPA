"""Database-backed tests for the price tracker controller and scheduled check."""
import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest

from app.bot.controller.price_tracker import price_tracker_controller as controller_module
from app.bot.controller.price_tracker.price_tracker_controller import PriceTrackerController
from app.bot.jobs import price_check
from app.db.session import SessionLocal
from app.models.price_tracker import PriceHistory, TrackedProduct
from app.models.user import TelegramUser, User
from app.services.price_tracker import BlockedError, ScrapeResult, Store

URL = "https://www.amazon.in/dp/B0FC2W8WJM"


def _result(price="1199", in_stock=True, url=URL):
    return ScrapeResult(
        store=Store.AMAZON,
        url=url,
        title="boAt Rockerz 411",
        price=Decimal(price) if price is not None else None,
        currency="INR",
        in_stock=in_stock,
    )


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def user(db):
    unique_id = str(uuid4())[:8]
    user = User(username=f"user_price_{unique_id}")
    db.add(user)
    db.commit()
    db.add(TelegramUser(telegram_id=f"tg_{unique_id}", user_id=user.id))
    db.commit()
    db.refresh(user)
    yield user

    # Remove everything this test created so the running bot's scheduler never
    # tries to check (and notify about) these fake products.
    db.rollback()
    product_ids = [p.id for p in db.query(TrackedProduct.id).filter(TrackedProduct.user_id == user.id)]
    if product_ids:
        db.query(PriceHistory).filter(PriceHistory.product_id.in_(product_ids)).delete(synchronize_session=False)
        db.query(TrackedProduct).filter(TrackedProduct.id.in_(product_ids)).delete(synchronize_session=False)
    db.query(TelegramUser).filter(TelegramUser.user_id == user.id).delete(synchronize_session=False)
    db.query(User).filter(User.id == user.id).delete(synchronize_session=False)
    db.commit()


@pytest.fixture
def fake_scrape(monkeypatch):
    """Replace the network scrape with a queue of canned results/errors."""
    queue = []

    async def _scrape(url, client=None):
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(controller_module, "scrape_product", _scrape)
    monkeypatch.setattr(price_check, "scrape_product", _scrape)
    return queue


def test_track_product_creates_and_dedupes(db, user, fake_scrape):
    fake_scrape.append(_result())
    controller = PriceTrackerController(user.id)

    msg = asyncio.run(controller.track_product(f"{URL}/ref=sr_1_3?tag=aff-21"))
    assert "Tracking: boAt Rockerz 411" in msg
    assert "₹1,199" in msg

    product = db.query(TrackedProduct).filter(TrackedProduct.user_id == user.id).one()
    assert product.url == URL
    assert len(product.price_history) == 1

    # Same product again (different tracking params) is recognised without fetching.
    msg = asyncio.run(controller.track_product(f"{URL}?th=1"))
    assert "already tracking" in msg
    assert fake_scrape == []


def test_track_product_unsupported_and_blocked(user, fake_scrape):
    controller = PriceTrackerController(user.id)
    assert "only track Amazon and Flipkart" in asyncio.run(controller.track_product("https://example.com/x"))

    fake_scrape.append(BlockedError("bot check"))
    assert "blocked" in asyncio.run(controller.track_product(URL))


def test_list_and_untrack(db, user, fake_scrape):
    fake_scrape.append(_result())
    controller = PriceTrackerController(user.id)
    asyncio.run(controller.track_product(URL))
    product = db.query(TrackedProduct).filter(TrackedProduct.user_id == user.id).one()

    listing = controller.list_products()
    assert "boAt Rockerz 411" in listing and str(product.id)[:8] in listing

    assert "Stopped tracking" in controller.untrack_product(str(product.id)[:8])
    assert "not tracking any products" in controller.list_products()

    # Tracking it again revives the same row.
    fake_scrape.append(_result(price="999"))
    assert "Tracking:" in asyncio.run(controller.track_product(URL))
    db.expire_all()
    revived = db.query(TrackedProduct).filter(TrackedProduct.user_id == user.id).one()
    assert revived.id == product.id and not revived.is_deleted and revived.current_price == Decimal("999")


def test_scheduled_check_notifies_on_change(db, user, fake_scrape):
    fake_scrape.append(_result(price="1199"))
    asyncio.run(PriceTrackerController(user.id).track_product(URL))
    product = db.query(TrackedProduct).filter(TrackedProduct.user_id == user.id).one()

    # Unchanged price: no notification, no new history row.
    assert price_check._apply_result(product.id, _result(price="1199"), None) is None

    note = price_check._apply_result(product.id, _result(price="999"), None)
    assert note is not None
    assert "dropped" in note.text and "₹1,199 → ₹999" in note.text
    assert note.chat_ids == [db.query(TelegramUser.telegram_id).filter(TelegramUser.user_id == user.id).scalar()]

    db.expire_all()
    history = db.query(PriceHistory).filter(PriceHistory.product_id == product.id).all()
    assert [h.price for h in history] == [Decimal("1199.00"), Decimal("999.00")]


def test_scheduled_check_pauses_after_repeated_failures(db, user, fake_scrape, monkeypatch):
    monkeypatch.setattr(price_check.settings, "PRICE_MAX_FAILURES", 2)
    fake_scrape.append(_result())
    asyncio.run(PriceTrackerController(user.id).track_product(URL))
    product = db.query(TrackedProduct).filter(TrackedProduct.user_id == user.id).one()

    assert price_check._apply_result(product.id, None, BlockedError("bot check")) is None
    note = price_check._apply_result(product.id, None, BlockedError("bot check"))
    assert note is not None and "paused" in note.text

    db.expire_all()
    assert db.get(TrackedProduct, product.id).is_active is False

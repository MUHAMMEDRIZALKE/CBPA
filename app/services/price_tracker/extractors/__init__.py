from typing import Callable, Dict

from app.services.price_tracker.extractors import amazon, flipkart
from app.services.price_tracker.models import ScrapeResult
from app.services.price_tracker.urls import Store

EXTRACTORS: Dict[Store, Callable[[str, str], ScrapeResult]] = {
    Store.AMAZON: amazon.extract,
    Store.FLIPKART: flipkart.extract,
}

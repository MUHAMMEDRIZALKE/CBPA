import re
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

_NUMBER_RE = re.compile(r"\d[\d.,]*")
_CENT = Decimal("0.01")

CURRENCY_SYMBOLS = {
    "INR": "₹",
    "USD": "$",
    "GBP": "£",
    "EUR": "€",
    "JPY": "¥",
}


def parse_price(value: Any) -> Optional[Decimal]:
    """
    Parse a displayed price such as "₹1,299.00", "Rs. 1,00,000", "1.299,00 €"
    or a JSON number into a Decimal rounded to 2 places.
    """
    if value is None:
        return None
    match = _NUMBER_RE.search(str(value))
    if not match:
        return None
    s = match.group(0).rstrip(".,")

    if "," in s and "." in s:
        # Whichever separator comes last is the decimal separator.
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        head, _, tail = s.rpartition(",")
        if s.count(",") == 1 and len(tail) == 2:
            s = f"{head}.{tail}"  # "12,50" -> decimal comma
        else:
            s = s.replace(",", "")  # "1,299" / "1,00,000" -> grouping
    elif s.count(".") > 1:
        s = s.replace(".", "")  # "1.299.000" -> grouping

    try:
        return Decimal(s).quantize(_CENT)
    except InvalidOperation:
        return None


def format_price(price: Optional[Decimal], currency: str) -> str:
    if price is None:
        return "n/a"
    symbol = CURRENCY_SYMBOLS.get(currency)
    amount = f"{price:,.0f}" if price == price.to_integral_value() else f"{price:,.2f}"
    return f"{symbol}{amount}" if symbol else f"{amount} {currency}"

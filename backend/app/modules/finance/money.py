from decimal import Decimal
from enum import StrEnum


class Currency(StrEnum):
    IRR = "IRR"
    IRT = "IRT"
    USD = "USD"


def convert_amount(amount: Decimal, source: Currency, target: Currency) -> Decimal:
    """Apply the owner-confirmed rial/toman ratio without rounding."""
    if source == target:
        return amount
    if Currency.USD in {source, target}:
        raise ValueError("USD conversion requires an explicit exchange-rate policy")
    return amount * 10 if source == Currency.IRT else amount / 10

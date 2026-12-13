import re
from decimal import Decimal


def parse_amount(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\.[0-9]{2}", value):
        raise ValueError("amount must be a rupee string with two decimal places")
    amount = Decimal(value)
    if amount <= 0:
        raise ValueError("amount must be positive")
    return amount


def to_paise(value):
    numerator, denominator = Decimal(value).as_integer_ratio()
    return numerator * 100 // denominator


def format_paise(paise):
    rupees, remainder = divmod(paise, 100)
    return f"{rupees}.{remainder:02d}"

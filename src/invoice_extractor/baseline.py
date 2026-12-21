import re
from decimal import Decimal

from invoice_extractor.money import parse_amount

TOTAL_LINE = re.compile(r"\btotal\b", re.IGNORECASE)
AMOUNT_TOKEN = re.compile(r"-?\d[\d.,]*\d|\d")


def amounts_in(text: str) -> list[Decimal]:
    """Every token in the text that parses as an amount."""
    found = []
    for token in AMOUNT_TOKEN.findall(text):
        try:
            found.append(parse_amount(token))
        except ValueError:
            pass  # not a valid amount; skip it
    return found


def extract_total(text: str) -> Decimal | None:
    candidate = None
    for line in text.splitlines():
        if TOTAL_LINE.search(line):
            amounts = amounts_in(line)
            if amounts:
                candidate = amounts[-1]  # keep overwriting, so the last total line wins
    return candidate
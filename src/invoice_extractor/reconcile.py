from decimal import Decimal

from invoice_extractor.schema import Receipt

TOLERANCE = Decimal(1)  # 1 rupiah: amounts are exact, so only rounding should differ


def expected_totals(r: Receipt) -> list[Decimal]:
    """Every total the receipt's other numbers could justify."""
    candidates: list[Decimal] = []

    items_sum = None
    if r.items and all(item.price is not None for item in r.items):
        items_sum = sum(item.price for item in r.items)
        candidates.append(items_sum)

    if r.subtotal is not None:
        candidates.append(r.subtotal)

    base = r.subtotal if r.subtotal is not None else items_sum
    if base is not None:
        extras = (r.tax or 0) + (r.service or 0) - abs(r.discount or 0)
        candidates.append(base + extras)

    return candidates


def total_is_consistent(r: Receipt) -> bool:
    if r.total is None:
        return False
    return any(abs(c - r.total) <= TOLERANCE for c in expected_totals(r))
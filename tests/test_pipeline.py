from decimal import Decimal

from invoice_extractor.pipeline import route
from invoice_extractor.schema import LineItem, Receipt


def receipt(total, *prices):
    items = [LineItem(name=f"item{i}", price=Decimal(p)) for i, p in enumerate(prices)]
    return Receipt(items=items, total=None if total is None else Decimal(total))


def test_grounded_consistent_total_is_auto_accepted():
    assert route(receipt(28000, 24000, 4000), []) == ("auto_accept", [])


def test_inconsistent_total_goes_to_review():
    decision, reasons = route(receipt(26000, 24000, 4000), [])
    assert decision == "review" and "arithmetic" in reasons[0]


def test_ungrounded_total_goes_to_review():
    decision, reasons = route(receipt(28000, 24000, 4000), ["total: '28,000' not found in OCR text"])
    assert decision == "review" and any("verbatim" in r for r in reasons)


def test_missing_total_goes_to_review():
    assert route(receipt(None, 5000), []) == ("review", ["no total found"])
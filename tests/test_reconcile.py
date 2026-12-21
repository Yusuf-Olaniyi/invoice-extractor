from decimal import Decimal

from invoice_extractor.reconcile import total_is_consistent
from invoice_extractor.schema import LineItem, Receipt


def items(*prices):
    return [LineItem(name=f"item{i}", price=Decimal(p)) for i, p in enumerate(prices)]


def test_items_sum_to_total():
    # Receipt 2 from CORD: 24,000 + 4,000 add-on = 28,000
    assert total_is_consistent(Receipt(items=items(24000, 4000), total=Decimal(28000)))


def test_ocr_digit_error_is_caught():
    # Same receipt with the OCR's misread total
    assert not total_is_consistent(Receipt(items=items(24000, 4000), total=Decimal(26000)))


def test_tax_added_on_top():
    r = Receipt(items=items(100000), subtotal=Decimal(100000), tax=Decimal(10000), total=Decimal(110000))
    assert total_is_consistent(r)


def test_one_digit_error_is_not_within_tolerance():
    # Receipt 14: true 281,435, LLM said 281,455
    assert not total_is_consistent(Receipt(items=items(281435), total=Decimal(281455)))


def test_missing_total_cannot_be_verified():
    assert not total_is_consistent(Receipt(items=items(5000)))


def test_unknown_item_price_and_no_subtotal_cannot_be_verified():
    r = Receipt(items=[LineItem(name="TEA", price=None)], total=Decimal(5000))
    assert not total_is_consistent(r)
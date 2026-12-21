import json
from unittest.mock import Mock

import pytest

from invoice_extractor.llm_extract import ExtractionError, extract_receipt


def llm_returning(**fields):
    base = {"items": [], "subtotal": None, "tax": None, "service": None, "discount": None, "total": None}
    base.update(fields)
    return Mock(return_value=json.dumps(base))


def test_amounts_are_converted_by_our_parser():
    llm = llm_returning(items=[{"name": "TEA", "quantity": "2", "price": "5.000"}], total="10,000")
    receipt, issues = extract_receipt("TEA 2 5.000\nTOTAL 10,000", llm)
    assert receipt.items[0].price == 5000
    assert receipt.items[0].quantity == 2
    assert receipt.total == 10000
    assert issues == []


def test_ocr_text_is_inside_the_prompt():
    llm = llm_returning()
    extract_receipt("TOTAL 28,000", llm)
    prompt = llm.call_args.args[0]
    assert "<receipt>\nTOTAL 28,000\n</receipt>" in prompt


def test_unparseable_amount_becomes_none_and_is_reported():
    llm = llm_returning(items=[{"name": "TEA", "quantity": "2", "price": "5,000"}], tax="6,818,0")
    receipt, issues = extract_receipt("TEA 2 5,000\nTAX 6,818,0", llm)
    assert receipt.tax is None
    assert len(issues) == 1 and "tax" in issues[0]


def test_invalid_json_raises_extraction_error():
    llm = Mock(return_value="not json")
    with pytest.raises(ExtractionError):
        extract_receipt("ocr text", llm)


def test_amount_not_in_ocr_text_is_flagged():
    llm = llm_returning(total="26,000")
    receipt, issues = extract_receipt("TOTAL 28,000", llm)
    assert receipt.total == 26000  # kept, so a human can review it
    assert len(issues) == 1 and "not found" in issues[0]
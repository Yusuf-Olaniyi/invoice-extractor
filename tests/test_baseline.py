from invoice_extractor.baseline import extract_total

RECEIPT_0_OCR = """-TICKET CP
TOTAL DIS: $ “40.000
ie 5.455
Subtotal rns
TOTAL caty 2.00 60,000
~ EDC CINB NIAGA No: xx7730 60.000
"""


def test_takes_last_amount_on_last_total_line():
    assert extract_total(RECEIPT_0_OCR) == 60000


def test_ignores_subtotal():
    assert extract_total("Subtotal 5,000\nTOTAL 28,000") == 28000


def test_subtotal_alone_is_not_a_total():
    assert extract_total("Subtotal 5,000") is None


def test_no_total_line_returns_none():
    assert extract_total("CASH 100,000") is None
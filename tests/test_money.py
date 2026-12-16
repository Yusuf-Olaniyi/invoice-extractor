from decimal import Decimal

import pytest

from invoice_extractor.money import parse_amount


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("60.000", 60000),
        ("24,000", 24000),
        ("17500", 17500),
        ("1.250.000", 1250000),
        ("-60.000", -60000),
        (" 28,000 ", 28000),
        ("Rp 15.000", 15000),
        ("Rp. 91,000", 91000),
        ("Rp.56.000", 56000),
        ("47619.00", 47619),
        ("45,000.00", 45000),
        ("9.500,00", 9500),
        ("48982.68", Decimal("48982.68")),
        ("60.00", 60),
        ("*46000", 46000),
        ("-", 0),
        ("(0)", 0),
        ("(1,500)", -1500),
    ],
)
def test_parses_valid_amounts(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["12.5", "", "abc", "1,2345", "1.000.00", "1,000,00", "1.000,000"],
)
def test_rejects_invalid_amounts(raw):
    with pytest.raises(ValueError):
        parse_amount(raw)

    
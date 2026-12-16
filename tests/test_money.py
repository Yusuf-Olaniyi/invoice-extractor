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
    ],
)
def test_parses_valid_amounts(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize("raw", ["12.5", "", "abc", "60.00", "1,2345"])
def test_rejects_invalid_amounts(raw):
    with pytest.raises(ValueError):
        parse_amount(raw)
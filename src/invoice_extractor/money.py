import re
from decimal import Decimal

# Optional "Rp" (with or without a dot), optional spaces, optional leading "*"
PREFIX = re.compile(r"^(?:Rp\.?\s*)?\*?")

AMOUNT = re.compile(
    r"(?P<sign>-)?"
    # either: digits grouped in threes by ONE separator style...
    r"(?P<whole>\d{1,3}(?:(?P<sep>[.,])\d{3})(?:(?P=sep)\d{3})*"
    # ...or plain digits with no grouping
    r"|\d+)"
    # optional decimal part: a separator followed by exactly 2 digits
    r"(?:(?P<dec>[.,])(?P<cents>\d{2}))?"
)


def parse_amount(raw: str) -> Decimal:
    text = PREFIX.sub("", raw.strip()).strip()

    if text == "-":                                    # a dash means "none" on a receipt
        return Decimal(0)
    negative = text.startswith("(") and text.endswith(")")
    if negative:                                       # accounting brackets mean negative
        text = text[1:-1].strip()

    m = AMOUNT.fullmatch(text)
    if not m:
        raise ValueError(f"Invalid amount: {raw!r}")
    if m["sep"] and m["dec"] and m["sep"] == m["dec"]:
        raise ValueError(f"Ambiguous separators: {raw!r}")
    
    whole = Decimal(m["whole"].replace(".", "").replace(",", ""))
    cents = Decimal(m["cents"]) / 100 if m["cents"] else Decimal(0)
    value = whole + cents
    if m["sign"]:
        value = -value
    return -value if negative else value

def parse_or_report(field: str, raw, issues: list[str]) -> Decimal | None:
    """Parse an amount; on failure, record an issue and return None instead of raising."""
    if raw is None:
        return None
    try:
        return parse_amount(str(raw))
    except ValueError:
        issues.append(f"{field}: could not parse {raw!r}")
        return None
import re

THOUSANDS = re.compile(r"-?\d{1,3}([.,]\d{3})*")
PLAIN = re.compile(r"-?\d+")


def parse_amount(raw: str) -> int:
    text = raw.strip()
    if text.startswith("Rp"):
        text = text[2:].strip()   
        
    if not (THOUSANDS.fullmatch(text) or PLAIN.fullmatch(text)):
        raise ValueError(f"Invalid amount: {raw!r}")

    return int(text.replace(".", "").replace(",", ""))
from typing import Literal

from invoice_extractor.reconcile import total_is_consistent
from invoice_extractor.schema import Receipt

Decision = Literal["auto_accept", "review"]


def route(receipt: Receipt, issues: list[str]) -> tuple[Decision, list[str]]:
    """Auto-accept only a grounded, arithmetically consistent total; otherwise say why not."""
    reasons: list[str] = []
    if receipt.total is None:
        reasons.append("no total found")
    else:
        if any(issue.startswith("total:") for issue in issues):
            reasons.append("total not found verbatim in the OCR text")
        if not total_is_consistent(receipt):
            reasons.append("total does not match the receipt's own arithmetic")
    return ("review" if reasons else "auto_accept"), reasons
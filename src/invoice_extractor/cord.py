import re

from invoice_extractor.money import parse_amount,parse_or_report
from invoice_extractor.schema import LineItem, Receipt

QUANTITY = re.compile(r"(\d+)\s*[xX]?")


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def merge_parts(value) -> dict:
    """sub_total / total can be a dict or a list of dicts; merge them into one dict."""
    merged = {}
    for part in as_list(value):
        if isinstance(part, dict):
            merged.update(part)
    return merged


def parse_quantity(raw) -> int | None:
    if raw is None:
        return None
    m = QUANTITY.fullmatch(str(raw).strip())
    return int(m.group(1)) if m else None


def receipt_from_cord(gt: dict) -> tuple[Receipt, list[str]]:
    issues: list[str] = []


    items: list[LineItem] = []
    for item in as_list(gt.get("menu")):
        # TODO 1: append a LineItem for the item itself (name, quantity, price)
        items.append(LineItem(
            name=item.get("nm", ""),
            quantity=parse_quantity(item.get("cnt")),
            price=parse_or_report("price", item.get("price"), issues),
            is_addon=False,
        ))
        # TODO 2: then append one LineItem per add-on in item.get("sub"), with is_addon=True
        for addon in as_list(item.get("sub")):
            items.append(LineItem(
                name=addon.get("nm", ""),
                quantity=parse_quantity(addon.get("cnt")),
                price=parse_or_report("price", addon.get("price"), issues),
                is_addon=True,
            ))

    sub_total = merge_parts(gt.get("sub_total"))
    total = merge_parts(gt.get("total"))

    receipt = Receipt(
        items=items,
        subtotal=parse_or_report("subtotal", sub_total.get("subtotal_price"), issues),
        tax=parse_or_report("tax", sub_total.get("tax_price"), issues   ),
        service=parse_or_report("service", sub_total.get("service_price"), issues),
        discount=parse_or_report("discount", sub_total.get("discount_price"), issues),
        total=parse_or_report("total", total.get("total_price"), issues),
    )
    return receipt, issues
from decimal import Decimal

from pydantic import BaseModel


class LineItem(BaseModel):
    name: str
    quantity: int | None = None
    price: Decimal | None = None
    is_addon: bool = False


class Receipt(BaseModel):
    items: list[LineItem]
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    service: Decimal | None = None
    discount: Decimal | None = None
    total: Decimal | None = None
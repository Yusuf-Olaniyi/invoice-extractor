from pydantic import BaseModel


class LineItem(BaseModel):
    name: str
    quantity: int | None = None
    price: int | None = None
    is_addon: bool = False


class Receipt(BaseModel):
    items: list[LineItem]
    subtotal: int | None = None
    tax: int | None = None
    service: int | None = None
    discount: int | None = None
    total: int | None = None
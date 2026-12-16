from invoice_extractor.cord import receipt_from_cord
from invoice_extractor.schema import LineItem

RECEIPT_0 = {
    "menu": {"nm": "-TICKET CP", "num": "901016", "cnt": "2", "price": "60.000", "itemsubtotal": "60.000"},
    "sub_total": {"subtotal_price": "60.000", "discount_price": "-60.000", "tax_price": "5.455"},
    "total": {"total_price": "60.000", "creditcardprice": "60.000", "menuqty_cnt": "2.00"},
}
RECEIPT_1 = {
    "menu": [
        {"nm": "J.STB PROMO", "price": "17500"},
        {"nm": "Y.B.BAT", "price": "46000"},
        {"nm": "Y.BASO PROM", "price": "27500"},
    ],
    "total": {"total_price": "91000", "cashprice": "91000"},
}
RECEIPT_2 = {
    "menu": {
        "nm": "JASMINE MT ( L )", "cnt": "1", "price": "24,000",
        "sub": {"nm": "COCONUT JELLY ( L )", "price": "4,000"},
    },
    "sub_total": {"subtotal_price": "28,000"},
    "total": {"total_price": "28,000", "cashprice": "100,000", "changeprice": "72,000", "menuqty_cnt": "1"},
}


def test_single_item_dict_with_totals():
    receipt, issues = receipt_from_cord(RECEIPT_0)
    assert receipt.items == [LineItem(name="-TICKET CP", quantity=2, price=60000)]
    assert (receipt.subtotal, receipt.tax, receipt.discount, receipt.total) == (60000, 5455, -60000, 60000)
    assert issues == []


def test_item_list_without_quantities():
    receipt, _ = receipt_from_cord(RECEIPT_1)
    assert [i.price for i in receipt.items] == [17500, 46000, 27500]
    assert all(i.quantity is None for i in receipt.items)
    assert receipt.total == 91000
    assert receipt.subtotal is None


def test_addon_is_flattened():
    receipt, _ = receipt_from_cord(RECEIPT_2)
    assert receipt.items == [
        LineItem(name="JASMINE MT ( L )", quantity=1, price=24000),
        LineItem(name="COCONUT JELLY ( L )", price=4000, is_addon=True),
    ]


def test_unparseable_label_becomes_none_and_is_reported():
    gt = {"menu": {"nm": "TEA", "price": "5,000"}, "sub_total": {"discount_price": "(0)"}}
    receipt, issues = receipt_from_cord(gt)
    assert receipt.discount is None
    assert len(issues) == 1 and "discount" in issues[0]


def test_quantity_with_x_suffix():
    receipt, _ = receipt_from_cord({"menu": {"nm": "TEA", "cnt": "1X", "price": "5,000"}})
    assert receipt.items[0].quantity == 1
    
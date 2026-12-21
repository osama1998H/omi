import json
from decimal import Decimal

from shop.checkout import Order, OrderLine, OrderStatus, Return
from shop.customers import Customer
from shop.invoices import invoice_dict, render_json, render_text


def eur_order(credit_applied=0):
    return Order(
        id="O0001",
        customer_id="C0001",
        lines=[
            OrderLine("TEA", "Tea", 2, 202, 404, 0),
            OrderLine("CUP", "Cup", 1, 1000, 1000, 0),
        ],
        subtotal=1404,
        discount=0,
        tax=140,
        total=1544,
        placed_on="2026-05-01",
        status=OrderStatus.SHIPPED,
        payment_ref="PAY-0001",
        currency="EUR",
        exchange_rate=Decimal("0.9"),
        credit_applied=credit_applied,
    )


def usd_order():
    return Order(
        id="O0002",
        customer_id="C0002",
        lines=[OrderLine("PEN", "Pen", 3, 333, 999, 0)],
        subtotal=999,
        discount=0,
        tax=100,
        total=1099,
        placed_on="2026-05-02",
        status=OrderStatus.SHIPPED,
    )


CUSTOMER = Customer("C0001", "Ben", "ben@example.com", currency="EUR")
OTHER = Customer("C0002", "Ada", "ada@example.com")


def ret(rid, order_id, amount, refund_to="gateway", currency="EUR"):
    return Return(rid, order_id, "C0001", {"TEA": 1}, amount, currency, refund_to)


def test_plain_invoice_is_unchanged_without_returns_or_credit():
    base = render_text(eur_order(), CUSTOMER)
    assert render_text(eur_order(), CUSTOMER, None) == base
    assert render_text(eur_order(), CUSTOMER, []) == base
    assert render_text(eur_order(), CUSTOMER, [ret("R0001", "O0099", 5)]) == base
    assert base.endswith("Rate: 1 USD = 0.9 EUR\n")
    assert "Credit applied" not in base and "Net total" not in base


def test_returns_are_listed_after_the_totals():
    returns = [ret("R0002", "O0001", 222), ret("R0001", "O0001", 222), ret("R0003", "O0099", 7)]
    text = render_text(eur_order(), CUSTOMER, returns)
    lines = text.splitlines()
    assert "Return R0003" not in text
    tail = lines[lines.index("Rate: 1 USD = 0.9 EUR") + 1 :]
    assert tail == ["Return R0001: 2.22 EUR", "Return R0002: 2.22 EUR", "Net total: 11.00 EUR"]


def test_credit_lines_come_before_return_lines_and_after_codes():
    order = eur_order(credit_applied=500)
    order.codes = ["SAVE5"]
    text = render_text(order, CUSTOMER, [ret("R0001", "O0001", 222)])
    lines = text.splitlines()
    start = lines.index("Codes: SAVE5")
    assert lines[start + 1 :] == [
        "Credit applied: 5.00 EUR",
        "Charged: 10.44 EUR",
        "Return R0001: 2.22 EUR",
        "Net total: 13.22 EUR",
    ]


def test_usd_order_with_credit_only():
    order = usd_order()
    order.credit_applied = 99
    lines = render_text(order, OTHER).splitlines()
    assert lines[-3:] == ["Total: 10.99 USD", "Credit applied: 0.99 USD", "Charged: 10.00 USD"]


def test_jpy_amounts_use_no_decimals():
    order = Order(
        id="O0003",
        customer_id="C0003",
        lines=[OrderLine("TEA", "Tea", 2, 1700, 3400, 0)],
        subtotal=3400,
        discount=0,
        tax=0,
        total=3400,
        placed_on="2026-05-03",
        status=OrderStatus.SHIPPED,
        currency="JPY",
        exchange_rate=Decimal("150"),
    )
    kai = Customer("C0003", "Kai", "kai@example.com", currency="JPY")
    text = render_text(order, kai, [Return("R0001", "O0003", "C0003", {"TEA": 1}, 1700, "JPY", "credit")])
    assert text.splitlines()[-2:] == ["Return R0001: 1700 JPY", "Net total: 1700 JPY"]


def test_invoice_dict_always_has_the_new_keys():
    data = invoice_dict(eur_order(), CUSTOMER)
    assert data["credit_applied"] == 0
    assert data["returns"] == []
    assert data["returned_total"] == 0
    assert data["net_total"] == 1544
    assert data["currency"] == "EUR" and data["base_total"] == 1716


def test_invoice_dict_with_returns_and_credit():
    returns = [ret("R0002", "O0001", 300, "credit"), ret("R0001", "O0001", 222), ret("R0009", "O0042", 50)]
    data = invoice_dict(eur_order(credit_applied=400), CUSTOMER, returns)
    assert data["credit_applied"] == 400
    assert data["returns"] == [
        {"id": "R0001", "amount": 222, "refund_to": "gateway"},
        {"id": "R0002", "amount": 300, "refund_to": "credit"},
    ]
    assert data["returned_total"] == 522
    assert data["net_total"] == 1022
    assert data["total"] == 1544


def test_render_json_matches_the_dict():
    returns = [ret("R0001", "O0001", 222)]
    text = render_json(eur_order(), CUSTOMER, returns)
    assert json.loads(text) == invoice_dict(eur_order(), CUSTOMER, returns)
    assert json.loads(render_json(usd_order(), OTHER))["returns"] == []

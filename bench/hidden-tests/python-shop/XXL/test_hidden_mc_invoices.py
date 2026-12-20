import json
from decimal import Decimal

from shop.checkout import Order, OrderLine, OrderStatus
from shop.customers import Customer
from shop.invoices import invoice_dict, render_json, render_text


def make_order(order_id, currency, rate, lines, subtotal, discount, tax, total, day="2026-06-01", customer="C0001", status=OrderStatus.PAID):
    return Order(
        id=order_id,
        customer_id=customer,
        lines=lines,
        subtotal=subtotal,
        discount=discount,
        tax=tax,
        total=total,
        placed_on=day,
        status=status,
        payment_ref=None,
        codes=[],
        currency=currency,
        exchange_rate=Decimal(rate),
    )


def kai():
    return Customer("C0001", "Kai", "kai@example.com", currency="JPY")


def jpy_order():
    lines = [OrderLine("TEA", "Tea", 2, 338, 676, 0), OrderLine("MAT", "Matcha", 1, 1800, 1800, 0)]
    return make_order("O0007", "JPY", "150", lines, 2476, 0, 248, 2724)


def test_text_invoice_for_jpy_order():
    order = jpy_order()
    text = render_text(order, kai())
    lines = text.splitlines()
    assert "Subtotal: 2476" in lines
    assert "Tax: 248" in lines
    index = lines.index("Total: 2724 JPY")
    assert lines[index + 1] == "Total (USD): 18.16 USD"
    assert lines[index + 2] == "Rate: 1 USD = 150 JPY"
    assert " 676" in text
    assert "6.76" not in text


def test_text_invoice_for_kwd_order():
    lines_in = [OrderLine("RUG", "Rug", 1, 12345, 12345, 345)]
    order = make_order("O0008", "KWD", "0.3075", lines_in, 12345, 345, 0, 12000)
    lines = render_text(order, kai()).splitlines()
    assert "Subtotal: 12.345" in lines
    assert "Discount: -0.345" in lines
    index = lines.index("Total: 12.000 KWD")
    assert lines[index + 1:index + 3] == ["Total (USD): 39.02 USD", "Rate: 1 USD = 0.3075 KWD"]


def test_text_invoice_for_usd_order_has_no_base_lines():
    order = make_order("O0009", "USD", "1", [OrderLine("A", "Alpha", 1, 1234, 1234, 0)], 1234, 0, 0, 1234)
    lines = render_text(order, Customer("C0001", "Ada", "ada@example.com")).splitlines()
    assert "Total: 12.34 USD" in lines
    assert not any(line.startswith("Total (USD)") or line.startswith("Rate:") for line in lines)


def test_json_invoice_has_both_currencies():
    eur = make_order("O0010", "EUR", "0.9", [OrderLine("CUP", "Cup", 1, 1404, 1404, 0)], 1404, 0, 140, 1544)
    data = json.loads(render_json(eur, kai()))
    assert data["currency"] == "EUR"
    assert data["exchange_rate"] == "0.9"
    assert data["base_currency"] == "USD"
    assert data["base_total"] == 1716
    assert data["total"] == 1544
    usd = make_order("O0011", "USD", "1", [OrderLine("A", "Alpha", 1, 500, 500, 0)], 500, 0, 0, 500)
    plain = invoice_dict(usd, kai())
    assert plain["exchange_rate"] == "1"
    assert plain["base_total"] == 500
    assert plain["currency"] == "USD"

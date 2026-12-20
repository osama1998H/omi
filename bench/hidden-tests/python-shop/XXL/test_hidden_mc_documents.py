import json
from decimal import Decimal

from shop.checkout import Order, OrderLine, OrderStatus
from shop.customers import Customer
from shop.invoices import invoice_dict, invoice_lines, render_json, render_text
from shop.reports import (
    render_summary,
    revenue_by_currency,
    revenue_by_customer,
    revenue_by_day,
    revenue_by_sku,
    summary,
    top_products,
)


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
    lines = invoice_lines(order, kai())
    text = render_text(order, kai())
    assert "Subtotal: 2476" in lines
    assert "Tax: 248" in lines
    index = lines.index("Total: 2724 JPY")
    assert lines[index + 1] == "Total (USD): 18.16 USD"
    assert lines[index + 2] == "Rate: 1 USD = 150 JPY"
    assert " 676" in text
    assert "6.76" not in text
    assert "18.00" not in text


def test_text_invoice_for_kwd_order():
    lines_in = [OrderLine("RUG", "Rug", 1, 12345, 12345, 345)]
    order = make_order("O0008", "KWD", "0.3075", lines_in, 12345, 345, 0, 12000)
    lines = invoice_lines(order, kai())
    assert "Subtotal: 12.345" in lines
    assert "Discount: -0.345" in lines
    index = lines.index("Total: 12.000 KWD")
    assert lines[index + 1:index + 3] == ["Total (USD): 39.02 USD", "Rate: 1 USD = 0.3075 KWD"]


def test_text_invoice_for_usd_order_has_no_base_lines():
    order = make_order("O0009", "USD", "1", [OrderLine("A", "Alpha", 1, 1234, 1234, 0)], 1234, 0, 0, 1234)
    lines = invoice_lines(order, Customer("C0001", "Ada", "ada@example.com"))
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


def history():
    return [
        make_order("O0001", "USD", "1", [OrderLine("A", "Alpha", 1, 1000, 1000, 0)], 1000, 0, 100, 1100),
        make_order(
            "O0002",
            "EUR",
            "0.9",
            [OrderLine("A", "Alpha", 1, 900, 900, 0), OrderLine("B", "Beta", 1, 450, 450, 45)],
            1350,
            45,
            130,
            1435,
            customer="C0002",
        ),
        make_order("O0003", "JPY", "150", [OrderLine("B", "Beta", 1, 1501, 1501, 0)], 1501, 0, 150, 1651, day="2026-06-02", customer="C0002"),
        make_order("O0004", "EUR", "0.8", [OrderLine("A", "Alpha", 5, 1000, 5000, 0)], 5000, 0, 500, 5500, status=OrderStatus.CANCELLED),
        make_order("O0005", "JPY", "100", [OrderLine("A", "Alpha", 1, 3, 3, 0)], 3, 0, 0, 3, day="2026-06-02", status=OrderStatus.SHIPPED),
        make_order("O0006", "JPY", "150", [OrderLine("B", "Beta", 1, 1, 1, 0)], 1, 0, 0, 1, day="2026-06-02", customer="C0003"),
    ]


def test_summary_converts_each_order_at_its_own_rate():
    report = summary(history())
    assert report.order_count == 5
    assert report.gross == 3505
    assert report.discount == 50
    assert report.tax == 344
    assert report.revenue == 3799
    assert report.average_order == 760


def test_groupings_are_in_base_currency():
    orders = history()
    assert revenue_by_day(orders) == {"2026-06-01": 2694, "2026-06-02": 1105}
    assert revenue_by_customer(orders) == {"C0001": 1103, "C0002": 2695, "C0003": 1}
    assert revenue_by_sku(orders) == {"A": 2003, "B": 1452}
    assert top_products(orders, 1) == [("A", 2003)]


def test_revenue_by_currency_uses_original_amounts():
    result = revenue_by_currency(history())
    assert result == {"EUR": 1435, "JPY": 1655, "USD": 1100}
    assert list(result) == ["EUR", "JPY", "USD"]
    assert revenue_by_currency([]) == {}


def test_render_summary_lists_currencies_last():
    text = render_summary(history())
    assert "Revenue: 37.99" in text
    assert "Orders: 5" in text
    assert text.endswith("By currency:\n  EUR: 14.35\n  JPY: 1655\n  USD: 11.00\n")

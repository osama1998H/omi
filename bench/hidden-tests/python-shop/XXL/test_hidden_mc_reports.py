from decimal import Decimal

from shop.checkout import Order, OrderLine, OrderStatus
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

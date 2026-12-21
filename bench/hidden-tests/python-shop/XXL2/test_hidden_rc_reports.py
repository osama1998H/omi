from decimal import Decimal

import pytest

from shop.checkout import Order, OrderLine, OrderStatus, Return
from shop.currency import ExchangeRates, UnknownCurrencyError
from shop.customers import Customer
from shop.reports import (
    credit_liability,
    net_revenue,
    render_summary,
    return_total,
    revenue_by_currency,
    summary,
)


def order(oid, total, currency="USD", rate="1", status=OrderStatus.SHIPPED):
    return Order(
        id=oid,
        customer_id="C0001",
        lines=[OrderLine("TEA", "Tea", 1, total, total, 0)],
        subtotal=total,
        discount=0,
        tax=0,
        total=total,
        placed_on="2026-05-01",
        status=status,
        currency=currency,
        exchange_rate=Decimal(rate),
    )


ORDERS = [
    order("O0001", 1544, "EUR", "0.9"),
    order("O0002", 1099),
    order("O0003", 3400, "JPY", "150"),
    order("O0004", 5000, status=OrderStatus.CANCELLED),
    order("O0005", 900, status=OrderStatus.PAID),
]


def ret(rid, order_id, amount, currency):
    return Return(rid, order_id, "C0001", {"TEA": 1}, amount, currency, "gateway")


RETURNS = [
    ret("R0001", "O0001", 222, "EUR"),
    ret("R0002", "O0001", 1100, "EUR"),
    ret("R0003", "O0003", 1700, "JPY"),
    ret("R0004", "O0004", 999, "USD"),
    ret("R0005", "O0777", 123, "USD"),
    ret("R0006", "O0002", 366, "USD"),
]


def test_return_total_converts_each_return_with_the_order_rate():
    # EUR 2.22 -> 247 (246.67), EUR 11.00 -> 1222 (1222.22), JPY 1700 -> 1133 (1133.33), USD 366
    assert return_total(ORDERS, RETURNS) == 247 + 1222 + 1133 + 366


def test_return_total_ignores_returns_of_uncounted_or_unknown_orders():
    assert return_total(ORDERS, [RETURNS[3], RETURNS[4]]) == 0
    assert return_total([], RETURNS) == 0
    assert return_total(ORDERS, []) == 0


def test_return_total_converts_before_adding():
    pair = [ret("R0001", "O0001", 4, "EUR"), ret("R0002", "O0001", 4, "EUR")]
    assert return_total(ORDERS, pair) == 8


def test_net_revenue():
    assert summary(ORDERS).revenue == 1716 + 1099 + 2267 + 900
    assert net_revenue(ORDERS, RETURNS) == 5982 - 2968
    assert net_revenue(ORDERS, []) == summary(ORDERS).revenue


def test_credit_liability_converts_each_balance_on_its_own():
    customers = [
        Customer("C0001", "Ada", "ada@example.com", credit=500),
        Customer("C0002", "Ben", "ben@example.com", currency="EUR", credit=1100),
        Customer("C0003", "Kai", "kai@example.com", currency="JPY", credit=1000),
        Customer("C0004", "Zed", "zed@example.com", currency="GBP", credit=0),
    ]
    rates = ExchangeRates({"EUR": "0.9", "JPY": "150"})
    assert credit_liability(customers, rates) == 500 + 1222 + 667
    assert credit_liability(customers[:1]) == 500
    assert credit_liability([]) == 0
    with pytest.raises(UnknownCurrencyError):
        credit_liability(customers[:2])


def test_credit_liability_uses_current_rates():
    customer = [Customer("C0002", "Ben", "ben@example.com", currency="EUR", credit=1000)]
    assert credit_liability(customer, ExchangeRates({"EUR": "0.9"})) == 1111
    assert credit_liability(customer, ExchangeRates({"EUR": "0.5"})) == 2000


def test_render_summary_is_unchanged_by_default():
    plain = render_summary(ORDERS)
    assert render_summary(ORDERS, None, None, None) == plain
    assert "Returns:" not in plain and "Store credit:" not in plain
    assert plain.splitlines()[-4:] == ["By currency:", "  EUR: 15.44", "  JPY: 3400", "  USD: 19.99"]


def test_render_summary_adds_returns_and_credit_at_the_end():
    customers = [Customer("C0002", "Ben", "ben@example.com", currency="EUR", credit=1100)]
    rates = ExchangeRates({"EUR": "0.9"})
    text = render_summary(ORDERS, RETURNS, customers, rates)
    lines = text.splitlines()
    assert lines[-3:] == ["Returns: 29.68", "Net revenue: 30.14", "Store credit: 12.22"]
    assert lines[: len(render_summary(ORDERS).splitlines())] == render_summary(ORDERS).splitlines()


def test_returns_lines_need_a_counted_return_and_credit_line_needs_a_balance():
    text = render_summary(ORDERS, [RETURNS[3], RETURNS[4]], [Customer("C0001", "Ada", "ada@example.com")])
    assert text == render_summary(ORDERS)
    only_credit = render_summary(ORDERS, [], [Customer("C0001", "Ada", "ada@example.com", credit=250)])
    assert only_credit.splitlines()[-1] == "Store credit: 2.50"
    assert "Returns:" not in only_credit


def test_other_reports_do_not_change_with_returns():
    assert revenue_by_currency(ORDERS) == {"EUR": 1544, "JPY": 3400, "USD": 1099 + 900}

from datetime import date

from shop.catalog import Catalog, Product
from shop.checkout import Checkout
from shop.customers import CustomerRegistry
from shop.inventory import Inventory
from shop.pricing import PricingEngine
from shop.reports import (
    render_summary,
    revenue_by_customer,
    revenue_by_day,
    revenue_by_sku,
    status_counts,
    summary,
    top_products,
    units_by_sku,
)


def history():
    days = iter([date(2026, 2, 1), date(2026, 2, 1), date(2026, 2, 2), date(2026, 2, 3)])
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com")
    customers.register("Bob", "bob@example.com")
    checkout = Checkout(
        Catalog([Product("A", "Alpha", 1000), Product("B", "Beta", 300), Product("C", "Gamma", 50)]),
        Inventory({"A": 50, "B": 50, "C": 50}),
        customers,
        PricingEngine(tax_bp=1000),
        clock=lambda: next(days),
    )
    for customer_id, items in [("C0001", {"A": 1, "B": 2}), ("C0002", {"B": 1}), ("C0001", {"C": 3}), ("C0002", {"A": 2})]:
        cart = checkout.new_cart(customer_id)
        for sku, quantity in items.items():
            cart.add(sku, quantity)
        checkout.place_order(cart)
    checkout.cancel("O0004")
    return checkout.orders()


def test_summary_excludes_cancelled_orders():
    report = summary(history())
    assert report.order_count == 3
    assert report.gross == 2050
    assert report.tax == 205
    assert report.revenue == 2255
    assert report.average_order == 752


def test_revenue_groupings():
    orders = history()
    assert revenue_by_day(orders) == {"2026-02-01": 2090, "2026-02-02": 165}
    assert revenue_by_customer(orders) == {"C0001": 1925, "C0002": 330}
    assert revenue_by_sku(orders) == {"A": 1000, "B": 900, "C": 150}
    assert units_by_sku(orders) == {"A": 1, "B": 3, "C": 3}


def test_top_products_and_status_counts():
    orders = history()
    assert top_products(orders, 2) == [("A", 1000), ("B", 900)]
    assert status_counts(orders) == {"cancelled": 1, "paid": 3}


def test_render_summary_text():
    text = render_summary(history())
    assert "Orders: 3" in text
    assert "Revenue: 22.55" in text
    assert "  A: 10.00" in text

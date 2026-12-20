import json
from datetime import date

from shop.catalog import Catalog, Product
from shop.checkout import Checkout
from shop.customers import CustomerRegistry
from shop.inventory import Inventory
from shop.invoices import invoice_dict, render_json, render_text
from shop.pricing import PercentOff, PricingEngine


def placed_order():
    customers = CustomerRegistry()
    customer = customers.register("Ada Lovelace", "ada@example.com")
    checkout = Checkout(
        Catalog([Product("BOOK-1", "Python Tricks", 2500, "books"), Product("MUG-1", "Snake Mug", 1200)]),
        Inventory({"BOOK-1": 9, "MUG-1": 9}),
        customers,
        PricingEngine([PercentOff("BOOKS10", 1000, category="books")], tax_bp=500),
        clock=lambda: date(2026, 1, 5),
    )
    cart = checkout.new_cart(customer.id)
    cart.add("BOOK-1", 2)
    cart.add("MUG-1")
    return checkout.place_order(cart), customer


def test_text_invoice_contains_header_lines_and_totals():
    order, customer = placed_order()
    text = render_text(order, customer)
    assert text.startswith("INVOICE INV-O0001\n")
    assert "Bill to: Ada Lovelace <ada@example.com>" in text
    assert "Date: 2026-01-05" in text
    assert "Python Tricks" in text
    assert "Subtotal: 62.00" in text
    assert "Discount: -5.00" in text
    assert "Tax: 2.85" in text
    assert "Total: 59.85" in text
    assert "Codes: BOOKS10" in text


def test_json_invoice_fields():
    order, customer = placed_order()
    data = json.loads(render_json(order, customer))
    assert data["invoice"] == "INV-O0001"
    assert data["customer"]["email"] == "ada@example.com"
    assert [line["amount"] for line in data["lines"]] == [4500, 1200]
    assert data["total"] == 5985
    assert data == invoice_dict(order, customer)

from datetime import date

import pytest

from shop.catalog import Catalog, Product
from shop.checkout import Checkout, FakeGateway, OrderStatus
from shop.customers import CustomerRegistry, Tier
from shop.errors import EmptyCartError, InvalidOrderStateError, OutOfStockError, PaymentDeclinedError, UnknownOrderError
from shop.events import EventBus
from shop.inventory import Inventory
from shop.pricing import PricingEngine


def build(decline_over=None):
    catalog = Catalog([Product("A", "Alpha", 1000), Product("B", "Beta", 250)])
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com", Tier.SILVER)
    checkout = Checkout(
        catalog,
        Inventory({"A": 5, "B": 5}),
        customers,
        PricingEngine(tax_bp=1000),
        FakeGateway(decline_over),
        EventBus(),
        clock=lambda: date(2026, 3, 1),
    )
    return checkout


def test_place_order_charges_commits_and_clears_cart():
    checkout = build()
    cart = checkout.new_cart("C0001")
    cart.add("A", 2)
    cart.add("B")
    order = checkout.place_order(cart)
    assert order.id == "O0001"
    assert order.subtotal == 2250
    assert order.discount == 112
    assert order.tax == 214
    assert order.total == 2352
    assert order.placed_on == "2026-03-01"
    assert order.status is OrderStatus.PAID
    assert checkout.gateway.charges[0].amount == 2352
    assert checkout.inventory.on_hand("A") == 3
    assert cart.is_empty()
    assert [e.name for e in checkout.bus.history()] == ["order.placed"]


def test_empty_cart_and_out_of_stock():
    checkout = build()
    cart = checkout.new_cart("C0001")
    with pytest.raises(EmptyCartError):
        checkout.place_order(cart)
    cart.add("A", 6)
    with pytest.raises(OutOfStockError):
        checkout.place_order(cart)
    assert checkout.inventory.available("A") == 5


def test_declined_payment_releases_stock():
    checkout = build(decline_over=500)
    cart = checkout.new_cart("C0001")
    cart.add("A")
    with pytest.raises(PaymentDeclinedError):
        checkout.place_order(cart)
    assert checkout.inventory.available("A") == 5
    assert checkout.orders() == []
    assert checkout.bus.history("payment.declined")[0].payload["order_id"] == "O0001"
    assert not cart.is_empty()


def test_ship_cancel_refund_transitions():
    checkout = build()
    first = checkout.new_cart("C0001")
    first.add("A")
    order = checkout.place_order(first)
    second = checkout.new_cart("C0001")
    second.add("B", 2)
    other = checkout.place_order(second)
    checkout.cancel(other.id)
    assert other.status is OrderStatus.CANCELLED
    assert checkout.inventory.on_hand("B") == 5
    checkout.ship(order.id)
    with pytest.raises(InvalidOrderStateError):
        checkout.cancel(order.id)
    checkout.refund(order.id)
    assert order.status is OrderStatus.REFUNDED
    assert [r.amount for r in checkout.gateway.refunds] == [other.total, order.total]


def test_lookup_and_customer_orders():
    checkout = build()
    cart = checkout.new_cart("C0001")
    cart.add("B")
    order = checkout.place_order(cart)
    assert checkout.get(order.id) is order
    assert checkout.orders_for("C0001") == [order]
    with pytest.raises(UnknownOrderError):
        checkout.get("O9999")

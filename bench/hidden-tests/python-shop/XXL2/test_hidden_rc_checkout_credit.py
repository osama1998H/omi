from datetime import date

import pytest

from shop.catalog import Catalog, Product
from shop.cart import Cart
from shop.checkout import Checkout, FakeGateway, OrderStatus
from shop.currency import ExchangeRates
from shop.customers import CustomerRegistry
from shop.errors import InvalidOrderStateError, PaymentDeclinedError, StoreCreditError
from shop.events import EventBus
from shop.inventory import Inventory
from shop.pricing import PricingEngine


def build(gateway=None):
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com")
    customers.register("Ben", "ben@example.com", currency="EUR")
    return Checkout(
        Catalog([Product("TEA", "Tea", 225), Product("CUP", "Cup", 1000, currency="EUR")]),
        Inventory({"TEA": 50, "CUP": 50}),
        customers,
        PricingEngine(tax_bp=1000),
        gateway or FakeGateway(),
        EventBus(),
        clock=lambda: date(2026, 5, 1),
        rates=ExchangeRates({"EUR": "0.9", "JPY": "150"}),
    )


def cart_for(checkout, customer_id, items):
    cart = checkout.new_cart(customer_id)
    for sku, quantity in items.items():
        cart.add(sku, quantity)
    return cart


def test_without_use_credit_nothing_changes():
    checkout = build()
    checkout.customers.add_credit("C0001", 1000)
    order = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 2}))
    assert order.credit_applied == 0
    assert order.total == 495
    assert checkout.gateway.charges[-1].amount == 495
    assert checkout.customers.credit_balance("C0001") == 1000
    assert checkout.bus.history("order.placed")[0].payload["credit_applied"] == 0


def test_partial_credit_reduces_the_charge():
    checkout = build()
    checkout.customers.add_credit("C0001", 200)
    order = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 2}), use_credit=True)
    assert order.total == 495
    assert order.credit_applied == 200
    charge = checkout.gateway.charges[-1]
    assert (charge.amount, charge.currency) == (295, "USD")
    assert order.payment_ref == charge.payment_ref
    assert checkout.customers.credit_balance("C0001") == 0
    assert checkout.bus.history("order.placed")[0].payload["credit_applied"] == 200


def test_credit_larger_than_total_pays_all_and_keeps_the_rest():
    checkout = build()
    checkout.customers.add_credit("C0002", 5000)
    cart = cart_for(checkout, "C0002", {"TEA": 2, "CUP": 1})
    order = checkout.place_order(cart, use_credit=True)
    assert order.total == 1544
    assert order.credit_applied == 1544
    assert order.payment_ref is None
    assert checkout.gateway.charges == []
    assert checkout.customers.credit_balance("C0002") == 5000 - 1544
    assert cart.is_empty()
    assert checkout.inventory.on_hand("CUP") == 49
    assert order.status == OrderStatus.PAID


def test_use_credit_with_zero_balance_is_a_normal_order():
    checkout = build()
    order = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 1}), use_credit=True)
    assert order.credit_applied == 0
    assert checkout.gateway.charges[-1].amount == order.total


def test_credit_must_match_the_order_currency():
    checkout = build()
    checkout.customers.add_credit("C0002", 1000)
    foreign = Cart("C0002", checkout.catalog, currency="USD")
    foreign.add("TEA", 1)
    with pytest.raises(StoreCreditError):
        checkout.place_order(foreign, use_credit=True)
    assert checkout.orders() == []
    assert checkout.gateway.charges == []
    assert checkout.inventory.on_hand("TEA") == 50
    assert not foreign.is_empty()
    assert checkout.customers.credit_balance("C0002") == 1000
    empty_balance = Cart("C0001", checkout.catalog, currency="EUR")
    empty_balance.add("TEA", 1)
    with pytest.raises(StoreCreditError):
        checkout.place_order(empty_balance, use_credit=True)


def test_declined_payment_keeps_the_balance():
    checkout = build(FakeGateway(decline_over=100))
    checkout.customers.add_credit("C0001", 200)
    cart = cart_for(checkout, "C0001", {"TEA": 2})
    with pytest.raises(PaymentDeclinedError):
        checkout.place_order(cart, use_credit=True)
    assert checkout.customers.credit_balance("C0001") == 200
    assert checkout.orders() == []
    assert not cart.is_empty()
    assert checkout.inventory.on_hand("TEA") == 50


def test_cancel_refunds_only_the_charged_part_and_restores_credit():
    checkout = build()
    checkout.customers.add_credit("C0001", 200)
    order = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 2}), use_credit=True)
    checkout.cancel(order.id)
    refund = checkout.gateway.refunds[-1]
    assert (refund.amount, refund.currency) == (295, "USD")
    assert checkout.customers.credit_balance("C0001") == 200
    assert order.status == OrderStatus.CANCELLED
    assert checkout.inventory.on_hand("TEA") == 50


def test_cancel_of_a_fully_credit_paid_order_skips_the_gateway():
    checkout = build()
    checkout.customers.add_credit("C0002", 5000)
    order = checkout.place_order(cart_for(checkout, "C0002", {"CUP": 1}), use_credit=True)
    checkout.cancel(order.id)
    assert checkout.gateway.refunds == []
    assert checkout.customers.credit_balance("C0002") == 5000


def test_cancel_without_credit_is_unchanged():
    checkout = build()
    order = checkout.place_order(cart_for(checkout, "C0002", {"CUP": 1}))
    checkout.cancel(order.id)
    refund = checkout.gateway.refunds[-1]
    assert (refund.amount, refund.currency) == (order.total, "EUR")
    assert checkout.customers.credit_balance("C0002") == 0


def test_whole_order_refund_restores_credit_and_blocks_after_returns():
    checkout = build()
    checkout.customers.add_credit("C0001", 200)
    order = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 2}), use_credit=True)
    checkout.ship(order.id)
    checkout.refund(order.id)
    assert checkout.gateway.refunds[-1].amount == 295
    assert checkout.customers.credit_balance("C0001") == 200
    assert order.status == OrderStatus.REFUNDED

    other = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 2}))
    checkout.ship(other.id)
    checkout.return_items(other.id, {"TEA": 1})
    before = len(checkout.gateway.refunds)
    with pytest.raises(InvalidOrderStateError):
        checkout.refund(other.id)
    assert len(checkout.gateway.refunds) == before
    assert other.status == OrderStatus.SHIPPED


def test_returning_a_credit_paid_order_sends_money_to_gateway_then_credit():
    checkout = build()
    checkout.customers.add_credit("C0001", 200)
    order = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 2}), use_credit=True)
    checkout.ship(order.id)
    first = checkout.return_items(order.id, {"TEA": 1})
    assert (first.amount, first.gateway_amount, first.credit_amount) == (248, 248, 0)
    second = checkout.return_items(order.id, {"TEA": 1})
    assert second.amount == 247
    assert (second.gateway_amount, second.credit_amount, second.credit_currency) == (47, 200, "USD")
    assert [r.amount for r in checkout.gateway.refunds] == [248, 47]
    assert checkout.customers.credit_balance("C0001") == 200


def test_fully_credit_paid_order_returns_everything_as_credit():
    checkout = build()
    checkout.customers.add_credit("C0001", 1000)
    order = checkout.place_order(cart_for(checkout, "C0001", {"TEA": 2}), use_credit=True)
    assert (order.total, order.credit_applied, order.payment_ref) == (495, 495, None)
    assert checkout.customers.credit_balance("C0001") == 505
    checkout.ship(order.id)
    ret = checkout.return_items(order.id, {"TEA": 2})
    assert (ret.amount, ret.gateway_amount, ret.credit_amount) == (495, 0, 495)
    assert checkout.gateway.refunds == []
    assert checkout.customers.credit_balance("C0001") == 1000

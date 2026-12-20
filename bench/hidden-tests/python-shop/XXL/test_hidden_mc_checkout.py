from datetime import date
from decimal import Decimal

import pytest

from shop.catalog import Catalog, Product
from shop.checkout import Checkout, FakeGateway
from shop.currency import ExchangeRates, UnknownCurrencyError
from shop.customers import CustomerRegistry
from shop.events import EventBus
from shop.inventory import Inventory
from shop.pricing import PricingEngine


def build(rates=None):
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com")
    customers.register("Ben", "ben@example.com", currency="EUR")
    customers.register("Kai", "kai@example.com", currency="JPY")
    return Checkout(
        Catalog([Product("TEA", "Tea", 225), Product("CUP", "Cup", 1000, currency="EUR")]),
        Inventory({"TEA": 50, "CUP": 50}),
        customers,
        PricingEngine(tax_bp=1000),
        FakeGateway(),
        EventBus(),
        clock=lambda: date(2026, 5, 1),
        rates=rates if rates is not None else ExchangeRates({"EUR": "0.9", "JPY": "150"}),
    )


def place(checkout, customer_id, items):
    cart = checkout.new_cart(customer_id)
    for sku, quantity in items.items():
        cart.add(sku, quantity)
    return checkout.place_order(cart)


def test_new_cart_uses_customer_currency_and_default_rates():
    checkout = build()
    assert checkout.new_cart("C0001").currency == "USD"
    assert checkout.new_cart("C0002").currency == "EUR"
    assert checkout.new_cart("C0003").currency == "JPY"
    bare = Checkout(Catalog(), Inventory(), CustomerRegistry(), PricingEngine())
    assert bare.rates.rate("USD") == Decimal("1")
    assert bare.rates.currencies() == ["USD"]


def test_order_is_priced_and_charged_in_customer_currency():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    assert order.currency == "EUR"
    assert order.exchange_rate == Decimal("0.9")
    assert [line.unit_price for line in order.lines] == [202, 1000]
    assert order.subtotal == 1404
    assert order.tax == 140
    assert order.total == 1544
    assert order.base_total == 1716
    charge = checkout.gateway.charges[-1]
    assert (charge.amount, charge.currency) == (1544, "EUR")


def test_order_keeps_rate_snapshot():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    checkout.rates.set_rate("EUR", "0.5")
    assert order.exchange_rate == Decimal("0.9")
    assert order.base_total == 1716
    later = place(checkout, "C0002", {"CUP": 1})
    assert later.exchange_rate == Decimal("0.5")


def test_order_placed_event_carries_currency():
    checkout = build()
    place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    payload = checkout.bus.history("order.placed")[0].payload
    assert payload["order_id"] == "O0001"
    assert payload["customer_id"] == "C0002"
    assert payload["total"] == 1544
    assert payload["currency"] == "EUR"
    assert payload["base_total"] == 1716


def test_jpy_order_and_cancel_refund_currency():
    checkout = build()
    order = place(checkout, "C0003", {"TEA": 1, "CUP": 1})
    assert [line.unit_price for line in order.lines] == [338, 1667]
    assert order.subtotal == 2005
    assert order.tax == 200
    assert order.total == 2205
    assert order.base_total == 1470
    checkout.cancel(order.id)
    refund = checkout.gateway.refunds[-1]
    assert (refund.amount, refund.currency) == (2205, "JPY")


def test_shipped_refund_uses_order_currency():
    checkout = build()
    order = place(checkout, "C0002", {"CUP": 1})
    checkout.ship(order.id)
    checkout.refund(order.id)
    refund = checkout.gateway.refunds[-1]
    assert (refund.amount, refund.currency) == (1100, "EUR")


def test_missing_rate_leaves_nothing_behind():
    checkout = build(ExchangeRates({"JPY": "150"}))
    cart = checkout.new_cart("C0002")
    cart.add("CUP", 2)
    with pytest.raises(UnknownCurrencyError):
        checkout.place_order(cart)
    assert checkout.inventory.available("CUP") == 50
    assert checkout.orders() == []
    assert checkout.gateway.charges == []
    assert not cart.is_empty()


def test_usd_orders_and_gateway_defaults():
    checkout = build()
    order = place(checkout, "C0001", {"TEA": 2})
    assert order.currency == "USD"
    assert order.exchange_rate == Decimal("1")
    assert order.total == 495
    assert order.base_total == 495
    assert checkout.gateway.charges[-1].currency == "USD"
    gateway = FakeGateway()
    payment = gateway.charge(100, "R1")
    gateway.refund(payment, 40)
    assert gateway.charges[0].currency == "USD"
    assert gateway.refunds[0].currency == "USD"

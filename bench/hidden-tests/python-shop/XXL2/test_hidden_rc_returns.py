from datetime import date
from decimal import Decimal

import pytest

from shop.catalog import Catalog, Product
from shop.checkout import Checkout, FakeGateway, OrderStatus, Return
from shop.currency import ExchangeRates, UnknownCurrencyError
from shop.customers import CustomerRegistry
from shop.errors import (
    InvalidOrderStateError,
    InvalidReturnError,
    UnknownOrderError,
    UnknownReturnError,
)
from shop.events import EventBus
from shop.inventory import Inventory
from shop.pricing import PricingEngine


def build(rates=None, gateway=None):
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com")
    customers.register("Ben", "ben@example.com", currency="EUR")
    customers.register("Kai", "kai@example.com", currency="JPY")
    return Checkout(
        Catalog(
            [
                Product("TEA", "Tea", 225),
                Product("CUP", "Cup", 1000, currency="EUR"),
                Product("PEN", "Pen", 333),
            ]
        ),
        Inventory({"TEA": 50, "CUP": 50, "PEN": 50}),
        customers,
        PricingEngine(tax_bp=1000),
        gateway or FakeGateway(),
        EventBus(),
        clock=lambda: date(2026, 5, 1),
        rates=rates if rates is not None else ExchangeRates({"EUR": "0.9", "JPY": "150"}),
    )


def place(checkout, customer_id, items, ship=True, **kwargs):
    cart = checkout.new_cart(customer_id)
    for sku, quantity in items.items():
        cart.add(sku, quantity)
    order = checkout.place_order(cart, **kwargs)
    if ship:
        checkout.ship(order.id)
    return order


def test_return_dataclass_fields():
    ret = Return("R0001", "O0001", "C0001", {"TEA": 1}, 100, "USD", "gateway")
    assert (ret.gateway_amount, ret.credit_amount, ret.credit_currency) == (0, 0, "USD")
    assert (ret.restock, ret.placed_on) == (True, "")


def test_partial_returns_share_tax_and_add_up_to_the_total():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    assert order.total == 1544
    first = checkout.return_items(order.id, {"TEA": 1})
    assert (first.id, first.amount, first.currency) == ("R0001", 222, "EUR")
    second = checkout.return_items(order.id, {"TEA": 1})
    assert (second.id, second.amount) == ("R0002", 222)
    third = checkout.return_items(order.id, {"CUP": 1})
    assert (third.id, third.amount) == ("R0003", 1100)
    assert sum(r.amount for r in checkout.returns_for(order.id)) == order.total


def test_rounding_is_cumulative_not_per_return():
    checkout = build()
    order = place(checkout, "C0001", {"PEN": 3})
    assert order.total == 1099
    amounts = [checkout.return_items(order.id, {"PEN": 1}).amount for _ in range(3)]
    assert amounts == [366, 367, 366]


def test_whole_order_in_one_return_refunds_the_total():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    ret = checkout.return_items(order.id, {"TEA": 2, "CUP": 1})
    assert ret.amount == 1544
    assert ret.items == {"TEA": 2, "CUP": 1}
    assert order.status == OrderStatus.SHIPPED


def test_gateway_refund_uses_order_currency():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    ret = checkout.return_items(order.id, {"TEA": 1})
    refund = checkout.gateway.refunds[-1]
    assert (refund.payment_ref, refund.amount, refund.currency) == (order.payment_ref, 222, "EUR")
    assert (ret.refund_to, ret.gateway_amount, ret.credit_amount) == ("gateway", 222, 0)
    assert checkout.customers.credit_balance("C0002") == 0
    assert ret.placed_on == "2026-05-01"
    assert ret.customer_id == "C0002" and ret.order_id == order.id


def test_return_to_credit_issues_credit_and_skips_gateway():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    ret = checkout.return_items(order.id, {"CUP": 1}, refund_to="credit")
    assert (ret.refund_to, ret.gateway_amount, ret.credit_amount, ret.credit_currency) == ("credit", 0, 1100, "EUR")
    assert checkout.gateway.refunds == []
    assert checkout.customers.credit_balance("C0002") == 1100


def test_credit_is_issued_in_the_customers_current_currency():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    checkout.customers.set_currency("C0002", "JPY")
    ret = checkout.return_items(order.id, {"CUP": 1}, refund_to="credit")
    assert ret.amount == 1100 and ret.currency == "EUR"
    assert (ret.credit_amount, ret.credit_currency) == (1833, "JPY")
    assert checkout.customers.credit_balance("C0002") == 1833


def test_missing_rate_for_credit_changes_nothing():
    rates = ExchangeRates({"EUR": "0.9", "JPY": "150"})
    checkout = build(rates)
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    checkout.customers.set_currency("C0002", "GBP")
    with pytest.raises(UnknownCurrencyError):
        checkout.return_items(order.id, {"CUP": 1}, refund_to="credit")
    assert checkout.returns() == []
    assert checkout.customers.credit_balance("C0002") == 0
    assert checkout.inventory.on_hand("CUP") == 49


def test_restock_flag():
    checkout = build()
    order = place(checkout, "C0001", {"TEA": 3})
    assert checkout.inventory.on_hand("TEA") == 47
    ret = checkout.return_items(order.id, {"TEA": 1})
    assert ret.restock is True and checkout.inventory.on_hand("TEA") == 48
    ret = checkout.return_items(order.id, {"TEA": 2}, restock=False)
    assert ret.restock is False and checkout.inventory.on_hand("TEA") == 48


@pytest.mark.parametrize(
    "items",
    [{}, {"NOPE": 1}, {"TEA": 0}, {"TEA": -1}, {"TEA": 4}, {"TEA": 1.0}, {"TEA": True}, {"TEA": "1"}, {"TEA": 1, "PEN": 1}],
)
def test_invalid_items_are_rejected_without_effects(items):
    checkout = build()
    order = place(checkout, "C0001", {"TEA": 3})
    with pytest.raises(InvalidReturnError):
        checkout.return_items(order.id, items)
    assert checkout.returns() == []
    assert checkout.gateway.refunds == []
    assert checkout.inventory.on_hand("TEA") == 47


def test_cannot_return_more_than_remains():
    checkout = build()
    order = place(checkout, "C0001", {"TEA": 3})
    checkout.return_items(order.id, {"TEA": 2})
    with pytest.raises(InvalidReturnError):
        checkout.return_items(order.id, {"TEA": 2})
    assert checkout.return_items(order.id, {"TEA": 1}).amount == 248
    with pytest.raises(InvalidReturnError):
        checkout.return_items(order.id, {"TEA": 1})
    assert [r.id for r in checkout.returns()] == ["R0001", "R0002"]


def test_bad_destination_and_order_checks():
    checkout = build()
    order = place(checkout, "C0001", {"TEA": 1})
    with pytest.raises(InvalidReturnError):
        checkout.return_items(order.id, {"TEA": 1}, refund_to="cash")
    with pytest.raises(UnknownOrderError):
        checkout.return_items("O9999", {"TEA": 1})
    paid = place(checkout, "C0001", {"TEA": 1}, ship=False)
    with pytest.raises(InvalidOrderStateError):
        checkout.return_items(paid.id, {"TEA": 1})
    cancelled = place(checkout, "C0001", {"TEA": 1}, ship=False)
    checkout.cancel(cancelled.id)
    with pytest.raises(InvalidOrderStateError):
        checkout.return_items(cancelled.id, {"TEA": 1})
    assert checkout.returns() == []


def test_failing_gateway_refund_records_nothing():
    class Broken(FakeGateway):
        def refund(self, payment_ref, amount, currency="USD"):
            raise ValueError("gateway down")

    checkout = build(gateway=Broken())
    order = place(checkout, "C0001", {"TEA": 2})
    with pytest.raises(ValueError):
        checkout.return_items(order.id, {"TEA": 1})
    assert checkout.returns() == []
    assert checkout.inventory.on_hand("TEA") == 48
    assert checkout.customers.credit_balance("C0001") == 0


def test_returns_lookup_and_ids_continue_across_orders():
    checkout = build()
    first = place(checkout, "C0001", {"TEA": 2})
    second = place(checkout, "C0002", {"CUP": 1})
    checkout.return_items(first.id, {"TEA": 1})
    checkout.return_items(second.id, {"CUP": 1})
    checkout.return_items(first.id, {"TEA": 1})
    assert [r.id for r in checkout.returns()] == ["R0001", "R0002", "R0003"]
    assert [r.id for r in checkout.returns_for(first.id)] == ["R0001", "R0003"]
    assert checkout.returns_for(second.id)[0].currency == "EUR"
    assert checkout.get_return("R0002").order_id == second.id
    with pytest.raises(UnknownReturnError):
        checkout.get_return("R0009")


def test_add_return_for_loaded_state():
    checkout = build()
    ret = Return("R0007", "O0500", "C0001", {"TEA": 1}, 247, "USD", "gateway")
    assert checkout.add_return(ret) is ret
    with pytest.raises(ValueError):
        checkout.add_return(Return("R0007", "O0500", "C0001", {"TEA": 1}, 1, "USD", "gateway"))
    order = place(checkout, "C0001", {"TEA": 1})
    assert checkout.return_items(order.id, {"TEA": 1}).id == "R0008"


def test_order_returned_event():
    checkout = build()
    order = place(checkout, "C0002", {"TEA": 2, "CUP": 1})
    checkout.return_items(order.id, {"CUP": 1}, refund_to="credit")
    payload = checkout.bus.history("order.returned")[0].payload
    assert payload["return_id"] == "R0001"
    assert payload["order_id"] == order.id
    assert payload["customer_id"] == "C0002"
    assert payload["amount"] == 1100
    assert payload["currency"] == "EUR"
    assert payload["base_amount"] == 1222
    assert payload["refund_to"] == "credit"
    assert payload["credit_amount"] == 1100
    assert payload["credit_currency"] == "EUR"


def test_return_amount_uses_order_snapshot_not_current_rates():
    checkout = build()
    order = place(checkout, "C0002", {"CUP": 1})
    checkout.rates.set_rate("EUR", "0.5")
    ret = checkout.return_items(order.id, {"CUP": 1})
    assert ret.amount == order.total
    assert order.exchange_rate == Decimal("0.9")
    assert checkout.bus.history("order.returned")[0].payload["base_amount"] == order.base_total

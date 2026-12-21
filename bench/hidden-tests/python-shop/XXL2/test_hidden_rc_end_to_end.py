import json
from datetime import date

from shop import (
    Checkout,
    ExchangeRates,
    FakeGateway,
    InvalidReturnError,
    Return,
    StoreCreditError,
    UnknownReturnError,
)
from shop.catalog import Catalog, Product
from shop.customers import CustomerRegistry
from shop.events import EventBus
from shop.inventory import Inventory
from shop.invoices import render_json, render_text
from shop.pricing import PricingEngine
from shop.reports import credit_liability, net_revenue, render_summary, return_total, summary
from shop.storage import ShopState, load_state, save_state


def build():
    customers = CustomerRegistry()
    customers.register("Ben", "ben@example.com", currency="EUR")
    customers.register("Kai", "kai@example.com", currency="JPY")
    customers.register("Ada", "ada@example.com")
    return Checkout(
        Catalog(
            [
                Product("TEA", "Tea", 225),
                Product("CUP", "Cup", 1000, currency="EUR"),
                Product("RAM", "Ramen", 900, currency="JPY"),
            ]
        ),
        Inventory({"TEA": 20, "CUP": 20, "RAM": 20}),
        customers,
        PricingEngine(tax_bp=1000),
        FakeGateway(),
        EventBus(),
        clock=lambda: date(2026, 5, 1),
        rates=ExchangeRates({"EUR": "0.9", "JPY": "150"}),
    )


def place(checkout, customer_id, items, **kwargs):
    cart = checkout.new_cart(customer_id)
    for sku, quantity in items.items():
        cart.add(sku, quantity)
    order = checkout.place_order(cart, **kwargs)
    checkout.ship(order.id)
    return order


def test_exports_from_package():
    assert Return.__name__ == "Return"
    assert issubclass(StoreCreditError, ValueError)
    assert issubclass(InvalidReturnError, ValueError)
    assert issubclass(UnknownReturnError, KeyError)


def test_full_story_with_save_and_reload(tmp_path):
    checkout = build()
    euro = place(checkout, "C0001", {"TEA": 2, "CUP": 1})
    yen = place(checkout, "C0002", {"RAM": 3})
    assert (euro.total, yen.total) == (1544, 2970)

    checkout.return_items(euro.id, {"TEA": 1})
    checkout.return_items(euro.id, {"CUP": 1}, refund_to="credit")
    checkout.return_items(yen.id, {"RAM": 1}, refund_to="credit", restock=False)
    assert checkout.customers.credit_balance("C0001") == 1100
    assert checkout.customers.credit_balance("C0002") == 990
    assert checkout.inventory.on_hand("RAM") == 17

    state = ShopState(
        checkout.catalog,
        checkout.customers,
        checkout.inventory,
        checkout.orders(),
        checkout.rates,
        checkout.returns(),
    )
    path = tmp_path / "shop.json"
    save_state(state, path)
    data = json.loads(path.read_text())
    assert data["version"] == 3
    assert [r["id"] for r in data["returns"]] == ["R0001", "R0002", "R0003"]

    loaded = load_state(path)
    assert loaded.returns == checkout.returns()
    assert loaded.customers.get("C0001").credit == 1100
    assert loaded.customers.get("C0002").credit == 990

    again = Checkout(
        loaded.catalog,
        loaded.inventory,
        loaded.customers,
        PricingEngine(tax_bp=1000),
        FakeGateway(),
        EventBus(),
        clock=lambda: date(2026, 5, 3),
        rates=loaded.rates,
    )
    for order in loaded.orders:
        again.add_order(order)
    for ret in loaded.returns:
        again.add_return(ret)
    assert [r.id for r in again.returns_for(euro.id)] == ["R0001", "R0002"]
    assert again.get_return("R0003").credit_currency == "JPY"
    cart = again.new_cart("C0001")
    cart.add("TEA", 1)
    order = again.place_order(cart, use_credit=True)
    assert order.credit_applied == min(1100, order.total)
    assert again.customers.credit_balance("C0001") == 1100 - order.credit_applied
    again.ship(order.id)
    assert again.return_items(order.id, {"TEA": 1}).id == "R0004"


def test_reports_and_invoices_after_returns():
    checkout = build()
    euro = place(checkout, "C0001", {"TEA": 2, "CUP": 1})
    yen = place(checkout, "C0002", {"RAM": 3})
    checkout.return_items(euro.id, {"TEA": 2}, refund_to="gateway")
    checkout.return_items(yen.id, {"RAM": 3}, refund_to="credit")
    orders, returns = checkout.orders(), checkout.returns()
    assert summary(orders).revenue == 1716 + 1980
    assert return_total(orders, returns) == 493 + 1980
    assert net_revenue(orders, returns) == 1716 + 1980 - 2473
    assert credit_liability(checkout.customers.all(), checkout.rates) == 1980
    text = render_summary(orders, returns, checkout.customers.all(), checkout.rates)
    assert text.splitlines()[-3:] == ["Returns: 24.73", "Net revenue: 12.23", "Store credit: 19.80"]
    invoice = render_text(euro, checkout.customers.get("C0001"), returns)
    assert invoice.splitlines()[-2:] == ["Return R0001: 4.44 EUR", "Net total: 11.00 EUR"]
    data = json.loads(render_json(yen, checkout.customers.get("C0002"), returns))
    assert data["returned_total"] == 2970 and data["net_total"] == 0


def test_credit_round_trip_through_cancel_and_spend():
    checkout = build()
    place(checkout, "C0003", {"TEA": 4})
    order = checkout.orders()[0]
    checkout.return_items(order.id, {"TEA": 4}, refund_to="credit")
    assert checkout.customers.credit_balance("C0003") == order.total
    cart = checkout.new_cart("C0003")
    cart.add("TEA", 2)
    paid = checkout.place_order(cart, use_credit=True)
    assert paid.payment_ref is None and paid.credit_applied == paid.total == 495
    checkout.cancel(paid.id)
    assert checkout.customers.credit_balance("C0003") == order.total
    assert [c.amount for c in checkout.gateway.charges] == [order.total]

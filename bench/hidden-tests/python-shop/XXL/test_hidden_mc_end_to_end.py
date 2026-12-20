from datetime import date
from decimal import Decimal

import shop
from shop import (
    BASE_CURRENCY,
    Catalog,
    Checkout,
    CustomerRegistry,
    ExchangeRates,
    Inventory,
    PricingEngine,
    Product,
    ShopState,
    UnknownCurrencyError,
    load_state,
    save_state,
)
from shop.invoices import render_text
from shop.pricing import AmountOff
from shop.reports import revenue_by_currency, summary


def test_package_exports():
    assert BASE_CURRENCY == "USD"
    assert issubclass(UnknownCurrencyError, shop.ShopError)
    assert ExchangeRates().rate("USD") == Decimal("1")


def test_multi_currency_shop_end_to_end(tmp_path):
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com")
    customers.register("Ben", "ben@example.com", currency="EUR")
    catalog = Catalog([Product("TEA", "Tea", 225), Product("CUP", "Cup", 1000, currency="EUR")])
    inventory = Inventory({"TEA": 10, "CUP": 10})
    checkout = Checkout(
        catalog,
        inventory,
        customers,
        PricingEngine([AmountOff("WELCOME", 100, min_subtotal=1000)], tax_bp=1000),
        clock=lambda: date(2026, 7, 1),
        rates=ExchangeRates({"EUR": "0.9"}),
    )
    ben_cart = checkout.new_cart("C0002")
    ben_cart.add("TEA", 2)
    ben_cart.add("CUP")
    euro = checkout.place_order(ben_cart)
    assert (euro.subtotal, euro.discount, euro.tax, euro.total) == (1404, 90, 131, 1445)
    assert euro.base_total == 1606
    ada_cart = checkout.new_cart("C0001")
    ada_cart.add("TEA")
    dollar = checkout.place_order(ada_cart)
    assert (dollar.discount, dollar.total) == (0, 247)
    text = render_text(euro, customers.get("C0002"))
    assert "Total: 14.45 EUR\nTotal (USD): 16.06 USD\nRate: 1 USD = 0.9 EUR\n" in text
    assert "Subtotal: 14.04" in text

    path = tmp_path / "shop.json"
    save_state(ShopState(catalog, customers, inventory, checkout.orders(), checkout.rates), path)
    checkout.rates.set_rate("EUR", "0.5")
    loaded = load_state(path)
    assert loaded.rates.rate("EUR") == Decimal("0.9")
    assert summary(loaded.orders).revenue == 1606 + 247
    assert summary(checkout.orders()).revenue == 1606 + 247
    assert revenue_by_currency(loaded.orders) == {"EUR": 1445, "USD": 247}
    reloaded = {o.id: o for o in loaded.orders}
    assert render_text(reloaded[euro.id], loaded.customers.get("C0002")) == text
    assert loaded.inventory.levels() == {"CUP": 9, "TEA": 7}

import pytest

from shop.cart import Cart
from shop.catalog import Catalog, Product
from shop.currency import ExchangeRates, UnknownCurrencyError
from shop.customers import CustomerRegistry
from shop.errors import UnknownCustomerError
from shop.pricing import AmountOff, PriceInput, PricingEngine


def rates():
    return ExchangeRates({"EUR": "0.9", "JPY": "150"})


def catalog():
    return Catalog(
        [
            Product("TEA", "Tea", 225, "food"),
            Product("MAT", "Matcha", 1800, "food", currency="JPY"),
            Product("CUP", "Cup", 100, "kitchen", currency="EUR"),
        ]
    )


def test_product_currency_field():
    assert Product("A", "Alpha", 1).currency == "USD"
    assert Product("B", "Beta", 100, currency="JPY").currency == "JPY"
    with pytest.raises(UnknownCurrencyError):
        Product("C", "Gamma", 1, currency="XYZ")


def test_customer_currency():
    registry = CustomerRegistry()
    ada = registry.register("Ada", "ada@example.com")
    ben = registry.register("Ben", "ben@example.com", currency="EUR")
    assert ada.currency == "USD"
    assert ben.currency == "EUR"
    with pytest.raises(UnknownCurrencyError):
        registry.register("Cy", "cy@example.com", currency="ABC")
    assert registry.set_currency(ada.id, "JPY").currency == "JPY"
    assert registry.get(ada.id).currency == "JPY"
    with pytest.raises(UnknownCurrencyError):
        registry.set_currency(ada.id, "nope")
    with pytest.raises(UnknownCustomerError):
        registry.set_currency("C9999", "EUR")


def test_cart_currency_default_and_validation():
    shop_catalog = catalog()
    usd = Cart("C0001", shop_catalog)
    assert usd.currency == "USD"
    usd.add("TEA", 2)
    assert usd.totals(PricingEngine()).total == 450
    assert Cart("C0001", shop_catalog, currency="EUR").currency == "EUR"
    with pytest.raises(UnknownCurrencyError):
        Cart("C0001", shop_catalog, currency="eur")


def test_unit_prices_are_converted_before_quantity():
    cart = Cart("C0001", catalog(), currency="EUR")
    cart.add("TEA", 2)
    assert cart.price_inputs(rates())[0].unit_price == 202
    quote = cart.totals(PricingEngine(), rates=rates())
    assert quote.subtotal == 404
    assert quote.total == 404
    assert quote.currency == "EUR"


def test_mixed_product_currencies_in_jpy_cart():
    cart = Cart("C0001", catalog(), currency="JPY")
    cart.add("TEA")
    cart.add("MAT")
    cart.add("CUP")
    assert [i.unit_price for i in cart.price_inputs(rates())] == [338, 1800, 167]
    quote = cart.totals(PricingEngine(tax_bp=1000), rates=rates())
    assert quote.subtotal == 2305
    assert quote.tax == 230
    assert quote.total == 2535
    assert quote.currency == "JPY"


def test_missing_rate_raises():
    cart = Cart("C0001", catalog(), currency="GBP")
    cart.add("TEA")
    with pytest.raises(UnknownCurrencyError):
        cart.price_inputs(rates())
    with pytest.raises(UnknownCurrencyError):
        cart.totals(PricingEngine(), rates=rates())


def test_amount_off_is_converted_from_usd():
    engine = PricingEngine([AmountOff("FIVE", 500, min_subtotal=1000)])
    applied = engine.quote([PriceInput("X", "c", 950, 1)], currency="EUR", rates=rates())
    assert applied.order_discount == 450
    assert applied.total == 500
    assert applied.codes == ["FIVE"]
    assert applied.currency == "EUR"
    skipped = engine.quote([PriceInput("X", "c", 899, 1)], currency="EUR", rates=rates())
    assert skipped.order_discount == 0
    assert skipped.codes == []
    yen = PricingEngine([AmountOff("YEN", 333)]).quote([PriceInput("X", "c", 2000, 1)], currency="JPY", rates=rates())
    assert yen.order_discount == 500
    assert yen.total == 1500
    usd = engine.quote([PriceInput("X", "c", 1000, 1)])
    assert usd.order_discount == 500
    assert usd.currency == "USD"

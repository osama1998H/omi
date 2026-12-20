import pytest

from shop.cart import Cart
from shop.catalog import Catalog, Product
from shop.errors import InactiveProductError, InvalidQuantityError, UnknownSKUError
from shop.pricing import PercentOff, PricingEngine


def catalog():
    return Catalog([Product("A", "Alpha", 1000, "x"), Product("B", "Beta", 250, "y"), Product("Z", "Gone", 1, active=False)])


def test_add_merges_quantities():
    cart = Cart("C0001", catalog())
    cart.add("A")
    cart.add("A", 2)
    cart.add("B", 4)
    assert [(i.sku, i.quantity) for i in cart.items()] == [("A", 3), ("B", 4)]
    assert cart.item_count() == 7


def test_add_rejects_bad_input():
    cart = Cart("C0001", catalog(), max_quantity=5)
    with pytest.raises(UnknownSKUError):
        cart.add("NOPE")
    with pytest.raises(InactiveProductError):
        cart.add("Z")
    with pytest.raises(InvalidQuantityError):
        cart.add("A", 0)
    cart.add("A", 5)
    with pytest.raises(InvalidQuantityError):
        cart.add("A")


def test_set_quantity_and_remove():
    cart = Cart("C0001", catalog())
    cart.add("A", 2)
    cart.add("B")
    cart.set_quantity("A", 5)
    cart.set_quantity("B", 0)
    assert [(i.sku, i.quantity) for i in cart.items()] == [("A", 5)]
    cart.remove("A")
    assert cart.is_empty()
    with pytest.raises(KeyError):
        cart.remove("A")


def test_totals_uses_current_catalog_prices():
    shop_catalog = catalog()
    cart = Cart("C0001", shop_catalog)
    cart.add("A", 2)
    cart.add("B", 2)
    shop_catalog.update_price("B", 300)
    quote = cart.totals(PricingEngine([PercentOff("ALL5", 500)]), tier_bp=1000)
    assert quote.subtotal == 2600
    assert quote.line_discount == 130
    assert quote.tier_discount == 247
    assert quote.total == 2223

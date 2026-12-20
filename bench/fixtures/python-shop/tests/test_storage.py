import json
from datetime import date

import pytest

from shop.catalog import Catalog, Product
from shop.checkout import Checkout, OrderStatus
from shop.customers import CustomerRegistry, Tier
from shop.inventory import Inventory
from shop.pricing import PricingEngine
from shop.storage import ShopState, load_state, save_state, state_from_dict, state_to_dict


def populated_state():
    catalog = Catalog([Product("A", "Alpha", 1000, "x", tags=("t",)), Product("B", "Beta", 250, active=False)])
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com", Tier.GOLD)
    inventory = Inventory({"A": 4, "B": 1})
    checkout = Checkout(catalog, inventory, customers, PricingEngine(tax_bp=500), clock=lambda: date(2026, 4, 2))
    cart = checkout.new_cart("C0001")
    cart.add("A", 2)
    order = checkout.place_order(cart)
    checkout.ship(order.id)
    return ShopState(catalog, customers, inventory, checkout.orders())


def test_round_trip_through_file(tmp_path):
    path = tmp_path / "nested" / "shop.json"
    save_state(populated_state(), path)
    loaded = load_state(path)
    assert loaded.catalog.get("A").tags == ("t",)
    assert loaded.catalog.get("B").active is False
    assert loaded.customers.get("C0001").tier is Tier.GOLD
    assert loaded.inventory.levels() == {"A": 2, "B": 1}
    order = loaded.orders[0]
    assert order.status is OrderStatus.SHIPPED
    assert order.total == 1890
    assert order.lines[0].net == 1800
    assert not (tmp_path / "nested" / "shop.json.tmp").exists()


def test_missing_file_gives_empty_state(tmp_path):
    state = load_state(tmp_path / "absent.json")
    assert len(state.catalog) == 0
    assert state.orders == []


def test_saved_file_is_json_with_version(tmp_path):
    path = tmp_path / "shop.json"
    save_state(populated_state(), path)
    data = json.loads(path.read_text())
    assert isinstance(data["version"], int)
    assert data["inventory"] == {"A": 2, "B": 1}


def test_future_version_rejected():
    data = state_to_dict(populated_state())
    data["version"] = 999
    with pytest.raises(ValueError):
        state_from_dict(data)

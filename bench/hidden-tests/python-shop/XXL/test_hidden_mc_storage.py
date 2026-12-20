import json
from decimal import Decimal

import pytest

from shop.catalog import Catalog, Product
from shop.checkout import Order, OrderLine, OrderStatus
from shop.currency import ExchangeRates
from shop.customers import CustomerRegistry
from shop.inventory import Inventory
from shop.storage import SCHEMA_VERSION, ShopState, load_state, save_state, state_from_dict, state_to_dict

V1_STATE = {
    "customers": [{"email": "ada@example.com", "id": "C0001", "name": "Ada", "tier": "silver"}],
    "inventory": {"BOOK-1": 8, "MUG-1": 9},
    "orders": [
        {
            "codes": [],
            "customer_id": "C0001",
            "discount": 310,
            "id": "O0001",
            "lines": [
                {"discount": 250, "gross": 5000, "name": "Python Tricks", "quantity": 2, "sku": "BOOK-1", "unit_price": 2500},
                {"discount": 60, "gross": 1200, "name": "Snake Mug", "quantity": 1, "sku": "MUG-1", "unit_price": 1200},
            ],
            "payment_ref": "PAY-0001",
            "placed_on": "2025-11-03",
            "status": "paid",
            "subtotal": 6200,
            "tax": 589,
            "total": 6479,
        }
    ],
    "products": [
        {"active": True, "category": "books", "name": "Python Tricks", "sku": "BOOK-1", "tags": [], "unit_price": 2500},
        {"active": True, "category": "kitchen", "name": "Snake Mug", "sku": "MUG-1", "tags": [], "unit_price": 1200},
    ],
    "version": 1,
}


def write_v1(tmp_path):
    path = tmp_path / "old.json"
    path.write_text(json.dumps(V1_STATE, indent=2, sort_keys=True))
    return path


def test_version_one_file_loads_with_defaults(tmp_path):
    state = load_state(write_v1(tmp_path))
    assert [p.currency for p in state.catalog.products()] == ["USD", "USD"]
    assert state.customers.get("C0001").currency == "USD"
    order = state.orders[0]
    assert order.currency == "USD"
    assert isinstance(order.exchange_rate, Decimal)
    assert order.exchange_rate == Decimal("1")
    assert order.total == 6479
    assert order.base_total == 6479
    assert state.rates.currencies() == ["USD"]
    unversioned = dict(V1_STATE)
    del unversioned["version"]
    assert state_from_dict(unversioned).orders[0].base_total == 6479


def test_version_one_file_is_resaved_as_version_two(tmp_path):
    path = write_v1(tmp_path)
    save_state(load_state(path), path)
    data = json.loads(path.read_text())
    assert data["version"] == 2
    assert [p["currency"] for p in data["products"]] == ["USD", "USD"]
    assert data["customers"][0]["currency"] == "USD"
    assert data["orders"][0]["currency"] == "USD"
    assert Decimal(data["orders"][0]["exchange_rate"]) == Decimal("1")
    assert isinstance(data["orders"][0]["exchange_rate"], str)
    assert data["rates"] == {}


def multi_currency_state():
    customers = CustomerRegistry()
    customers.register("Ben", "ben@example.com", currency="EUR")
    order = Order(
        id="O0001",
        customer_id="C0001",
        lines=[OrderLine("CUP", "Cup", 1, 1404, 1404, 0)],
        subtotal=1404,
        discount=0,
        tax=140,
        total=1544,
        placed_on="2026-05-01",
        status=OrderStatus.SHIPPED,
        payment_ref="PAY-0001",
        codes=[],
        currency="EUR",
        exchange_rate=Decimal("0.9"),
    )
    return ShopState(
        Catalog([Product("CUP", "Cup", 1000, currency="EUR"), Product("MAT", "Matcha", 1800, currency="JPY")]),
        customers,
        Inventory({"CUP": 3}),
        [order],
        ExchangeRates({"EUR": "0.9", "JPY": "150"}),
    )


def test_version_two_round_trip(tmp_path):
    path = tmp_path / "shop.json"
    save_state(multi_currency_state(), path)
    loaded = load_state(path)
    assert loaded.rates.rate("EUR") == Decimal("0.9")
    assert loaded.rates.rate("JPY") == Decimal("150")
    assert loaded.catalog.get("MAT").currency == "JPY"
    assert loaded.customers.get("C0001").currency == "EUR"
    order = loaded.orders[0]
    assert order.currency == "EUR"
    assert order.exchange_rate == Decimal("0.9")
    assert order.base_total == 1716
    data = json.loads(path.read_text())
    assert {k: Decimal(v) for k, v in data["rates"].items()} == {"EUR": Decimal("0.9"), "JPY": Decimal("150")}


def test_default_state_has_empty_rates():
    state = ShopState()
    assert state.rates.currencies() == ["USD"]
    assert state_to_dict(state)["rates"] == {}


def test_unsupported_versions_rejected():
    assert SCHEMA_VERSION == 2
    for version in [3, "2"]:
        data = dict(V1_STATE)
        data["version"] = version
        with pytest.raises(ValueError):
            state_from_dict(data)

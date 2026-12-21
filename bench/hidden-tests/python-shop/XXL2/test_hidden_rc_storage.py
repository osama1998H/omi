import json
from decimal import Decimal

import pytest

from shop.checkout import Return
from shop.storage import SCHEMA_VERSION, ShopState, load_state, save_state, state_from_dict, state_to_dict

V1_STATE = {
    "customers": [{"email": "ada@example.com", "id": "C0001", "name": "Ada", "tier": "silver"}],
    "inventory": {"BOOK-1": 8},
    "orders": [
        {
            "codes": [],
            "customer_id": "C0001",
            "discount": 0,
            "id": "O0001",
            "lines": [{"discount": 0, "gross": 5000, "name": "Python Tricks", "quantity": 2, "sku": "BOOK-1", "unit_price": 2500}],
            "payment_ref": "PAY-0001",
            "placed_on": "2025-11-03",
            "status": "shipped",
            "subtotal": 5000,
            "tax": 500,
            "total": 5500,
        }
    ],
    "products": [{"active": True, "category": "books", "name": "Python Tricks", "sku": "BOOK-1", "tags": [], "unit_price": 2500}],
    "version": 1,
}

V2_STATE = {
    "customers": [{"currency": "EUR", "email": "ben@example.com", "id": "C0001", "name": "Ben", "tier": "standard"}],
    "inventory": {"TEA": 5},
    "orders": [
        {
            "codes": [],
            "currency": "EUR",
            "customer_id": "C0001",
            "discount": 0,
            "exchange_rate": "0.9",
            "id": "O0001",
            "lines": [{"discount": 0, "gross": 404, "name": "Tea", "quantity": 2, "sku": "TEA", "unit_price": 202}],
            "payment_ref": "PAY-0001",
            "placed_on": "2026-05-01",
            "status": "shipped",
            "subtotal": 404,
            "tax": 40,
            "total": 444,
        }
    ],
    "products": [{"active": True, "category": "general", "currency": "USD", "name": "Tea", "sku": "TEA", "tags": [], "unit_price": 225}],
    "rates": {"EUR": "0.9"},
    "version": 2,
}


def sample_return():
    return Return(
        id="R0002",
        order_id="O0001",
        customer_id="C0001",
        items={"TEA": 1},
        amount=222,
        currency="EUR",
        refund_to="credit",
        gateway_amount=0,
        credit_amount=1833,
        credit_currency="JPY",
        restock=False,
        placed_on="2026-05-02",
    )


def test_schema_version_is_three():
    assert SCHEMA_VERSION == 3
    assert state_to_dict(ShopState())["version"] == 3
    assert state_to_dict(ShopState())["returns"] == []


def test_version_one_loads_with_defaults_and_resaves_as_three(tmp_path):
    state = state_from_dict(V1_STATE)
    assert state.returns == []
    assert state.customers.get("C0001").credit == 0
    assert state.orders[0].credit_applied == 0
    path = tmp_path / "shop.json"
    path.write_text(json.dumps(V1_STATE))
    save_state(load_state(path), path)
    data = json.loads(path.read_text())
    assert data["version"] == 3
    assert data["returns"] == []
    assert data["customers"][0]["credit"] == 0
    assert data["orders"][0]["credit_applied"] == 0


def test_unversioned_and_version_two_files_load():
    unversioned = dict(V1_STATE)
    del unversioned["version"]
    assert state_from_dict(unversioned).orders[0].total == 5500
    state = state_from_dict(V2_STATE)
    assert state.rates.rate("EUR") == Decimal("0.9")
    assert state.orders[0].base_total == 493
    assert state.returns == []
    assert state.customers.get("C0001").credit == 0
    assert state_to_dict(state)["version"] == 3


def test_version_three_round_trip(tmp_path):
    data = json.loads(json.dumps(V2_STATE))
    data["version"] = 3
    data["customers"][0]["credit"] = 1500
    data["orders"][0]["credit_applied"] = 100
    ret = sample_return()
    data["returns"] = [
        {
            "id": ret.id,
            "order_id": ret.order_id,
            "customer_id": ret.customer_id,
            "items": {"TEA": 1},
            "amount": 222,
            "currency": "EUR",
            "refund_to": "credit",
            "gateway_amount": 0,
            "credit_amount": 1833,
            "credit_currency": "JPY",
            "restock": False,
            "placed_on": "2026-05-02",
        }
    ]
    state = state_from_dict(data)
    assert state.customers.get("C0001").credit == 1500
    assert state.orders[0].credit_applied == 100
    assert state.returns == [ret]
    again = state_to_dict(state)
    assert again["customers"][0]["credit"] == 1500
    assert again["orders"][0]["credit_applied"] == 100
    assert again["returns"] == data["returns"]
    path = tmp_path / "nested" / "shop.json"
    save_state(state, path)
    assert json.loads(path.read_text())["returns"] == data["returns"]
    assert load_state(path).returns == [ret]


def test_returns_are_saved_sorted_by_id():
    state = state_from_dict(V2_STATE)
    later = sample_return()
    earlier = Return("R0001", "O0001", "C0001", {"TEA": 1}, 100, "EUR", "gateway", gateway_amount=100)
    state.returns = [later, earlier]
    assert [r["id"] for r in state_to_dict(state)["returns"]] == ["R0001", "R0002"]


def test_shop_state_returns_defaults_to_independent_empty_lists():
    first, second = ShopState(), ShopState()
    first.returns.append(sample_return())
    assert second.returns == []
    assert first.rates.currencies() == ["USD"]


@pytest.mark.parametrize("version", [4, 0, "3", "2", 2.0, 3.5, None, [3]])
def test_unsupported_versions_rejected(version):
    data = dict(V2_STATE)
    data["version"] = version
    with pytest.raises(ValueError):
        state_from_dict(data)


def test_load_state_missing_file_gives_empty_state(tmp_path):
    state = load_state(tmp_path / "absent.json")
    assert state.returns == [] and state.orders == []

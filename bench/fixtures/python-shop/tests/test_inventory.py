import pytest

from shop.errors import InvalidQuantityError, OutOfStockError
from shop.inventory import Inventory


def test_receive_and_levels():
    inventory = Inventory({"A": 2})
    inventory.receive("A", 3)
    inventory.receive("B", 1)
    assert inventory.levels() == {"A": 5, "B": 1}
    with pytest.raises(InvalidQuantityError):
        inventory.receive("A", 0)


def test_reserve_reduces_available_not_on_hand():
    inventory = Inventory({"A": 5})
    inventory.reserve("A", 2, "O1")
    assert inventory.on_hand("A") == 5
    assert inventory.available("A") == 3
    with pytest.raises(OutOfStockError) as info:
        inventory.reserve("A", 4, "O2")
    assert info.value.available == 3


def test_reserve_all_is_atomic():
    inventory = Inventory({"A": 5, "B": 1})
    with pytest.raises(OutOfStockError):
        inventory.reserve_all({"A": 2, "B": 2}, "O1")
    assert inventory.reservations() == []


def test_commit_and_release():
    inventory = Inventory({"A": 5, "B": 5})
    inventory.reserve_all({"A": 2, "B": 1}, "O1")
    inventory.reserve("A", 1, "O2")
    assert inventory.commit_order("O1") == {"A": 2, "B": 1}
    assert inventory.on_hand("A") == 3
    assert inventory.release_order("O2") == 1
    assert inventory.available("A") == 3


def test_low_stock_and_adjust():
    inventory = Inventory({"A": 1, "B": 10})
    assert inventory.low_stock(2) == ["A"]
    inventory.reserve("B", 4, "O1")
    with pytest.raises(InvalidQuantityError):
        inventory.adjust("B", -7)
    assert inventory.adjust("B", -6) == 4

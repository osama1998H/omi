import pytest

from shop.customers import CustomerRegistry, Tier
from shop.errors import DuplicateError, UnknownCustomerError


def test_register_assigns_sequential_ids():
    registry = CustomerRegistry()
    ada = registry.register("Ada", "Ada@Example.com")
    bob = registry.register("Bob", "bob@example.com", Tier.GOLD)
    assert (ada.id, bob.id) == ("C0001", "C0002")
    assert ada.email == "ada@example.com"
    assert bob.discount_bp == 1000


def test_duplicate_email_and_invalid_email():
    registry = CustomerRegistry()
    registry.register("Ada", "ada@example.com")
    with pytest.raises(DuplicateError):
        registry.register("Other", "ADA@example.com")
    with pytest.raises(ValueError):
        registry.register("Bad", "not-an-email")


def test_get_find_and_set_tier():
    registry = CustomerRegistry()
    ada = registry.register("Ada", "ada@example.com")
    assert registry.find_by_email("ada@EXAMPLE.com") is ada
    assert registry.find_by_email("nobody@example.com") is None
    registry.set_tier(ada.id, Tier.SILVER)
    assert registry.get(ada.id).discount_bp == 500
    with pytest.raises(UnknownCustomerError):
        registry.get("C9999")


def test_loaded_ids_continue_sequence():
    registry = CustomerRegistry()
    registry.register("Ada", "ada@example.com")
    copy = CustomerRegistry(registry.all())
    assert copy.register("Bob", "bob@example.com").id == "C0002"

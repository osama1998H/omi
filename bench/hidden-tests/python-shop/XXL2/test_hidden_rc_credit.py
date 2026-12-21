import pytest

from shop.currency import ExchangeRates
from shop.customers import Customer, CustomerRegistry
from shop.errors import (
    InvalidReturnError,
    ShopError,
    StoreCreditError,
    UnknownCustomerError,
    UnknownReturnError,
)


def registry():
    customers = CustomerRegistry()
    customers.register("Ada", "ada@example.com")
    customers.register("Ben", "ben@example.com", currency="EUR")
    return customers


def test_error_classes():
    assert issubclass(InvalidReturnError, ShopError) and issubclass(InvalidReturnError, ValueError)
    assert issubclass(StoreCreditError, ShopError) and issubclass(StoreCreditError, ValueError)
    assert issubclass(UnknownReturnError, ShopError) and issubclass(UnknownReturnError, KeyError)


def test_customer_credit_defaults_to_zero_and_is_last_field():
    assert Customer("C1", "Ada", "ada@example.com").credit == 0
    customer = Customer("C1", "Ada", "ada@example.com", currency="EUR", credit=250)
    assert (customer.currency, customer.credit) == ("EUR", 250)
    assert registry().credit_balance("C0002") == 0


def test_add_and_spend_credit():
    customers = registry()
    assert customers.add_credit("C0002", 500).credit == 500
    assert customers.add_credit("C0002", 25).credit == 525
    assert customers.spend_credit("C0002", 100).credit == 425
    assert customers.credit_balance("C0002") == 425
    assert customers.credit_balance("C0001") == 0
    assert customers.spend_credit("C0002", 425).credit == 0


@pytest.mark.parametrize("amount", [0, -5, 1.5, "10", True, None])
def test_invalid_credit_amounts(amount):
    customers = registry()
    customers.add_credit("C0001", 100)
    with pytest.raises(StoreCreditError):
        customers.add_credit("C0001", amount)
    with pytest.raises(StoreCreditError):
        customers.spend_credit("C0001", amount)
    assert customers.credit_balance("C0001") == 100


def test_cannot_overspend_credit():
    customers = registry()
    customers.add_credit("C0001", 100)
    with pytest.raises(StoreCreditError):
        customers.spend_credit("C0001", 101)
    assert customers.credit_balance("C0001") == 100


def test_unknown_customer_for_credit_calls():
    customers = registry()
    for call in (customers.credit_balance, lambda cid: customers.add_credit(cid, 5), lambda cid: customers.spend_credit(cid, 5)):
        with pytest.raises(UnknownCustomerError):
            call("C9999")


def test_currency_change_is_blocked_by_a_balance():
    customers = registry()
    customers.add_credit("C0002", 300)
    with pytest.raises(StoreCreditError):
        customers.set_currency("C0002", "JPY")
    assert customers.get("C0002").currency == "EUR"
    assert customers.get("C0002").credit == 300
    assert customers.set_currency("C0002", "EUR").credit == 300
    customers.spend_credit("C0002", 300)
    assert customers.set_currency("C0002", "JPY").currency == "JPY"


def test_currency_change_checks_still_apply():
    customers = registry()
    customers.add_credit("C0002", 300)
    from shop.currency import UnknownCurrencyError

    with pytest.raises(UnknownCurrencyError):
        customers.set_currency("C0002", "XYZ")
    with pytest.raises(UnknownCustomerError):
        customers.set_currency("C9999", "EUR")


def test_balance_is_never_converted():
    customers = registry()
    customers.add_credit("C0001", 1234)
    customers.set_currency("C0001", "USD")
    assert customers.credit_balance("C0001") == 1234
    assert ExchangeRates().currencies() == ["USD"]

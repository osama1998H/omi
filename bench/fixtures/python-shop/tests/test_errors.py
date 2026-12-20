from shop.errors import (
    InvalidQuantityError,
    OutOfStockError,
    ShopError,
    UnknownCustomerError,
    UnknownOrderError,
    UnknownSKUError,
)


def test_lookup_errors_are_key_errors_and_shop_errors():
    for error_type in (UnknownSKUError, UnknownCustomerError, UnknownOrderError):
        assert issubclass(error_type, KeyError)
        assert issubclass(error_type, ShopError)
    assert issubclass(InvalidQuantityError, ValueError)


def test_out_of_stock_carries_details():
    error = OutOfStockError("A", 5, 2)
    assert (error.sku, error.requested, error.available) == ("A", 5, 2)
    assert "requested 5" in str(error)

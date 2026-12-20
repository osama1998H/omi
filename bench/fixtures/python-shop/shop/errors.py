class ShopError(Exception):
    pass


class UnknownSKUError(ShopError, KeyError):
    pass


class UnknownCustomerError(ShopError, KeyError):
    pass


class UnknownOrderError(ShopError, KeyError):
    pass


class DuplicateError(ShopError, ValueError):
    pass


class InvalidQuantityError(ShopError, ValueError):
    pass


class EmptyCartError(ShopError, ValueError):
    pass


class InactiveProductError(ShopError, ValueError):
    pass


class OutOfStockError(ShopError):
    def __init__(self, sku: str, requested: int, available: int) -> None:
        super().__init__(f"{sku}: requested {requested}, available {available}")
        self.sku = sku
        self.requested = requested
        self.available = available


class PaymentDeclinedError(ShopError):
    pass


class InvalidOrderStateError(ShopError):
    pass

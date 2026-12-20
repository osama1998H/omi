from decimal import Decimal

import pytest

from shop.currency import (
    ExchangeRates,
    UnknownCurrencyError,
    exponent,
    format_amount,
    from_base,
    parse_amount,
    to_base,
)
from shop.errors import ShopError


def rates():
    return ExchangeRates({"EUR": "0.9", "JPY": 150, "KWD": Decimal("0.3075")})


def test_exponents_and_unknown_codes():
    assert exponent("USD") == 2
    assert exponent("JPY") == 0
    assert exponent("KWD") == 3
    with pytest.raises(UnknownCurrencyError) as info:
        exponent("usd")
    assert isinstance(info.value, ShopError)
    assert isinstance(info.value, KeyError)
    with pytest.raises(UnknownCurrencyError):
        exponent("XYZ")


def test_format_amount_uses_exponent():
    assert format_amount(1234, "USD") == "12.34"
    assert format_amount(-5, "EUR") == "-0.05"
    assert format_amount(0, "GBP") == "0.00"
    assert format_amount(1500, "JPY") == "1500"
    assert format_amount(-7, "JPY") == "-7"
    assert format_amount(1234, "KWD") == "1.234"
    assert format_amount(7, "KWD") == "0.007"
    with pytest.raises(UnknownCurrencyError):
        format_amount(1, "ABC")


def test_parse_amount_uses_exponent():
    assert parse_amount("12.3", "USD") == 1230
    assert parse_amount(" 7 ", "KWD") == 7000
    assert parse_amount("-1.5", "EUR") == -150
    assert parse_amount("1500", "JPY") == 1500
    for text, code in [("12.5", "JPY"), ("1.234", "USD"), ("x", "USD"), ("", "EUR")]:
        with pytest.raises(ValueError):
            parse_amount(text, code)
    with pytest.raises(UnknownCurrencyError):
        parse_amount("1", "ABC")


def test_rate_lookup_and_validation():
    table = ExchangeRates({"EUR": "0.9"})
    assert table.rate("EUR") == Decimal("0.9")
    assert isinstance(table.rate("EUR"), Decimal)
    assert table.rate("USD") == Decimal("1")
    with pytest.raises(UnknownCurrencyError):
        table.rate("GBP")
    with pytest.raises(UnknownCurrencyError):
        table.rate("XYZ")
    with pytest.raises(UnknownCurrencyError):
        table.set_rate("XYZ", "1")
    for bad_type in [0.9, True]:
        with pytest.raises(TypeError):
            table.set_rate("EUR", bad_type)
    for bad_value in ["0", -1, "abc", "NaN"]:
        with pytest.raises(ValueError):
            table.set_rate("EUR", bad_value)
    with pytest.raises(ValueError):
        table.set_rate("USD", "2")
    table.set_rate("USD", 1)
    table.set_rate("JPY", 150)
    table.set_rate("EUR", Decimal("0.95"))
    assert table.rate("JPY") == Decimal(150)
    assert table.rate("EUR") == Decimal("0.95")
    assert table.currencies() == ["EUR", "JPY", "USD"]


def test_convert_from_base_rounds_half_even():
    table = rates()
    assert table.convert(225, "USD", "EUR") == 202
    assert table.convert(275, "USD", "EUR") == 248
    assert table.convert(1, "USD", "JPY") == 2
    assert table.convert(3, "USD", "JPY") == 4
    assert table.convert(7, "USD", "JPY") == 10
    assert table.convert(1000, "USD", "KWD") == 3075


def test_convert_between_non_base_currencies_rounds_once():
    table = rates()
    assert table.convert(100, "EUR", "JPY") == 167
    assert table.convert(3075, "KWD", "USD") == 1000
    assert table.convert(202, "EUR", "USD") == 224
    assert table.convert(-225, "USD", "EUR") == -202


def test_convert_same_currency_and_missing_rates():
    table = rates()
    assert table.convert(999, "GBP", "GBP") == 999
    with pytest.raises(UnknownCurrencyError):
        table.convert(1, "USD", "GBP")
    with pytest.raises(UnknownCurrencyError):
        table.convert(1, "CHF", "EUR")
    with pytest.raises(UnknownCurrencyError):
        table.convert(1, "XXX", "XXX")


def test_to_base_and_from_base():
    assert to_base(202, "EUR", Decimal("0.9")) == 224
    assert to_base(75, "JPY", Decimal("150")) == 50
    assert to_base(3, "JPY", Decimal("200")) == 2
    assert to_base(5, "JPY", Decimal("200")) == 2
    assert to_base(1234, "USD", Decimal("1")) == 1234
    assert from_base(225, "EUR", Decimal("0.9")) == 202
    assert from_base(5, "JPY", Decimal("150")) == 8
    assert from_base(1000, "KWD", Decimal("0.3075")) == 3075


def test_rates_dict_round_trip():
    table = ExchangeRates({"EUR": "0.90", "JPY": 150})
    data = table.to_dict()
    assert set(data) == {"EUR", "JPY"}
    assert all(isinstance(value, str) for value in data.values())
    assert Decimal(data["EUR"]) == Decimal("0.9")
    rebuilt = ExchangeRates.from_dict(data)
    assert rebuilt.rate("JPY") == Decimal(150)
    assert rebuilt.to_dict() == data
    assert ExchangeRates().to_dict() == {}
    assert ExchangeRates().currencies() == ["USD"]

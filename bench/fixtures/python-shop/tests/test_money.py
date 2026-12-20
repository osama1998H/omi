import pytest

from shop.money import allocate, bp_of, format_cents, parse_cents, round_half_even


def test_round_half_even_ties():
    assert round_half_even(5, 2) == 2
    assert round_half_even(7, 2) == 4
    assert round_half_even(-5, 2) == -2
    assert round_half_even(10, 3) == 3


def test_bp_of_rounds_half_even():
    assert bp_of(1000, 825) == 82
    assert bp_of(150, 1000) == 15
    assert bp_of(25, 1000) == 2
    assert bp_of(35, 1000) == 4


def test_allocate_preserves_total_and_prefers_larger_remainders():
    assert allocate(10, [1, 1, 1]) == [4, 3, 3]
    assert sum(allocate(101, [300, 200, 500])) == 101
    assert allocate(5, []) == []
    assert allocate(7, [0, 0]) == [7, 0]


def test_format_and_parse_cents():
    assert format_cents(1234) == "12.34"
    assert format_cents(-5) == "-0.05"
    assert parse_cents("12.3") == 1230
    assert parse_cents("-0.05") == -5
    assert parse_cents("7") == 700
    with pytest.raises(ValueError):
        parse_cents("1.234")
    with pytest.raises(ValueError):
        parse_cents("abc")

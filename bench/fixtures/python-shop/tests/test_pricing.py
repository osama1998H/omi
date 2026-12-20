import pytest

from shop.pricing import AmountOff, BuyXGetY, PercentOff, PriceInput, PricingEngine


def items():
    return [PriceInput("BOOK-1", "books", 2500, 2), PriceInput("MUG-1", "kitchen", 1200, 3)]


def test_plain_quote_with_tax():
    quote = PricingEngine(tax_bp=800).quote(items())
    assert quote.subtotal == 8600
    assert quote.discount == 0
    assert quote.tax == 688
    assert quote.total == 9288


def test_percent_off_by_category():
    engine = PricingEngine([PercentOff("BOOKS10", 1000, category="books")])
    quote = engine.quote(items())
    assert quote.lines[0].line_discount == 500
    assert quote.lines[1].line_discount == 0
    assert quote.total == 8100
    assert quote.codes == ["BOOKS10"]


def test_buy_x_get_y():
    engine = PricingEngine([BuyXGetY("MUG3", "MUG-1", 2, 1)])
    quote = engine.quote(items())
    assert quote.lines[1].line_discount == 1200
    assert quote.total == 7400


def test_tier_and_amount_off_are_allocated_to_lines():
    engine = PricingEngine([AmountOff("TENOFF", 1000, min_subtotal=5000)])
    quote = engine.quote(items(), tier_bp=500)
    assert quote.tier_discount == 430
    assert quote.order_discount == 1000
    assert sum(line.order_discount for line in quote.lines) == 1430
    assert sum(line.net for line in quote.lines) == quote.taxable == 7170


def test_amount_off_respects_minimum_and_cap():
    engine = PricingEngine([AmountOff("BIG", 100_000), AmountOff("MIN", 50, min_subtotal=99_999)])
    quote = engine.quote([PriceInput("MUG-1", "kitchen", 1200, 1)])
    assert quote.order_discount == 1200
    assert quote.total == 0
    assert quote.codes == ["BIG"]


def test_rule_validation():
    with pytest.raises(ValueError):
        PercentOff("X", 0)
    with pytest.raises(ValueError):
        PricingEngine([AmountOff("A", 1), AmountOff("A", 2)])
    with pytest.raises(ValueError):
        PricingEngine().quote([PriceInput("A", "c", 1, 0)])

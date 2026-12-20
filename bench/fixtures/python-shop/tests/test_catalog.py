import pytest

from shop.catalog import Catalog, Product
from shop.errors import DuplicateError, UnknownSKUError


def sample() -> Catalog:
    return Catalog(
        [
            Product("BOOK-1", "Python Tricks", 2500, "books", tags=("python",)),
            Product("MUG-1", "Snake Mug", 1200, "kitchen"),
            Product("TEE-1", "Logo Tee", 1800, "apparel", active=False),
        ]
    )


def test_get_and_unknown():
    catalog = sample()
    assert catalog.get("BOOK-1").unit_price == 2500
    with pytest.raises(UnknownSKUError):
        catalog.get("NOPE")
    with pytest.raises(KeyError):
        catalog.get("NOPE")


def test_duplicate_and_validation():
    catalog = sample()
    with pytest.raises(DuplicateError):
        catalog.add(Product("MUG-1", "Other", 1))
    with pytest.raises(ValueError):
        Product("X", "Bad", -1)
    with pytest.raises(ValueError):
        Product(" ", "Blank", 1)


def test_listing_hides_inactive():
    catalog = sample()
    assert [p.sku for p in catalog.products()] == ["BOOK-1", "MUG-1"]
    assert len(catalog.products(include_inactive=True)) == 3
    assert catalog.categories() == ["books", "kitchen"]


def test_update_price_and_activation():
    catalog = sample()
    assert catalog.update_price("MUG-1", 1500).unit_price == 1500
    assert catalog.get("MUG-1").unit_price == 1500
    catalog.activate("TEE-1")
    assert [p.sku for p in catalog.by_category("apparel")] == ["TEE-1"]
    with pytest.raises(ValueError):
        catalog.update_price("MUG-1", -3)


def test_search_matches_name_sku_and_tags():
    catalog = sample()
    assert [p.sku for p in catalog.search("snake")] == ["MUG-1"]
    assert [p.sku for p in catalog.search("PYTHON")] == ["BOOK-1"]
    assert [p.sku for p in catalog.search("book-")] == ["BOOK-1"]

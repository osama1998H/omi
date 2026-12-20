import io

from shop.cli import main
from shop.storage import load_state


def run(state, *argv):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--state", str(state), *argv], out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def test_set_rate_and_list_rates(tmp_path):
    state = tmp_path / "shop.json"
    assert run(state, "set-rate", "JPY", "150") == (0, "1 USD = 150 JPY\n", "")
    assert run(state, "set-rate", "EUR", "0.9")[1] == "1 USD = 0.9 EUR\n"
    assert run(state, "rates") == (0, "EUR\t0.9\nJPY\t150\n", "")


def test_set_rate_errors_do_not_save(tmp_path):
    state = tmp_path / "shop.json"
    for args in [("XYZ", "1"), ("EUR", "abc"), ("EUR", "-2"), ("USD", "3")]:
        code, out, err = run(state, "set-rate", *args)
        assert code == 1
        assert err.startswith("error:")
    assert run(state, "rates")[1] == ""


def test_products_in_other_currencies(tmp_path):
    state = tmp_path / "shop.json"
    assert run(state, "add-product", "J-1", "Tea", "1500", "--currency", "JPY")[0] == 0
    assert run(state, "add-product", "A", "Alpha", "1.5")[0] == 0
    assert run(state, "add-product", "K", "Kettle", "2.5", "--currency", "KWD")[0] == 0
    assert run(state, "add-product", "X", "Bad", "1.5", "--currency", "JPY")[0] == 1
    assert run(state, "add-product", "Y", "Bad", "1", "--currency", "ABC")[0] == 1
    assert run(state, "set-price", "J-1", "1600")[0] == 0
    code, out, _ = run(state, "products")
    assert code == 0
    assert out == "A\tAlpha\t1.50\tgeneral\nJ-1\tTea\t1600 JPY\tgeneral\nK\tKettle\t2.500 KWD\tgeneral\n"
    assert load_state(state).catalog.get("K").unit_price == 2500


def test_add_customer_with_currency(tmp_path):
    state = tmp_path / "shop.json"
    assert run(state, "add-customer", "Ben", "ben@example.com", "--currency", "EUR")[0] == 0
    assert load_state(state).customers.get("C0001").currency == "EUR"
    code, _, err = run(state, "add-customer", "Cy", "cy@example.com", "--currency", "ABC")
    assert code == 1
    assert err.startswith("error:")
    assert len(load_state(state).customers) == 1

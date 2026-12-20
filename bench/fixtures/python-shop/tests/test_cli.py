import io

from shop.cli import main


def run(state, *argv):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--state", str(state), *argv], out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def test_add_and_list_products(tmp_path):
    state = tmp_path / "shop.json"
    assert run(state, "add-product", "A", "Alpha", "12.50", "--category", "x")[0] == 0
    assert run(state, "add-product", "B", "Beta", "3")[0] == 0
    code, out, _ = run(state, "products", "--category", "x")
    assert code == 0
    assert out == "A\tAlpha\t12.50\tx\n"


def test_receive_stock_and_errors(tmp_path):
    state = tmp_path / "shop.json"
    run(state, "add-product", "A", "Alpha", "1.00")
    assert run(state, "receive", "A", "4")[1] == "A on hand 4\n"
    assert run(state, "stock")[1] == "A\t4\n"
    code, _, err = run(state, "receive", "NOPE", "1")
    assert code == 1
    assert err.startswith("error:")


def test_customers_and_report(tmp_path):
    state = tmp_path / "shop.json"
    run(state, "add-customer", "Ada", "ada@example.com", "--tier", "gold")
    assert run(state, "customers")[1] == "C0001\tAda\tada@example.com\tgold\n"
    code, out, _ = run(state, "report")
    assert code == 0
    assert "Orders: 0" in out


def test_unknown_invoice(tmp_path):
    code, _, err = run(tmp_path / "shop.json", "invoice", "O0001")
    assert code == 1
    assert "O0001" in err

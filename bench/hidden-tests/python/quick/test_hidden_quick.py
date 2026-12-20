import pytest

from tracker import TaskStore


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_blank_title_message(title):
    with pytest.raises(ValueError, match=r"^Title cannot be empty$"):
        TaskStore().add(title)


def test_valid_title_still_works():
    assert TaskStore().add("ok").title == "ok"

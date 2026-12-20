import pytest

from tracker import TaskStore


def test_add_assigns_incrementing_ids():
    store = TaskStore()
    assert store.add("a").id == 1
    assert store.add("b").id == 2


def test_add_strips_title():
    assert TaskStore().add("  write docs  ").title == "write docs"


def test_add_rejects_blank_title():
    with pytest.raises(ValueError):
        TaskStore().add("   ")


def test_list_orders_by_id():
    store = TaskStore()
    store.add("first")
    store.add("second")
    assert [task.title for task in store.list()] == ["first", "second"]


def test_complete_marks_done():
    store = TaskStore()
    task = store.add("x")
    store.complete(task.id)
    assert store.get(task.id).done


def test_get_unknown_raises_key_error():
    with pytest.raises(KeyError):
        TaskStore().get(99)

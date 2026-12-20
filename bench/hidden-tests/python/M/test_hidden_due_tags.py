from datetime import date

import pytest

from tracker import TaskStore

TODAY = date(2026, 6, 15)


def make_store():
    store = TaskStore()
    store.add("past", due=date(2026, 6, 1), tags=["work", "urgent", "work"])
    store.add("future", due=date(2026, 7, 1), tags=["work"])
    store.add("nodue", tags=["home"])
    done = store.add("past-done", due=date(2026, 5, 1), tags=["work"])
    store.complete(done.id)
    return store


def test_defaults():
    task = TaskStore().add("x")
    assert task.due is None
    assert task.tags == []


def test_tags_deduplicated_in_order():
    assert make_store().get(1).tags == ["work", "urgent"]


def test_overdue_filter():
    assert [task.title for task in make_store().list(overdue=True, today=TODAY)] == ["past"]


def test_overdue_requires_today():
    with pytest.raises(ValueError):
        make_store().list(overdue=True)


def test_tag_filter():
    assert [task.title for task in make_store().list(tag="work")] == ["past", "future", "past-done"]


def test_filters_combine():
    assert [task.title for task in make_store().list(overdue=True, today=TODAY, tag="home")] == []


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "tasks.json"
    original = make_store()
    original.save(path)
    loaded = TaskStore.load(path)
    assert [(t.id, t.title, t.done, t.due, t.tags) for t in loaded.list()] == [
        (t.id, t.title, t.done, t.due, t.tags) for t in original.list()
    ]
    assert loaded.add("next").id == 5

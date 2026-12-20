import csv

import pytest

from tracker import TaskStore


def test_undo_redo_add_and_complete():
    store = TaskStore()
    a = store.add("a")
    store.add("b")
    store.complete(a.id)
    assert store.undo() is True
    assert store.get(a.id).done is False
    assert store.undo() is True
    assert [t.title for t in store.list()] == ["a"]
    assert store.redo() is True
    assert [(t.id, t.title) for t in store.list()] == [(1, "a"), (2, "b")]
    assert store.redo() is True
    assert store.get(a.id).done is True
    assert store.redo() is False


def test_undo_on_empty_returns_false():
    assert TaskStore().undo() is False
    assert TaskStore().redo() is False


def test_new_operation_clears_redo():
    store = TaskStore()
    store.add("a")
    store.undo()
    store.add("c")
    assert store.redo() is False
    assert [t.title for t in store.list()] == ["c"]


def test_export_csv(tmp_path):
    store = TaskStore()
    store.add('say "hi", now')
    done = store.add("b")
    store.complete(done.id)
    path = tmp_path / "out.csv"
    store.export_csv(path)
    with path.open(newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows == [["id", "title", "done"], ["1", 'say "hi", now', "false"], ["2", "b", "true"]]


def test_import_csv_with_errors(tmp_path):
    path = tmp_path / "in.csv"
    path.write_text(
        'id,title,done\n'
        '3,"x, y",TRUE\n'
        'abc,bad id,false\n'
        '3,duplicate,false\n'
        '5,  ,false\n'
        '6,bad done,maybe\n'
        '7,ok,false\n'
        '0,zero,false\n',
        newline="",
    )
    store, errors = TaskStore.import_csv(path)
    assert [(t.id, t.title, t.done) for t in store.list()] == [(3, "x, y", True), (7, "ok", False)]
    assert [line for line, _ in errors] == [3, 4, 5, 6, 8]
    assert all(isinstance(message, str) and message for _, message in errors)
    assert store.add("next").id == 8


def test_csv_roundtrip(tmp_path):
    store = TaskStore()
    store.add("one")
    store.complete(store.add("two").id)
    path = tmp_path / "rt.csv"
    store.export_csv(path)
    loaded, errors = TaskStore.import_csv(path)
    assert errors == []
    assert [(t.id, t.title, t.done) for t in loaded.list()] == [(t.id, t.title, t.done) for t in store.list()]

import { readFileSync } from "node:fs";
import { TaskStore } from "../../src/store";
import { mountApp } from "../../src/ui";

test("undo and redo add and complete", () => {
  const store = new TaskStore();
  const a = store.add("a");
  store.add("b");
  store.complete(a.id);
  expect(store.undo()).toBe(true);
  expect(store.get(a.id).done).toBe(false);
  expect(store.undo()).toBe(true);
  expect(store.list().map((t) => t.title)).toEqual(["a"]);
  expect(store.redo()).toBe(true);
  expect(store.list().map((t) => [t.id, t.title])).toEqual([[1, "a"], [2, "b"]]);
  expect(store.redo()).toBe(true);
  expect(store.get(a.id).done).toBe(true);
  expect(store.redo()).toBe(false);
});

test("empty undo and redo return false", () => {
  expect(new TaskStore().undo()).toBe(false);
  expect(new TaskStore().redo()).toBe(false);
});

test("new operation clears redo", () => {
  const store = new TaskStore();
  store.add("a");
  store.undo();
  store.add("c");
  expect(store.redo()).toBe(false);
  expect(store.list().map((t) => t.title)).toEqual(["c"]);
});

test("toCSV quotes titles", () => {
  const store = new TaskStore();
  store.add('say "hi", now');
  store.complete(store.add("b").id);
  expect(store.toCSV().trim().split(/\r?\n/)).toEqual(["id,title,done", '1,"say ""hi"", now",false', "2,b,true"]);
});

test("fromCSV imports valid rows and reports bad ones", () => {
  const csv = 'id,title,done\n3,"x, y",TRUE\nabc,bad id,false\n3,duplicate,false\n5,  ,false\n6,bad done,maybe\n7,ok,false\n0,zero,false\n';
  const { store, errors } = TaskStore.fromCSV(csv);
  expect(store.list().map((t) => [t.id, t.title, t.done])).toEqual([[3, "x, y", true], [7, "ok", false]]);
  expect(errors.map((e) => e.line)).toEqual([3, 4, 5, 6, 8]);
  expect(errors.every((e) => typeof e.message === "string" && e.message.length > 0)).toBe(true);
  expect(store.add("next").id).toBe(8);
});

test("csv roundtrip", () => {
  const store = new TaskStore();
  store.add("one");
  store.complete(store.add("two").id);
  const { store: loaded, errors } = TaskStore.fromCSV(store.toCSV());
  expect(errors).toEqual([]);
  expect(loaded.list()).toEqual(store.list());
});

test("undo button undoes and is disabled when nothing to undo", () => {
  document.documentElement.innerHTML = readFileSync("index.html", "utf8");
  const store = new TaskStore();
  mountApp(document, store);
  const undo = document.getElementById("undo-button") as HTMLButtonElement;
  expect(undo.disabled).toBe(true);
  (document.getElementById("title") as HTMLInputElement).value = "milk";
  document.getElementById("add-form")!.dispatchEvent(new Event("submit"));
  expect(document.querySelectorAll("#task-list li")).toHaveLength(1);
  expect(undo.disabled).toBe(false);
  undo.click();
  expect(document.querySelectorAll("#task-list li")).toHaveLength(0);
  expect(undo.disabled).toBe(true);
});

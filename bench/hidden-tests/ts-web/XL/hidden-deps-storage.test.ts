import { readFileSync } from "node:fs";
import { LocalStorageAdapter, MemoryStorage, TaskStore } from "../../src/store";
import { mountApp } from "../../src/ui";

function chain(store = new TaskStore()): TaskStore {
  store.add("design");
  store.add("build", { dependsOn: [1] });
  store.add("docs");
  store.add("ship", { dependsOn: [3, 2] });
  return store;
}

test("dependsOn is sorted and validated", () => {
  const store = chain();
  expect(store.get(4).dependsOn).toEqual([2, 3]);
  expect(() => store.add("x", { dependsOn: [99] })).toThrow();
});

test("cycles are rejected and the store is unchanged", () => {
  const store = chain();
  expect(() => store.addDependency(1, 4)).toThrow();
  expect(() => store.addDependency(2, 2)).toThrow();
  expect(() => store.addDependency(1, 42)).toThrow();
  expect(store.get(1).dependsOn).toEqual([]);
});

test("complete requires dependencies", () => {
  const store = chain();
  expect(() => store.complete(2)).toThrow();
  store.complete(1);
  store.complete(2);
  expect(store.get(2).done).toBe(true);
});

test("nextActionable", () => {
  const store = chain();
  expect(store.nextActionable().map((t) => t.id)).toEqual([1, 3]);
  store.complete(1);
  expect(store.nextActionable().map((t) => t.id)).toEqual([2, 3]);
  store.complete(2);
  store.complete(3);
  expect(store.nextActionable().map((t) => t.id)).toEqual([4]);
});

test("topologicalOrder prefers lower ids", () => {
  const store = new TaskStore();
  store.add("a");
  store.add("b");
  store.add("c");
  store.addDependency(1, 3);
  expect(store.topologicalOrder().map((t) => t.id)).toEqual([2, 3, 1]);
});

test("memory storage persists across stores", () => {
  const storage = new MemoryStorage();
  const store = chain(new TaskStore(storage));
  store.complete(1);
  expect(storage.load()).toHaveLength(4);
  const reopened = new TaskStore(storage);
  expect(reopened.list().map((t) => [t.id, t.done, t.dependsOn])).toEqual([[1, true, []], [2, false, [1]], [3, false, []], [4, false, [2, 3]]]);
  expect(reopened.add("next").id).toBe(5);
});

test("localStorage adapter stores JSON under the key", () => {
  localStorage.clear();
  const store = new TaskStore(new LocalStorageAdapter(localStorage, "tasks"));
  store.add("a");
  expect(JSON.parse(localStorage.getItem("tasks")!)).toHaveLength(1);
  expect(new TaskStore(new LocalStorageAdapter(localStorage, "tasks")).list().map((t) => t.title)).toEqual(["a"]);
});

test("blocked tasks render with class and ignore clicks", () => {
  document.documentElement.innerHTML = readFileSync("index.html", "utf8");
  const store = chain();
  mountApp(document, store);
  const items = [...document.querySelectorAll("#task-list li")];
  expect(items.map((li) => li.classList.contains("blocked"))).toEqual([false, true, false, true]);
  expect(() => (items[1] as HTMLLIElement).click()).not.toThrow();
  expect(store.get(2).done).toBe(false);
});

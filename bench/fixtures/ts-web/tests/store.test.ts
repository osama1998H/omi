import { TaskStore } from "../src/store";

test("add assigns incrementing ids", () => {
  const store = new TaskStore();
  expect(store.add("a").id).toBe(1);
  expect(store.add("b").id).toBe(2);
});

test("add rejects blank titles", () => {
  expect(() => new TaskStore().add("  ")).toThrow();
});

test("complete marks done", () => {
  const store = new TaskStore();
  const task = store.add("x");
  store.complete(task.id);
  expect(store.get(task.id).done).toBe(true);
});

import { TaskStore } from "../../src/store";

test("default priority is normal", () => {
  expect(new TaskStore().add("a").priority).toBe("normal");
});

test("allowed priorities are accepted", () => {
  const store = new TaskStore();
  for (const priority of ["low", "normal", "high"] as const) {
    expect(store.add("a", { priority }).priority).toBe(priority);
  }
});

test("invalid priority throws", () => {
  expect(() => new TaskStore().add("a", { priority: "urgent" as never })).toThrow();
});

test("sortByPriority orders high, normal, low and is stable", () => {
  const store = new TaskStore();
  store.add("l1", { priority: "low" });
  store.add("h1", { priority: "high" });
  store.add("n1");
  store.add("h2", { priority: "high" });
  store.add("l2", { priority: "low" });
  expect(store.list({ sortByPriority: true }).map((t) => t.title)).toEqual(["h1", "h2", "n1", "l1", "l2"]);
});

test("default list order unchanged", () => {
  const store = new TaskStore();
  store.add("a", { priority: "low" });
  store.add("b", { priority: "high" });
  expect(store.list().map((t) => t.title)).toEqual(["a", "b"]);
});

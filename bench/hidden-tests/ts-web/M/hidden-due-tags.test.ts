import { readFileSync } from "node:fs";
import { TaskStore } from "../../src/store";
import { mountApp } from "../../src/ui";

const TODAY = "2026-06-15";

function makeStore(): TaskStore {
  const store = new TaskStore();
  store.add("past", { dueDate: "2026-06-01", tags: ["work", "urgent", "work"] });
  store.add("future", { dueDate: "2026-07-01", tags: ["work"] });
  store.add("nodue", { tags: ["home"] });
  const done = store.add("past-done", { dueDate: "2026-05-01", tags: ["work"] });
  store.complete(done.id);
  return store;
}

test("defaults", () => {
  const task = new TaskStore().add("x");
  expect(task.dueDate).toBeNull();
  expect(task.tags).toEqual([]);
});

test("invalid date throws", () => {
  expect(() => new TaskStore().add("x", { dueDate: "2026-13-45" })).toThrow();
});

test("tags deduplicated in order", () => {
  expect(makeStore().get(1).tags).toEqual(["work", "urgent"]);
});

test("overdue filter", () => {
  expect(makeStore().list({ overdue: true, today: TODAY }).map((t) => t.title)).toEqual(["past"]);
});

test("overdue requires today", () => {
  expect(() => makeStore().list({ overdue: true })).toThrow();
});

test("tag filter", () => {
  expect(makeStore().list({ tag: "work" }).map((t) => t.title)).toEqual(["past", "future", "past-done"]);
});

test("json roundtrip keeps tasks and continues ids", () => {
  const original = makeStore();
  const restored = TaskStore.fromJSON(original.toJSON());
  expect(restored.list()).toEqual(original.list());
  expect(restored.add("next").id).toBe(5);
});

test("ui shows tag chips and filters by tag", () => {
  document.documentElement.innerHTML = readFileSync("index.html", "utf8");
  mountApp(document, makeStore());
  const first = document.querySelector("#task-list li")!;
  expect([...first.querySelectorAll("span.tag")].map((s) => s.textContent)).toEqual(["work", "urgent"]);
  const filter = document.getElementById("tag-filter") as HTMLInputElement;
  filter.value = "home";
  filter.dispatchEvent(new Event("input"));
  expect(document.querySelectorAll("#task-list li")).toHaveLength(1);
  filter.value = "";
  filter.dispatchEvent(new Event("input"));
  expect(document.querySelectorAll("#task-list li")).toHaveLength(4);
});

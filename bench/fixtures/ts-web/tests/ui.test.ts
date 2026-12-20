import { readFileSync } from "node:fs";
import { TaskStore } from "../src/store";
import { mountApp } from "../src/ui";

function loadPage(): Document {
  document.documentElement.innerHTML = readFileSync("index.html", "utf8");
  return document;
}

test("submitting the form adds a task to the list", () => {
  const page = loadPage();
  mountApp(page, new TaskStore());
  (page.getElementById("title") as HTMLInputElement).value = "buy milk";
  page.getElementById("add-form")!.dispatchEvent(new Event("submit"));
  expect(page.querySelectorAll("#task-list li")).toHaveLength(1);
});

test("clicking a task marks it done", () => {
  const page = loadPage();
  const store = new TaskStore();
  store.add("x");
  mountApp(page, store);
  (page.querySelector("#task-list li") as HTMLLIElement).click();
  expect(page.querySelector("#task-list li")!.classList.contains("done")).toBe(true);
});

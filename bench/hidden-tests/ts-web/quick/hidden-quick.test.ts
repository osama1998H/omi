import { readFileSync } from "node:fs";

test("add button label is 'Add task'", () => {
  document.documentElement.innerHTML = readFileSync("index.html", "utf8");
  expect(document.getElementById("add-button")!.textContent!.trim()).toBe("Add task");
});

test("add button background is #2563eb", () => {
  const css = readFileSync("styles.css", "utf8");
  const block = css.match(/#add-button\s*\{([^}]*)\}/);
  expect(block).not.toBeNull();
  expect(block![1]).toMatch(/background(-color)?\s*:\s*#2563eb/i);
});

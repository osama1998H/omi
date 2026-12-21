import { existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import assert from "node:assert/strict";
import { modeContext } from "../../hooks/mode-context.mjs";

const hook = join(import.meta.dirname, "..", "..", "hooks", "mode-context.mjs");
const estimateCli = join(import.meta.dirname, "..", "..", "hooks", "estimate.mjs");
const tempProject = () => mkdtempSync(join(tmpdir(), "omi-mode-"));

test("plan mode prints the scout note and records the mode", () => {
  const dir = tempProject();
  const out = modeContext({ permission_mode: "plan", prompt: "add returns" }, dir, 100);
  assert.match(out, /omi:scout/);
  assert.match(out, /Execute: omi:roadmap from step 3/);
  assert.deepEqual(JSON.parse(readFileSync(join(dir, ".omi", "mode.json"), "utf8")), { mode: "plan", writtenAt: 100 });
});

test("plan note asks for the Strategy, Review and QA lines and web research for unknowns", () => {
  const out = modeContext({ permission_mode: "plan", prompt: "x" }, tempProject(), 1);
  assert.match(out, /`Strategy:`, `Review:` and `QA:`/);
  assert.match(out, /--strategy/);
  assert.match(out, /web-research scout/);
});

test("a new prompt deletes a leftover estimate, a task notification keeps it", () => {
  const dir = tempProject();
  modeContext({ permission_mode: "auto", prompt: "x" }, dir, 1);
  const file = join(dir, ".omi", "current-estimate.json");
  writeFileSync(file, "{}");
  modeContext({ permission_mode: "auto", prompt: "<task-notification>done" }, dir, 2);
  assert.equal(existsSync(file), true);
  modeContext({ permission_mode: "auto", prompt: "y" }, dir, 3);
  assert.equal(existsSync(file), false);
});

test("every new prompt clears the stuck log", () => {
  const dir = tempProject();
  modeContext({ permission_mode: "auto", prompt: "x" }, dir, 1);
  writeFileSync(join(dir, ".omi", "stuck.log"), "{\"key\":\"a\"}\n");
  modeContext({ permission_mode: "auto", prompt: "y" }, dir, 2);
  assert.equal(readFileSync(join(dir, ".omi", "stuck.log"), "utf8"), "");
});

test("other modes print nothing but still record the mode", () => {
  for (const mode of ["auto", "default", "acceptEdits"]) {
    const dir = tempProject();
    assert.equal(modeContext({ permission_mode: mode, prompt: "x" }, dir, 5), "");
    assert.equal(JSON.parse(readFileSync(join(dir, ".omi", "mode.json"), "utf8")).mode, mode);
  }
});

test("a task notification prints and writes nothing", () => {
  const dir = tempProject();
  assert.equal(modeContext({ permission_mode: "plan", prompt: "<task-notification>done" }, dir), "");
  assert.equal(existsSync(join(dir, ".omi")), false);
});

test("a payload without permission_mode prints and writes nothing", () => {
  const dir = tempProject();
  assert.equal(modeContext({ prompt: "x" }, dir), "");
  assert.equal(existsSync(join(dir, ".omi")), false);
});

test("the command exits 0 and prints nothing on malformed stdin", () => {
  const result = spawnSync("node", [hook], { input: "not json", encoding: "utf8", env: { ...process.env, CLAUDE_PROJECT_DIR: tempProject() } });
  assert.equal(result.status, 0);
  assert.equal(result.stdout, "");
});

test("the command prints the plan note from stdin", () => {
  const dir = tempProject();
  const result = spawnSync("node", [hook], { input: JSON.stringify({ permission_mode: "plan", prompt: "x" }), encoding: "utf8", env: { ...process.env, CLAUDE_PROJECT_DIR: dir } });
  assert.match(result.stdout, /Plan mode \(Omi\)/);
});

test("estimate --print-only writes no estimate file", () => {
  const dir = tempProject();
  const args = [estimateCli, "--mode", "full", "--size", "M", "--units", "2", "--depth", "1", "--project", dir];
  const printed = spawnSync("node", [...args, "--print-only"], { encoding: "utf8" });
  assert.match(printed.stdout, /^≈ /);
  assert.equal(existsSync(join(dir, ".omi", "current-estimate.json")), false);
  spawnSync("node", args, { encoding: "utf8" });
  assert.equal(existsSync(join(dir, ".omi", "current-estimate.json")), true);
});

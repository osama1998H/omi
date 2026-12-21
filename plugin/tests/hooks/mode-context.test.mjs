import { existsSync, mkdtempSync, readFileSync } from "node:fs";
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

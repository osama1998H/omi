import { mkdtempSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import assert from "node:assert/strict";
import { check, resetStuck } from "../../hooks/stuck.mjs";

const hook = join(import.meta.dirname, "..", "..", "hooks", "stuck.mjs");
const project = () => { const dir = mkdtempSync(join(tmpdir(), "omi-stuck-")); resetStuck(dir); return dir; };
const fail = (command, stderr = "boom: not found") => ({ tool_name: "Bash", tool_input: { command }, tool_response: { exitCode: 1, stderr } });

test("first failure is silent, second nudges once, third is silent", () => {
  const dir = project();
  assert.equal(check(fail("npm test"), dir), null);
  const second = check(fail("npm  test "), dir);
  assert.equal(second.hookSpecificOutput.hookEventName, "PostToolUse");
  assert.match(second.hookSpecificOutput.additionalContext, /omi:scout/);
  assert.equal(check(fail("npm test"), dir), null);
});

test("different errors or commands never trigger", () => {
  const dir = project();
  assert.equal(check(fail("npm test", "err one"), dir), null);
  assert.equal(check(fail("npm test", "err two"), dir), null);
  assert.equal(check(fail("npm build", "err one"), dir), null);
});

test("successful calls never trigger", () => {
  const dir = project();
  const ok = { tool_name: "Bash", tool_input: { command: "ls" }, tool_response: { exitCode: 0, stdout: "error.txt" } };
  for (let i = 0; i < 3; i++) assert.equal(check(ok, dir), null);
});

test("PostToolUseFailure payloads nudge on the second identical error", () => {
  const dir = project();
  const failed = { hook_event_name: "PostToolUseFailure", tool_name: "Bash", tool_input: { command: "npm i" }, error: "Exit code 1\nnpm ERR! 404 Not Found" };
  assert.equal(check(failed, dir), null);
  const second = check(failed, dir);
  assert.equal(second.hookSpecificOutput.hookEventName, "PostToolUseFailure");
  assert.match(second.hookSpecificOutput.additionalContext, /omi:scout/);
  assert.equal(check(failed, dir), null);
});

test("a successful command that prints to stderr is not a failure", () => {
  const dir = project();
  const ok = { tool_name: "Bash", tool_input: { command: "git checkout main" }, tool_response: { stdout: "", stderr: "Switched to branch main" } };
  for (let i = 0; i < 3; i++) assert.equal(check(ok, dir), null);
});

test("builders get the stuck-reply nudge and their failures are counted separately", () => {
  const dir = project();
  const inAgent = (id) => ({ ...fail("npm test"), agent_id: id });
  assert.equal(check(inAgent("a"), dir), null);
  assert.equal(check(inAgent("b"), dir), null);
  const second = check(inAgent("a"), dir);
  assert.match(second.hookSpecificOutput.additionalContext, /stuck:/);
  assert.doesNotMatch(second.hookSpecificOutput.additionalContext, /dispatch an omi:scout/);
});

test("resetStuck clears the log", () => {
  const dir = project();
  check(fail("npm test"), dir);
  resetStuck(dir);
  assert.equal(readFileSync(join(dir, ".omi", "stuck.log"), "utf8"), "");
  assert.equal(check(fail("npm test"), dir), null);
});

test("the command exits 0 and prints nothing on malformed stdin", () => {
  const result = spawnSync("node", [hook], { input: "x", encoding: "utf8", env: { ...process.env, CLAUDE_PROJECT_DIR: project() } });
  assert.equal(result.status, 0);
  assert.equal(result.stdout, "");
});

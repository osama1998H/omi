import { mkdtempSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import assert from "node:assert/strict";
import { gate, resetGate } from "../../hooks/plan-gate.mjs";

const hook = join(import.meta.dirname, "..", "..", "hooks", "plan-gate.mjs");
const project = () => { const dir = mkdtempSync(join(tmpdir(), "omi-gate-")); resetGate(dir); return dir; };
const call = (tool, extra = {}) => ({ permission_mode: "plan", tool_name: tool, tool_input: {}, ...extra });

test("allows two direct calls, denies the third", () => {
  const dir = project();
  assert.equal(gate(call("Read"), dir), null);
  assert.equal(gate(call("Bash"), dir), null);
  assert.equal(gate(call("Grep"), dir).hookSpecificOutput.permissionDecision, "deny");
});

test("each scout dispatch grants two more direct calls", () => {
  const dir = project();
  gate(call("Read"), dir); gate(call("Read"), dir);
  assert.equal(gate(call("Agent"), dir), null);
  assert.equal(gate(call("Read"), dir), null);
  assert.equal(gate(call("Read"), dir), null);
  assert.notEqual(gate(call("Read"), dir), null);
});

test("other modes, subagents, other tools and the plan file are never gated", () => {
  const dir = project();
  for (let i = 0; i < 5; i++) {
    assert.equal(gate({ ...call("Read"), permission_mode: "auto" }, dir), null);
    assert.equal(gate(call("Read", { agent_id: "a1" }), dir), null);
    assert.equal(gate(call("Edit"), dir), null);
    assert.equal(gate(call("Read", { tool_input: { file_path: "/Users/x/.claude/plans/p.md" } }), dir), null);
  }
});

test("a new prompt resets the budget", () => {
  const dir = project();
  gate(call("Read"), dir); gate(call("Read"), dir);
  resetGate(dir);
  assert.equal(gate(call("Read"), dir), null);
});

test("the command exits 0 and prints nothing on malformed stdin", () => {
  const result = spawnSync("node", [hook], { input: "x", encoding: "utf8", env: { ...process.env, CLAUDE_PROJECT_DIR: project() } });
  assert.equal(result.status, 0);
  assert.equal(result.stdout, "");
});

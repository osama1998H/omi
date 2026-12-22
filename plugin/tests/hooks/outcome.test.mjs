import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import assert from "node:assert/strict";
import { record } from "../../hooks/outcome.mjs";

const hook = join(import.meta.dirname, "..", "..", "hooks", "outcome.mjs");
const project = (writtenAt = 1000) => {
  const dir = mkdtempSync(join(tmpdir(), "omi-outcome-"));
  mkdirSync(join(dir, ".omi"));
  writeFileSync(join(dir, ".omi", "current-estimate.json"), JSON.stringify({ seconds: 300, rawSeconds: 150, writtenAt, mode: "full", size: "M", units: 3, depth: 2, strategy: "parallel", review: true, qa: false }));
  return dir;
};
const start = (dir, t, agent) => appendFileSync(join(dir, ".omi", "timings.jsonl"), JSON.stringify({ t, event: "SubagentStart", agent }) + "\n");
const rows = (dir) => readFileSync(join(dir, ".omi", "outcomes.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));

test("records one row with correct fields", () => {
  const dir = project();
  start(dir, 1010, "omi:scout");
  start(dir, 1020, "omi:builder");
  start(dir, 1030, "omi:builder");
  start(dir, 1040, "omi:reviewer");
  record({ session_id: "s1" }, dir, 1400);
  assert.deepEqual(rows(dir), [{ t: 1400, writtenAt: 1000, session: "s1", mode: "full", size: "M", units: 3, depth: 2, strategy: "parallel", estimateSeconds: 300, rawSeconds: 150, actualSeconds: 400, helpers: { scout: 1, builder: 2, reviewer: 1, qa: 0 }, reviewed: true, qaRun: false }]);
});

test("a later Stop replaces the row for the same estimate", () => {
  const dir = project();
  record({}, dir, 1400);
  record({}, dir, 1500);
  assert.equal(rows(dir).length, 1);
  assert.equal(rows(dir)[0].actualSeconds, 500);
});

test("missing estimate is ignored", () => {
  const dir = mkdtempSync(join(tmpdir(), "omi-outcome-"));
  assert.equal(record({}, dir, 1400), null);
  assert.equal(existsSync(join(dir, ".omi", "outcomes.jsonl")), false);
});

test("counts helpers only at or after writtenAt", () => {
  const dir = project(1000);
  start(dir, 999, "omi:builder");
  start(dir, 1000, "omi:qa");
  record({}, dir, 1100);
  assert.deepEqual(rows(dir)[0].helpers, { scout: 0, builder: 0, reviewer: 0, qa: 1 });
  assert.equal(rows(dir)[0].qaRun, true);
});

test("bad stdin exits 0 with no output", () => {
  const result = spawnSync("node", [hook], { input: "not json", encoding: "utf8" });
  assert.equal(result.status, 0);
  assert.equal(result.stdout + result.stderr, "");
});

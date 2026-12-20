import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import assert from "node:assert/strict";
import { estimate, measure } from "../../hooks/estimate.mjs";

const defaults = { turnSeconds: { quick: 12, S: 20, M: 44 }, agentSeconds: { scout: 20, builder: 90, reviewer: 60 }, fixRoundFactor: 0.5 };

function project(events) {
  const dir = mkdtempSync(join(tmpdir(), "omi-est-"));
  mkdirSync(join(dir, ".omi"));
  writeFileSync(join(dir, ".omi", "timings.jsonl"), events.map((event) => JSON.stringify(event)).join("\n") + "\nnot json\n");
  return dir;
}

test("measure pairs turns by session and subagents by agent_id, even when they overlap", () => {
  const { turns, agents } = measure([
    { t: 0, event: "UserPromptSubmit", session: "s" },
    { t: 1, event: "SubagentStart", agent_id: "a", agent: "omi:builder" },
    { t: 2, event: "SubagentStart", agent_id: "b", agent: "omi:builder" },
    { t: 31, event: "SubagentStop", agent_id: "a", agent: "omi:builder" },
    { t: 42, event: "SubagentStop", agent_id: "b", agent: "omi:builder" },
    { t: 50, event: "Stop", session: "s" },
  ]);
  assert.deepEqual(turns, [50]);
  assert.deepEqual(agents.builder, [30, 40]);
});

test("falls back to defaults without history", () => {
  const result = estimate({ mode: "full", size: "M", units: 3, depth: 2, projectDir: project([]), defaults });
  assert.equal(result.source, "Omi defaults");
  assert.equal(result.breakdown.build, 180);
  assert.equal(result.seconds, 20 + 180 + 27 + 60 + 45);
});

test("uses project medians once there are enough samples", () => {
  const events = [];
  for (let i = 0; i < 5; i++) {
    events.push({ t: i * 100, event: "UserPromptSubmit", session: `s${i}` }, { t: i * 100 + 30, event: "Stop", session: `s${i}` });
    events.push({ t: i * 100, event: "SubagentStart", agent_id: `b${i}`, agent: "omi:builder" }, { t: i * 100 + 50, event: "SubagentStop", agent_id: `b${i}` });
  }
  const dir = project(events);
  assert.equal(estimate({ mode: "quick", size: "M", units: 1, depth: 1, projectDir: dir, defaults }).seconds, 30);
  const full = estimate({ mode: "full", size: "M", units: 2, depth: 1, projectDir: dir, defaults });
  assert.equal(full.source, "project history for builder, Omi defaults for the rest");
  assert.equal(full.breakdown.build, 50);
});

test("a turn woken by background agents runs from the real prompt to its last Stop", () => {
  const { turns } = measure([
    { t: 0, event: "UserPromptSubmit", session: "s" },
    { t: 7, event: "Stop", session: "s" },
    { t: 10, event: "TaskNotification", session: "s" },
    { t: 19, event: "Stop", session: "s" },
    { t: 30, event: "TaskNotification", session: "s" },
    { t: 47, event: "Stop", session: "s" },
    { t: 47, event: "SessionEnd", session: "s" },
    { t: 60, event: "UserPromptSubmit", session: "s" },
    { t: 70, event: "Stop", session: "s" },
  ]);
  assert.deepEqual(turns, [47, 10]);
});

test("full mode says project history only when every agent type has enough samples", () => {
  const events = [];
  for (let i = 0; i < 5; i++) {
    for (const type of ["scout", "builder", "reviewer"]) {
      events.push({ t: i * 100, event: "SubagentStart", agent_id: `${type}${i}`, agent: `omi:${type}` }, { t: i * 100 + 10, event: "SubagentStop", agent_id: `${type}${i}` });
    }
  }
  const full = estimate({ mode: "full", size: "M", units: 2, depth: 1, projectDir: project(events), defaults });
  assert.equal(full.source, "project history");
  assert.equal(full.breakdown.review, 10);
  assert.equal(estimate({ mode: "quick", size: "M", units: 1, depth: 1, projectDir: project(events), defaults }).source, "Omi defaults");
});

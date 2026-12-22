import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import assert from "node:assert/strict";
import { estimate, measure, readOutcomes } from "../../hooks/estimate.mjs";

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

const qaDefaults = { ...defaults, agentSeconds: { ...defaults.agentSeconds, qa: 60 } };

function outcomes(rows) {
  const dir = mkdtempSync(join(tmpdir(), "omi-est-"));
  mkdirSync(join(dir, ".omi"));
  writeFileSync(join(dir, ".omi", "outcomes.jsonl"), rows.map((row) => JSON.stringify(row)).join("\n") + "\nbad\n");
  return dir;
}

const row = (ratio, mode = "full") => ({ mode, estimateSeconds: 100, actualSeconds: 100 * ratio });

test("single builds per unit, parallel per depth", () => {
  const base = { mode: "full", size: "M", units: 3, depth: 2, projectDir: project([]), defaults };
  assert.equal(estimate({ ...base, strategy: "single" }).breakdown.build, 270);
  assert.equal(estimate({ ...base, strategy: "parallel" }).breakdown.build, 180);
});

test("review=no drops review and fixes; qa=yes adds qa", () => {
  const base = { mode: "full", size: "M", units: 1, depth: 1, projectDir: project([]), defaults: qaDefaults };
  const noReview = estimate({ ...base, review: false });
  assert.equal("review" in noReview.breakdown || "fixes" in noReview.breakdown, false);
  assert.equal("qa" in noReview.breakdown, false);
  assert.equal(estimate({ ...base, qa: true }).breakdown.qa, 60);
});

test("calibration starts at 5 rows and is clamped", () => {
  const base = { mode: "full", size: "M", units: 1, depth: 1, defaults };
  const raw = estimate({ ...base, projectDir: project([]) }).seconds;
  assert.equal(estimate({ ...base, projectDir: outcomes([1, 1, 1, 1].map((r) => row(r * 2))) }).source, "Omi defaults");
  const doubled = estimate({ ...base, projectDir: outcomes([2, 2, 2, 2, 2].map((r) => row(r))) });
  assert.equal(doubled.source, "calibrated on 5 runs");
  assert.equal(doubled.seconds, raw * 2);
  assert.equal(estimate({ ...base, projectDir: outcomes([10, 10, 10, 10, 10].map((r) => row(r))) }).seconds, raw * 3);
  assert.equal(estimate({ ...base, projectDir: outcomes([0.1, 0.1, 0.1, 0.1, 0.1].map((r) => row(r))) }).seconds, raw * 0.5);
  assert.equal(estimate({ ...base, projectDir: outcomes([2, 2, 2, 2, 2].map((r) => row(r, "quick"))) }).source, "Omi defaults");
});

test("calibration uses rawSeconds so it does not feed on itself", () => {
  const rawRow = (rawSeconds, estimateSeconds, actualSeconds) => ({ mode: "full", rawSeconds, estimateSeconds, actualSeconds });
  const dir = outcomes(Array.from({ length: 5 }, () => rawRow(100, 200, 200)));
  const calibrated = estimate({ mode: "full", size: "M", units: 1, depth: 1, defaults, projectDir: dir });
  assert.equal(calibrated.rawSeconds, Math.round(calibrated.seconds / 2));
});

test("readOutcomes skips bad lines and CLI writes the exact JSON shape", () => {
  assert.equal(readOutcomes(outcomes([row(1), row(2)])).length, 2);
  const dir = mkdtempSync(join(tmpdir(), "omi-est-"));
  const script = fileURLToPath(new URL("../../hooks/estimate.mjs", import.meta.url));
  execFileSync("node", [script, "--project", dir, "--units", "2", "--strategy", "single", "--review", "no", "--qa", "yes"]);
  const written = JSON.parse(readFileSync(join(dir, ".omi", "current-estimate.json"), "utf8"));
  assert.deepEqual(Object.keys(written), ["seconds", "rawSeconds", "writtenAt", "mode", "size", "units", "depth", "strategy", "review", "qa"]);
  assert.equal(written.strategy, "single");
  assert.equal(written.review, false);
  assert.equal(written.qa, true);
  const printed = execFileSync("node", [script, "--project", dir, "--units", "2", "--strategy", "single", "--review", "no", "--qa", "yes", "--print-only"], { encoding: "utf8" });
  assert.match(printed, new RegExp(`≈ ${Math.round(written.seconds / 60)} min|≈ ${Math.round(written.seconds)} s`));
});

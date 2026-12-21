import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const MIN_SAMPLES = 5;

function median(values) {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

export function readTimings(projectDir) {
  const file = join(projectDir, ".omi", "timings.jsonl");
  if (!existsSync(file)) return [];
  return readFileSync(file, "utf8")
    .split("\n")
    .filter(Boolean)
    .flatMap((line) => {
      try {
        return [JSON.parse(line)];
      } catch {
        return [];
      }
    });
}

export function measure(events) {
  const turns = [];
  const openTurns = new Map();
  const agentStarts = new Map();
  const agents = {};
  const closeTurn = (session) => {
    const turn = openTurns.get(session);
    if (turn?.end != null) turns.push(turn.end - turn.start);
    openTurns.delete(session);
  };
  for (const event of events) {
    if (event.event === "UserPromptSubmit") {
      closeTurn(event.session);
      openTurns.set(event.session, { start: event.t, end: null });
    }
    if (event.event === "Stop" && openTurns.has(event.session)) openTurns.get(event.session).end = event.t;
    if (event.event === "SessionEnd") closeTurn(event.session);
    if (event.event === "SubagentStart" && event.agent_id) agentStarts.set(event.agent_id, event);
    if (event.event === "SubagentStop" && agentStarts.has(event.agent_id)) {
      const start = agentStarts.get(event.agent_id);
      const type = (start.agent || "unknown").replace(/^omi:/, "");
      (agents[type] ??= []).push(event.t - start.t);
      agentStarts.delete(event.agent_id);
    }
  }
  [...openTurns.keys()].forEach(closeTurn);
  return { turns, agents };
}

export function readOutcomes(projectDir) {
  const file = join(projectDir, ".omi", "outcomes.jsonl");
  if (!existsSync(file)) return [];
  return readFileSync(file, "utf8")
    .split("\n")
    .filter(Boolean)
    .flatMap((line) => {
      try {
        const row = JSON.parse(line);
        return row && typeof row === "object" ? [row] : [];
      } catch {
        return [];
      }
    });
}

function calibrate(result, mode, projectDir) {
  const ratios = readOutcomes(projectDir)
    .filter((row) => row.mode === mode)
    .map((row) => ({ actual: row.actualSeconds, base: row.rawSeconds ?? row.estimateSeconds }))
    .filter((row) => row.base > 0 && row.actual > 0)
    .map((row) => row.actual / row.base);
  if (ratios.length < MIN_SAMPLES) return { ...result, rawSeconds: result.seconds };
  const factor = Math.min(3, Math.max(0.5, median(ratios)));
  const breakdown = Object.fromEntries(Object.entries(result.breakdown).map(([phase, value]) => [phase, Math.round(value * factor)]));
  return { ...result, rawSeconds: result.seconds, seconds: Math.round(result.seconds * factor), breakdown, source: `calibrated on ${ratios.length} runs` };
}

export function estimate({ mode, size, units, depth, projectDir, defaults, strategy = "parallel", review = true, qa = false }) {
  return calibrate(rawEstimate({ mode, size, units, depth, projectDir, defaults, strategy, review, qa }), mode, projectDir);
}

function rawEstimate({ mode, size, units, depth, projectDir, defaults, strategy, review, qa }) {
  const { turns, agents } = measure(readTimings(projectDir));
  const local = (type) => (agents[type]?.length >= MIN_SAMPLES ? median(agents[type]) : null);
  if (mode === "quick") {
    const measured = turns.length >= MIN_SAMPLES;
    const seconds = measured ? median(turns) : defaults.turnSeconds[size] ?? defaults.turnSeconds.S;
    return { seconds, breakdown: { work: seconds }, source: measured ? "project history" : "Omi defaults" };
  }
  const measuredTypes = ["scout", "builder", "reviewer"].filter((type) => local(type) !== null);
  const source = measuredTypes.length === 3 ? "project history" : measuredTypes.length ? `project history for ${measuredTypes.join(", ")}, Omi defaults for the rest` : "Omi defaults";
  const scout = local("scout") ?? defaults.agentSeconds.scout;
  const builder = local("builder") ?? defaults.agentSeconds.builder;
  const reviewer = local("reviewer") ?? defaults.agentSeconds.reviewer;
  const breakdown = {
    explore: scout,
    build: builder * (strategy === "single" ? Math.max(1, units) : Math.max(1, depth)),
    integrate: Math.round(builder * 0.3),
  };
  if (review) {
    breakdown.review = reviewer;
    breakdown.fixes = Math.round(builder * defaults.fixRoundFactor);
  }
  if (qa) breakdown.qa = local("qa") ?? defaults.agentSeconds.qa;
  const seconds = Object.values(breakdown).reduce((sum, value) => sum + value, 0);
  return { seconds, breakdown, source, units };
}

function minutes(seconds) {
  return seconds < 90 ? `${Math.round(seconds)} s` : `${Math.round(seconds / 60)} min`;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { values } = parseArgs({
    options: {
      mode: { type: "string", default: "full" },
      size: { type: "string", default: "M" },
      units: { type: "string", default: "1" },
      depth: { type: "string", default: "1" },
      project: { type: "string", default: process.env.CLAUDE_PROJECT_DIR ?? process.cwd() },
      strategy: { type: "string", default: "parallel" },
      review: { type: "string", default: "yes" },
      qa: { type: "string", default: "no" },
      "print-only": { type: "boolean", default: false },
    },
  });
  const defaults = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), "..", "data", "defaults.json"), "utf8"));
  const result = estimate({
    mode: values.mode, size: values.size, units: Number(values.units), depth: Number(values.depth), projectDir: values.project, defaults,
    strategy: values.strategy === "single" ? "single" : "parallel", review: values.review !== "no", qa: values.qa === "yes",
  });
  if (!values["print-only"]) {
    mkdirSync(join(values.project, ".omi"), { recursive: true });
    writeFileSync(join(values.project, ".omi", "current-estimate.json"), JSON.stringify({
      seconds: result.seconds, rawSeconds: result.rawSeconds, writtenAt: Math.floor(Date.now() / 1000), mode: values.mode, size: values.size, units: Number(values.units),
      depth: Number(values.depth), strategy: values.strategy === "single" ? "single" : "parallel", review: values.review !== "no", qa: values.qa === "yes",
    }));
  }
  const parts = Object.entries(result.breakdown).map(([phase, seconds]) => `${phase} ${minutes(seconds)}`).join(", ");
  process.stdout.write(`≈ ${minutes(result.seconds)} (${parts}; from ${result.source})\n`);
}

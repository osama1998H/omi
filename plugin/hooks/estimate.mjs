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

export function estimate({ mode, size, units, depth, projectDir, defaults }) {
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
    build: builder * Math.max(1, depth),
    integrate: Math.round(builder * 0.3),
    review: reviewer,
    fixes: Math.round(builder * defaults.fixRoundFactor),
  };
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
      "print-only": { type: "boolean", default: false },
    },
  });
  const defaults = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), "..", "data", "defaults.json"), "utf8"));
  const result = estimate({
    mode: values.mode, size: values.size, units: Number(values.units), depth: Number(values.depth), projectDir: values.project, defaults,
  });
  if (!values["print-only"]) {
    mkdirSync(join(values.project, ".omi"), { recursive: true });
    writeFileSync(join(values.project, ".omi", "current-estimate.json"), JSON.stringify({ seconds: result.seconds, writtenAt: Math.floor(Date.now() / 1000) }));
  }
  const parts = Object.entries(result.breakdown).map(([phase, seconds]) => `${phase} ${minutes(seconds)}`).join(", ");
  process.stdout.write(`≈ ${minutes(result.seconds)} (${parts}; from ${result.source})\n`);
}

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { readOutcomes, readTimings } from "./estimate.mjs";

export function record(payload, projectDir, now = Math.floor(Date.now() / 1000)) {
  const file = join(projectDir, ".omi", "current-estimate.json");
  if (!existsSync(file)) return null;
  const est = JSON.parse(readFileSync(file, "utf8"));
  const helpers = { scout: 0, builder: 0, reviewer: 0, qa: 0 };
  for (const event of readTimings(projectDir)) {
    if (event.event !== "SubagentStart" || event.t < est.writtenAt) continue;
    const name = String(event.agent ?? "").replace(/^omi:/, "");
    if (name in helpers) helpers[name] += 1;
  }
  const row = {
    t: now,
    writtenAt: est.writtenAt,
    session: payload?.session_id ?? "",
    mode: est.mode,
    size: est.size,
    units: est.units,
    depth: est.depth,
    strategy: est.strategy,
    estimateSeconds: est.seconds,
    rawSeconds: est.rawSeconds ?? est.seconds,
    actualSeconds: now - est.writtenAt,
    helpers,
    reviewed: helpers.reviewer > 0,
    qaRun: helpers.qa > 0,
  };
  mkdirSync(join(projectDir, ".omi"), { recursive: true });
  const kept = readOutcomes(projectDir).filter((existing) => existing.writtenAt !== est.writtenAt);
  writeFileSync(join(projectDir, ".omi", "outcomes.jsonl"), [...kept, row].map((entry) => JSON.stringify(entry)).join("\n") + "\n");
  return row;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  try {
    const payload = JSON.parse(readFileSync(0, "utf8"));
    record(payload, process.env.CLAUDE_PROJECT_DIR ?? payload.cwd ?? process.cwd());
  } catch {}
}

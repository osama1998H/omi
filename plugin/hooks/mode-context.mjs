import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { resetGate } from "./plan-gate.mjs";
import { resetStuck } from "./stuck.mjs";

const PLAN_MODE_NOTE = "Plan mode (Omi): explore through `omi:scout` agents, not your own Read/Grep/Bash. Send every open question as its own scout in one message (up to 4). Anything unclear, or newer than your knowledge (libraries, APIs, flags, versions), goes to a web-research scout now. Read a file yourself only when it is already named and you need its exact text. Write the plan as an Omi roadmap: shared interfaces; units that own disjoint files, each with an acceptance check and the units it waits on; the estimate line (`estimate.mjs --print-only --strategy <single|parallel> --review <yes|no> --qa <yes|no>`); then the lines `Strategy:`, `Review:` and `QA:`. End the plan with `Execute: omi:roadmap from step 3 with the Units table above.`\n";

export function modeContext(payload, projectDir, now = Math.floor(Date.now() / 1000)) {
  if (typeof payload?.prompt === "string" && payload.prompt.startsWith("<task-notification>")) return "";
  const mode = payload?.permission_mode;
  if (typeof mode !== "string" || !mode) return "";
  mkdirSync(join(projectDir, ".omi"), { recursive: true });
  writeFileSync(join(projectDir, ".omi", "mode.json"), JSON.stringify({ mode, writtenAt: now }));
  resetGate(projectDir);
  resetStuck(projectDir);
  rmSync(join(projectDir, ".omi", "current-estimate.json"), { force: true });
  return mode === "plan" ? PLAN_MODE_NOTE : "";
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  try {
    const payload = JSON.parse(readFileSync(0, "utf8"));
    const projectDir = process.env.CLAUDE_PROJECT_DIR ?? payload.cwd ?? process.cwd();
    process.stdout.write(modeContext(payload, projectDir));
  } catch {}
}

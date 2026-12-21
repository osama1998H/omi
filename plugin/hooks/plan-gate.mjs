import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const FREE_CALLS = 2;
const CALLS_PER_SCOUT = 2;
const DIRECT = new Set(["Read", "Grep", "Glob", "Bash"]);
const REASON = "Plan mode (Omi): you have used your direct exploration calls. Send each open question as its own `omi:scout` in one message, then continue.";

const logPath = (projectDir) => join(projectDir, ".omi", "plan-gate.log");

export function resetGate(projectDir) {
  mkdirSync(join(projectDir, ".omi"), { recursive: true });
  writeFileSync(logPath(projectDir), "");
}

function readsPlanFile(input) {
  const target = input?.file_path ?? input?.path ?? "";
  return typeof target === "string" && target.includes("/.claude/plans/");
}

export function gate(payload, projectDir) {
  if (payload?.permission_mode !== "plan" || payload.agent_id) return null;
  const tool = payload.tool_name;
  const file = logPath(projectDir);
  if (tool === "Agent" || tool === "Task") {
    mkdirSync(join(projectDir, ".omi"), { recursive: true });
    appendFileSync(file, "s\n");
    return null;
  }
  if (!DIRECT.has(tool) || readsPlanFile(payload.tool_input)) return null;
  const marks = existsSync(file) ? readFileSync(file, "utf8").split("\n").filter(Boolean) : [];
  const scouts = marks.filter((mark) => mark === "s").length;
  const direct = marks.length - scouts;
  if (direct >= FREE_CALLS + CALLS_PER_SCOUT * scouts) {
    return { hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: REASON } };
  }
  mkdirSync(join(projectDir, ".omi"), { recursive: true });
  appendFileSync(file, "d\n");
  return null;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  try {
    const payload = JSON.parse(readFileSync(0, "utf8"));
    const projectDir = process.env.CLAUDE_PROJECT_DIR ?? payload.cwd ?? process.cwd();
    const decision = gate(payload, projectDir);
    if (decision) process.stdout.write(JSON.stringify(decision));
  } catch {}
}

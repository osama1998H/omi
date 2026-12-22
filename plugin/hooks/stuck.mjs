import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const ERROR_LINE = /error|fail|not found|denied|cannot|unknown/i;
const NUDGE_AGENT = "Omi: this failed twice the same way. Stop and reply `stuck: <error> | tried: <what you tried> | versions: <tool and library versions>` so the main agent can search for the fix.";
const NUDGE = "Omi: this failed twice the same way. Before trying again, dispatch an omi:scout to web-search the exact error (versions, what you tried) for the easiest fix.";

const logPath = (projectDir) => join(projectDir, ".omi", "stuck.log");

export function resetStuck(projectDir) {
  mkdirSync(join(projectDir, ".omi"), { recursive: true });
  writeFileSync(logPath(projectDir), "");
}

const text = (value) => (typeof value === "string" ? value : "");
const lines = (value) => text(value).split("\n").map((line) => line.trim()).filter(Boolean);

function errorLine(response) {
  const stderr = lines(response.stderr)[0];
  if (stderr) return stderr.slice(0, 200);
  const output = lines(response.stdout).concat(lines(response.output)).find((line) => ERROR_LINE.test(line));
  return output ? output.slice(0, 200) : "";
}

function failure(response) {
  if (!response || typeof response !== "object") return { failed: false, line: "" };
  const code = response.exitCode ?? response.exit_code;
  const flagged = (code !== undefined && code !== null && Number(code) !== 0) || response.interrupted === true || response.is_error === true;
  const line = errorLine(response);
  return { failed: flagged, line };
}

function failureFromError(error) {
  const line = lines(error).find((row) => !/^exit code \d+$/i.test(row));
  return { failed: true, line: line ? line.slice(0, 200) : "" };
}

export function check(payload, projectDir) {
  if (payload?.tool_name !== "Bash") return null;
  const event = payload.hook_event_name === "PostToolUseFailure" ? "PostToolUseFailure" : "PostToolUse";
  const { failed, line } = event === "PostToolUseFailure" ? failureFromError(payload.error) : failure(payload.tool_response);
  if (!failed) return null;
  const command = text(payload.tool_input?.command).replace(/\s+/g, " ").trim().slice(0, 200);
  if (!command) return null;
  const agent = payload.agent_id ?? "main";
  const key = `${agent}|${command}|${line}`;
  const file = logPath(projectDir);
  const entries = existsSync(file)
    ? readFileSync(file, "utf8").split("\n").filter(Boolean).map((row) => { try { return JSON.parse(row); } catch { return null; } }).filter(Boolean)
    : [];
  const seen = entries.filter((entry) => entry.key === key);
  const nudged = seen.some((entry) => entry.nudged);
  const trigger = seen.length >= 1 && !nudged;
  mkdirSync(join(projectDir, ".omi"), { recursive: true });
  appendFileSync(file, JSON.stringify({ key, nudged: trigger }) + "\n");
  return trigger ? { hookSpecificOutput: { hookEventName: event, additionalContext: payload.agent_id ? NUDGE_AGENT : NUDGE } } : null;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  try {
    const payload = JSON.parse(readFileSync(0, "utf8"));
    const projectDir = process.env.CLAUDE_PROJECT_DIR ?? payload.cwd ?? process.cwd();
    const output = check(payload, projectDir);
    if (output) process.stdout.write(JSON.stringify(output));
  } catch {}
}

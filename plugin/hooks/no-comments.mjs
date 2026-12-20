import { spawnSync } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { addedCommentLinesInPatch, commentLines, syntaxesFor } from "./comment-detect.mjs";

const DEFAULT_IGNORES = [
  /(^|\/)(node_modules|vendor|third_party|dist|build|out|target|bin|obj|\.git|\.venv|venv|__pycache__|generated|gen)\//,
  /(^|\/)migrations?\//,
  /\.(min|bundle|generated|g|pb|gen)\.[a-z]+$/,
  /\.d\.ts$/,
  /(^|\/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|Cargo\.lock|go\.sum|poetry\.lock|uv\.lock)$/,
];

function readStdin() {
  try {
    return JSON.parse(readFileSync(0, "utf8"));
  } catch {
    return null;
  }
}

function projectIgnores(projectDir) {
  const file = join(projectDir, ".omi", "no-comments-ignore");
  if (!existsSync(file)) return [];
  return readFileSync(file, "utf8")
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line && !line.startsWith("#"))
    .map((glob) => new RegExp("^" + glob.replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*\*/g, "\u0000").replace(/\*/g, "[^/]*").replace(/\u0000/g, ".*") + "$"));
}

function addedComments(before, after, syntaxes) {
  const remaining = new Map();
  for (const line of commentLines(before, syntaxes)) remaining.set(line, (remaining.get(line) ?? 0) + 1);
  const added = [];
  for (const line of commentLines(after, syntaxes)) {
    const count = remaining.get(line) ?? 0;
    if (count > 0) remaining.set(line, count - 1);
    else added.push(line);
  }
  return added;
}

function changes(toolName, input, filePath) {
  if (toolName === "Write") {
    const before = existsSync(filePath) ? readFileSync(filePath, "utf8") : "";
    return [[before, input.content ?? ""]];
  }
  if (toolName === "Edit") return [[input.old_string ?? "", input.new_string ?? ""]];
  if (toolName === "MultiEdit") return (input.edits ?? []).map((edit) => [edit.old_string ?? "", edit.new_string ?? ""]);
  return [];
}

function isIgnored(projectDir, relativePath) {
  return [...DEFAULT_IGNORES, ...projectIgnores(projectDir)].some((pattern) => pattern.test(relativePath));
}

function git(projectDir, args) {
  const result = spawnSync("git", args, { cwd: projectDir, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  return result.status === 0 ? result.stdout : null;
}

function commentsInWorkingTree(projectDir) {
  const patch = git(projectDir, ["diff", "HEAD", "-U0", "--no-color", "--no-ext-diff"]) ?? "";
  const found = addedCommentLinesInPatch(patch, (file) => isIgnored(projectDir, file)).map(({ file, line }) => `${file}: ${line}`);
  const untracked = git(projectDir, ["ls-files", "--others", "--exclude-standard"]) ?? "";
  for (const file of untracked.split("\n").filter(Boolean)) {
    const syntaxes = syntaxesFor(file);
    if (!syntaxes.length || isIgnored(projectDir, file)) continue;
    for (const line of commentLines(readFileSync(join(projectDir, file), "utf8"), syntaxes)) found.push(`${file}: ${line}`);
  }
  return found;
}

function baselineFile(projectDir, sessionId) {
  return join(projectDir, ".omi", `comment-baseline-${String(sessionId ?? "default").replace(/[^\w-]/g, "")}.json`);
}

function withoutBaseline(found, baseline) {
  const remaining = new Map();
  for (const entry of baseline) remaining.set(entry, (remaining.get(entry) ?? 0) + 1);
  return found.filter((entry) => {
    const count = remaining.get(entry) ?? 0;
    if (count === 0) return true;
    remaining.set(entry, count - 1);
    return false;
  });
}

const payload = readStdin();
if (!payload) process.exit(0);
const sessionProjectDir = process.env.CLAUDE_PROJECT_DIR ?? payload.cwd ?? process.cwd();

if (payload.hook_event_name === "SessionStart") {
  if (git(sessionProjectDir, ["rev-parse", "--git-dir"]) === null) process.exit(0);
  mkdirSync(join(sessionProjectDir, ".omi"), { recursive: true });
  const exclude = join(sessionProjectDir, ".git", "info", "exclude");
  if (existsSync(exclude) && !readFileSync(exclude, "utf8").split("\n").includes(".omi/")) appendFileSync(exclude, "\n.omi/\n");
  writeFileSync(baselineFile(sessionProjectDir, payload.session_id), JSON.stringify(commentsInWorkingTree(sessionProjectDir)));
  process.exit(0);
}

if (payload.hook_event_name === "SessionEnd") {
  rmSync(baselineFile(sessionProjectDir, payload.session_id), { force: true });
  process.exit(0);
}

if (payload.hook_event_name === "Stop" || payload.hook_event_name === "SubagentStop") {
  if (payload.stop_hook_active) process.exit(0);
  const baselinePath = baselineFile(sessionProjectDir, payload.session_id);
  const baseline = existsSync(baselinePath) ? JSON.parse(readFileSync(baselinePath, "utf8")) : [];
  const found = withoutBaseline(commentsInWorkingTree(sessionProjectDir), baseline);
  if (found.length === 0) process.exit(0);
  process.stderr.write(
    `Omi no-comments: the uncommitted changes add ${found.length} comment line(s):\n` +
      found.slice(0, 5).map((line) => `  ${line}`).join("\n") +
      "\nRemove them before finishing; say it in code instead (clearer names, smaller functions, types).\n",
  );
  process.exit(2);
}

const input = payload.tool_input ?? {};
const filePath = input.file_path ?? input.path;
if (!filePath) process.exit(0);
const syntaxes = syntaxesFor(filePath);
if (syntaxes.length === 0) process.exit(0);
const projectDir = process.env.CLAUDE_PROJECT_DIR ?? payload.cwd ?? process.cwd();
const relativePath = relative(projectDir, filePath).split("\\").join("/");
if (isIgnored(projectDir, relativePath)) process.exit(0);

const added = changes(payload.tool_name, input, filePath).flatMap(([before, after]) => addedComments(before, after, syntaxes));
if (added.length === 0) process.exit(0);

const shown = added.slice(0, 5).map((line) => `  ${line}`).join("\n");
process.stderr.write(
  `Omi no-comments: this edit adds ${added.length} comment line(s) to ${relativePath}:\n${shown}\n` +
    "Remove them and redo the edit. Say it in code instead: clearer names, smaller functions, types. " +
    "Tool pragmas, license headers and paths listed in .omi/no-comments-ignore are allowed.\n",
);
process.exit(2);

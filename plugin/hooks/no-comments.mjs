import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { extname, join, relative } from "node:path";

const HASH = /^\s*#(?!!)/;
const SLASH = /^\s*(\/\/|\/\*|\*(?![*/])|\*\/)/;
const DASH = /^\s*--(?!-)/;
const MARKUP = /^\s*<!--/;
const CSS = /^\s*(\/\*|\*(?![*/])|\*\/)/;

const SYNTAX_BY_EXTENSION = {
  ".py": [HASH], ".rb": [HASH], ".sh": [HASH], ".bash": [HASH], ".zsh": [HASH], ".yaml": [HASH], ".yml": [HASH],
  ".toml": [HASH], ".r": [HASH], ".pl": [HASH], ".ps1": [HASH], ".tf": [HASH, SLASH],
  ".ts": [SLASH], ".tsx": [SLASH], ".js": [SLASH], ".jsx": [SLASH], ".mjs": [SLASH], ".cjs": [SLASH],
  ".go": [SLASH], ".rs": [SLASH], ".java": [SLASH], ".kt": [SLASH], ".kts": [SLASH], ".cs": [SLASH],
  ".c": [SLASH], ".h": [SLASH], ".cc": [SLASH], ".cpp": [SLASH], ".hpp": [SLASH], ".swift": [SLASH],
  ".dart": [SLASH], ".php": [SLASH, HASH], ".scala": [SLASH], ".gd": [HASH],
  ".css": [CSS], ".scss": [SLASH], ".less": [SLASH],
  ".html": [MARKUP], ".xml": [MARKUP], ".vue": [MARKUP, SLASH], ".svelte": [MARKUP, SLASH], ".md": [],
  ".sql": [DASH], ".lua": [DASH], ".hs": [DASH],
};

const ALLOWED_PRAGMAS = [
  /^\s*#\s*(type:|noqa|pragma|pylint:|fmt:|mypy:|pyright:|ruff:|isort:|-\*-|shellcheck|nosec)/,
  /^\s*#\s*(region|endregion|nullable|if|else|elif|endif|define|undef|warning|error|line)\b/,
  /^\s*\/\/\s*(@ts-|eslint-|prettier-ignore|biome-ignore|deno-lint|tslint:|istanbul|c8 |v8 |jshint|nolint|lint:|swiftlint:|NOLINT|clang-format|#region|#endregion)/,
  /^\s*\/\/(go:|\s*\+build|line )/,
  /^\s*\/\/\/\s*<reference/,
  /^\s*\/\*\s*(eslint|istanbul|c8|webpackChunkName|@vite-ignore|prettier-ignore|biome-ignore)/,
  /^\s*<!--\s*(prettier-ignore|markdownlint|htmlhint)/,
  /^\s*--\s*(luacheck|selene|noqa)/,
  /SPDX-License-Identifier|Copyright \(c\)|Licensed under/i,
];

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

function commentLines(text, syntaxes) {
  return text
    .split("\n")
    .filter((line) => syntaxes.some((syntax) => syntax.test(line)))
    .filter((line) => !ALLOWED_PRAGMAS.some((pragma) => pragma.test(line)))
    .map((line) => line.trim());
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
  const found = [];
  let currentFile = "";
  for (const line of patch.split("\n")) {
    if (line.startsWith("+++ ")) {
      currentFile = line.startsWith("+++ b/") ? line.slice(6) : "";
      continue;
    }
    if (!currentFile || !line.startsWith("+") || line.startsWith("+++")) continue;
    const syntaxes = SYNTAX_BY_EXTENSION[extname(currentFile).toLowerCase()];
    if (!syntaxes?.length || isIgnored(projectDir, currentFile)) continue;
    if (commentLines(line.slice(1), syntaxes).length) found.push(`${currentFile}: ${line.slice(1).trim()}`);
  }
  const untracked = git(projectDir, ["ls-files", "--others", "--exclude-standard"]) ?? "";
  for (const file of untracked.split("\n").filter(Boolean)) {
    const syntaxes = SYNTAX_BY_EXTENSION[extname(file).toLowerCase()];
    if (!syntaxes?.length || isIgnored(projectDir, file)) continue;
    for (const line of commentLines(readFileSync(join(projectDir, file), "utf8"), syntaxes)) found.push(`${file}: ${line}`);
  }
  return found;
}

const payload = readStdin();
if (!payload) process.exit(0);

if (payload.hook_event_name === "Stop" || payload.hook_event_name === "SubagentStop") {
  if (payload.stop_hook_active) process.exit(0);
  const projectDir = process.env.CLAUDE_PROJECT_DIR ?? payload.cwd ?? process.cwd();
  const found = commentsInWorkingTree(projectDir);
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
const syntaxes = SYNTAX_BY_EXTENSION[extname(filePath).toLowerCase()];
if (!syntaxes || syntaxes.length === 0) process.exit(0);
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

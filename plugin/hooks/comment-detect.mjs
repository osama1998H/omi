import { spawnSync } from "node:child_process";
import { extname } from "node:path";
import { fileURLToPath } from "node:url";

const HASH = "hash";
const SLASH = "slash";
const CSS = "css";
const MARKUP = "markup";
const DASH = "dash";
const DOCSTRING = "docstring";

export const SYNTAX_BY_EXTENSION = {
  ".py": [HASH, DOCSTRING], ".rb": [HASH], ".sh": [HASH], ".bash": [HASH], ".zsh": [HASH], ".yaml": [HASH], ".yml": [HASH],
  ".toml": [HASH], ".r": [HASH], ".pl": [HASH], ".ps1": [HASH], ".tf": [HASH, SLASH], ".gd": [HASH],
  ".ts": [SLASH], ".tsx": [SLASH], ".js": [SLASH], ".jsx": [SLASH], ".mjs": [SLASH], ".cjs": [SLASH],
  ".go": [SLASH], ".rs": [SLASH], ".java": [SLASH], ".kt": [SLASH], ".kts": [SLASH], ".cs": [SLASH],
  ".c": [SLASH], ".h": [SLASH], ".cc": [SLASH], ".cpp": [SLASH], ".hpp": [SLASH], ".swift": [SLASH],
  ".dart": [SLASH], ".php": [SLASH, HASH], ".scala": [SLASH],
  ".css": [CSS], ".scss": [SLASH], ".less": [SLASH],
  ".html": [MARKUP], ".xml": [MARKUP], ".vue": [MARKUP, SLASH], ".svelte": [MARKUP, SLASH],
  ".sql": [DASH], ".lua": [DASH], ".hs": [DASH],
};

const ALLOWED_PRAGMAS = [
  /^#\s*(type:|noqa|pragma|pylint:|fmt:|mypy:|pyright:|ruff:|isort:|-\*-|shellcheck|nosec)/,
  /^#\s*(region|endregion|nullable|if|else|elif|endif|define|undef|warning|error|line)\b/,
  /^\/\/\s*(@ts-|eslint-|prettier-ignore|biome-ignore|deno-lint|tslint:|istanbul|c8 |v8 |jshint|nolint|lint:|swiftlint:|NOLINT|clang-format|#region|#endregion)/,
  /^\/\/(go:|\s*\+build|line )/,
  /^\/\/\/\s*<reference/,
  /^\/\*\s*(eslint|istanbul|c8|webpackChunkName|@vite-ignore|prettier-ignore|biome-ignore|@ts-)/,
  /^<!--\s*(prettier-ignore|markdownlint|htmlhint)/,
  /^--\s*(luacheck|selene|noqa)/,
  /SPDX-License-Identifier|Copyright \(c\)|Licensed under/i,
];

const STRING_LITERALS = /"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`/g;

export function syntaxesFor(path) {
  return SYNTAX_BY_EXTENSION[extname(path).toLowerCase()] ?? [];
}

function segmentFor(syntax, raw, code) {
  const trimmed = raw.trimStart();
  if (syntax === DOCSTRING) return /^[rRuUbBfF]?("""|''')\S/.test(trimmed) ? trimmed : null;
  if (syntax === MARKUP) return /^<!--/.test(trimmed) ? trimmed : null;
  if (syntax === CSS) {
    if (/^(\*(?![*/])(\s|$)|\*\/)/.test(trimmed)) return trimmed;
    const index = code.indexOf("/*");
    return index >= 0 ? code.slice(index) : null;
  }
  if (syntax === HASH) {
    if (/^#!/.test(trimmed) && raw === trimmed) return null;
    const match = code.match(/(^|\s)#(?![!{\[])/);
    return match ? code.slice(match.index + match[1].length) : null;
  }
  if (syntax === SLASH) {
    if (/^(\*(?![*/])(\s|$)|\*\/)/.test(trimmed)) return trimmed;
    const match = code.match(/(^|[^:\\])(\/\/|\/\*)/);
    return match ? code.slice(match.index + match[1].length) : null;
  }
  if (syntax === DASH) {
    const match = code.match(/(^|\s)--(?!-)/);
    return match ? code.slice(match.index + match[1].length) : null;
  }
  return null;
}

export function commentSegment(line, syntaxes) {
  const code = line.replace(STRING_LITERALS, '""');
  for (const syntax of syntaxes) {
    const segment = segmentFor(syntax, line, code);
    if (segment === null) continue;
    const trimmed = segment.trim();
    if (ALLOWED_PRAGMAS.some((pragma) => pragma.test(trimmed))) continue;
    return trimmed;
  }
  return null;
}

export function commentLines(text, syntaxes) {
  return text
    .split("\n")
    .filter((line) => commentSegment(line, syntaxes) !== null)
    .map((line) => line.trim());
}

export function addedCommentLinesInPatch(patch, isIgnored = () => false) {
  const found = [];
  let currentFile = "";
  for (const line of patch.split("\n")) {
    if (line.startsWith("+++ ")) {
      currentFile = line.startsWith("+++ b/") ? line.slice(6) : "";
      continue;
    }
    if (!currentFile || !line.startsWith("+") || line.startsWith("+++")) continue;
    const syntaxes = syntaxesFor(currentFile);
    if (!syntaxes.length || isIgnored(currentFile)) continue;
    if (commentSegment(line.slice(1), syntaxes) !== null) found.push({ file: currentFile, line: line.slice(1).trim() });
  }
  return found;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [repo, ...pathspec] = process.argv.slice(2);
  const result = spawnSync("git", ["diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--", ...pathspec], {
    cwd: repo, encoding: "utf8", maxBuffer: 64 * 1024 * 1024,
  });
  const found = addedCommentLinesInPatch(result.stdout ?? "");
  process.stdout.write(JSON.stringify({ count: found.length, lines: found.slice(0, 50) }) + "\n");
}

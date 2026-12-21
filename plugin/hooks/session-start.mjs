import { existsSync, readFileSync } from "node:fs";
import { homedir, platform } from "node:os";
import { detect } from "./toolchain.mjs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const OVERLAPPING = ["superpowers", "ponytail", "i-have-adhd"];

function enabledPlugins() {
  const configDir = process.env.CLAUDE_CONFIG_DIR ?? join(homedir(), ".claude");
  const files = [join(configDir, "settings.json"), join(process.env.CLAUDE_PROJECT_DIR ?? process.cwd(), ".claude", "settings.json")];
  const enabled = new Set();
  for (const file of files) {
    if (!existsSync(file)) continue;
    try {
      for (const [id, on] of Object.entries(JSON.parse(readFileSync(file, "utf8")).enabledPlugins ?? {})) {
        if (on) enabled.add(id.split("@")[0]);
      }
    } catch {}
  }
  return enabled;
}

let card = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "card.md"), "utf8");
function projectLine() {
  try {
    const chains = detect(process.env.CLAUDE_PROJECT_DIR ?? process.cwd());
    if (!chains.length) return "";
    const parts = chains.map((chain) => `${chain.language}: test \`${chain.test}\`${chain.typecheck ? `, check \`${chain.typecheck}\`` : ""}`);
    const shell = platform() === "darwin" ? " Shell is macOS (BSD sed: use `sed -i ''`)." : "";
    return `\nThis project: ${parts.join("; ")}.${shell}\n`;
  } catch {
    return "";
  }
}

card += projectLine();
const overlap = process.env.OMI_SKIP_OVERLAP_CHECK ? [] : OVERLAPPING.filter((name) => enabledPlugins().has(name));
if (overlap.length) {
  card += `\nNote: ${overlap.join(", ")} ${overlap.length > 1 ? "are" : "is"} also enabled, with overlapping instructions. Where they conflict, follow Omi; tell the user once that disabling ${overlap.join(", ")} avoids the clash.\n`;
}
if (process.env.OMI_MEMO !== "0") {
  const memo = join(dirname(fileURLToPath(import.meta.url)), "memo.mjs");
  card += `\nAfter exploring and before your first edit, save each answer that took 3+ reads: \`node "${memo}" put --q "..." --files a,b [--scope "glob"]\` with the answer on stdin (at most 8 lines, cite path:line).\nIf a known answer proves wrong, run \`node "${memo}" drop <id>\` (the id in brackets).\n`;
}
process.stdout.write(card);

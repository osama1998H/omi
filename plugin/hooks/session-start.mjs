import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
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
const overlap = process.env.OMI_SKIP_OVERLAP_CHECK ? [] : OVERLAPPING.filter((name) => enabledPlugins().has(name));
if (overlap.length) {
  card += `\nNote: ${overlap.join(", ")} ${overlap.length > 1 ? "are" : "is"} also enabled and gives overlapping instructions. Where they conflict, follow Omi; tell the user once that disabling ${overlap.join(", ")} avoids the clash.\n`;
}
process.stdout.write(card);

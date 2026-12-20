import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const toolchains = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), "..", "data", "toolchains.json"), "utf8"));

function matches(projectDir, pattern) {
  if (!pattern.includes("*")) return existsSync(join(projectDir, pattern));
  const suffix = pattern.replace("*", "");
  return readdirSync(projectDir).some((name) => name.endsWith(suffix));
}

function installed(command) {
  const binary = command.split(" ")[0] === "npx" ? null : command.split(" ")[0];
  if (!binary) return true;
  return spawnSync(process.platform === "win32" ? "where" : "which", [binary], { stdio: "ignore" }).status === 0;
}

export function detect(projectDir) {
  return Object.entries(toolchains)
    .filter(([, chain]) => chain.detect?.some((pattern) => matches(projectDir, pattern)))
    .map(([language, chain]) => ({
      language,
      test: chain.test,
      typecheck: chain.typecheck,
      deadcode: chain.deadcode.map((tool) => ({ ...tool, installed: installed(tool.command) })),
    }));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const projectDir = process.argv[2] ?? process.env.CLAUDE_PROJECT_DIR ?? process.cwd();
  process.stdout.write(JSON.stringify(detect(projectDir), null, 2) + "\n");
}

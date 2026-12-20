import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

process.stdout.write(readFileSync(join(dirname(fileURLToPath(import.meta.url)), "card.md"), "utf8"));

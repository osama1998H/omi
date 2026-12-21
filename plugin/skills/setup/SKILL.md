---
name: setup
description: Configure Omi for this project: permission mode, an allowlist for the project's own test/build/lint commands, Omi's local data folder, and QA prerequisites. Use for /omi:setup or when the user asks to set Omi up for a project.
---

1. Run `node "${CLAUDE_PLUGIN_ROOT}/hooks/toolchain.mjs"` to learn the languages and commands.
2. Draft the change to `.claude/settings.json` (create it if missing; never touch other keys):
   - `model`: `opusplan` (recommended): Opus while in plan mode, Sonnet while executing. Omi's `omi:reviewer` stays on Opus, so review keeps the strong model. In Omi's benchmark, Sonnet as the main model matched every hidden test at less than half of Opus's time and cost.
   - `advisorModel`: offer `claude-opus-5-5` as optional, not default. Sonnet does the work and can consult Opus before big decisions. In Omi's benchmark it added about 15% time and cost without changing results on tasks up to a 13-module feature, so suggest it for large or ambiguous work. For one session only, the same thing is `claude --advisor claude-opus-5-5`.
   - `permissions.defaultMode`: `auto` (recommended), or what the user prefers.
   - `permissions.allow`: `Bash(<command>:*)` for each test, type-check and dead-code command found.
   - `permissions.deny`: `Bash(git push --force:*)`, `Bash(rm -rf /:*)`, and anything the user names.
   - Also allow `Bash(node "<plugin root>/hooks/memo.mjs":*)` so the main session can save and drop known answers. The path includes the plugin-cache version, so re-run `/omi:setup` after a plugin update.
3. Show the user the exact diff and ask before writing it. Write only after a yes.
4. Make sure `.omi/` is listed in `.git/info/exclude` (the timing hook also does this).
5. If the project has a UI: for web pages, check that Claude in Chrome is connected; for desktop or Android apps, run `cua-driver permissions status`. Report what is missing. Never grant permissions on the user's behalf.
6. Offer to install missing dead-code detectors.

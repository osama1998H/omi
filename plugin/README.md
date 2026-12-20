# Omi

A lean harness for Claude Code. It routes each job to the model that fits it, and leaves the method to the model.

| Job | Who |
|---|---|
| Search, read, run commands, web lookups, UI checks | `omi:scout`, `omi:qa` on Haiku |
| Implement a unit with a clear shape | `omi:builder` on Sonnet, several in parallel |
| Roadmap, design, hard debugging, review | the main session or `omi:reviewer` on Opus |

## Install

```
/plugin marketplace add <owner>/omi
/plugin install omi@omi
```

It is then active in every project. To set up a project, run `/omi:setup`. It covers the model, permission mode, allowlist and QA checks.

The recommended model is `opusplan` (Opus in plan mode, Sonnet while executing), with Opus as the advisor (`advisorModel`) and `omi:reviewer` on Opus. In Omi's benchmark, Sonnet as the main model passed every hidden test at less than half of Opus's time and cost. With Omi it was the fastest setup tested and added zero comments.

## What it does

- **Vague requests** are reframed into a precise prompt first (`omi:reframe`), automatically.
- **Quick mode** (default): small clear changes are done directly with the least code that works.
- **Full mode** (`omi:roadmap`): Omi plans independent units with disjoint files, builds them in parallel, integrates them, and gets one fresh-context Opus review of the whole diff.
- **No comments:** a hook blocks code comments and docstrings as they are written, and again before Claude finishes. Tool pragmas and licence headers are allowed. To skip paths, list them in `.omi/no-comments-ignore`.
- **No dead code:** builders delete what their change orphans, and the reviewer flags the rest. `/omi:sweep` runs each language's detector across the repo and keeps a ledger in `.omi/deadcode.md`.
- **Agent-time estimates:** a hook logs timings to `.omi/timings.jsonl`. The log is kept per project and excluded from git. `omi:estimate` forecasts in agent minutes from that history.
- **Short reports:** the first line says what works now, followed by at most 5 lines.
- **Status band:** a line above the prompt shows the mode (quick or full), the time so far against the estimate, how many helpers ran, and the session cost.
- **Review with a refactor hint:** `omi:reviewer` lists at most 5 findings and a verdict. When the code it touched has one clear refactoring opportunity, it adds a one-line refactor hint.

## Data it writes

Everything goes in `<project>/.omi/` and is excluded from git through `.git/info/exclude`. Nothing leaves the machine.

## Requirements

- Node 18+ for the hooks.
- `sh` and `awk` for the timing hook. On Windows these come with Git Bash, which Claude Code uses to run hooks there. CI runs the hook tests on Windows, macOS and Linux.
- Claude Code 2.1.290 or later for the status band.
- Optional: per-language dead-code tools (`/omi:setup` offers to install them), Claude in Chrome, and cua-driver for `omi:qa`.

## Credits

See [NOTICE](NOTICE). Omi adapts ideas from Superpowers, Ponytail, pstack and i-have-adhd.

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

The recommended model is `opusplan` (Opus in plan mode, Sonnet while executing), with `omi:reviewer` on Opus. An Opus advisor (`advisorModel`) is optional, for large or ambiguous work. See the benchmark below.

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

## Benchmark

Omi was measured against bare Opus, bare Sonnet, Superpowers 7.0.2 and Ponytail 5.4.0. The harness has hidden tests, an Opus judge, and Python, TypeScript web, Rust, Go and .NET apps, from one-line fixes up to a feature across 13 modules. Full tables are in [`bench/`](../bench).

| Large feature (13 modules, 3 runs each) | Hidden tests | Median time | Cost |
|---|---|---|---|
| **Omi + Sonnet main** | 100% | **80 s** | **$1.04** |
| Sonnet, no plugin | 100% | 89 s | $1.10 |
| Opus + Superpowers | 100% | 151 s | $2.84 |
| Opus, no plugin | 100% | 147 s | $3.01 |

- Across Rust, Go and .NET, Omi + Sonnet matched bare Sonnet's correctness.
- It added **zero comments** (bare Opus adds about 5%).
- It scored higher with the judge on code, path and report.
- Parallel builders have not been exercised yet: no tested task was big enough for the model to split it.

## Data it writes

Everything goes in `<project>/.omi/` and is excluded from git through `.git/info/exclude`. Nothing leaves the machine.

## Requirements

- Node 18+ for the hooks.
- `sh` and `awk` for the timing hook. On Windows these come with Git Bash, which Claude Code uses to run hooks there. CI runs the hook tests on Windows, macOS and Linux.
- Claude Code 2.1.290 or later for the status band.
- Optional: per-language dead-code tools (`/omi:setup` offers to install them), Claude in Chrome, and cua-driver for `omi:qa`.

## Credits

See [NOTICE](NOTICE). Omi adapts ideas from Superpowers, Ponytail, pstack and i-have-adhd.

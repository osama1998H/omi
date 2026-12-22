# Omi plugin

Routes each job to the right model. Keeps instructions short.

## Install

```
/plugin marketplace add osama1998H/omi
/plugin install omi@omi
```

Run `/omi:setup` per project. It sets the model, permission mode and allowlist.

Recommended model: `opusplan`. An Opus advisor (`advisorModel`) is optional, for large or vague work.

## Parts

| Part | What it does |
|---|---|
| `omi:scout` (Haiku) | Searches, reads, runs commands. Returns findings only. |
| `omi:builder` (Sonnet) | Builds one unit with the least code that works. |
| `omi:reviewer` (Opus) | Reviews the whole diff fresh. Max 5 findings, optional refactor hint, verdict. |
| `omi:qa` (Haiku) | Checks the UI with Claude in Chrome or cua-driver. |
| `omi:roadmap` | Plans independent units, builds in parallel, integrates, reviews once. |
| `omi:sweep` | Finds dead code. Ledger in `.omi/deadcode.md`. |
| `omi:estimate` | Forecasts agent minutes from this project's timing log. |
| `omi:setup` | Sets up a project. |
| `omi:reframe` | Turns a vague request into a precise prompt. |
| Hooks | No-comments guard, timing log, outcome log, repeat-failure nudge, session card, status band. |

## Flow

- **Plan mode**: scouts explore in parallel (after a few direct reads a hook asks for a scout). The plan holds a roadmap, an estimate and `Strategy:`, `Review:`, `QA:` lines. The approved plan runs as-is.
- **Every other mode**: triage first. Simple and clear: do it directly. Key knowledge missing: scouts first. Otherwise: `omi:roadmap`.
- **Strategy**: `parallel` builders when units own disjoint files and are worth it, else the main agent builds the units in order.
- **Gates**: one `omi:reviewer` for a substantial or high-risk change; `omi:qa` for a UI change. Both apply on the direct path too.
- **Unstuck**: the same command failing twice, or anything unclear or newer than the model's knowledge, goes to a web-research `omi:scout`. A hook notices repeat failures. A stuck builder replies `stuck: ...` and the main agent searches for it.
- **Learn**: each finished estimate is logged against the real time in `.omi/outcomes.jsonl`. After 5 runs the estimate is calibrated on them.

## No comments

A hook blocks comments and docstrings as they are written, and again before Claude finishes. Tool pragmas and licence headers pass. Skip paths by listing them in `.omi/no-comments-ignore`.

## Data

Everything stays in `<project>/.omi/`, excluded from git. Nothing leaves your machine.

## Requirements

- Node 18+
- `sh` and `awk` (Git Bash on Windows)
- Claude Code 2.1.290+ for the status band
- Optional: per-language dead-code tools, Claude in Chrome, cua-driver

## Benchmark

See the [root README](../README.md#results) and [`bench/`](../bench).

## Credits

[NOTICE](NOTICE).

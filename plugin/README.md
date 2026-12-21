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
| Hooks | No-comments guard, timing log, session card, status band, exploration cache (`memo.mjs`). |

## Modes

- **Quick** (default): small change, done directly.
- **Full** (`omi:roadmap`): plan, parallel builds, one review.

## No comments

A hook blocks comments and docstrings as they are written, and again before Claude finishes. Tool pragmas and licence headers pass. Skip paths by listing them in `.omi/no-comments-ignore`.

## Data

Everything stays in `<project>/.omi/`, excluded from git. Nothing leaves your machine.

Saved exploration answers live in `<project>/.omi/memo/`. Set `OMI_MEMO=0` to turn the cache off.

## Requirements

- Node 18+
- `sh` and `awk` (Git Bash on Windows)
- Claude Code 2.1.290+ for the status band
- Optional: per-language dead-code tools, Claude in Chrome, cua-driver

## Benchmark

See the [root README](../README.md#results) and [`bench/`](../bench).

## Credits

[NOTICE](NOTICE).

# Omi

Faster, cheaper Claude Code. Right model for each job. No code comments. Short reports.

## Install

```
/plugin marketplace add osama1998H/omi
/plugin install omi@omi
```

Then, in your project:

```
/omi:setup
```

It shows what it will change and asks first.

## What you get

- **Opus** plans and reviews.
- **Sonnet** builds. Several in parallel on big work.
- **Haiku** searches, runs commands, checks the UI.
- **No comments.** A hook blocks them.
- **No dead code.** `/omi:sweep` finds it.
- **Short reports.** What works now, then 5 lines max.
- **Agent-time estimates.** `/omi:estimate`.

## Results

One large feature across 13 modules. 3 runs each.

| | Hidden tests | Time | Cost |
|---|---|---|---|
| **Omi + Sonnet** | 100% | **80 s** | **$1.04** |
| Sonnet | 100% | 89 s | $1.10 |
| Opus + Superpowers | 100% | 151 s | $2.84 |
| Opus | 100% | 147 s | $3.01 |

Rust, Go, .NET. 15 tasks.

| | Hidden tests | Comments | Judge (code / path / report) |
|---|---|---|---|
| **Omi + Sonnet** | 100% | **0%** | **4.4 / 4.2 / 4.1** |
| Sonnet | 100% | 1.08% | 4.2 / 3.7 / 3.6 |
| Opus | 100% | 4.99% | 3.7 / 4.5 / 3.3 |

- Same correctness as bare models.
- 1.9× faster and 2.7× cheaper than Superpowers on large work.
- Parallel builders and reviewer flow: not measured yet.

Tables: [`bench/`](bench). Run it yourself: [`bench/README.md`](bench/README.md).

## Layout

| Path | What |
|---|---|
| `plugin/` | The plugin. [Details](plugin/README.md). |
| `bench/` | Benchmark: fixtures, hidden tests, runner, results. |
| `docs/` | Plan, ideas, spike notes. |

## License

MIT. Ideas adapted from [Superpowers](https://github.com/obra/superpowers), [Ponytail](https://github.com/DietrichGebert/ponytail), [pstack](https://github.com/cursor/plugins) and [i-have-adhd](https://github.com/ayghri/i-have-adhd). See [`plugin/NOTICE`](plugin/NOTICE).

# Benchmark

Compares Omi with bare Opus, bare Sonnet, Superpowers 7.0.2 and Ponytail 5.4.0.

- Hidden tests grade correctness. The agent never sees them.
- An Opus judge scores code, path and report, 1 to 5.
- Languages: Python, TypeScript web, Rust, Go, .NET.
- Sizes: one-line fix up to a 13-module feature.

## Results

- [Stage 1: Python and TypeScript, 5 sizes](RESULTS-stage1-combined.md)
- [Stage 2: large feature, Rust, Go, .NET](RESULTS-stage2.md)

## Need

- Claude Code
- Node 22 and bun
- Python 3.11+ with `pytest`
- Rust, Go 1.22+, .NET 10 SDK, for the languages you run

## Run

```
python3 -I runner/run.py --arms A1 B2v2 --langs python ts-web --tracks quick S M \
  --runs 1 --budget-usd 5 --work-root /tmp/omi-bench --out results/my-run
python3 -I runner/judge.py results/my-run --only-run 1
python3 -I runner/report.py results/my-run/metrics.jsonl "My run"
```

| Option | Values |
|---|---|
| `--arms` | Files in `arms/`. `A0` Opus, `A1` Sonnet, `A2` Superpowers, `A3` Ponytail, `B1` Omi + Opus, `B2v2` Omi 0.0.3 + Sonnet, `B2v2-pin` Omi 0.0.5 + Sonnet (needs `git worktree add <dir> 67fa8ba`, path in the arm file), `B2v3` Omi 0.0.6 + Sonnet. |
| `--langs` | `python`, `ts-web`, `rust`, `go`, `dotnet`, `python-shop` |
| `--tracks` | `quick`, `S`, `M`, `L`, `XL`, `XXL` (`python-shop` only) |

- Each run uses a fresh fixture copy, no user plugins or MCP servers, and a hard budget cap.
- Output: `metrics.jsonl`, plus patches and transcripts.
- `A2` needs Superpowers installed. `A3` needs Ponytail cloned to `vendor/ponytail`.

## Add a language

1. Seed app in `fixtures/<lang>/`.
2. Specs in `features/<track>/<lang>.md`.
3. Hidden tests in `hidden-tests/<lang>/<track>/`.
4. `lang/<lang>/`: `visible.sh`, `hidden.sh`, `typecheck.sh`, `suffixes.txt`. `hidden.sh` must end with `HIDDEN <passed> <total>`.

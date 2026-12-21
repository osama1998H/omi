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
| `--arms` | Files in `arms/`. `A0` Opus, `A1` Sonnet, `A2` Superpowers, `A3` Ponytail, `B1` Omi + Opus, `B2v2` Omi + Sonnet. |
| `--langs` | `python`, `ts-web`, `rust`, `go`, `dotnet`, `python-shop` |
| `--tracks` | `quick`, `S`, `M`, `L`, `XL`, `XXL`, `XXL2` (`python-shop` only) |

- Each run uses a fresh fixture copy, no user plugins or MCP servers, and a hard budget cap.
- Output: `metrics.jsonl`, plus patches and transcripts.
- `A2` needs Superpowers installed. `A3` needs Ponytail cloned to `vendor/ponytail`.

## Paired sequences (memo)

```
python3 -I runner/run.py --arms M1 --sequence python-shop:XXL,XXL2 --runs 3 \
  --budget-usd 8 --work-root /tmp/omi-bench --out results/memo
python3 -I runner/report.py results/memo/metrics.jsonl "Memo"
```

- `--sequence <lang>:<trackA>,<trackB>` can be repeated. Each pair is one cell: run A, grade it, commit it, clone the folder twice, then run B in both copies.
- Rows: `<arm>-<lang>-<A>+<B>-r<n>-A`, `-Bkept` (keeps `.omi/memo`), `-Bcold` (memo removed, `OMI_MEMO=0`). Each has `pair` and `phase`. B rows also have `regress_passed` and `regress_total`, which are A's hidden tests run on B's result.
- `M1` is `B2v2` with `OMI_MEMO=1`. `M0` is the same with `OMI_MEMO=0`. An arm `env` field is merged into the `claude` environment.
- `--budget-usd` must cover 3 runs per pair (A, Bkept, Bcold, each up to `--per-run-usd`). The runner reserves all 3 up front, so a pair never ends with an A and no B. Re-running with the same `--out` resumes: a pair with a finished A and a surviving committed A folder runs only its missing phases; otherwise all 3 rerun and replace the old rows (their cost still counts as spent).
- New row fields: `explore_calls` (main session, before the first edit), `subagent_explore_calls` (same rule, in subagents), `explore_total` (their sum, used by the verdict), `scout_dispatches`, `haiku_tokens`, `input_tokens`, `memo` counts.
- The report adds a Pairs section and a keep, kill or inconclusive verdict from docs/idea-2-plan.md section 5.
- Gate: run spike S2 first (does `UserPromptSubmit` context injection work headless?). Do not spend on pairs until it passes.

## Add a language

1. Seed app in `fixtures/<lang>/`.
2. Specs in `features/<track>/<lang>.md`.
3. Hidden tests in `hidden-tests/<lang>/<track>/`.
4. `lang/<lang>/`: `visible.sh`, `hidden.sh`, `typecheck.sh`, `suffixes.txt`. `hidden.sh` must end with `HIDDEN <passed> <total>`.

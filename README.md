# Omi

Omi is a lean harness for Claude Code. It sends each job to the model that suits it, keeps instructions short, and lets the model do the work:

- **Opus** plans and reviews.
- **Sonnet** builds.
- **Haiku** explores and runs commands.

It also blocks code comments, removes dead code, keeps final reports short, and estimates work in agent minutes.

This repo holds the plugin, the benchmark used to judge it, and the design notes behind it.

```
plugin/      the Claude Code plugin you install (agents, skills, hooks, evals)
bench/       the benchmark: fixtures in 5 languages, hidden tests, runner, judge, results
IDEAS.md     ideas not built yet, each with a verdict and the cheapest test
idea-2-plan.md, exploration-approch-idea-2.md   design for idea 2 (reuse answers already worked out)
PLAN.md      the original plan and its amendments
SPIKE.md     early feasibility checks
```

## Install

```
/plugin marketplace add osama1998H/omi
/plugin install omi@omi
```

Then run `/omi:setup` in a project. It writes:

- the recommended model (`opusplan`: Opus in plan mode, Sonnet while working);
- `auto` permission mode;
- an allowlist for the project's own test and build commands.

It shows you the change and asks before writing anything. See [`plugin/README.md`](plugin/README.md) for everything the plugin does.

To try Omi without your other plugins, run this in an empty folder:

```
OMI_SKIP_OVERLAP_CHECK=1 claude --plugin-dir <path-to-this-repo>/plugin \
  --setting-sources project --strict-mcp-config --model opusplan --permission-mode auto
```

## What is in the plugin

| Part | What it does |
|---|---|
| `omi:scout` (Haiku) | Searches, reads, runs commands. Returns findings only. |
| `omi:builder` (Sonnet) | Builds one unit with the least code that works. Several run in parallel. |
| `omi:reviewer` (Opus) | Reviews the whole diff in a fresh context. Lists at most 5 findings, an optional refactor hint, and a verdict. |
| `omi:qa` (Haiku) | Checks the UI: Claude in Chrome for web pages, cua-driver for desktop and Android. |
| `omi:roadmap` | Full mode: plan independent units, build them in parallel, integrate, review once. |
| `omi:sweep` | Finds dead code with each language's own detectors and keeps a ledger in `.omi/deadcode.md`. |
| `omi:estimate` | Forecasts agent time from this project's own timing history. |
| `omi:setup`, `omi:reframe` | Project setup, and turning a vague request into an execution-ready prompt. |
| Hooks | No-comments guard, timing log, session card, a status band above the prompt. |

All data stays on your machine in `<project>/.omi/`, which is excluded from git.

## Benchmark

`bench/` compares Omi against bare Opus, bare Sonnet, Superpowers 7.0.2 and Ponytail 5.4.0:

- **Correctness:** every task is graded by hidden tests the agent never sees.
- **Judge:** an Opus judge scores code, path and report from 1 to 5.
- **Languages:** Python, TypeScript web (HTML and CSS), Rust, Go and .NET.
- **Task sizes:** from a one-line fix up to a multi-currency feature across a 13-module app.

### Headline results

| Large feature (13 modules, 3 runs each) | Hidden tests | Median time | Cost |
|---|---|---|---|
| **Omi + Sonnet main** | 100% | **80 s** | **$1.04** |
| Sonnet, no plugin | 100% | 89 s | $1.10 |
| Opus + Ponytail | 100% | 110 s | $2.39 |
| Opus, no plugin | 100% | 147 s | $3.01 |
| Opus + Superpowers | 100% | 151 s | $2.84 |

| Rust, Go, .NET (15 tasks) | Hidden tests | Median time | Cost | Comments | Judge code/path/report |
|---|---|---|---|---|---|
| **Omi + Sonnet main** | 100% | 22 s | $1.33 | **0%** | **4.4/4.2/4.1** |
| Sonnet, no plugin | 100% | 19 s | $1.20 | 1.08% | 4.2/3.7/3.6 |
| Omi + Opus main | 100% | 43 s | $3.63 | 0% | 4.3/4.7/4.0 |
| Opus, no plugin | 100% | 49 s | $3.56 | 4.99% | 3.7/4.5/3.3 |

What it shows:

- **Correctness is a tie.** Every arm passed every hidden test.
- **Speed and cost:** Omi + Sonnet is the fastest and cheapest on large work, 1.9× faster and 2.7× cheaper than Superpowers. On small and medium work it costs about the same as bare Sonnet.
- **Quality:** it adds zero comments and scores higher with the judge.
- **Not yet proven:** no tested task was big enough for the model to split it, so parallel builders, the reviewer flow and agent-time estimates have not been measured.

Full tables: [`bench/RESULTS-stage1-combined.md`](bench/RESULTS-stage1-combined.md) (Python and TypeScript, 5 sizes) and [`bench/RESULTS-stage2.md`](bench/RESULTS-stage2.md) (large feature, Rust, Go, .NET).

### Run it yourself

You need:

- Claude Code;
- Node 22 and bun;
- Python 3.11+ with `pytest` on `PATH`;
- Rust, Go 1.22+ and the .NET 10 SDK, for the languages you want to run.

```
cd bench
python3 -I runner/run.py --arms A1 B2v2 --langs python ts-web --tracks quick S M \
  --runs 1 --budget-usd 5 --work-root /tmp/omi-bench --out results/my-run
python3 -I runner/judge.py results/my-run --only-run 1
python3 -I runner/report.py results/my-run/metrics.jsonl "My run"
```

| Option | Values |
|---|---|
| `--arms` | Files in `bench/arms/`, for example `A0` Opus, `A1` Sonnet, `A2` Superpowers, `A3` Ponytail, `B1` Omi + Opus, `B2v2` Omi + Sonnet. |
| `--langs` | `python`, `ts-web`, `rust`, `go`, `dotnet`, `python-shop` |
| `--tracks` | `quick`, `S`, `M`, `L`, `XL` (and `XXL` for `python-shop`) |

- Each run happens in a fresh copy of the fixture, isolated from your own plugins and MCP servers, with a hard budget cap.
- Results go to `metrics.jsonl`, with per-run patches and transcripts.
- `A2` points at an installed Superpowers. `A3` expects Ponytail cloned into `bench/vendor/ponytail`.

To add a language:

- put a seed app in `bench/fixtures/<lang>/`;
- put specs in `bench/features/<track>/<lang>.md`;
- put hidden tests in `bench/hidden-tests/<lang>/<track>/`;
- add `visible.sh`, `hidden.sh`, `typecheck.sh` and `suffixes.txt` in `bench/lang/<lang>/`. `hidden.sh` must print `HIDDEN <passed> <total>` as its last line.

## Ideas in progress

[`IDEAS.md`](IDEAS.md) holds:

1. predicting and pre-running the next check;
2. reusing answers already worked out, until the files behind them change.

[`idea-2-plan.md`](idea-2-plan.md) has the design for the second, starting with an exploration cache, and how the benchmark would prove or kill it.

## Credits and license

MIT. Omi adapts ideas from [Superpowers](https://github.com/obra/superpowers), [Ponytail](https://github.com/DietrichGebert/ponytail), [pstack](https://github.com/cursor/plugins) and [i-have-adhd](https://github.com/ayghri/i-have-adhd), all MIT. See [`plugin/NOTICE`](plugin/NOTICE).

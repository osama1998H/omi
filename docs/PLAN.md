# Plan: Omi, a lean, parallel, model-routing harness plugin for Claude Code, proved by a benchmark

## Context

Osama wants their own Claude Code harness, published as the plugin **Omi**. Developers install it once, like Superpowers, from a marketplace, and it works in every project. Osama finds Superpowers **slow**: it controls every step, sends long instructions to each subagent, writes long specs and plans, and runs implementers one at a time. Omi goes the other way. Following Anthropic's current guidance, it gives the model short instructions and trusts it to do most of the work. Omi owns only these things:

1. **Model routing**, the core idea:
   - **Opus**: strategy, roadmap, hard debugging, review.
   - **Sonnet**: implementing units whose shape is clear.
   - **Haiku**: exploration, search, web research, renames, running builds and tests, driving the UI for QA.
2. **Two working modes:**
   - **Quick**: do exactly what was asked, in the simplest way, without complicating it. Taken from Ponytail.
   - **Full**: real software engineering with a roadmap, parallel builders and review.
3. **Parallel execution:** Opus writes a strategic roadmap and splits the work into units whose files do not overlap. Several Sonnet builders run at the same time. One Opus reviewer then checks the **whole feature** in a fresh context.
4. **No code comments:** a hard limit, enforced by a hook, of at most 0.05% of lines. Clear names replace comments.
5. **Dead code removed at every level:** deterministic per-language detectors, the reviewer, and a regular sweep.
6. **Time estimates in agent time:** hooks record how long agent work really takes, and the roadmap forecasts the time, for example "≈ 30 min including review".
7. **Short reports:** Osama skips about 99% of long recaps, so the i-have-adhd output method is built in.
8. **Recommended permission mode**, chosen by the benchmark.
9. **UI QA through cua-driver** for web, desktop and Android acceptance checks.

Setups are ranked by **speed, then tokens, then quality**, with low context use. Nothing is published until a repeatable benchmark shows that Omi beats the alternatives.

### Facts checked on this machine and the web

- **Superpowers 7.0.2** (MIT, Jesse Vincent): about 850 tokens are always on, each skill costs 1k to 7k tokens when it runs, and implementers run one at a time.
- **pstack 0.15.51** (MIT, Lauren Tan): the upstream of `reframe`. Its `no-comments` and `setup-pstack` skills are prior art.
- **i-have-adhd 0.5.0** (MIT, Ayoub Ghriss): one skill of about 1.2k words with 10 rules and a pre-send check. Its own evals report +0.43 overall, concision +1.1, and no loss in correctness.
- **Ponytail** (MIT, DietrichGebert/ponytail):
  - **Method:** a "lazy senior developer". Before writing, it lists every place the change must reach. Then it takes the first option that works: does it need to exist, does it already exist in the code, is it in the standard library or the platform, is it an installed dependency, can it be one line, otherwise the minimum that works. Non-trivial logic gets one small test. Validation, data loss, security and accessibility are never cut.
  - **Levels:** lite, full and ultra. Ultra pushes back on parts of the request the need does not justify.
  - **Self-reported results:** −53% code, −41% time and −45% tokens over 39 tasks on Opus 5.5.
  - Its status band shows cost, tokens and agent time.
  - It does **not** detect dead code.
- **Claude Code 2.1.353:**
  - It has `claude plugin eval`.
  - Headless `claude -p --output-format stream-json` supports `--plugin-dir`, `--settings`, `--agents`, `--max-budget-usd`, `--setting-sources` and `--strict-mcp-config`.
  - Permission modes: `manual`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions` and `plan`. The per-project default is `permissions.defaultMode` in `.claude/settings.json`.
- **cua-driver 0.38.0** is installed as both a CLI and an MCP server.
  - It drives elements through the accessibility tree using tokens, so it does not need a screenshot for every step.
  - `run_steps` and `run_script` batch many actions into one call.
- **Real-time "acting while you talk"**, as in OpenAI Skydive (released 2026-12-14) or the GitHub "Freefall" clones, is **not possible inside Claude Code**.
  - Claude Code works in turns and has no live video stream.
  - Omi gets close with cua-driver: Haiku drives the UI, uses accessibility tokens instead of screenshots, and batches steps.
  - True real-time control is out of scope. We revisit it if Anthropic releases a real-time computer-use API.
- **Toolchains present:** Python 3.15 + uv, Node 22 + bun, Rust 1.100, Go 1.26, .NET 10.

## Recommended approach

### Repo layout (`~/ome`, new git repo, kept local until Osama decides to push)

```
~/ome/
  .claude-plugin/marketplace.json  # the repo is its own marketplace: /plugin marketplace add <repo>
  plugin/                          # the plugin "omi"
    .claude-plugin/plugin.json
    agents/
      scout.md      haiku   read-only + Bash + web; returns findings only
      builder.md    sonnet  one unit in its own files; minimum code (Ponytail method); runs its tests
      reviewer.md   opus    fresh context, no Edit/Write; reviews whole-feature diff + dead-code report
      qa.md         haiku   drives the UI through cua-driver (run_steps), reports pass/fail per check
    skills/
      route/        picks quick vs full and the tier for each job; escalation rule
      roadmap/      full mode: strategic roadmap → parallel units → integrate → review → fix
      quick/        quick mode: Ponytail method, single pass, deterministic checks
      estimate/     forecast in agent-minutes from the timing log
      sweep/        whole-repo dead-code sweep → ledger → fix or delete
      report/       short output shape (from i-have-adhd)
      setup/        per project: permission mode, allowlist, toolchain map, git-ignore .omi/
      reframe/      generic version of pstack's reframe
    hooks/
      hooks.json
      session-start   card under 500 tokens: routing, modes, no comments, report shape
      no-comments     PostToolUse Edit|Write|MultiEdit: blocks new comments
      timing          appends one line per event to <project>/.omi/timings.jsonl
    output-styles/omi.md   optional: report shape as an output style
    statusline/omi.sh      optional: elapsed time and estimate, tokens, mode
    data/
      defaults.json   starting time medians per language × tier, taken from the benchmark
      toolchains.json per language: test, build, lint and dead-code commands
    NOTICE          MIT credits: Superpowers, pstack, i-have-adhd, Ponytail, mattpocock/skills (check license)
  bench/            fixtures, features, hidden-tests, chores, quick-tasks, arms, runner
  evals/            a small `claude plugin eval` suite that ships with Omi
```

### 1. How developers get and use it

- **Install once, globally, like Superpowers:**
  - `/plugin marketplace add osama1998H/omi`, then `/plugin install omi@omi`.
  - It is enabled at user scope, so it works in every project.
  - A team can instead enable it per project in `.claude/settings.json`.
  - Nobody needs to fork it.
- **What a plugin can shape** (no system-prompt rewrite is needed):
  - A SessionStart card, skills, agents with fixed models, hooks, an output style and a statusline.
  - `/omi:setup` writes per-project settings (mode, allowlist, toolchain map) and asks first.
  - Users can tune it with their own `CLAUDE.md` and settings.
  - At build time, check every one of these surfaces against the current Claude Code plugin docs.

### 2. Plugin design

**Lean rule:** short instructions that name each job and who does it, and leave the method to the model. There are no long prompt templates and no multi-page specs.

**Picking a mode** (`route`):

- **Quick mode** is chosen for small, clear requests, for example "change the button colour", "add this field", "rename this".
- **Full mode** is chosen for features that cross modules or need design.
- The main session decides. The user can force a mode with `/omi:quick` or `/omi:full`.

**Quick mode** (Ponytail method):

1. Locate every place the change must reach. Haiku `scout` helps only if it is not obvious.
2. Make the smallest change that works, in the main session or with one `builder`.
3. Deterministic checks only: build, tests, `no-comments`, and dead code in the changed files.
4. No LLM review, unless the diff is larger than a threshold or touches a risky area (auth, data, migrations). The benchmark sets the threshold.

**Full mode** (`roadmap`):

1. **Explore:** up to 3 `scout`s in parallel.
2. **Roadmap** (Opus): the goal, plus units of one line each (files, acceptance check, tier), with dependencies. Units do not overlap in files.
3. **Estimate:** for example, "≈ 28 min: explore 2, build 3×9 in parallel, review 6, fixes 5".
4. **Build:** all independent `builder`s are sent in **one message**. Builders use the Ponytail method too.
5. **Integrate:** the main session merges. A `scout` runs build, tests and the dead-code detectors, and reports only failures.
6. **Review:** one `reviewer` (Opus, fresh context) reads the whole feature diff and the dead-code report, and returns findings ranked by severity.
7. **Fix:** findings go back to builders in parallel. A unit that fails twice goes up to Opus.
8. **QA** (only if the project has a UI): the `qa` agent runs the acceptance checks through cua-driver.

**Route table:** use the cheapest tier that can do the job, and go up one tier after a failure.

| Tier | Jobs |
|---|---|
| Haiku | Search, summaries, renames, commands, web lookups, UI QA |
| Sonnet | Units with a clear shape, quick-mode edits |
| Opus | Roadmap, cross-unit design, hard debugging, review |

**No comments, as a hard line:**

- The rule is "use clear names, and rename unclear names instead of explaining them".
- The hook blocks added comment lines, with comment syntax per language.
- Allowed: shebangs, license headers, tool pragmas (`@ts-expect-error`, `//go:build`, `# type: ignore`, `#[allow]`), and doc comments only where a linter needs them on a public API.
- The budget is **≤ 0.05%** of diff lines. A Ponytail-style `shortcut:` debt comment is replaced by a ledger file, so the code stays free of comments.

**Dead code, in three layers:**

1. **Every change (deterministic and cheap):**
   - `data/toolchains.json` maps each language to its detector, run only on the changed files:
     - Python: `ruff` F401/F841 + `vulture`.
     - TypeScript: `tsc --noUnusedLocals --noUnusedParameters` + `knip`.
     - Rust: `cargo clippy` dead_code/unused + `cargo machete`.
     - Go: `staticcheck` U1000 or `deadcode`.
     - .NET: `dotnet build` with IDE0051/IDE0052/IDE0060 as warnings.
   - A missing tool is skipped and reported once. `setup` offers to install it.
2. **Every review:** the reviewer gets the detector output and must also flag what the diff left orphaned: replaced functions, old flags, unused exports and parameters, stale config or routes. The builder that made the change deletes what it orphaned: move the callers over, then delete.
3. **Regular sweep** (`/omi:sweep`, whole repo):
   - Detectors plus a Haiku pass for framework-specific references (routes, DI, reflection, templates) write `.omi/deadcode.md`.
   - Each entry is marked confirmed (delete it), in use but unclear (rename or fix it), or a false positive (add it to `.omi/deadcode-allow`).
   - The ledger and allowlist replace "this is dead" comments in the code.
   - An entry left unhandled for two sweeps is deleted in a reviewed change.

**Timing log** (`timing` hook):

- **Storage:** **per project**, in `<project>/.omi/timings.jsonl`, excluded from git through `.git/info/exclude`. It is never stored in the plugin folder.
- **New projects:** start from `data/defaults.json` until they have their own history.
- **Speed:** each hook is a tiny POSIX `sh` script that appends one JSON line with `>>`. There are no locks and nothing is calculated, so parallel subagents never block each other.
- **Events:** prompt and stop (turn time), Agent pre and post (time per subagent, with its type, model, tier and phase), permission prompts (time waiting on the human, kept apart), and session end.
- **Estimates:** `estimate` takes medians per phase × tier × language × mode, follows the roadmap's critical path, and records the actual time against the estimate after each feature.
- **Statusline:** shows the time so far against the estimate.

**Reports** (`report`, from i-have-adhd, a card under 250 tokens):

- The first line is the result or the next action.
- No preamble, no recap list, no closing pleasantries.
- Errors are stated as cause, then fix.
- Lists show at most 5 items.
- The report ends with one next action.
- How it fits the other pieces: "unit 3 of 5 done" comes from the roadmap units, "≈ 12 min left incl. review" comes from `estimate`, and "what works now + how to try it" takes one or two lines.
- Subagents return only their findings or results, which keeps the main context small.

**Permission mode** (`setup` + benchmark):

- **Proposed default:** `auto` with a toolchain allowlist and deny rules for risky commands. `manual` stalls parallel builders, and `bypassPermissions` is unsafe on a real machine. `plan` stays something the user turns on for large features.
- **Changing it:** Shift+Tab in a session, or `--permission-mode` at launch.

**UI QA** (`qa` agent + cua-driver):

- **Targets:** browser pages, desktop apps and Android, through cua-driver's typed browser tools, accessibility tokens and ADB.
- **Efficiency:** each acceptance check is one `run_steps` or `run_script` batch with a final `verify_state`, so there is no screenshot-reason-click loop per action.
- **Permissions:** it needs macOS Accessibility and Screen Recording. `setup` checks these through `check_permissions` and asks the user. It never approves them on its own.

**Generic `reframe`:** keeps pstack's method and the execution-ready prompt at the end, and drops the game and Blender defaults.

### 3. Benchmark

**Fixtures:** a "task tracker" seed app with visible tests, in the same domain for Python, ts-web (TypeScript + HTML/CSS, vitest + jsdom), Rust, Go and .NET.

**Tracks:**

| Track | Content |
|---|---|
| Quick tasks | Change a UI colour or label, add one field, fix one validation message |
| S | `priority` field + sort |
| M | Due dates, filters, JSON persistence |
| L | Undo/redo + CSV import/export with error reports |
| XL | Task dependencies (cycle detection, next-actionable order), storage behind an interface, safe for concurrent use |
| Chores | Find callers, rename across files, a web docs question, summarise a failing build |
| Dead code | Fixtures with planted dead code, including some framework-referenced decoys that are really in use |
| QA | ts-web acceptance checks driven through cua-driver |

**Metrics per run:**

- Wall time.
- Tokens and cost per model (`modelUsage`).
- Peak main context.
- Tool calls.
- Dispatches by agent and model, and builders running at once.
- Hidden-test pass rate.
- Build and lint clean.
- Comment density.
- Dead code added, and dead code removed against the decoys.
- Size of the diff, in Ponytail's sense of less code.
- Number of review findings and fix rounds.
- Estimate against actual time.
- Length of the final report.
- An Opus judge rubric for code quality and for the path taken.

**Arms:**

| Arm | Setup |
|---|---|
| A0 | Opus, no plugin |
| A1 | Sonnet, no plugin |
| A2 | Opus + Superpowers |
| A3 | Opus + Ponytail |
| B1 | Omi full: Opus main, parallel Sonnet builders, Haiku scouts and qa, Opus reviewer |
| B2 | B1 with builders run one at a time |
| B3 | B1 with a Sonnet reviewer |
| B4 | B1 with review in a separate headless `claude -p` session |
| B5 | B1 with a worktree per builder |
| B6 | Omi with `route` choosing quick or full automatically, against forcing full mode on quick tasks |
| P-axis | The winner under `auto`, `acceptEdits` + allowlist, `dontAsk` + allowlist, and `bypassPermissions` (sandboxed temp dir only). `manual` is measured from human-wait times in real sessions. |

**Scoring:**

- **Gate:** hidden tests at least as good as A0, comment density ≤ 0.05%, and no dead code added.
- **Ranking:** median wall time, then tokens, then judge score.

**Runner:**

- Each run uses a fresh temp copy of the fixture with `git init`.
- Each run is isolated from Osama's other plugins and MCP servers.
- Each run has a budget cap.
- Every cell is run 3 times.
- Results go to a resumable `metrics.jsonl`, and the runner produces `report.html`.

### 4. Execution order

1. **Spike:**
   - `git init`.
   - Check that a headless run is isolated and signs in.
   - Check that per-model usage and subagent timing can be parsed.
   - Check that a parallel Agent dispatch really runs at the same time.
   - Check that cua-driver can drive a local ts-web page from a headless run.
2. **Hooks first:** `no-comments`, `timing`, and `toolchains.json` with the dead-code commands.
3. **Bench, step 1:** Python and ts-web, quick tasks + S + M, runner, report. Smoke run on A0 to A3.
4. **Bench, step 2:** Rust, Go and .NET. Tracks L, XL, chores, dead code and QA. Full baselines A0 to A3.
5. **Omi v0:** route, quick, roadmap, the agents, estimate, sweep, report, setup and reframe. Run B1 to B6, then the P-axis. Change one thing at a time, and keep it only if the gated score improves.
6. **Package:**
   - The marketplace repo.
   - A README with the benchmark results and estimate accuracy.
   - The `evals/` suite.
   - The NOTICE file.
   - Publish the report as a page for Osama to review before anything is pushed or shared.

## Verification

- **Fixtures:** in each language, the visible tests pass and the hidden tests fail before any feature work. The planted dead code is found by `data/toolchains.json`'s detectors, and the decoys are not.
- **`no-comments`:** unit tests per language. A plain comment is blocked, the allowed pragmas pass, and the density counter is correct.
- **`timing`:**
  - One real session writes paired events to `<project>/.omi/timings.jsonl`.
  - `git status` stays clean.
  - Each hook takes less than 20 ms.
  - `estimate` works from the defaults and then from local data.
- **Modes:** "change the button colour" on ts-web runs in quick mode with no roadmap and no LLM review. The XL task runs in full mode with parallel builders, which shows as overlapping timings.
- **Routing:** the transcripts show scout and qa on Haiku, builder on Sonnet and reviewer on Opus. `claude plugin details ./plugin` shows an always-on cost below Superpowers' ~850 tokens.
- **Sweep:** on a dead-code fixture it writes the ledger, deletes the confirmed items, and keeps the decoys through the allowlist.
- **QA:** the `qa` agent passes and fails the right ts-web acceptance checks through cua-driver, using batched steps.
- **Install:** in a scratch project, `/plugin marketplace add ~/ome` and `/plugin install omi@omi` work, `/omi:setup` writes settings only after confirmation, and a new session starts in that mode.
- **Decision:** the report names a winning arm under gate → speed → tokens, with the spread over 3 runs. Nothing is published until Osama reviews it.

## Open items to confirm during execution

- The budget cap per full matrix run.
- The diff-size threshold at which quick mode still calls a reviewer. The benchmark sets it.
- Whether linter-required doc comments on a public API count as an allowed exception.

## Amendments (agreed 2026-12-21)

1. **Staged benchmark with a cost cap.**
   - **Stage 1** has a $50 total cap: Python + ts-web, quick/S/M tracks, arms A0–A3, 3 runs.
   - The runner enforces the total cap plus a cap per run, and stops cleanly when the cap is hit.
   - Later stages run only the setups that pass the stage-1 gate, and each needs a new budget agreed with Osama.
2. **Fixed models and reasoning effort.**
   - Every arm names exact model IDs: `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`.
   - Reasoning effort (low, medium, high) becomes a test variable for the main session and for each agent.
   - `metrics.jsonl` records the Claude Code version for every run.
3. **Windows hooks.** Each hook ships a POSIX `sh` script and a `.cmd` launcher, following Superpowers' `run-hook.cmd`. CI runs the hook tests on macOS, Linux and Windows.
4. **Warning about other plugins.** The SessionStart hook checks `installed_plugins.json` for Superpowers, Ponytail or i-have-adhd being enabled. If it finds one, it warns once, in one line, that the instructions overlap.
5. **No-comments exclusions.**
   - The hook skips generated, vendored, lock and migration files, plus paths listed in `.omi/no-comments-ignore`.
   - The default patterns live in `data/toolchains.json`.

## Amendment: which QA driver for which target (agreed 2026-12-21)

- **Browser QA:** use **Claude in Chrome** (`mcp__claude-in-chrome__*`), working in a new tab.
  - **Fallback:** cua-driver with a driver-owned isolated browser (`browser_prepare` with `allow_launch=true`, `isolated_new`). Use it when the extension is not installed or not reachable from a headless run.
  - The spike showed this fallback works: 8 calls, 19 s, and no consent needed.
- **Desktop and Android QA:** use **cua-driver**.
- **Before step 3:** spike whether Claude in Chrome can be reached from a headless `claude -p` run. If not, the benchmark's QA track uses the cua-driver browser path, and Claude in Chrome is for interactive sessions only.

## Amendment: plan-mode loop (2026-12-21, Omi 0.0.5)

- Done: `mode-context.mjs` hook (plan-mode scout reminder, `.omi/mode.json`), `estimate.mjs --print-only`, roadmap entry rule for an approved plan, fix-twice escalation to Opus, QA step, band shows `omi plan`.
- Measured: the reminder gets scouts dispatched but not in one message and not exclusively (see `SPIKE.md`). The `plan-gate.mjs` PreToolUse hook then limits direct Read/Grep/Glob/Bash in plan mode to 2 calls, plus 2 per scout dispatch; the headless check cut the main session from 8 direct calls to 2.

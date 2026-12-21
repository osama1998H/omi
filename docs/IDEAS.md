# Ideas

Add ideas here. Each one gets a short verdict and the cheapest test that would prove it.

## 1. Predict the next command locally and run it before the model asks

**Idea:** a small local model, or rules, predicts the agent's next command and runs it ahead of time. The aim is to cut tokens, and possibly skip a model call.

**Verdict:** worth testing in a narrow form. The broad form would hurt quality.

- **Where it helps (speed):** most next steps are predictable. After an edit the agent runs the tests. After a failing test it reads the failing file. Running those ahead of time, as read-only commands only, makes the result ready the moment the model asks for it. That saves wall time, which is our top criterion.
- **Where it does not help (tokens):** the model still has to read the result before it can decide anything. Skipping the model call means acting without it, which only works for steps that are fully mechanical. Tokens are saved by sending **less**, not by guessing earlier:
  - pass only the failing tests, not the full log;
  - pass a one-line build summary;
  - pass only the diff, not the whole file.
- **Risk:** a wrong prediction that runs a command with side effects (writes, installs, network). So pre-running must be limited to an allowlist of read-only, idempotent commands: tests, lint, type check, `git status`, `git diff`. Results that are not used are thrown away. Their cost is CPU only, not tokens.
- **A local model is probably not needed at first.** A few rules cover most cases, for example "after an Edit or Write to a source file, run that language's test and type-check commands". The rules can live in `data/toolchains.json`. A learned predictor only makes sense once the `timings.jsonl` logs hold enough tool sequences to train on and to measure accuracy.

**Cheapest test:** an `auto-check` PostToolUse hook.
- After each Edit or Write, run the project's fast checks in the background.
- When the next turn starts, add **only** a one-line result, such as `tests: 7 passed` or `tests: 2 failed: test_x, test_y`.
- Bench arm: H0 against H0 + auto-check, on the M, L and XL tracks.
- Measure wall time, tool calls and tokens.
- Keep it if both time and tokens drop and the hidden-test pass rate holds.

## 2. Dynamic programming for the harness: solve each sub-problem once, reuse the answer

**Idea:** treat agent work like dynamic programming. Store the answer to every sub-problem so no agent re-reads, re-explores or recomputes it.

**Status:** exploration cache built (`plugin/hooks/memo.mjs`, see `docs/idea-2-plan.md`); bench verdict pending. Other applications not implemented.

**Where it applies:**

- **Exploration cache.** A scout's findings ("where X lives", "what the conventions are") are saved per project in `.omi/memo/`, keyed by the question and the git tree hash of the files involved. A later scout, or a later session, asking the same question gets the cached answer, until those files change.
- **File summaries.** A one-paragraph summary per file is cached and keyed by the file's content hash. Agents read the summary first and open the full file only when they need it, which cuts tokens on big repos.
- **Test results.** Test results are cached by the hash of the source and test files they touch. Re-running unchanged tests is skipped, which saves time in the integrate and fix loops.
- **Plan reuse.** A finished roadmap is stored with its feature type, units and real timings. When a similar request comes in, the old roadmap is offered as a starting template. This also feeds `estimate`, the same way DP reuses solved sub-problems.
- **Unit decomposition.** A feature is split into independent units, and each unit's result is stored. When a fix touches one unit, only that unit is re-run and re-reviewed. The other results are reused, much like memoized sub-solutions.

**Risk:** stale answers. Every cache entry must be keyed by content hashes, never by time, and a miss must be cheap.

**Cheapest test:** the exploration cache only. Run the same M and L features twice in one project, once with the cache and once without. Measure scout tokens and wall time on the second run.

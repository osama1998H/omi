# Idea 2 plan: never pay twice for an answer

**Status:** increment 1 built on `feat/idea-2-memo` (`plugin/hooks/memo.mjs`, bench `--sequence`, XXL2 track). Spikes S1 and S2 and the paid bench are not run yet. XXL2 bumps `SCHEMA_VERSION` to 3, so two XXL hidden tests that pin version 2 fail on any correct XXL2 result (ceiling 41/43 on the regression check; Bkept and Bcold are hit equally).

This is a plan only. It builds on `exploration-approach-idea-2.md` and says where it disagrees with that file.

## 0. What the bench data changes

- **No arm has ever dispatched a subagent.** That covers every stage-1 arm and track, and the python-shop XXL runs recorded so far in stage 2. `plugin/data/defaults.json` says the same.
- **The main session explores on its own.** The card tells it to ("In a small repo, read it yourself").
- **So the cache must also serve the main session's own exploration, not only `omi:scout`.** A cache wired only into scouts would measure 0 against 0.
- **The roadmap, builders and reviewer never ran in the bench either.** So unit reuse and plan reuse have no usage data to save against yet, and that decides the order below.
- **The fixtures are small.** python-shop is about 2,100 lines, with a peak main context of about 25k tokens, most of it system prompt. A "kill" result is possible on this bench. The plan says how to tell "no benefit" apart from "fixture too small".
- **The runner cannot do a repeat run today.** `prepare_workdir` re-copies the fixture for every cell, and cells run in no fixed order. Section 5 lists the changes it needs.

## 1. Recommended approach

| # | Application | Decision | Why |
|---|---|---|---|
| 1 | Exploration cache (main session and scouts) | **Build first** | Repeated exploration happens in every new session. Risk is bounded by per-answer file hashes. Cheap to test. |
| 2 | File summaries, as one-line notes per file | Second, only if #1 is kept | Cleanest invalidation: one file, one hash. Reuses #1's storage. Only pays off on repos bigger than the fixtures. |
| 3 | Test results | **Narrow it to exact repeats, drop the rest** | Skip only an exact repeat on an identical tree. Per-test dependency tracking is left to the toolchains' own incremental modes. |
| 4 | Plan reuse | Defer | Needs real full-mode runs; the bench has none. `estimate.mjs` already learns from timings. |
| 5 | Unit reuse | Defer | Needs the roadmap flow to be used. The reviewer already runs once per feature, so the saving is limited to fix round 2. |

Where this plan disagrees with the exploration file:

- **No shared "memoization engine" up front.** Build one small `memo.mjs` that does hashing, validation, atomic writes and eviction. Pull out a shared core only when a second cache really lands.
- **The test-result cache is not "very high".**
  - Bench test suites take seconds, and what the model sees from them is short.
  - Most toolchains already cache by content: Go, cargo, pytest `--lf` and testmon, vitest `--changed`, jest `--onlyChanged`.
  - A false green would break Omi's core rule, "never claim tests pass without running them". That makes it the costliest failure of the five.
- **Unit reuse is not "the biggest long-term improvement" yet.** It may become one, but no builder has ever been dispatched, so the bench cannot show it.
- **Agreed on project knowledge vs task knowledge.** Conventions belong in the user's `CLAUDE.md`, and Omi should not build a second one. The cache holds task knowledge with exact dependencies.

## 2. First increment: the exploration cache

### Who does what

- **Script** (`plugin/hooks/memo.mjs`, Node, no dependencies):
  - storage, normalisation and hashing;
  - checking that an answer is still fresh;
  - lexical ranking;
  - eviction and logging.
- **Model:**
  - decides what is worth saving;
  - writes the question and answer;
  - decides whether a recalled answer applies.
- No embeddings, and no model calls from hooks. Nothing leaves the machine.

### Storage under `<project>/.omi/memo/`

```
.omi/memo/entries/<id>.json   one file per answer; id = first 12 hex of sha256(normalised question)
.omi/memo/log.jsonl           append-only: put, recall, fresh, stale, drop, evict
.omi/memo/shown/<session>     ids already injected in this session
```

One file per entry means there is no shared index to corrupt. `.omi/` is already excluded from git.

### Entry schema (v1)

```json
{ "v": 1, "id": "3f2a9c1b7d04", "q": "where are amount-off discounts applied?",
  "a": "shop/pricing.py:88 PricingEngine.quote applies AmountOff after percentage rules; min_subtotal checked at :95",
  "deps": [{"path": "shop/pricing.py", "sha256": "..."}],
  "scopes": [{"glob": "shop/**/*.py", "sha256": "...", "files": 14}],
  "by": {"agent": "main", "model": "claude-sonnet-5-5"},
  "omi": "0.0.4", "created": 1766300000, "shown": 0, "last_shown": 0 }
```

- **Question normalisation** (used for the id only): lowercase, strip punctuation, collapse spaces. Saving the same question again replaces the old entry.
- **Answer:** at most 8 lines or 800 characters, and it must cite at least one `path:line`.
- **`deps`:**
  - the files named with `--files`, plus every path parsed from the `path:line` citations;
  - each stored as the sha256 of its working-tree bytes;
  - git is not required.
- **`scopes`:**
  - required for negative or exhaustive answers, such as "X is not used anywhere";
  - the hash covers the sorted list of (path, content hash) for every matching file;
  - a scope with more than 200 files is refused.
- **Time fields** only decide eviction order, never freshness.
- **Not cacheable:**
  - answers with no file dependency (web lookups, command output, test results);
  - any dependency matching `.env*`, `*.pem`, `*.key`, `id_rsa*` or `secrets.*`.

### Write path

- **Main session:** one line is added to the card, with the absolute script path filled in by `session-start.mjs`:
  > After exploring and before your first edit, save each answer that took 3+ reads: `node <path>/memo.mjs put --q "..." --files a,b [--scope "glob"]`, with the answer on stdin.
  - "Before your first edit" matters: hashes are taken when `put` runs.
- **`omi:roadmap` step 1:** the main session saves each scout answer with `memo put`. The scout itself never writes.
- **Spike S1:** check whether the SubagentStop payload exposes the scout's final message. If it does, a hook can save scout answers at zero prompt cost.

### Lookup and matching

- **Hook:** a second `UserPromptSubmit` command, `node memo.mjs recall`.
- **Steps:**
  1. Rank entries by how many content words they share with the prompt (question, answer and dependency paths), using a simple BM25-style score.
  2. Re-hash dependencies and scopes in rank order. Stop at 5 fresh entries or 15 checked.
  3. Skip ids already shown in this session.
  4. Print them as context, at most about 600 tokens:
     ```
     Known answers (files unchanged since they were found; open a file before editing it):
     - [3f2a] where are amount-off discounts applied? -> shop/pricing.py:88 ...
     ```
- **The model decides relevance.** A hit replaces a Glob/Grep/Read loop or a scout dispatch.
- **Spike S2:** confirm that `UserPromptSubmit` output reaches the model, both headless and interactively. If not, fall back to injecting from SessionStart.
- **Correction:** a card line says "If a known answer proves wrong, run `memo.mjs drop <id>`."

### Invalidation

- Freshness is checked on every recall against the current file bytes. This covers edits made through Bash, codegen and `git checkout`.
- Stale entries are not shown, but they are kept. Content addressing brings them back if the files return to the same content, for example on a branch switch-back.
- A change in the `omi` answer format marks old entries stale.

### Size limits and eviction

- At most 200 entries or 256 KB, checked on `put`.
- Stale entries are evicted first, then the least-shown, oldest ones.
- Each recall injects at most 5 entries or about 600 tokens, and each id at most once per session.

### Concurrency

- Each write goes to a temp file in the same folder, then is renamed into place. Different ids never touch the same file, so there is no index and no lock.
- The log is append-only lines, the same pattern as `timings.jsonl`.
- Updates to `shown` are best effort.

### Hook cost

- Node starts in about 40 ms.
- Target for recall: p95 under 100 ms at 200 entries.
- Hard exit after 500 ms, printing nothing.

### Files touched

| File | Change |
|---|---|
| `plugin/hooks/memo.mjs` | New: `put`, `recall`, `drop`, `stats` |
| `plugin/hooks/hooks.json` | `recall` added on UserPromptSubmit (and SubagentStop if S1 passes) |
| `plugin/hooks/card.md` | 2 lines: the save rule and the drop rule |
| `plugin/hooks/session-start.mjs` | Fill in the absolute `memo.mjs` path |
| `plugin/skills/roadmap/SKILL.md` | Step 1 checks known answers and saves scout answers |
| `plugin/skills/setup/SKILL.md` | Allowlist entry for `node .../memo.mjs` |
| `plugin/tests/hooks/memo.test.mjs` | New deterministic tests (section 4) |
| `plugin/README.md` | One bullet each under "What it does" and "Data it writes" |

## 3. Later increments

### File summaries (only if #1 is kept)

- **Entry:** type `file`, id = path. It holds one line on the file's purpose and key symbols, plus a single dependency: that file's hash.
- **Written by:**
  - the scout, one extra line per file it read;
  - the main model, with `memo put --file-note`.
- **Rule:** a summary never replaces reading the file before an edit.
- **Proving it** needs a repo bigger than the fixtures.

### Test-result cache (narrow)

- **Tree hash:** covers tracked source, test, config and lock files. Fast path with git: `git ls-files -s` plus hashes of dirty files.
- **When it applies:** only an exact repeat on an identical tree, for example the reviewer re-running tests right after integration. The test output then shrinks to one line: `tests: 41 passed on this exact tree`.
- **Per-test dependency graphs are dropped.** Native incremental flags go into `toolchains.json` instead.
- **Shares a core with idea 1:** the auto-check skips itself when the tree hash is unchanged.

### Plan reuse (deferred until about 10 real full-mode runs exist)

- **Record:** at roadmap step 6, append to `.omi/plans.jsonl`: goal, units (names and owned files), depth, estimate, and the actual times taken from `timings.jsonl`.
- **Use in planning:** step 2 offers the closest past plan as a template. A script ranks candidates by shared words, and the model picks.
- **Use in estimating:** `estimate.mjs` corrects its forecasts by the median ratio of actual to estimated time.
- **Staleness:** a plan is a template, never treated as correct, so it needs no hashes.

### Unit reuse (deferred until fix rounds are observed)

- **Record per unit:** the hashes of its owned files after the builder finishes, plus the review verdict.
- **In fix round 2:** only units whose hashes changed are re-reviewed, plus the seams between units. Units that wait on a changed unit are invalidated too.
- **Prerequisite:** bench tracks that actually trigger full mode.

## 4. Failure modes and guards

| Risk | Guard |
|---|---|
| Stale answer | Every recall re-hashes dependencies and scopes. Stale entries are never shown. No time-based validity. |
| A negative or exhaustive answer goes stale when a new file appears | Such answers must carry a scope covering the file list and contents. Scopes over 200 files are refused. |
| Incomplete "where X lives" | Accepted risk: still true, just not complete. Tests and the reviewer catch the rest. |
| Hash taken after the answer's files were edited | Save before the first edit (card rule). |
| Wrong or poisoned answer persists | Must cite `path:line`. Shown with "open a file before editing it". `drop <id>` removes it. It lives only while its files are unchanged. |
| Prompt injection planted in the repo | Answers are data, with the same trust as reading the repo, and capped at 800 characters. |
| Context bloat | At most 5 entries or about 600 tokens per recall, and each id once per session. |
| Disk bloat | 200 entries or 256 KB, with stale entries evicted first. |
| Secrets | Secret files are refused as dependencies. Everything stays in `.omi/`, with no network use. |
| Git hygiene | `.omi/` is in `.git/info/exclude` and never committed. Works without git. |
| Slow hook | p95 under 100 ms is tested. Hard exit after 500 ms. |
| Permission prompt on `memo put` | Allowlist entry added by `/omi:setup`. |

**Deterministic tests** (no model calls):

- editing a dependency file stops the entry being recalled;
- editing an unrelated file keeps it recalled;
- adding a file inside a scope marks the entry stale;
- reverting the edit makes it fresh again;
- 20 parallel `put`s produce no corrupt JSON;
- eviction happens in the right order;
- secret paths are refused;
- recall latency at 200 entries is within target.

## 5. How to prove it with the bench

### Runner changes

1. **An arm `env` field.** The same plugin folder can then run with `OMI_MEMO=1` or `OMI_MEMO=0`.
2. **Paired sequence cells,** `--sequence <lang>:<trackA>,<trackB>`:
   1. Run A with the cache on.
   2. Grade A and commit the result.
   3. Clone the folder twice.
   4. Run B with the cache kept in one copy, and with it removed and turned off in the other.
   - Both B runs start from the same tree, so randomness in A cancels out.
   - Grade B on B's hidden tests, and re-run A's hidden tests to catch regressions.
3. **New metrics:**
   - `explore_calls`: read and search calls made before the first edit;
   - input tokens per model;
   - Haiku tokens;
   - memo put, recall, fresh and stale counts, read from `log.jsonl`.
4. **Report:** columns for these metrics and the paired difference.

### Arms

- `M1`: B2v2 (Omi, Sonnet main) with `OMI_MEMO=1`.
- `M0`: the same with `OMI_MEMO=0`.

### Fixtures and tracks

- **Primary: python-shop.** A = `XXL` (multi-currency). B = a new `XXL2` touching the same modules, such as returns and store credit across checkout, invoices, reports, storage and cli. It needs a spec and hidden tests.
- **Overhead check: the python tracker,** M then L. The expected saving is about zero, so this shows the cache costs nothing on small tasks.
- **At least 3 pairs per fixture,** about $5 in total on Sonnet.

### Keep or kill (python-shop pairs, medians)

- **Keep** if all of these hold:
  - explore calls drop by at least 30%;
  - wall time or input tokens drop by at least 10%;
  - no new hidden-test failures;
  - the judge's approach score drops by no more than 0.3;
  - zero stale or wrong injected facts;
  - overhead on the A runs is at most 5%;
  - overhead on the tracker is not measurable.
- **Kill** if B saves under 10% on both time and tokens, or if any injected fact was stale or wrong in a way that changed the code.
- **Inconclusive** if explore calls drop but time and tokens don't. That means the fixture is too small, so re-run on a larger real repo before deciding.

### Spikes first (about one hour, a few cents)

- S1: what the SubagentStop payload contains.
- S2: whether UserPromptSubmit context injection works headless.
- S3: recall latency at 200 entries.

## 6. Open questions

1. **Larger repo:** is there a larger real repo (tens of thousands of lines) we can use for the final keep or kill? The fixtures may be too small to show a saving.
2. **Saving through Bash:** `memo put` runs through Bash, which needs an allowlist entry to avoid a permission prompt. Is that acceptable? The alternative is a Write-tool inbox, which reintroduces the hash-timing race. Bash is recommended.
3. **Main-session writes:** should the main session write entries? It costs about 200–400 output tokens and one tool call per exploring session. Without it, the cache only learns from scouts, which the bench never dispatches.
4. **Shared across worktrees and clones:** content hashing makes sharing safe, but storage would move from `<project>/.omi/memo` to a per-user location keyed by repo.

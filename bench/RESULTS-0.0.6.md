# Omi 0.0.6 vs 0.0.5

Arms `B2v2-pin` (Omi 0.0.5, pinned to 67fa8ba) and `B2v3` (Omi 0.0.6), both with Sonnet as the main model. Python and TypeScript web, tracks S, M, L and XL, one run per cell, three cells at a time. 16 runs, $1.34 in total. The Opus judge was not run.

| Arm | Hidden tests | Total time | Cost | Output tokens | Tool calls | Subagents | Comment lines |
|---|---|---|---|---|---|---|---|
| B2v2-pin (0.0.5) | 59/59 | 175 s | $0.65 | 19,078 | 24 | 0 | 0 |
| B2v3 (0.0.6) | 59/59 | 195 s | $0.69 | 21,082 | 26 | 0 | 0 |

By track, median time (0.0.5 / 0.0.6): S 15 s / 20 s, M 18 s / 20 s.

## Reading

- Correctness holds: every hidden test passes in both arms.
- 0.0.6 is about 11% slower in total, costs 6% more and writes 10% more output tokens. Direction is consistent on S and M, but with one run per cell and three cells in parallel it cannot be told from noise.
- No helper agent ran in either arm, so these sizes never reach the review and QA gates, and the strategy choice, the unstuck hook and calibration are not exercised. The only difference measured here is the longer session card and the triage step.
- Not shown here: the gates themselves. They are covered by the `review-gate` and `qa-gate` evals, which pass 3/3.

## Rerun: S and M, 3 runs per cell, one cell at a time

24 runs, $1.72. The Opus judge scored all 24.

| Arm | Hidden tests | Mean time | Median time | Cost | Output tokens | Judge code / path / report |
|---|---|---|---|---|---|---|
| B2v2-pin (0.0.5) | 90/90 | 18.1 s | 16.1 s | $0.855 | 22,466 | 4.67 / 4.08 / 4.17 |
| B2v3 (0.0.6) | 90/90 | 18.1 s | 16.8 s | $0.861 | 22,681 | 4.00 / 3.83 / 3.92 |

Judge code score by slice (0.0.5 / 0.0.6): S 4.83 / 3.67, M 4.50 / 4.33, python 4.67 / 4.33, ts-web 4.67 / 3.67.

- Time, cost and tokens are the same within 1%. The gap in the first run was noise from running three cells at once.
- The code-quality gap is real and concentrated in one cell. In `ts-web` S, 0.0.6 scored code 3 in all three runs (0.0.5 scored 5 in all three). The cause is the same each time: 0.0.6 never opens the existing test file, appends a new test block with aliased re-imports (`TaskStore as PriorityStore`, `it as pit`), and the judge marks that down. 0.0.5 appended too, but reused the existing imports.
- Everywhere else the two are within the noise of a one-point judge scale.
- Both arms edit through Bash scripts here, so "use Edit/Write" is not what separates them.
- Still no helper agents, so the gates and the unstuck hook were not exercised here.

## Verdict

0.0.6 is as fast and as cheap as 0.0.5 and passes every hidden test, but writes worse tests in one scenario: it does not read the existing test file before adding to it. Suggested fix, to be benched before release: one card line telling the agent to read the existing tests and reuse their imports and structure before adding a test.

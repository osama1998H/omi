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

24 runs, $1.72. The Opus judge scored run 1 of each cell (4 cells per arm).

| Arm | Hidden tests | Mean time | Median time | Cost | Output tokens | Judge code / path / report |
|---|---|---|---|---|---|---|
| B2v2-pin (0.0.5) | 90/90 | 18.1 s | 16.1 s | $0.855 | 22,466 | 4.8 / 4.0 / 4.0 |
| B2v3 (0.0.6) | 90/90 | 18.1 s | 16.8 s | $0.861 | 22,681 | 3.8 / 4.0 / 3.8 |

- Time, cost and tokens are the same within 1%. The gap in the first run was noise from running three cells at once.
- The judge's code score is a point lower for 0.0.6, but on four cells per arm and one run each. Its notes name one-off causes (duplicate aliased imports in a test, a test that passes by accident), not a pattern. Not enough to call a regression.
- Still no helper agents, so the gates and the unstuck hook were not exercised here.

## Verdict

0.0.6 costs nothing measurable at S and M and passes every hidden test. Its gates are covered by the evals, not the bench. To check the code-quality gap, re-score all three runs of each cell with the judge.

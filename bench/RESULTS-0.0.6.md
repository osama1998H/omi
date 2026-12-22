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

## To settle it

Re-run S and M with `--runs 3` and `--concurrency 1`, and run the Opus judge.

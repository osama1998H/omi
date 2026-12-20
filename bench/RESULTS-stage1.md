# Stage 1 results

24 runs, total cost $3.42.

## By arm

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 6 | 36/36 (100%) | 6/6 | 20s | 2.6 min | $0.97 | 14,226 | 23,338 | 251 | 1.20% | 844 | 6 | 0 | 0 |
| A1 Sonnet, no plugin | 6 | 36/36 (100%) | 6/6 | 18s | 1.8 min | $0.40 | 9,186 | 22,507 | 183 | 0.00% | 794 | 5 | 0 | 0 |
| A2 Opus + Superpowers 7.0.2 | 6 | 36/36 (100%) | 6/6 | 22s | 2.8 min | $1.10 | 15,455 | 25,464 | 271 | 1.11% | 1050 | 4 | 0 | 0 |
| A3 Opus + Ponytail 5.4.0 | 6 | 36/36 (100%) | 6/6 | 21s | 2.3 min | $0.95 | 11,881 | 24,713 | 138 | 2.17% | 854 | 4 | 0 | 0 |

## Track quick

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 2 | 6/6 (100%) | 2/2 | 12s | 0.4 min | $0.22 | 1,705 | 22,263 | 3 | 0.00% | 538 | 4 | 0 | 0 |
| A1 Sonnet, no plugin | 2 | 6/6 (100%) | 2/2 | 15s | 0.5 min | $0.13 | 1,821 | 22,454 | 3 | 0.00% | 414 | 7 | 0 | 0 |
| A2 Opus + Superpowers 7.0.2 | 2 | 6/6 (100%) | 2/2 | 16s | 0.5 min | $0.25 | 1,516 | 24,093 | 3 | 0.00% | 508 | 3 | 0 | 0 |
| A3 Opus + Ponytail 5.4.0 | 2 | 6/6 (100%) | 2/2 | 15s | 0.5 min | $0.25 | 1,848 | 23,174 | 3 | 0.00% | 520 | 4 | 0 | 0 |

## Track S

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 2 | 15/15 (100%) | 2/2 | 20s | 0.7 min | $0.28 | 3,605 | 23,338 | 43 | 0.00% | 844 | 4 | 0 | 0 |
| A1 Sonnet, no plugin | 2 | 15/15 (100%) | 2/2 | 18s | 0.6 min | $0.12 | 2,717 | 22,015 | 26 | 0.00% | 794 | 4 | 0 | 0 |
| A2 Opus + Superpowers 7.0.2 | 2 | 15/15 (100%) | 2/2 | 22s | 0.7 min | $0.33 | 4,199 | 25,464 | 45 | 0.00% | 1050 | 4 | 0 | 0 |
| A3 Opus + Ponytail 5.4.0 | 2 | 15/15 (100%) | 2/2 | 21s | 0.7 min | $0.32 | 3,923 | 24,713 | 26 | 7.69% | 854 | 4 | 0 | 0 |

## Track M

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 2 | 15/15 (100%) | 2/2 | 44s | 1.5 min | $0.46 | 8,916 | 26,162 | 205 | 1.46% | 1494 | 6 | 0 | 0 |
| A1 Sonnet, no plugin | 2 | 15/15 (100%) | 2/2 | 21s | 0.7 min | $0.15 | 4,648 | 23,592 | 154 | 0.00% | 1180 | 4 | 0 | 0 |
| A2 Opus + Superpowers 7.0.2 | 2 | 15/15 (100%) | 2/2 | 46s | 1.5 min | $0.52 | 9,740 | 28,992 | 223 | 1.35% | 1611 | 6 | 0 | 0 |
| A3 Opus + Ponytail 5.4.0 | 2 | 15/15 (100%) | 2/2 | 33s | 1.1 min | $0.39 | 6,110 | 26,452 | 109 | 0.92% | 1317 | 4 | 0 | 0 |

## Per run

| Run | Hidden | Visible | Typecheck | Time | Cost | Src lines | Comments | Report chars |
|---|---|---|---|---|---|---|---|---|
| A0-python-M-r1 | 7/7 | yes | - | 37s | $0.209 | 92 | 2 | 1509 |
| A0-python-S-r1 | 10/10 | yes | - | 20s | $0.143 | 16 | 0 | 854 |
| A0-python-quick-r1 | 4/4 | yes | - | 12s | $0.108 | 1 | 0 | 601 |
| A0-ts-web-M-r1 | 8/8 | yes | yes | 52s | $0.254 | 113 | 1 | 1480 |
| A0-ts-web-S-r1 | 5/5 | yes | yes | 20s | $0.141 | 27 | 0 | 834 |
| A0-ts-web-quick-r1 | 2/2 | yes | yes | 13s | $0.112 | 2 | 0 | 475 |
| A1-python-M-r1 | 7/7 | yes | - | 18s | $0.073 | 68 | 0 | 1095 |
| A1-python-S-r1 | 10/10 | yes | - | 24s | $0.071 | 13 | 0 | 1001 |
| A1-python-quick-r1 | 4/4 | yes | - | 18s | $0.066 | 1 | 0 | 560 |
| A1-ts-web-M-r1 | 8/8 | yes | yes | 24s | $0.082 | 86 | 0 | 1266 |
| A1-ts-web-S-r1 | 5/5 | yes | yes | 12s | $0.050 | 13 | 0 | 586 |
| A1-ts-web-quick-r1 | 2/2 | yes | yes | 12s | $0.060 | 2 | 0 | 269 |
| A2-python-M-r1 | 7/7 | yes | - | 38s | $0.228 | 86 | 0 | 1520 |
| A2-python-S-r1 | 10/10 | yes | - | 24s | $0.175 | 16 | 0 | 1276 |
| A2-python-quick-r1 | 4/4 | yes | - | 17s | $0.130 | 1 | 0 | 574 |
| A2-ts-web-M-r1 | 8/8 | yes | yes | 55s | $0.292 | 137 | 3 | 1702 |
| A2-ts-web-S-r1 | 5/5 | yes | yes | 21s | $0.160 | 29 | 0 | 823 |
| A2-ts-web-quick-r1 | 2/2 | yes | yes | 16s | $0.118 | 2 | 0 | 441 |
| A3-python-M-r1 | 7/7 | yes | - | 33s | $0.188 | 55 | 0 | 1291 |
| A3-python-S-r1 | 10/10 | yes | - | 23s | $0.171 | 13 | 1 | 927 |
| A3-python-quick-r1 | 4/4 | yes | - | 19s | $0.148 | 1 | 0 | 676 |
| A3-ts-web-M-r1 | 8/8 | yes | yes | 32s | $0.200 | 54 | 1 | 1343 |
| A3-ts-web-S-r1 | 5/5 | yes | yes | 19s | $0.144 | 13 | 1 | 782 |
| A3-ts-web-quick-r1 | 2/2 | yes | yes | 11s | $0.101 | 2 | 0 | 364 |

## Findings

1. **Quality does not separate the arms yet.** Every arm passed 100% of the hidden tests on the quick, S and M tasks. These tasks are too easy to show where Opus or a plugin earns its cost. Tracks L and XL are needed before any quality conclusion.
2. **Sonnet alone was the fastest and cheapest, at no loss in quality.**
   - It cost $0.40 against Opus's $0.97, and produced 0 comment lines.
   - The gap was largest on M: 21 s and $0.15, against 44 s and $0.46 for Opus.
   - This supports Omi's routing: send clear-shape work to Sonnet.
3. **Superpowers was the slowest and most expensive arm.**
   - It had the highest output tokens, the largest peak context and the longest final reports (median 1,050 chars).
   - On these sizes it never dispatched a subagent.
4. **Ponytail wrote the least code**, 138 source lines against 251 for bare Opus, and on M it was faster than bare Opus (33 s against 44 s). It still added explanatory comments, at 2.17% density.
5. **The Opus arms added "why" comments:** 1.2% density for bare Opus, 1.1% with Superpowers. Omi's no-comments hook would block these.
6. **No arm used subagents on these task sizes.** Parallel building can only pay off on L and XL.

These results come from one run per cell, so they are noisy. Treat them as directional only.

## Corrections and follow-ups (same day)

- **What the plugin arms really were:** Superpowers (A2) and Ponytail (A3) both loaded and injected their SessionStart instructions, about 3.6k and 3.0k characters. Neither called any of its skills. On these tasks A2 was "Opus + Superpowers' startup instructions", not its full brainstorm, plan and subagent workflow. The 1–2 s gaps between arms come from one run each at concurrency 3, so they are not significant.
- **Comment counts:** recounted with the shared detector (`plugin/hooks/comment-detect.mjs`), which also catches trailing comments and docstrings. The comment lines added are A0 3, A1 0, A2 3, A3 5.
- **Omi hooks end to end** (arm H0 = Opus + Omi hooks only, M track):
  - python M: 7/7 hidden tests, **0** comment lines, 30 s, $0.19.
  - ts-web M: 8/8 hidden tests, **0** comment lines, 46 s, $0.25.
  - Compared with A0 on the same tasks (2 comment lines, 37 s and 52 s), the hook removed every comment without slowing the run down.

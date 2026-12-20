# Stage 2 results

Runs used Omi 0.0.3. One judge run (Opus) scored one run per cell on code, path and report, each from 1 to 5. Single-run cells are noisy, so read small gaps as hints.

## python-shop XXL: one large feature across 13 modules, 43 hidden tests, 3 runs per arm

| Arm | Hidden tests | Median time | Cost (3 runs) | Source lines | Comments | Judge code/path/report |
|---|---|---|---|---|---|---|
| **Omi + Sonnet main** | 129/129 | **80 s** | **$1.04** | 891 | 0% | 4.0/4.0/4.0 |
| Sonnet, no plugin | 129/129 | 89 s | $1.10 | 900 | 0% | 4.0/4.0/4.0 |
| Omi + Sonnet + Opus advisor | 129/129 | 92 s | $1.17 | 919 | 0% | 4.0/4.0/4.0 |
| Opus + Ponytail 5.4.0 | 129/129 | 110 s | $2.39 | 851 | 0.71% | 4.0/4.0/3.0 |
| Opus, no plugin | 129/129 | 147 s | $3.01 | 1003 | 0% | 4.0/4.0/3.0 |
| Opus + Superpowers 7.0.2 | 129/129 | 151 s | $2.84 | 1023 | 0.10% | 4.0/4.0/3.0 |
| Omi + Opus main | 129/129 | 155 s | $2.99 | 972 | 0% | 4.0/4.0/4.0 |

## Rust, Go and .NET: 5 sizes each, 1 run per cell

| Arm | Hidden tests | Median time | Cost | Comments | Judge code/path/report |
|---|---|---|---|---|---|
| **Omi + Sonnet main** | 105/105 | 22 s | $1.33 | **0%** | **4.4/4.2/4.1** |
| Sonnet, no plugin | 105/105 | **19 s** | **$1.20** | 1.08% | 4.2/3.7/3.6 |
| Omi + Opus main | 105/105 | 43 s | $3.63 | 0% | 4.3/4.7/4.0 |
| Opus, no plugin | 105/105 | 49 s | $3.56 | 4.99% | 3.7/4.5/3.3 |

Medians per language (time / cost for 5 tasks):

| Language | Omi + Sonnet | Sonnet | Omi + Opus | Opus |
|---|---|---|---|---|
| Rust | **21 s** / $0.45 | 23 s / $0.42 | 43 s / $1.38 | 46 s / $1.17 |
| Go | 23 s / $0.43 | **19 s** / $0.37 | 44 s / $1.16 | 54 s / $1.21 |
| .NET | 25 s / $0.45 | **16 s** / $0.41 | 26 s / $1.09 | 51 s / $1.18 |

## Findings

1. **Correctness is a tie.** Every arm passed every hidden test in every language and at every size, including the multi-module XXL feature. Hidden tests cannot pick a winner here.
2. **Omi + Sonnet is the best trade-off.**
   - On the large feature it was fastest and cheapest: 1.9× faster and 2.7× cheaper than Superpowers.
   - Across Rust, Go and .NET it was close to bare Sonnet on time and cost (+3 s median, +11% cost). It added zero comments, against 1.08%, and scored higher with the judge on all three axes. The biggest gain was in path (4.2 against 3.7).
3. **Opus as main pays in path quality only.** Omi + Opus has the best path score (4.7) but is about 2× slower and 2.7× costlier than Omi + Sonnet. That matches the `opusplan` recommendation: use Opus for planning and review, not for typing code.
4. **The Opus advisor did not pay off on these tasks.** It cost +15% time and +13% cost for the same tests and the same judge scores. It stays optional in `/omi:setup` rather than recommended by default. Bigger or more ambiguous work may change that.
5. **No arm ever dispatched a subagent**, not even on the 13-module feature. So parallel builders, `omi:reviewer` and agent-time estimates are still unmeasured in the benchmark. The tasks, including XXL, are within one session's reach for Sonnet in about 90 s. Measuring them needs either a larger real repo or a forced full-mode arm.
6. **Comments:** bare Opus adds about 5% comment lines in Rust, Go and C#. Omi's hook keeps every Omi arm at 0%. One flagged line turned out to be a Rust pointer dereference (`*n = …`), a detector false positive. It is fixed and tested.

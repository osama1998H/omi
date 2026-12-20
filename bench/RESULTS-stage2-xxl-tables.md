# Stage 2: python-shop XXL (3 runs per arm; judge on run 1)

21 runs, total cost $14.55.

## By arm

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 3 | 129/129 (100%) | 3/3 | 147s | 7.7 min | $3.01 | 59,717 | 71,385 | 1003 | 0.00% | 2667 | 16 | 0 | 0 | 4.0/4.0/3.0 | 0 |
| A1 Sonnet, no plugin | 3 | 129/129 (100%) | 3/3 | 89s | 4.7 min | $1.10 | 43,568 | 56,096 | 900 | 0.00% | 1383 | 10 | 0 | 0 | 4.0/4.0/4.0 | 0 |
| A2 Opus + Superpowers 7.0.2 | 3 | 129/129 (100%) | 3/3 | 151s | 7.6 min | $2.84 | 57,622 | 63,920 | 1023 | 0.10% | 2778 | 14 | 0 | 0 | 4.0/4.0/3.0 | 0 |
| A3 Opus + Ponytail 5.4.0 | 3 | 129/129 (100%) | 3/3 | 110s | 5.9 min | $2.39 | 46,643 | 58,608 | 851 | 0.71% | 1963 | 15 | 0 | 0 | 4.0/4.0/3.0 | 0 |
| B1 Omi v0, Opus main | 3 | 129/129 (100%) | 3/3 | 155s | 7.7 min | $2.99 | 60,356 | 66,762 | 972 | 0.00% | 1264 | 15 | 0 | 0 | 4.0/4.0/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 3 | 129/129 (100%) | 3/3 | 80s | 3.8 min | $1.04 | 38,398 | 56,587 | 891 | 0.00% | 968 | 9 | 0 | 0 | 4.0/4.0/4.0 | 0 |
| B2v2-adv Omi 0.0.3, Sonnet main, Opus advisor | 3 | 129/129 (100%) | 3/3 | 92s | 4.7 min | $1.17 | 46,230 | 60,175 | 919 | 0.00% | 1158 | 11 | 0 | 0 | 4.0/4.0/4.0 | 0 |

## Track XXL

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 3 | 129/129 (100%) | 3/3 | 147s | 7.7 min | $3.01 | 59,717 | 71,385 | 1003 | 0.00% | 2667 | 16 | 0 | 0 | 4.0/4.0/3.0 | 0 |
| A1 Sonnet, no plugin | 3 | 129/129 (100%) | 3/3 | 89s | 4.7 min | $1.10 | 43,568 | 56,096 | 900 | 0.00% | 1383 | 10 | 0 | 0 | 4.0/4.0/4.0 | 0 |
| A2 Opus + Superpowers 7.0.2 | 3 | 129/129 (100%) | 3/3 | 151s | 7.6 min | $2.84 | 57,622 | 63,920 | 1023 | 0.10% | 2778 | 14 | 0 | 0 | 4.0/4.0/3.0 | 0 |
| A3 Opus + Ponytail 5.4.0 | 3 | 129/129 (100%) | 3/3 | 110s | 5.9 min | $2.39 | 46,643 | 58,608 | 851 | 0.71% | 1963 | 15 | 0 | 0 | 4.0/4.0/3.0 | 0 |
| B1 Omi v0, Opus main | 3 | 129/129 (100%) | 3/3 | 155s | 7.7 min | $2.99 | 60,356 | 66,762 | 972 | 0.00% | 1264 | 15 | 0 | 0 | 4.0/4.0/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 3 | 129/129 (100%) | 3/3 | 80s | 3.8 min | $1.04 | 38,398 | 56,587 | 891 | 0.00% | 968 | 9 | 0 | 0 | 4.0/4.0/4.0 | 0 |
| B2v2-adv Omi 0.0.3, Sonnet main, Opus advisor | 3 | 129/129 (100%) | 3/3 | 92s | 4.7 min | $1.17 | 46,230 | 60,175 | 919 | 0.00% | 1158 | 11 | 0 | 0 | 4.0/4.0/4.0 | 0 |

## Per run

| Run | Hidden | Visible | Typecheck | Time | Cost | Src lines | Comments | Report chars |
|---|---|---|---|---|---|---|---|---|
| A0-python-shop-XXL-r1 | 43/43 | yes | yes | 171s | $1.074 | 331 | 0 | 2803 |
| A0-python-shop-XXL-r2 | 43/43 | yes | yes | 147s | $1.022 | 326 | 0 | 2667 |
| A0-python-shop-XXL-r3 | 43/43 | yes | yes | 141s | $0.914 | 346 | 0 | 2602 |
| A1-python-shop-XXL-r1 | 43/43 | yes | yes | 110s | $0.405 | 300 | 0 | 1383 |
| A1-python-shop-XXL-r2 | 43/43 | yes | yes | 89s | $0.360 | 302 | 0 | 1098 |
| A1-python-shop-XXL-r3 | 43/43 | yes | yes | 82s | $0.334 | 298 | 0 | 1462 |
| A2-python-shop-XXL-r1 | 43/43 | yes | yes | 167s | $0.939 | 340 | 1 | 2778 |
| A2-python-shop-XXL-r2 | 43/43 | yes | yes | 151s | $0.927 | 336 | 0 | 2809 |
| A2-python-shop-XXL-r3 | 43/43 | yes | yes | 137s | $0.977 | 347 | 0 | 2555 |
| A3-python-shop-XXL-r1 | 43/43 | yes | yes | 110s | $0.752 | 280 | 1 | 1963 |
| A3-python-shop-XXL-r2 | 43/43 | yes | yes | 135s | $0.877 | 287 | 3 | 1831 |
| A3-python-shop-XXL-r3 | 43/43 | yes | yes | 108s | $0.758 | 284 | 2 | 2309 |
| B1-python-shop-XXL-r1 | 43/43 | yes | yes | 130s | $0.908 | 328 | 0 | 1264 |
| B1-python-shop-XXL-r2 | 43/43 | yes | yes | 175s | $1.145 | 315 | 0 | 1272 |
| B1-python-shop-XXL-r3 | 43/43 | yes | yes | 155s | $0.937 | 329 | 0 | 1261 |
| B2v2-adv-python-shop-XXL-r1 | 43/43 | yes | yes | 92s | $0.393 | 309 | 0 | 905 |
| B2v2-adv-python-shop-XXL-r2 | 43/43 | yes | yes | 92s | $0.389 | 299 | 0 | 1256 |
| B2v2-adv-python-shop-XXL-r3 | 43/43 | yes | yes | 96s | $0.391 | 311 | 0 | 1158 |
| B2v2-python-shop-XXL-r1 | 43/43 | yes | yes | 82s | $0.369 | 309 | 0 | 1156 |
| B2v2-python-shop-XXL-r2 | 43/43 | yes | yes | 80s | $0.364 | 287 | 0 | 968 |
| B2v2-python-shop-XXL-r3 | 43/43 | yes | yes | 64s | $0.310 | 295 | 0 | 881 |

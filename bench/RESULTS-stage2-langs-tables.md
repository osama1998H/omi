# Stage 2: Rust, Go, .NET (1 run per cell)

62 runs, total cost $9.91.

## By arm

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 16 | 109/109 (100%) | 16/16 | 49s | 11.2 min | $3.69 | 76,936 | 27,626 | 2386 | 4.99% | 1772 | 4 | 0 | 0 | 3.7/4.5/3.3 | 0 |
| A1 Sonnet, no plugin | 15 | 105/105 (100%) | 15/15 | 19s | 5.6 min | $1.20 | 38,967 | 23,959 | 1765 | 1.08% | 1061 | 3 | 0 | 0 | 4.2/3.7/3.6 | 0 |
| B1 Omi v0, Opus main | 15 | 105/105 (100%) | 15/15 | 43s | 10.0 min | $3.63 | 69,315 | 28,131 | 1832 | 0.00% | 912 | 6 | 0 | 0 | 4.3/4.7/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 16 | 109/109 (100%) | 16/16 | 22s | 5.9 min | $1.38 | 42,075 | 25,380 | 1692 | 0.00% | 668 | 2 | 0 | 0 | 4.4/4.2/4.1 | 0 |

## Track quick

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 4 | 16/16 (100%) | 4/4 | 16s | 1.1 min | $0.52 | 5,079 | 23,064 | 5 | 20.00% | 728 | 6 | 0 | 0 | 4.3/5.0/4.0 | 0 |
| A1 Sonnet, no plugin | 3 | 12/12 (100%) | 3/3 | 11s | 0.6 min | $0.15 | 2,079 | 21,888 | 3 | 0.00% | 391 | 4 | 0 | 0 | 5.0/4.3/4.3 | 0 |
| B1 Omi v0, Opus main | 3 | 12/12 (100%) | 3/3 | 14s | 0.7 min | $0.41 | 3,535 | 24,147 | 3 | 0.00% | 647 | 6 | 0 | 0 | 4.7/4.7/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 4 | 16/16 (100%) | 4/4 | 10s | 0.8 min | $0.22 | 2,339 | 22,788 | 4 | 0.00% | 358 | 2 | 0 | 0 | 5.0/4.0/4.7 | 0 |

## Track S

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 3 | 30/30 (100%) | 3/3 | 24s | 1.2 min | $0.49 | 7,867 | 24,861 | 141 | 10.64% | 1119 | 3 | 0 | 0 | 4.0/4.7/4.0 | 0 |
| A1 Sonnet, no plugin | 3 | 30/30 (100%) | 3/3 | 14s | 0.7 min | $0.18 | 3,705 | 22,509 | 104 | 0.96% | 851 | 2 | 0 | 0 | 4.7/3.7/3.7 | 0 |
| B1 Omi v0, Opus main | 3 | 30/30 (100%) | 3/3 | 23s | 1.2 min | $0.54 | 7,947 | 25,779 | 109 | 0.00% | 832 | 6 | 0 | 0 | 4.7/5.0/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 3 | 30/30 (100%) | 3/3 | 14s | 0.7 min | $0.20 | 4,361 | 24,424 | 92 | 0.00% | 728 | 2 | 0 | 0 | 4.7/4.3/4.3 | 0 |

## Track M

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 3 | 21/21 (100%) | 3/3 | 51s | 2.6 min | $0.80 | 18,037 | 28,473 | 482 | 5.60% | 1801 | 5 | 0 | 0 | 3.3/4.0/3.0 | 0 |
| A1 Sonnet, no plugin | 3 | 21/21 (100%) | 3/3 | 19s | 1.0 min | $0.21 | 6,498 | 23,959 | 279 | 0.36% | 1061 | 2 | 0 | 0 | 4.0/3.3/3.3 | 0 |
| B1 Omi v0, Opus main | 3 | 21/21 (100%) | 3/3 | 43s | 1.9 min | $0.67 | 12,553 | 28,131 | 252 | 0.00% | 1046 | 5 | 0 | 0 | 4.3/4.7/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 3 | 21/21 (100%) | 3/3 | 23s | 1.1 min | $0.26 | 7,588 | 25,396 | 254 | 0.00% | 640 | 2 | 0 | 0 | 4.3/4.0/4.0 | 0 |

## Track L

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 3 | 18/18 (100%) | 3/3 | 54s | 2.9 min | $0.89 | 20,874 | 30,182 | 701 | 5.28% | 1906 | 4 | 0 | 0 | 3.7/4.3/3.0 | 0 |
| A1 Sonnet, no plugin | 3 | 18/18 (100%) | 3/3 | 33s | 1.7 min | $0.32 | 12,547 | 26,460 | 557 | 1.97% | 1154 | 5 | 0 | 0 | 3.7/3.3/3.3 | 0 |
| B1 Omi v0, Opus main | 3 | 18/18 (100%) | 3/3 | 51s | 2.7 min | $0.90 | 18,888 | 30,193 | 624 | 0.00% | 1020 | 7 | 0 | 0 | 4.0/4.7/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 3 | 18/18 (100%) | 3/3 | 30s | 1.5 min | $0.32 | 12,046 | 26,962 | 529 | 0.00% | 788 | 2 | 0 | 0 | 4.0/4.0/3.7 | 0 |

## Track XL

| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 Opus, no plugin | 3 | 24/24 (100%) | 3/3 | 72s | 3.4 min | $0.99 | 25,079 | 30,803 | 1057 | 3.69% | 2197 | 3 | 0 | 0 | 3.3/4.7/2.7 | 0 |
| A1 Sonnet, no plugin | 3 | 24/24 (100%) | 3/3 | 31s | 1.7 min | $0.33 | 14,138 | 26,508 | 822 | 0.73% | 1237 | 3 | 0 | 0 | 3.7/3.7/3.3 | 0 |
| B1 Omi v0, Opus main | 3 | 24/24 (100%) | 3/3 | 56s | 3.5 min | $1.12 | 26,392 | 31,092 | 844 | 0.00% | 1061 | 8 | 0 | 0 | 4.0/4.3/4.0 | 0 |
| B2v2 Omi 0.0.3, Sonnet main | 3 | 24/24 (100%) | 3/3 | 34s | 1.8 min | $0.39 | 15,741 | 28,759 | 813 | 0.00% | 774 | 4 | 0 | 0 | 4.0/4.7/3.7 | 0 |

## Per run

| Run | Hidden | Visible | Typecheck | Time | Cost | Src lines | Comments | Report chars |
|---|---|---|---|---|---|---|---|---|
| A0-dotnet-L-r1 | 6/6 | yes | yes | 67s | $0.324 | 265 | 6 | 2344 |
| A0-dotnet-M-r1 | 7/7 | yes | yes | 51s | $0.273 | 187 | 0 | 1833 |
| A0-dotnet-S-r1 | 10/10 | yes | yes | 23s | $0.161 | 30 | 1 | 1119 |
| A0-dotnet-XL-r1 | 8/8 | yes | yes | 60s | $0.298 | 369 | 5 | 1788 |
| A0-dotnet-quick-r1 | 4/4 | yes | yes | 19s | $0.120 | 1 | 0 | 781 |
| A0-go-L-r1 | 6/6 | yes | yes | 54s | $0.280 | 194 | 13 | 1906 |
| A0-go-M-r1 | 7/7 | yes | yes | 56s | $0.284 | 179 | 20 | 1801 |
| A0-go-S-r1 | 10/10 | yes | yes | 26s | $0.158 | 54 | 11 | 1231 |
| A0-go-XL-r1 | 8/8 | yes | yes | 73s | $0.346 | 374 | 17 | 2238 |
| A0-go-quick-r1 | 4/4 | yes | yes | 18s | $0.142 | 2 | 1 | 802 |
| A0-rust-L-r1 | 6/6 | yes | yes | 52s | $0.287 | 242 | 18 | 1895 |
| A0-rust-M-r1 | 7/7 | yes | yes | 46s | $0.244 | 116 | 7 | 1756 |
| A0-rust-S-r1 | 10/10 | yes | yes | 24s | $0.166 | 57 | 3 | 1106 |
| A0-rust-XL-r1 | 8/8 | yes | yes | 72s | $0.349 | 314 | 17 | 2197 |
| A0-rust-quick-r1 | 4/4 | yes | yes | 15s | $0.128 | 1 | 0 | 674 |
| A0-rust-quick-r2 | 4/4 | yes | yes | 15s | $0.128 | 1 | 0 | 504 |
| A1-dotnet-L-r1 | 6/6 | yes | yes | 46s | $0.129 | 210 | 2 | 1200 |
| A1-dotnet-M-r1 | 7/7 | yes | yes | 15s | $0.065 | 75 | 0 | 1061 |
| A1-dotnet-S-r1 | 10/10 | yes | yes | 16s | $0.059 | 16 | 0 | 774 |
| A1-dotnet-XL-r1 | 8/8 | yes | yes | 31s | $0.103 | 293 | 2 | 1271 |
| A1-dotnet-quick-r1 | 4/4 | yes | yes | 14s | $0.057 | 1 | 0 | 582 |
| A1-go-L-r1 | 6/6 | yes | yes | 23s | $0.082 | 164 | 7 | 1154 |
| A1-go-M-r1 | 7/7 | yes | yes | 19s | $0.075 | 108 | 1 | 1117 |
| A1-go-S-r1 | 10/10 | yes | yes | 10s | $0.056 | 42 | 0 | 851 |
| A1-go-XL-r1 | 8/8 | yes | yes | 30s | $0.107 | 293 | 2 | 1187 |
| A1-go-quick-r1 | 4/4 | yes | yes | 10s | $0.046 | 1 | 0 | 331 |
| A1-rust-L-r1 | 6/6 | yes | yes | 33s | $0.113 | 183 | 2 | 1146 |
| A1-rust-M-r1 | 7/7 | yes | yes | 23s | $0.074 | 96 | 0 | 1021 |
| A1-rust-S-r1 | 10/10 | yes | yes | 14s | $0.061 | 46 | 1 | 908 |
| A1-rust-XL-r1 | 8/8 | yes | yes | 40s | $0.124 | 236 | 2 | 1237 |
| A1-rust-quick-r1 | 4/4 | yes | yes | 11s | $0.051 | 1 | 0 | 391 |
| B1-dotnet-L-r1 | 6/6 | yes | yes | 60s | $0.320 | 251 | 0 | 1020 |
| B1-dotnet-M-r1 | 7/7 | yes | yes | 26s | $0.173 | 50 | 0 | 912 |
| B1-dotnet-S-r1 | 10/10 | yes | yes | 23s | $0.171 | 18 | 0 | 910 |
| B1-dotnet-XL-r1 | 8/8 | yes | yes | 52s | $0.303 | 276 | 0 | 1061 |
| B1-dotnet-quick-r1 | 4/4 | yes | yes | 14s | $0.126 | 1 | 0 | 659 |
| B1-go-L-r1 | 6/6 | yes | yes | 50s | $0.287 | 160 | 0 | 1118 |
| B1-go-M-r1 | 7/7 | yes | yes | 44s | $0.256 | 100 | 0 | 1069 |
| B1-go-S-r1 | 10/10 | yes | yes | 20s | $0.157 | 45 | 0 | 832 |
| B1-go-XL-r1 | 8/8 | yes | yes | 56s | $0.312 | 305 | 0 | 1025 |
| B1-go-quick-r1 | 4/4 | yes | yes | 16s | $0.145 | 1 | 0 | 647 |
| B1-rust-L-r1 | 6/6 | yes | yes | 51s | $0.290 | 213 | 0 | 826 |
| B1-rust-M-r1 | 7/7 | yes | yes | 43s | $0.241 | 102 | 0 | 1046 |
| B1-rust-S-r1 | 10/10 | yes | yes | 29s | $0.208 | 46 | 0 | 777 |
| B1-rust-XL-r1 | 8/8 | yes | yes | 101s | $0.510 | 263 | 0 | 1283 |
| B1-rust-quick-r1 | 4/4 | yes | yes | 14s | $0.135 | 1 | 0 | 410 |
| B2v2-dotnet-L-r1 | 6/6 | yes | yes | 31s | $0.114 | 189 | 0 | 697 |
| B2v2-dotnet-M-r1 | 7/7 | yes | yes | 25s | $0.085 | 53 | 0 | 619 |
| B2v2-dotnet-S-r1 | 10/10 | yes | yes | 12s | $0.061 | 20 | 0 | 848 |
| B2v2-dotnet-XL-r1 | 8/8 | yes | yes | 32s | $0.118 | 269 | 0 | 988 |
| B2v2-dotnet-quick-r1 | 4/4 | yes | yes | 18s | $0.069 | 1 | 0 | 460 |
| B2v2-go-L-r1 | 6/6 | yes | yes | 26s | $0.099 | 165 | 0 | 788 |
| B2v2-go-M-r1 | 7/7 | yes | yes | 23s | $0.092 | 108 | 0 | 702 |
| B2v2-go-S-r1 | 10/10 | yes | yes | 14s | $0.068 | 32 | 0 | 599 |
| B2v2-go-XL-r1 | 8/8 | yes | yes | 34s | $0.123 | 308 | 0 | 774 |
| B2v2-go-quick-r1 | 4/4 | yes | yes | 11s | $0.049 | 1 | 0 | 335 |
| B2v2-rust-L-r1 | 6/6 | yes | yes | 30s | $0.105 | 175 | 0 | 1190 |
| B2v2-rust-M-r1 | 7/7 | yes | yes | 21s | $0.079 | 93 | 0 | 640 |
| B2v2-rust-S-r1 | 10/10 | yes | yes | 15s | $0.074 | 40 | 0 | 728 |
| B2v2-rust-XL-r1 | 8/8 | yes | yes | 43s | $0.146 | 236 | 0 | 387 |
| B2v2-rust-quick-r1 | 4/4 | yes | yes | 9s | $0.051 | 1 | 0 | 348 |
| B2v2-rust-quick-r2 | 4/4 | yes | yes | 8s | $0.051 | 1 | 0 | 369 |

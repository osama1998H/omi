---
name: estimate
description: Forecast how long a task will take in agent time (minutes of agent work including review and fixes), from this project's own timing history or Omi's defaults. Use when planning a feature, when the user asks how long something will take, or in the roadmap step.
---

Run `node "${CLAUDE_PLUGIN_ROOT}/hooks/estimate.mjs" --mode <quick|full> --size <quick|S|M|L|XL> --units <n> --depth <d> --strategy <single|parallel> --review <yes|no> --qa <yes|no>` from the project root.

- `units`: how many units the roadmap has. `depth`: the longest chain of units that must run one after another (parallel units count once).
- `--strategy`: `parallel` if builders run units at the same time, `single` if the main agent builds them in order. `--review` and `--qa`: whether those steps will run, from the Gate rules in `omi:roadmap`.
- In plan mode add `--print-only`, so nothing is written; the roadmap's build step runs it again without the flag.
- Calibration from outcomes happens automatically: the actual time of finished work is recorded and later estimates use it. Do not record anything by hand.
- Show the one line it prints, as is. Do not pad it with human-time equivalents.
- After the work, say the actual time next to the estimate in the final report, so the user sees the error.

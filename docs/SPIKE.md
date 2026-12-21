# Spike results (2026-12-21)

| Check | Result | Cost |
|---|---|---|
| Isolated headless run | Pass. No user plugins or MCP servers load; only built-ins. `modelUsage`, duration, turns and Claude Code version are all present. | $0.002 |
| Parallel subagents | Pass. 3 Haiku agents started in the same second; 16 s wall time, against about 30 s run one by one. | $0.05 |
| cua-driver from a headless run | Pass, on the 3rd try. Haiku launched a throwaway driver-owned Chromium (`isolated_new`), opened the local page, clicked the button and confirmed the result: 8 calls, 19 s. No user consent was needed and the user's profile was not touched. Attaching to the user's own Chrome needs a launch grant, and `file://` URLs are refused, so a local http server is needed. | $0.02 total |

## What the runner and plugin must handle

- **Several `result` events per run.** A headless run emits one `result` event per resume after a background subagent finishes. The runner measures wall time itself and reads cost from the last `result`.
- **Subagents run in the background.** This happens even when the main session sends each `Agent` call in its own message, so the parallel metric is overlapping subagent start and end times, not "calls per message".
- **Allowlist patterns.** A pattern like `Bash(echo *)` does not match compound commands (`;`, `$( )`). The benchmark allowlists must be broad inside the temp fixture dir.
- **QA browser.** Use a driver-owned isolated browser and serve fixtures over http on localhost. Never attach to the user's own profile.

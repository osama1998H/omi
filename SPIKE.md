# Spike results (2026-12-21)

| Check | Result | Cost |
|---|---|---|
| Isolated headless run | Pass. No user plugins or MCP servers load; only built-ins. `modelUsage`, duration, turns and Claude Code version are all present. | $0.002 |
| Parallel subagents | Pass. 3 Haiku agents started in the same second; 16 s wall time, against about 30 s run one by one. | $0.05 |
| cua-driver from a headless run | Partial. Haiku called the cua-driver tools (6 calls, 17 s), but was blocked by Chrome's profile picker and `browser_consent_required`. This needs a one-time grant from the user. | $0.007 |

## What the runner and plugin must handle

- **Several `result` events per run.** A headless run emits one `result` event per resume after a background subagent finishes. The runner measures wall time itself and reads cost from the last `result`.
- **Subagents run in the background.** This happens even when the main session sends each `Agent` call in its own message, so the parallel metric is overlapping subagent start and end times, not "calls per message".
- **Allowlist patterns.** A pattern like `Bash(echo *)` does not match compound commands (`;`, `$( )`). The benchmark allowlists must be broad inside the temp fixture dir.
- **QA browser.** QA needs a dedicated Chrome profile with cua-driver browser consent granted once. `/omi:setup` should guide the user through this. Omi never grants it itself.

---
name: sweep
description: Find and remove dead code across the whole repository with each language's own detectors plus a check for framework-only references, and keep a ledger instead of code comments. Use for /omi:sweep, "remove dead code", "find unused code", or a periodic cleanup.
---

1. Run `node "${CLAUDE_PLUGIN_ROOT}/hooks/toolchain.mjs"` to get the project's languages and dead-code commands. Offer to install any missing detector once; skip it if the user declines.
2. Run every installed detector. Dispatch one `omi:scout` per language in one message when there are several.
3. For each candidate, check references the detectors cannot see: routes, dependency injection, reflection, templates, config, entry points, public API exports, tests that are the only user. Use `omi:scout` for the searches.
4. Write `.omi/deadcode.md`, one row per candidate: `path:symbol`, detector, verdict (`dead`, `unclear`, `false-positive`), reason, first-seen date, sweeps-seen count (carry it over from the previous ledger).
   - `dead`: delete it now, with its imports, tests and config.
   - `unclear`: rename or fix it so its use is obvious, or ask the user.
   - `false-positive`: add `path:symbol` to `.omi/deadcode-allow` so later sweeps skip it.
   - An `unclear` entry seen in two sweeps is deleted in this sweep.
5. Run the tests and type check after deleting. Restore anything whose removal breaks them and mark it `false-positive` with the reason.
6. Report: how many removed, how many lines gone, what is left unclear.

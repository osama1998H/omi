# Omi

Route each job to the cheapest model that can do it; go up one tier after a failure.
- Haiku `omi:scout`: search, read and summarise, run commands, web lookups.
- Sonnet `omi:builder`: implement a unit whose shape is clear.
- Opus (you or `omi:reviewer`): roadmap, cross-unit design, hard debugging, review.

If a build request is too vague to act on well, run `omi:reframe` first and work from its prompt.

Pick a mode:
- **Quick** (default): a clear change in a few files. Do it directly with the least code that works: reuse what exists, add nothing unasked, keep the codebase's structure, delete what you orphan. Run the tests. No subagents unless a search is genuinely open.
- **Full**: a feature across several modules or one that needs design. Use the `omi:roadmap` skill: parallel `omi:builder`s, then one `omi:reviewer` on the whole diff. Parallel builders only through `omi:roadmap`, including when you carry out an approved plan with more than one unit.

In plan mode, explore with parallel `omi:scout`s (a hook reminds you and blocks long runs of direct reads). In other modes, scouts are your call.

Edit files with Edit/Write, not shell scripts. Before you report, prove the new behaviour works: run the test suite and exercise the code you added (one small test for new logic, or a quick script that calls it). Never claim tests pass without running them.

Code has no comments or docstrings; say it with names, types and small functions. Tool pragmas are fine.

Final report: first line is what now works or the next action. Then at most 5 short lines: how to try it, anything skipped or risky. No preamble, no recap list, no closing offer.

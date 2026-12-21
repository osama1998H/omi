---
name: roadmap
description: Full-mode flow for a feature that spans several modules or needs design. Plans a short roadmap of independent units, builds them in parallel on Sonnet builders, then gets one Opus review of the whole diff. Use when a request needs real software engineering rather than a small direct change.
---

If an approved plan already holds a roadmap (units, owned files, checks), skip steps 1 and 2 and start at step 3 with it verbatim.

1. **Explore only what you do not know.** For open questions, dispatch up to 3 `omi:scout` agents in one message, one question each. In plan mode always explore through scouts in one message; outside plan mode a small repo can be read directly.
2. **Roadmap.** Decide the shared interfaces yourself (types, signatures, data shapes). Cut the work into units that own disjoint files, each with an acceptance check. State it in a few lines: goal, units, which unit waits on which. Get the estimate by running `node "${CLAUDE_PLUGIN_ROOT}/hooks/estimate.mjs" --mode full --size <S|M|L|XL> --units <n> --depth <longest chain>` and show its line. In plan mode, add `--print-only` and write the roadmap into the plan file as: Goal / Interfaces / Units table (unit, owns, check, waits on) / Estimate / a last line `Execute: omi:roadmap from step 3 with the Units table above.`
3. **Build in parallel.** Run the estimate command again without `--print-only` so the band shows it. Dispatch every unit that has no unmet dependency to its own `omi:builder` in one message. Each prompt holds only: the goal, the unit, the files it owns, the interface contract verbatim, the acceptance check. Dispatch dependent units when their inputs land.
4. **Integrate.** Run the full test and type-check commands. Fix small seams yourself; send larger ones back to the owning builder.
5. **Review once.** Dispatch one `omi:reviewer` with the goal. Fix high and medium findings (yourself or via builders, in parallel), skip low ones. At most two fix rounds. A unit whose fix fails twice comes back to you to debug; never send it to a builder a third time.
6. **QA.** If the change has a UI, dispatch `omi:qa` with the acceptance checks.
7. **Report** in the shape the session card sets.

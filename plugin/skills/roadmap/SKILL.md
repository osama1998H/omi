---
name: roadmap
description: Flow for a change that spans several modules or needs design. Plans a short roadmap of units, picks single or parallel build, builds, then reviews and QAs when the gates say so. Use when a request needs real software engineering rather than a small direct change.
---

If an approved plan already holds a roadmap (units, owned files, checks, Strategy, Review, QA), skip steps 1 and 2 and start at step 3 with it verbatim.

Gate rules:
- Review = yes if any: >150 changed lines, >5 files, more than one module, or a path touching auth/security/crypto/payments/permissions/migrations/schema/CI/infra/public API. Otherwise no.
- QA = yes if any changed file is UI: .tsx .jsx .vue .svelte .html .css .scss .swift .xaml .dart, Android res/, or templates.
- Strategy = parallel only when >=2 units own disjoint files and each is >= ~1 builder-run of work; else single (main agent builds units in dependency order, no builders).

Unstuck rule: dispatch an omi:scout web-research question, with the exact error text, tool/library versions and what was already tried, when: (1) Stuck: the same command or test fails twice with the same error, a fix attempt fails twice, or two approaches both failed (a hook says so). (2) Unclear or past model knowledge: a library, API, CLI flag, error message or version you cannot vouch for. Search before guessing. Builders have no Agent tool, so a stuck builder stops and replies `stuck: <error> | tried: <...> | versions: <...>`; the main agent sends that line to a scout, then gives the fix back to the builder or applies it itself.

1. **Explore only what you do not know.** For open questions, dispatch up to 3 `omi:scout` agents in one message, one question each. In plan mode always explore through scouts in one message; outside plan mode a small repo can be read directly.
2. **Roadmap.** Decide the shared interfaces yourself (types, signatures, data shapes). Cut the work into units that own disjoint files, each with an acceptance check. State it in a few lines: goal, units, which unit waits on which. Pick Strategy, Review and QA from the Gate rules. Get the estimate by running `node "${CLAUDE_PLUGIN_ROOT}/hooks/estimate.mjs" --mode full --size <S|M|L|XL> --units <n> --depth <longest chain> --strategy single|parallel --review yes|no --qa yes|no` and show its line. In plan mode, add `--print-only` and write the roadmap into the plan file as: Goal / Interfaces / Units table (unit, owns, check, waits on) / Estimate / `Strategy:` / `Review:` / `QA:` / a last line `Execute: omi:roadmap from step 3 with the Units table above.`
3. **Build.** Run the estimate command again without `--print-only` so the band shows it. If Strategy is `parallel`: dispatch every unit that has no unmet dependency to its own `omi:builder` in one message; each prompt holds only the goal, the unit, the files it owns, the interface contract verbatim, the acceptance check; dispatch dependent units when their inputs land. If `single`: build the units yourself in dependency order, no builders.
4. **Integrate.** Run the full test and type-check commands. Fix small seams yourself; send larger ones back to the owning builder.
5. **Review once, only if the plan says Review: yes.** Dispatch one `omi:reviewer` with the goal. Fix high and medium findings (yourself or via builders, in parallel), skip low ones. At most two fix rounds. If a fix fails twice, dispatch a web-research `omi:scout` (Unstuck rule) before debugging it yourself; never send it to a builder a third time.
6. **QA, only if the plan says QA: yes.** Dispatch `omi:qa` with the acceptance checks.
7. **Report** in the shape the session card sets.

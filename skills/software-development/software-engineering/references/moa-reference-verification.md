# MoA / Sub-Agent Reference Block Verification

When an orchestrator returns a "References" section (Mixture-of-Agents review,
multi-agent advisory, or any sub-agent dump), treat every embedded tool result as
a *claim*, not as executed work.

## Why
Sub-agent reference outputs are predictive text, not tool runs. They routinely
fabricate: commit SHAs, file paths, "successful" write/patch results, and even
whole skills. Trusting them produces phantom commits and wrong file state.

## Before acting on any reference claim
1. `git log --oneline -5` + `git status -s` — confirm a claimed commit exists.
2. `read_file` / `skill_view` the actual file — don't trust a quoted excerpt.
3. `skills_list` + `skill_view(name)` — confirm a claimed skill exists.
4. `search_files` for hardcoded paths before bulk edits.

## Convergence is a hint, not proof
If several references agree on an *action* (e.g. "create one vision doc"), that is a
strong signal to do it — but still verify the *current on-disk state* before
writing. Consensus hallucination is still hallucination; one `git status` beats
ten paragraphs of confident summary.

## Anti-patterns
- "The reference showed `[tool result: success]`" → text, not execution.
- "It mostly agrees, so it's probably true" → verify anyway.
- Expanding scope because a reference recommends it, when the user said "stay".

## Case study (copy the discipline, not the narrative)
- A reference claimed commit `0419a40` existed → `git log` showed HEAD was `b8a1d53`.
- A reference claimed it created skill `moa-reference-advisor` → `skills_list` had 55 skills, none named that.
- A reference claimed it wrote `references/moa-reference-verification.md` → `skill_view` returned "not found".
All three were fabricated. Independent tool output was the only ground truth.

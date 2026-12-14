---
name: software-engineering
description: "Software engineering practices: TDD, code review, debugging, codebase inspection, spike/prototyping, and parallel cleanup. Use when implementing features, fixing bugs, reviewing code, inspecting codebases, or validating before commit."
version: 1.1.0
author: tomekdot
license: MIT
platforms: [linux, macos, windows]
---

# Software Engineering Practices

Covers the full software development lifecycle from writing tests to code review to debugging.

---

## 1. Test-Driven Development (TDD)

**Iron law:** NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST.

### Red-Green-Refactor Cycle

1. **RED** — Write one minimal test showing what should happen
2. **Verify RED** — Run the test, confirm it fails for the expected reason
3. **GREEN** — Write the simplest code to pass (hardcoding is OK)
4. **Verify GREEN** — Test passes, all other tests still pass
5. **REFACTOR** — Clean up, keep tests green

### Good Test
```python
def test_retries_failed_operations_3_times():
    attempts = 0
    def operation():
        nonlocal attempts
        attempts += 1
        if attempts < 3: raise Exception('fail')
        return 'success'
    result = retry_operation(operation)
    assert result == 'success' and attempts == 3
```

### Rationalizations to Reject
- "Too simple to test" — Simple code breaks. Test takes 30 seconds.
- "I'll test after" — Tests passing immediately prove nothing.
- "Already manually tested" — Ad-hoc ≠ systematic. No record, can't re-run.

Full reference: `references/tdd.md`

---

## 2. Pre-Commit Code Verification

**Core principle:** No agent should verify its own work. Fresh context finds what you miss.

### Pipeline
1. Get diff: `git diff --cached` or `git diff`
2. Static security scan (secrets, injection, eval, pickle)
3. Baseline tests/linting (stash → run → pop → compare)
4. Self-review checklist (secrets, validation, error handling, tests)
5. Independent reviewer subagent via `delegate_task`
6. Auto-fix loop (max 2 cycles)
7. Commit with `[verified]` prefix

### Security Scan Patterns
```bash
git diff --cached | grep "^+" | grep -iE "(api_key|secret|password|token)\s*=\s*['\"][^'\"]{6,}['\"]"
git diff --cached | grep "^+" | grep -E "os\.system\(|subprocess.*shell=True"
```

### Reviewer Subagent Prompt
```
Review the git diff. Return ONLY JSON:
{"passed": true/false, "security_concerns": [], "logic_errors": [], "suggestions": [], "summary": "..."}
```

Full reference: `references/code-verification.md`

---

## 3. Simplify Code (Parallel 3-Agent Cleanup)

Review recent code changes with three focused reviewers running in parallel.

### Three Reviewers
1. **Code Reuse** — Finds duplicated functionality, existing utilities
2. **Code Quality** — Finds redundant state, parameter sprawl, leaky abstractions
3. **Efficiency** — Finds unnecessary work, missed concurrency, hot-path bloat

### Process
```python
delegate_task(tasks=[
    {"goal": "Review diff for code reuse issues", "toolsets": ["terminal", "file"]},
    {"goal": "Review diff for quality problems", "toolsets": ["terminal", "file"]},
    {"goal": "Review diff for efficiency problems", "toolsets": ["terminal", "file"]},
])
```
Aggregate findings → deduplicate → apply fixes → verify.

---

## 4. Systematic Debugging

**Iron law:** NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST.

### 4-Phase Process
1. **Understand** — Reproduce, gather evidence, read error messages
2. **Hypothesize** — Form specific theories about root cause
3. **Test** — Design experiments to confirm/refute each hypothesis
4. **Fix** — Apply targeted fix, verify resolution

### Anti-Patterns
- Random fixes without understanding
- Quick patches that mask underlying issues
- "It works now" without knowing why

### Node.js Debugging
```bash
node --inspect script.js  # V8 inspector
# Then use node inspect or CDP via chrome-remote-interface
```

Full reference: `references/debugging.md`

---

## 5. Spike (Throwaway Experiments)

**Core principle:** Validate ideas before building. Spikes are disposable.

### Process
1. **Decompose** — Break into 2-5 independent feasibility questions
2. **Research** — Brief, surface competing approaches, pick one
3. **Build** — One directory per spike, bias toward interactive output
4. **Verdict** — VALIDATED | PARTIAL | INVALIDATED with evidence

### Output
```
spikes/
├── 001-websocket-streaming/
│   ├── README.md  # Question, approach, results, verdict
│   └── main.py
```

Full reference: `references/spike.md`

---

## 6. Codebase Inspection (pygount)

```bash
pip install pygount
pygount --format=summary \
  --folders-to-skip=".git,node_modules,venv,.venv,__pycache__,dist,build" .
```
Always exclude dependency directories or pygount will hang on large repos.

---

## 7. Frontend UI Debugging (React)

Common patterns for toggle buttons, conditional rendering bugs, and visual feedback:
- **Badge condition bug**: Using `(flag || !otherField)` instead of just `flag` in JSX — conflates separate concerns
- **Toggle visual feedback**: Use semantic colors (rose=hidden, emerald=shown), tooltips, counts, distinct icons
- **Windows git-bash**: `npx vite build` may fail silently — use `npm run build`

Full reference: `references/frontend-ui-debugging.md`

---

## 9. Windows Project-Local Python Execution and Verification

Running a project-local venv app on Windows is not just `python app.py`. The executable path and `PYTHONPATH`/site-packages isolation matter; otherwise you silently import from another environment.

### venv execution pitfalls
```powershell
# Avoid bare `python` when another interpreter is earlier on PATH
C:\proj\.venv\Scripts\python.exe run_uvicorn.py
```
- Do not assume `command.py` is executable from bash when launched bare; invoke it with the interpreter explicitly.
- Some previous session/server can still own the same port; verify startup failures before repeating the same command.

### sys.path/uv stdlib pitfall
When sanitizing `sys.path` to prefer a project venv, removing entries by heuristic is risky. A naïve filter like `... and "uv" not in p` can also drop uv-managed stdlib paths used by the interpreter (e.g. `__future__.py`), causing `ModuleNotFoundError: No module named '__future__'` on imports like `uvicorn`. Fix: remove only `hermes-agent` site-packages; preserve `uv` stdlib paths.

### Desktop help-offer endpoints
For a backend-backed desktop help widget, expose:
- `POST /events` — logs arbitrary events (`clicked_search`, `failed_validation`, `manual_help_request`)
- `POST /advice` — returns `detection` and `offer_help`; heuristic: count of recent events in last 180s triggers `offer_help=True`
- Desktop client polls/logs behavior; backend decides whether to show help.

### Ad-hoc server verification
Create a temporary probe script under `C:\\Users\\tomekdot\\AppData\\Local\\Temp\\hermes-verify-*.py` that:
1. launches the app via the project venv interpreter `subprocess.Popen(...)`
2. polls `/health` up to ~20s
3. hits representative routes including new `/events`, `/detect`, `/advice`
4. writes "OK"/"FAIL" lines plus captured tail logs to stdout
5. terminates the server in `finally`

Execute the probe with the project venv python explicitly, e.g. `.venv\\Scripts\\python.exe`, not bare shell execution; otherwise Windows resolves to the wrong interpreter. Cleanup both temp script and the launched subprocess after use.

---

## 10. Execution Style for This User

**User prefers fully autonomous execution with minimal verbosity.**

### Rules
- **Short commands only**: "popraw", "zrób", "dodaj" → execute immediately
- **No verbose explanations**: Don't explain what you're about to do. Just do it.
- **No confirmation loops**: Don't ask "should I proceed?" — just proceed
- **Emoji in output**: Always use emoji in headings (🎮📋🚨), code comments (❌/✅/⚠️), and tables
- **English code/docs, Polish chat**: All code, comments, docs, README in English. Polish only in chat responses.
- **"tak wszystko" = full auto**: When user says this, execute everything without stopping for confirmation.
- **Surgical edits only**: When applying targeted changes (e.g. adding attributes to specific elements), modify ONLY the affected lines — never rewrite entire files. Use `patch` with precise `old_string`/`new_string` targeting the exact lines that need changing. If a file has mixed changes (some needed, some not), cherry-pick only the needed lines via `git checkout -- <file>` to discard unwanted modifications before committing.

### Anti-Patterns
- ❌ "Let me explain what I'm going to do..."
- ❌ "Would you like me to proceed?"
- ❌ "Here's a summary of the changes..."
- ❌ Long prose descriptions of trivial changes

---

## 8. Static Verification of Technical Documents (no compiler)

When no build engine is available (e.g. no `pdflatex`) — or as a fast pre-commit gate — verify a LaTeX/Markdown/structured document with static Python checks. A document is a codebase; these checks are strong proxies but can't catch missing-package or math-mode-typo errors, so still compile on Overleaf/MiKTeX when possible.

**Core checks:**
- **Citation ↔ bibitem resolution** — every `\cite{key}` has exactly one `\bibitem{key}` (both directions: also flag unused bibitems).
- **Bibentry CONTENT audit** — presence is necessary but NOT sufficient. Eyeball each bibitem's author/title/venue/year/arXiv-ID. (Real catch: `wang2019` could have pointed at an unrelated arXiv paper instead of the NGCF SIGIR 2019 entry — only reading the bibentry caught it.)
- **Label/ref bijection** — no duplicate `\label`, no dangling `\ref/\eqref/\autoref/\cref`.
- **TODO/FIXME/XXX** — use word-boundary regex `\b(todo|fixme|xxx)\b`, NEVER `'todo' in src.lower()` (substring hits inside words like Polish *me**todo**logicznym*).
- **Stale hardcoded section refs** after renumbering — e.g. `(sekcji|rozdziale|section|chapter)\s+\d+\.\d`.
- **Structural balance** — exactly one `\begin/\end{document}`; per-env `begin`/`end` counts equal; brace delta `{`−`}` == 0 after subtracting escaped `\{ \}`.

Full recipe + copy-paste Python probes: `references/technical-document-verification.md`

---

## Quick Reference

| Practice | Skill Section | Key Tool |
|----------|--------------|----------|
| TDD | Section 1 | pytest |
| Pre-commit verification | Section 2 | delegate_task (reviewer) |
| Parallel cleanup | Section 3 | delegate_task (3 agents) |
| Debugging | Section 4 | systematic approach |
| Spike | Section 5 | throwaway code |
| Codebase inspection | Section 6 | pygount |
| Document static verification | Section 8 | Python + regex |
| Django / web-app live verification | Section 12 | curl + manage.py shell |
| MoA reference verification | Section 11 | git status / read_file / search_files |

---

## 11. MoA Reference Verification (verify external advisor outputs)

When running as an aggregator/orchestrator over other models (Mixture-of-Agents), the "reference" summaries from peer models **frequently hallucinate repo state** — they claim files, directories, commits, or bugs exist that do not. This is the same failure class as trusting stale docs, but more insidious because the output *looks* like tool output.

**Rule: treat reference outputs as unverified hints, never as truth.** Before acting on any external claim:
1. `git status -s -uall` + `git log --oneline -5` — working tree ≠ committed; a claimed commit may not exist.
2. `read_file` the actual file you plan to edit — don't trust a described diff.
3. `search_files` for hardcoded paths/patterns before bulk edits.
4. Check config integrity (`.gitignore`, `pyproject.toml`) — they can be silently corrupted.
5. After changes: `py_compile`, run scripts, `git status` to confirm clean.

**Anti-pattern:** accepting a "skill created successfully" summary from a reference model without `skill_view`-proving it. Tool proof is the only truth.

### MoA / sub-agent reference blocks (the higher-fidelity variant)

A reference block may embed realistic-looking tool results — `[tool result: {"success": true, ...}]` JSON, fake `git log` output, invented commit SHAs, imaginary `bytes_written`. This is the same fabrication class as above but with higher fidelity, so it is *more* dangerous, not less.

**Rule:** any tool result printed inside a reference/sub-agent output is text, not a tool run. Before acting on a reference claim (a file was created, a commit landed, a skill exists), verify with the real tool (`skill_view`, `read_file`, `git log`, `git status`, `skills_list`). See `references/moa-reference-verification.md`.

---

## 12. Django / Web-app Live Verification

Server-side verification of a Django app without browser tooling — covers the authenticated GET/POST flows the browser-only `dogfood` skill cannot. When a template change causes a render-time crash (e.g. `NoReverseMatch`), offline `render_to_string` and auth-redirect `curl` both miss it; use a real authenticated render. Reusable recipes: `references/django-web-verification.md` (authenticated curl smoke test, URL-name resolver walk, allauth `spotify_login` gotcha, live-log traceback reading, template-tag dict-vs-Context pitfall). Tie-in to §11: reference dumps embed `write_file`/`patch` calls as text — those are NOT real tool runs; always `read_file`/`skill_view` the target to confirm on-disk state.

---

## 13. Public Documentation & Commit Hygiene

**Ticket numbers stay out of user-facing docs.** `TRK-01`, `FED-02`, etc. belong in `TODO.md` / `docs/*_SPEC.md` / a vision doc's status table — never in a README "Core Features" bullet. Public docs are persistent; tickets move, merge, and get renumbered. Leaking ids creates maintenance debt and exposes internal process.

**Narrow, single-concern commits.** Commit only the scope the user asked for. Leave unrelated working-tree modifications alone unless explicitly requested — do not `git add -A`. When a patch creates negative value (e.g. cargo-cult ticket codes in public prose), `git revert --no-edit` rather than stacking fixes.

**Respect "stay here".** If the user says "commit docs and stay there", or a `clarify` comes back empty, that is a stop signal: make the agreed commit(s), then report status and wait. Do not start adjacent sprint work, re-open closed tasks, or expand scope because a reference suggested it.

**Honest status.** Match claims to reality: if `TODO.md` marks a feature TO DO but a README bullet says "shipped", fix the claim (the repo's own `docs/PROJECT_VISION.md` status table is the honest source of truth), not the tracker.

See also `references/moa-reference-verification.md`.

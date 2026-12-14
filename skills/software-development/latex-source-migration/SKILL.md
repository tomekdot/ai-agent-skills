---
name: latex-source-migration
description: "Move LaTeX .tex sources from repo root into a subdirectory (draft/, src/, tex/) without breaking compilation, figure paths, or build scripts. Covers the dual-path \\graphicspath trick for scripts that os.chdir to root, script-path audits, and git safety on dirty trees."
version: 1.0.0
author: tomekdot
license: MIT
platforms: [linux, macos, windows]
---

# LaTeX Source Migration to a Subdirectory

Move `.tex` sources from repo root into a subdirectory (e.g. `draft/`, `src/`, `tex/`) without breaking compilation, figure paths, or build scripts.

## When to use
- User wants to tidy the root by moving `.tex` files into a folder.
- Thesis / paper sources live in root alongside Python build scripts.

## Sequence

1. **Audit before moving**
   - Repo-wide grep for `\includegraphics{`, `\input{`, `\include{`, `\bibliography{`, `\addbibresource{` to catch all relative paths.
   - Find build scripts that `os.chdir`, `__file__`, or `sys.path` manipulate — these often hardcode root.
   - Check `.gitignore` integrity; a corrupted one (missing `*.csv`/`*.ipynb`/`*.png`) leaks large files on `git add -A`.

2. **Move**
   - `git mv` tracked `.tex` (preserves history).
   - plain `mv` for untracked/generated files (e.g. `main-draft.tex`).

3. **Fix figure paths (robust) — KEY STEP**
   - If a build script `os.chdir`s to root before `pdflatex`, `\includegraphics` resolves relative to **ROOT**, not the `.tex` file's folder.
   - Use: `\graphicspath{{figures/}{../figures/}}` in the preamble, and keep **bare filenames** in `\includegraphics{screenshot3.1.png}`.
   - `figures/` wins when cwd=root; `../figures/` wins when cwd=`draft/`. Works in both contexts.
   - Audit EVERY moved `.tex`, including `\input`'d files (`ch3-narrative.tex`) — they have their own `\includegraphics` that the preamble `\graphicspath` does not fully cover across cwd changes.

4. **Audit scripts repo-wide**
   - After patching path constants, grep to ensure no remaining root-hardcoded `.tex` paths outside intended dirs.
   - `py_compile` only catches syntax — run the actual build script (`python scripts/assemble_draft.py`) and confirm exit 0.

5. **Git safety with dirty trees**
   - Use `git add <explicit paths>` (NOT `git add -A`) to avoid staging untracked CSV/notebooks/PNG.

## Pitfalls
- Single `\graphicspath{{../figures/}}` breaks if someone later compiles from `draft/` — use the dual-path form.
- `\graphicspath` in `main.tex` does NOT apply to files `\input` from other dirs unless they share cwd — fix each file's own `\includegraphics`.
- If a script emits a `.pre-assembly` backup, ensure `*.pre-*` gitignores it.
- Build script `os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))` → cwd is repo root, not the `.tex` folder.

## Verification
- `py_compile` all patched scripts.
- Run the assembly/build script; confirm exit 0 and expected output lines.
- `git status` clean before commit; `git ls-files figures/` confirms PNGs tracked if expected.

See `references/latex-path-migration.md` for the canonical `os.chdir` + `\graphicspath` case study.

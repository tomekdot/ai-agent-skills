# LaTeX Path Migration — Reference Case

Session: 2025-07-11 — context-aware-music-recommendation-system (KUL thesis)

## Problem
Moved `main.tex` + `ch3-narrative.tex` from root → `draft/`. Compilation broke because:
- `scripts/assemble_draft.py` runs `os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))` → cwd = repo root.
- `\includegraphics{figures/x.png}` in `draft/main.tex` resolved relative to ROOT.
- A naive `\graphicspath{{../figures/}}` would work for cwd=root but NOT for cwd=draft.

## Robust fix
```latex
\usepackage{graphicx}
\graphicspath{{figures/}{../figures/}}
```
Body:
```latex
\includegraphics[width=\textwidth]{screenshot3.1.png}
```
- cwd=root → finds `root/figures/screenshot3.1.png` (first path wins).
- cwd=draft/ → `figures/` misses, `../figures/` finds `root/figures/screenshot3.1.png`.

## Checklist for future migrations
1. Grep ALL `.tex` for `\includegraphics{` before & after move.
2. Grep for `\input{` / `\include{` to find orphan files needing path updates.
3. Verify script `os.chdir` targets — do not assume cwd == `.tex` location.
4. Run the actual build script post-migration, not just `py_compile`.

## Traps
| Trap | Symptom | Fix |
|------|---------|-----|
| Single `\graphicspath{{../figures/}}` | breaks when compiling from `draft/` | dual-path `{{figures/}{../figures/}}` |
| `\includegraphics` still has `../figures/` | bad sub-path after move | strip to bare filename |
| Script lacks `os.chdir` | aux/pdf land in wrong dir | point `os.chdir` at repo root |
| Corrupted `.gitignore` | `git add -A` leaks PNG/CSV/ipynb | restore `*.csv/*.ipynb/*.png` + `!figures/*.png` + `*.pre-*` |

---
name: jupyter-notebook-dev
description: "Jupyter notebook development in VS Code — Pylance configuration, Colab-to-local migration, ipywidgets, kernel setup, and diagnostic suppression. Use when working with .ipynb files in VS Code, migrating Colab notebooks to local, or configuring Pylance for notebook environments."
version: 1.0.0
author: tomekdot
license: MIT
platforms: [windows, linux, macos]
---

# Jupyter Notebook Development in VS Code

Covers: Pylance configuration, Colab-to-local migration, ipywidgets compatibility, kernel setup, and diagnostic suppression.

---

## 1. Pylance Configuration for Notebooks

### The Problem
When opening Jupyter notebooks in VS Code, Pylance flags imports that aren't installed in the active Python environment — even if they exist in the notebook's runtime kernel. This is especially common with:
- `google.colab` (Colab-only, cannot be installed locally)
- ML/data science packages (`pandas`, `numpy`, `sklearn`, `efficient_apriori`, etc.)
- Notebook-specific packages (`ipywidgets`, `IPython`)

### Solution A: `# type: ignore` (works everywhere — VS Code AND Colab)
Add `# type: ignore` after imports that Pylance cannot resolve:
```python
import pandas as pd  # type: ignore
from google.colab import drive  # type: ignore
```
This is the **preferred** approach — it works in both VS Code and Colab without any IDE config.

### Solution B: `.vscode/settings.json` (VS Code local ONLY — NOT for Colab)
⚠️ **This file only works in local VS Code. It has NO effect in Google Colab.**
User explicitly confirmed: `.vscode/settings.json` is purely local developer config.

Create this file in the project root to suppress false-positive diagnostics:
```json
{
    "python.analysis.diagnosticSeverityOverrides": {
        "reportMissingImports": "none",
        "reportMissingModuleSource": "none",
        "reportUndefinedVariable": "none"
    },
    "python.analysis.typeCheckingMode": "off",
    "jupyter.notebookFileRoot": "${workspaceFolder}"
}
```

> **Note:** Add `.vscode/` to `.gitignore` — it's local-only config, not project config. Never commit it to shared repos.

---

## 2. Colab-to-Local Migration Pattern

### The Problem
Notebooks authored in Google Colab contain Colab-specific code that doesn't work locally:
- `from google.colab import drive` — crashes outside Colab
- `drive.mount('/content/drive')` — crashes outside Colab
- Hardcoded Google Drive paths
- `!pip install` instead of `%pip install`

### Safe Import Pattern
Replace direct Colab imports with `try/except`:
```python
import os

try:
    from google.colab import drive  # type: ignore
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

if IN_COLAB:
    drive.mount('/content/drive', force_remount=True)
    DATA_PATH = '/content/drive/MyDrive/path/to/data.csv'
else:
    DATA_PATH = os.path.join(os.getcwd(), 'data.csv')

if os.path.exists(DATA_PATH):
    df = pd.read_csv(DATA_PATH)
else:
    print(f"❌ File not found: {DATA_PATH}")
```

### Demo Fallback Pattern
When the real dataset is missing, provide minimal demo data so the notebook still runs:
```python
if not os.path.exists(DATA_PATH):
    print("⚠️ Loading demo data...")
    df = pd.DataFrame({
        'col1': ['A', 'B', 'C'],
        'col2': [1, 2, 3]
    })
```

---

## 3. `%pip` vs `!pip` in Notebooks

### Rule
Always use `%pip` (magic command) instead of `!pip` (shell escape):
- `%pip install package` — installs into the notebook's runtime kernel
- `!pip install package` — may install into a different Python environment

VS Code's Jupyter extension warns about `!pip`. Replace all instances:
```python
# ❌ Bad
!pip install efficient-apriori -q

# ✅ Good
%pip install efficient-apriori -q
```

---

## 4. Project Structure for Multi-Environment Notebooks

When a project needs to run in both Colab and VS Code:

```
project/
├── .vscode/
│   └── settings.json          # Pylance config
├── notebooks/
│   ├── project_colab.ipynb     # Colab edition (Drive paths)
│   ├── project_vscode.ipynb    # VS Code edition (ipywidgets)
│   └── project_terminal.ipynb  # VS Code edition (input(), no widgets)
├── data/
│   └── dataset.csv             # Local copy of data
├── requirements.txt
└── README.md
```

Each notebook variant should have a header comment explaining its target environment.

---

## 5. Requirements File

Always include a `requirements.txt` so users can set up the kernel:
```txt
pandas>=2.0
numpy>=1.24
scikit-learn>=1.3
efficient-apriori>=2.0
matplotlib>=3.7
seaborn>=0.12
ipywidgets>=8.1
jupyter>=1.0
```

Install with: `pip install -r requirements.txt`

---

## 6. Common Pitfalls

| Pitfall | Fix |
|---------|-----|
| Pylance flags `google.colab` | `try/except ImportError` or `# type: ignore` |
| Pylance flags data science packages | `.vscode/settings.json` with `reportMissingImports: none` |
| `!pip` Jupyter warning | Replace with `%pip` |
| `.vscode/settings.json` committed to repo | Local-only config. Add `.vscode/` to `.gitignore` — no effect in Colab |
| **Pure Colab notebook has `try/except` on `google.colab`** | **Don't add `try/except` to the Colab edition.** Use `from google.colab import drive  # type: ignore` directly — it only runs in Colab. Only VS Code/local editions need `try/except`. |
| **CSV not found — wrong `cwd`** | **Colab's `cwd` is `/content/`, not the project folder.** Always use `IN_COLAB` flag to select path, never hardcode `os.path.join(os.getcwd(), ...)` without checking environment first |
| `.venv` in git | Add `.venv/` and `venv/` to `.gitignore` |
| Long path errors on Windows (`.venv` in git) | Run `git rm -r --cached .venv` then commit |
| Branch naming | Use `main` as default branch, not `master`. Rename: `git branch -m master main && git push -u origin main` |
| `.py` scripts exported from Colab | Same fix pattern as notebooks: add `# type: ignore` to all external imports, `try/except` on `google.colab`, `%pip` instead of `!pip` |
| Large binary files in repo | Keep code-only in repo. Exclude `.pdf`, `.zip`, large images. Add to `.gitignore` or `git rm --cached` |

| Large binary files in repo | Keep code-only in repo. Exclude `.pdf`, `.zip`, large images. Add to `.gitignore` or `git rm --cached` |
| **GitHub notebook rendering broken** | **GitHub cannot render `ipywidgets`.** Remove `metadata.widgets` from notebook JSON and delete all `application/vnd.jupyter.widget-view+json` outputs. Use `nbformat` or manual JSON edit. Without this, GitHub shows: *"the 'state' key is missing from 'metadata.widgets'"* |
| **GitHub repo naming** | **GitHub repos use kebab-case** (`context-aware-music-recommendation-system`), NOT PascalCase (`ContextAwareMusicRecommendationSystem`). Always check the actual repo URL before pushing. |
| **Dependabot** | User wants dependabot on repos. Create `.github/dependabot.yml` with pip ecosystem, monthly interval. See `templates/dependabot.yml` |
| **Git repo lost/corrupted** | If `.git` is missing or renamed (e.g. `.git_disabled`), reinitialize: `git init && git remote add origin <url> && git add -A && git commit -m "..." && git push`. Then force-push or pull-merge if remote has history. |

Full reference: `references/pylance-notebook-patterns.md`, `references/github-notebook-rendering.md`

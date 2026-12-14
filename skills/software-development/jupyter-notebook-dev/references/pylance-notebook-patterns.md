# Pylance + Jupyter Notebook Patterns

## Colab-to-Local Import Pattern

```python
import os

# ── Environment detection ──
try:
    from google.colab import drive  # type: ignore
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

# ── Data path selection ──
if IN_COLAB:
    drive.mount('/content/drive', force_remount=True)
    DATA_PATH = '/content/drive/MyDrive/KUL/ColabNotebooks/RYM/rym_clean1.csv'
else:
    DATA_PATH = os.path.join(os.getcwd(), 'rym_clean1.csv')

# ── Load with fallback ──
if os.path.exists(DATA_PATH):
    df_original = pd.read_csv(DATA_PATH)
    print(f"✅ Loaded {len(df_original)} records")
else:
    print(f"❌ File not found: {DATA_PATH}")
    # Demo fallback so notebook still runs
    df_original = pd.DataFrame({
        'release_name': ['OK Computer', 'Kid A', 'In Rainbows'],
        'artist_name': ['Radiohead', 'Radiohead', 'Radiohead'],
        'primary_genres': ['Electronic, Rock', 'Electronic, Experimental', 'Electronic, Art Rock'],
        'secondary_genres': ['Art Rock, Ambient', 'IDM, Ambient', 'Electronic, Indie Rock'],
        'descriptors': ['melancholic, atmospheric', 'cold, abstract', 'melancholic, warm'],
        'avg_rating': [4.2, 4.0, 4.1]
    })
    print("⚠️ Demo data loaded (3 records).")
```

## VS Code Settings for Notebook Projects

⚠️ **`.vscode/settings.json` is local-only — it has NO effect in Google Colab.**
It should be listed in `.gitignore` since it's a developer-local preference, not project config.

`.vscode/settings.json`:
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

**Preferred approach:** Use `# type: ignore` on individual imports instead — it works everywhere (VS Code + Colab) without any IDE config file.

## `# type: ignore` Placement

Add after the import statement, not on a separate line:
```python
# ✅ Correct
import pandas as pd  # type: ignore
from google.colab import drive  # type: ignore

# ❌ Wrong (doesn't suppress the diagnostic)
# type: ignore
import pandas as pd
```

## `%pip` Magic Command

Always prefer `%pip` over `!pip` in notebooks:
```python
# ✅ Correct — installs into notebook kernel
%pip install efficient-apriori -q

# ❌ Wrong — may install into wrong environment, triggers Jupyter warning
!pip install efficient-apriori -q
```

## Multi-Version Notebook Strategy

For projects that need both Colab and local execution:

| File | Environment | UI | Data Source |
|------|-------------|-----|-------------|
| `project_colab.ipynb` | Google Colab | ipywidgets | Google Drive |
| `project_vscode.ipynb` | VS Code | ipywidgets | Local CSV |
| `project_terminal.ipynb` | VS Code | `input()` | Local CSV |

### ⚠️ Pure Colab Notebook — Do NOT Add `try/except`

The **Colab edition** should be clean Colab code — no `try/except` on `google.colab`:

```python
# ✅ Colab edition — keep it pure
from google.colab import drive  # type: ignore
drive.mount('/content/drive', force_remount=True)
PATH = '/content/drive/MyDrive/KUL/ColabNotebooks/RYM/rym_clean1.csv'
```

Only the **VS Code/local editions** need `try/except`:

```python
# ✅ VS Code edition — safe import
try:
    from google.colab import drive  # type: ignore
    IN_COLAB = True
except ImportError:
    IN_COLAB = False
```

**Why?** The Colab notebook only runs in Colab where `google.colab` exists. Adding `try/except` to the Colab edition is unnecessary complexity and can mask real errors.

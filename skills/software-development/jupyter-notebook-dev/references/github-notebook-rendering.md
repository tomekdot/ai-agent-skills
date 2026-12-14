# GitHub Notebook Rendering Fix

## Problem
GitHub's notebook renderer fails when `metadata.widgets` is present without a `state` key, or when widget outputs exist.

Error: "the 'state' key is missing from 'metadata.widgets'"

## Fix

```python
import json

nb_path = "notebook.ipynb"

with open(nb_path, 'r', encoding='utf-8') as f:
    nb = json.load(f)

# Remove metadata.widgets
if 'widgets' in nb.get('metadata', {}):
    del nb['metadata']['widgets']

# Remove widget outputs
for cell in nb['cells']:
    cell['outputs'] = [o for o in cell.get('outputs', [])
        if 'application/vnd.jupyter.widget-view+json' not in o.get('data', {})]

with open(nb_path, 'w', encoding='utf-8') as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)
```

## When to Apply
- Before pushing notebooks with ipywidgets to GitHub
- When GitHub shows the "state key is missing" error

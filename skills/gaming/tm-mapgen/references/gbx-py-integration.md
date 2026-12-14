# gbx-py Integration (schadocalex/gbx-py)

## Overview
The `gbx-py` package (https://github.com/schadocalex/gbx-py) is a modern, pure-Python .Gbx parser that supports both TM2 and TM3 formats. It uses the `construct` library for binary parsing.

## Installation & Setup

```bash
git clone https://github.com/schadocalex/gbx-py.git
```

### Fix Required: Import Conflict
The package has a naming conflict — `gbx_structs.py` imports `gbx.lzo` which collides with an unrelated "gopher proxy" package also named `gbx`. Fix:

```python
# In gbx-py/src/gbx_structs.py, line 7:
# Change: import gbx.lzo
# To:     import mini_lzo
```

Also change all `gbx.lzo.decompress(...)` → `mini_lzo.decompress(...)` and `gbx.lzo.compress(...)` → `mini_lzo.compress(...)`.

### Fix Required: Relative Imports
Files in `src/` use relative imports (`from .gbx_structs import ...`). Add `src/` to `sys.path`:

```python
import sys
sys.path.insert(0, r"C:\Users\tomekdot\gbx-py\src")
```

## Usage

```python
import sys
sys.path.insert(0, r"C:\Users\tomekdot\gbx-py\src")

import parser
from pathlib import Path

with open("path/to/map.Map.Gbx", "rb") as f:
    raw = f.read()

result = parser.parse_bytes(raw, "path/to/map.Map.Gbx")

# Access blocks
if hasattr(result, 'body') and hasattr(result.body, 'challenge'):
    blocks = result.body.challenge.blocks
    for b in blocks:
        print(f"{b.name} pos={b.position} rot={b.rotation}")
```

## Integration with TMMapGen
The `gbx_parser.py` module in this project wraps `gbx-py` with fallback to binary carving:

```python
from tm_mapgen.gbx_parser import extract_blocks

# Auto: tries pygbx first, falls back to carving
blocks = extract_blocks(Path("map.Map.Gbx"))

# Force carving (works for both TM2 and TM3 without gbx-py)
blocks = extract_blocks(Path("map.Map.Gbx"), method="carving")
```

## Key Learnings
- `construct` library must be installed: `pip install construct`
- Python version matters — Hermes venv (3.14) vs system (3.11) have different packages
- The `gbx` pip package (gopher proxy) conflicts with `gbx-py` — they share the same import name
- `mini_lzo.py` in `gbx-py/src/` is a pure-Python LZO implementation — no external dependency needed

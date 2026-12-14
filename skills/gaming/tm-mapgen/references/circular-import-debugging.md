# Circular Import Debugging in TMMapGen

## Problem
`UnboundLocalError: cannot access local variable 'TrackGenerator' where it is not associated with a value`

## Root Cause
When a local import of a name exists inside any conditional block in a function (e.g., `from tm_mapgen.generator import TrackGenerator` inside `if args.command == "gbx":`), Python treats that name as a **local variable** for the entire function scope. This means any reference to that name in OTHER branches (like `if args.command == "generate":`) will fail with `UnboundLocalError`.

## The Fix
**Never re-import module-level imports inside conditional blocks.** Put all imports at the top of the file:

```python
# Top of cli.py — module level
from tm_mapgen.generator import (
    MarkovLearner, TrackGenerator, PreferenceModel,
    STYLE_BLOCKS, generate_mission, Track,
    CollisionGrid3D, validate_next_block,
)

def main():
    # ...
    if args.command == "generate":
        gen = TrackGenerator(style, diff, markov)  # ✅ Works
    
    if args.command == "gbx":
        from tm_mapgen.gbx_patcher import GbxPatcher  # ✅ Only import what's NEW
        # DON'T re-import TrackGenerator here!
```

## Lesson
1. All shared imports go at module top level
2. Conditional imports should only introduce NEW names not already imported
3. If you see `UnboundLocalError` for a name that IS imported at module level, check for a local assignment (including `from X import Y`) in another branch of the same function

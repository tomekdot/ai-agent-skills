# TMTrackNN Analysis (donadigo/TMTrackNN)

## Overview
Neural network track generator for TrackMania. Uses LSTM to generate block sequences.
- Repo: https://github.com/donadigo/TMTrackNN
- Stars: 101, Forks: 6
- License: GPL-3.0
- Language: Python + AngelScript (for TM2 plugin)

## Key Files

### `savegbx.py` — GBX file writer
Contains `GbxSaveContext` class that **manually builds .Gbx files byte-by-byte**:
- `write_lookback_string()` — writes block names with lookback optimization
- `write_block()` — writes block: name + rotation + position (X,Y,Z) + flags
- `write_byte()`, `write_uint32()`, `write_string()` — low-level writers

This is the **correct way** to generate playable .Gbx files — build them from scratch with proper structure, not patch existing files.

### `builder.py` — Track building logic
Converts generated block sequences into game-compatible track format.

### `App/` — TM2 Plugin
AngelScript plugin for ManiaPlanet that uses the Python-generated data.

### `dist_utils/` — Uses `pygbx`
Switched from custom parser to `pygbx` library.

## Key Insight
The `GbxSaveContext` pattern is what TMMapGen should use for generating playable .Gbx files. It builds the file with:
1. Proper header (magic, version)
2. Lookback string table (block names)
3. Block data (name_id, rotation, position, flags)
4. Correct chunk structure

## Integration Approach
Instead of template patching (which corrupts files), TMMapGen should:
1. Use `GbxSaveContext`-like writer to build .Gbx from scratch
2. Include all required chunks (CGameCtnChallenge, etc.)
3. Use proper LZO compression for body data

This is a future enhancement — current skill focuses on JSON generation + Openplanet plugin workflow.

# GBX Template Patching — No Openplanet Needed

## Overview

Generate playable `.Map.Gbx` files by patching a template (empty map created in editor). Works for both ManiaPlanet (TM2) and Trackmania 2020 (TM3).

## How It Works

```
template.Map.Gbx (empty map from editor)
    ↓
1. Read as raw bytes
2. Find CGameCtnChallenge chunk (class ID 0x0304301F)
3. Skip ~64 bytes of challenge metadata
4. Replace block data with generated sequence
5. Write output .Map.Gbx
    ↓
Open in TrackMania → Playable!
```

## Block Chunk Structure

After `0x0304301F` (Little Endian: `1F 30 04 03`):

| Offset | Size | Field |
|--------|------|-------|
| +0 | 4B | Map UID (lookback string) |
| +4 | 4B | Environment (lookback string) |
| +8 | 4B | Map author (lookback string) |
| +12 | var | Map name (string) |
| +var | 4B | Mood (lookback string) |
| +var | 4B | Env background (lookback string) |
| +var | 4B | Env author (lookback string) |
| +var | 12B | Map size (3 × int32) |
| +var | 4B | Unlock requirement |
| +var | 4B | Flags |
| +var | 4B | **num_blocks** ← this is what we replace |

## Block Entry Format

Each block in the challenge:

```
[name_id (4B)] [rotation (1B)] [x (1B)] [y (1B)] [z (1B)] [flags (2B)]
```

- `name_id`: Lookback string reference (0 = new string follows)
- `rotation`: 0-3 (N, E, S, W)
- `x, y, z`: Position in 3D grid
- `flags`: Block flags (0 for standard blocks)

## Lookback String Table

Nadeo optimizes block names with a lookback table:
- First occurrence: `[0 (4B)] [length (4B)] [name_bytes]`
- Subsequent occurrences: `[index (4B)]` (index = position in table + 1)

## Implementation

See `generator_gbx.py` for the working implementation.

## Pitfalls

1. **Wrong offset**: The exact offset to `num_blocks` varies by template. Use ~64 bytes as starting point and scan.
2. **Missing end marker**: Block data ends at next chunk marker (`0xFACADE01`) or another class ID.
3. **LZO compression**: Some templates have compressed body sections. The `gbx_patcher.py` handles this with `python-lzo`.
4. **Block name encoding**: Names must be ASCII-encoded, not UTF-8.
5. **Flags field**: TM2 uses 2-byte flags, TM3 with `flags > 0` uses 4-byte flags.

## User-Provided Raw Byte Patching Approach

Alternative: skip LZO entirely and do raw byte search/replace:

```python
# Find block chunk
chunk_id = b'\x1f\x30\x04\x03'
chunk_pos = data.find(chunk_id)

# Build new block payload
payload = struct.pack('<I', len(blocks))
for b in blocks:
    # ... build lookback strings + positions ...
    pass

# Replace: header + new_payload + tail
final = data[:offset] + payload + data[offset+old_size:]
```

This avoids `python-lzo` dependency but requires precise offset calculation.

## External Tool: gbx-py (schadocalex)

For full parsing of TM3 .Gbx files, use [gbx-py](https://github.com/schadocalex/gbx-py):

```bash
git clone https://github.com/schadocalex/gbx-py.git
cd gbx-py/src
# Add to sys.path, then:
from parser import parse_bytes
result = parse_bytes(raw_bytes, filepath)
# result.body.challenge.blocks → list of blocks with name, position, rotation
```

Note: `gbx-py` uses `construct` library and has relative import issues when installed as separate files. Clone and add `src/` to `sys.path` directly.

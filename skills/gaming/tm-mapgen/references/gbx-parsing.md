# GBX File Parsing — TM3 .Map.Gbx Format

## The GBX File Structure

TrackMania 2020 saves maps as `.Map.Gbx` files. The format has two main variants:
- **TM2/Classic**: GBX format version ≤ 5
- **TM3/Stadium2020**: GBX format version 6+

### Header (first ~128 bytes)
```
Bytes 0-2: Magic "GBX" (0x47 0x42 0x58)
Bytes 3-4: Version (u16) — 6 for TM3
Bytes 5+: Class lookup table + chunk data
```

### Key Chunks
- `CGameChallenge` (class ID: 0x03043000 for TM2) — main map data including blocks
- `CGameCtnCollectorList` — item/collector list
- `CGameHeader` — map metadata (name, author, env)
- `CGameReplayRecord` — replay data (also contains block sequence in drive order)

### Block Data in CGameChallenge
Each block has:
- Block type name (lookback string reference)
- Position (X, Y, Z as ints)
- Rotation (0-3: N, E, S, W)
- Connected blocks (references)

## pygbx Library Bug

`pygbx` 0.3 has a bug in `bytereader.py`:

```python
# BROKEN CODE:
def read_string(self):
    strlen = self.read_uint32()
    return self.read(strlen, str(strlen) + 's').decode('utf-8')
    # ^ struct.unpack returns int for 's' format, .decode() fails
```

**Fix:**
```python
def read_string(self):
    strlen = self.read_uint32()
    if strlen <= 0:
        return ''
    raw = self.read(strlen, None)  # no typestr = returns bytes
    if isinstance(raw, bytes):
        return raw.decode('utf-8')
    return str(raw)
```

**Location:** `venv/Lib/site-packages/pygbx/bytereader.py` line ~178

### Even with the fix...
TM3 .Gbx files (format v6) still fail with `bytearray index out of range` — `pygbx` 0.3 doesn't fully support format v6 chunk headers. Most TM3 maps crash.

## Alternative Approaches

1. **TMX API JSON metadata**: Use TMX API to get map metadata (style, tags, awards) without parsing .Gbx binary
2. **Custom minimal parser**: Write a v6-compatible parser (~200 lines of struct parsing)
3. **Replay-based extraction**: Parse replay files instead (contain map + drive order)

## TMX vs .Gbx Relationship
- TMX stores map metadata as JSON (name, author, style, awards, tags)
- The actual .Gbx file is downloadable via TMX API
- For learning block patterns, TMX metadata + synthetic sequences are sufficient
- For exact block extraction, you need a working .Gbx parser

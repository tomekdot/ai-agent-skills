---
name: tm-mapgen
description: "TMMapGen — Personal TrackMania map generator. Generates maps from user prompts like 'generate a tech map difficulty 3' or 'wygeneruj mapę puzzle 4/5'. Use whenever the user asks to generate a track, map, or route for TrackMania or ManiaPlanet."
version: 0.5.0
author: tomekdot
license: MIT
---

# 🎮 TMMapGen — Personal TrackMania 2020 Map Generator

Procedural map generator that learns from your maps + TMX favorites. Located at `C:\Users\tomekdot\Documents\VSCode\TMMapGen\`.

## 📋 When to use

Use this skill whenever the user says:
- "generate a map" / "wygeneruj mapę"
- "generate a tech map difficulty 3" / "wygeneruj mapę tech 4/5"
- "make me a pursuit track" / "zrób mi trasę pursuit"
- Any request involving TrackMania map generation, styles, or difficulty

## 🔄 Workflow

### Step 1: Train (first time or periodic)

```bash
cd C:\Users\tomekdot\Documents\VSCode\TMMapGen
python -m tm_mapgen train --source both --count 60
```

### Step 2: Generate from user prompt

Parse the user's request to extract:
- **Style**: tech, fullspeed, pursuit, puzzle, rpg, exploration, trial
- **Difficulty**: 1-5 (default: 3)
- **Length**: number of blocks (default: 50)

Then run:

```bash
python -m tm_mapgen generate --style <STYLE> --difficulty <DIFFICULTY> --length <LENGTH> --output <OUTPUT_PATH>
```

### Step 3: Make map playable in-game

**Recommended: gbx-py library (schadocalex)**
- Clone: https://github.com/schadocalex/gbx-py
- Full parser for TM2 and TM3 .Gbx files
- Uses `construct` library — no `pygbx` dependency
- See `references/gbx-py-integration.md` for setup

**Alternative: Openplanet Plugin**
- `TrackGeneratorExtended.op` (user has it in Downloads)
- 7637 blocks in BlockData.json
- Stawia bloki przez CGameCtnEditorCommon API

## 🎮 Game Versions

| Game | Folder | Block Set | Flag |
|------|--------|-----------|------|
| **ManiaPlanet** | `~/Documents/ManiaPlanet/Maps/My Maps/` | Stadium, Canyon, Valley, Lagoon (classic blocks) | `--game mp` |
| **Trackmania** | `~/Documents/Trackmania/Maps/My Maps/` | Stadium2020, Water, Plastic, Dirt, Tech, Boost (expanded) | `--game tm` |

Use `--game mp` or `--game tm` flag with `carver` and `carver-stats` commands.

## 🎨 Styles

| Style | Description | Key Blocks |
|-------|-------------|------------|
| `tech` | Tight turns, flow-focused | TechStraight, TechTurn, TechCurve, TechBoost |
| `fullspeed` | High speed, ramps, jumps | Road, Boost, Ramp, Jump, Slope |
| `pursuit` | Chase-style, checkpoints | Road, TechStraight, Boost, Ramp |
| `puzzle` | Hidden paths, exploration | HiddenPath, Shortcut, Mover, Slow |
| `rpg` | Adventure, varied terrain | RPGRoad, RPGTech, RPGStunt |
| `exploration` | Tunnels, hidden paths | Road, Tunnel, HiddenPath, FreeWheeling |
| `trial` | Hard stunts, loops | Ramp, Wallride, Spiral, Loop |

## 📊 How It Works

1. **Import** — reads your local maps from `Documents/ManiaPlanet/Maps/My Maps/`
2. **Learn** — Markov chain learns block transitions
3. **Generate** — picks blocks based on style + difficulty + your preferences
4. **Rate** — your ratings update the preference model
5. **Iterate** — the more you rate, the better it matches your taste

## 🧠 Architecture

```
tm_mapgen/
├── __init__.py      # Exports generator + tmx_client
├── __main__.py      # Entry point for python -m tm_mapgen
├── generator.py     # Core: STYLE_BLOCKS, MarkovLearner, TrackGenerator, PreferenceModel
├── tmx_client.py    # TmxClient — independent API client
├── gbx_carver.py    # Binary carving from .Gbx files
├── gbx_patcher.py   # Template-based .Gbx generation (LZO)
└── cli.py           # CLI — imports from all modules (one-way deps)
```

**Design rule**: `tmx_client.py` and `gbx_carver.py` are fully independent. `cli.py` imports from everything.

## 🎯 Mission Generator

```bash
python -m tm_mapgen mission --style puzzle --difficulty 4
```

## ⚙️ Configuration

- Data stored in `~/.tm_mapgen/` (preferences.json, markov.json)
- Maps directory: `~/Documents/ManiaPlanet/Maps/My Maps/`
- TMX API: `https://trackmania.exchange/api/tracks` (public, no auth)

## 🔑 TMX API Reference

**Endpoint**: `GET https://trackmania.exchange/api/tracks?fields=MapId,Name,Authors,Style,Length,Difficulty,Tags&style=<ID>`

**Valid fields**: `MapId`, `Name`, `Authors`, `Style`, `Length`, `Difficulty`, `Tags`, `Uploader.Name`, `Uploader.UserId`, `Environment`, `Type`, `MapType`, `Mood`, `UpdatedAt`, `UploadedAt`

**Response format**:
```json
{
  "More": true,
  "Results": [{"MapId": 329738, "Name": "Mood Up", "Authors": [{"User": {"UserId": 44871, "Name": "Mosqido"}}], "Style": 27, "Length": 38655, "Difficulty": 1, "Tags": [{"TagId": 27, "Name": "Mixed"}]}]
}
```

**TMX Style IDs**: 1=Race, 2=FullSpeed, 3=Tech, 5=Stunt, 15=Dirt, 23=Kacky, 26=Mini, 27=Mixed, 45=Pathfinding, 50=SnowCar, 60=SpeedMapping, 62=Cruise Control

## 📦 JSON Export Format (for Openplanet)

```json
{
  "name": "Tech_5497",
  "style": "tech",
  "difficulty": 3,
  "tags": ["tech"],
  "blocks": [
    {"block": "Start", "pos": [0, 0, 0], "rot": 0},
    {"block": "Road", "pos": [0, 0, 0], "rot": 0}
  ]
}
```

## ✅ Confirmed Working (ManiaPlanet)

```bash
# Train on local maps
python -m tm_mapgen train --source local  # ✅ 22 maps loaded

# Scan blocks from .Gbx
python -m tm_mapgen carver --game mp  # ✅ 4 maps, 82 unique blocks

# Generate new map
python -m tm_mapgen generate -s tech -d 3 -l 60 -o output.json  # ✅ 63 blocks
```

**Top blocks on MP maps:** Road, Start, FinishLine, SlopeEnd, RampLow, RoadMain, Straight

## 🚨 Pitfalls

- **Template patching does NOT work for TM2/TM3**: Raw byte patching of .Gbx files corrupts them. The game refuses to load patched files. Do NOT use `gbx` command expecting playable results.
- **gbx-py is the correct parser**: Use `schadocalex/gbx-py` for reading blocks from .Gbx files. It handles both TM2 and TM3 formats.
- First generation may be repetitive — train on more maps for better variety
- CP (checkpoint) frequency is auto-managed (~every 20 blocks)
- On Windows git-bash, `python -c` with backslash paths causes unicode escape errors. Write test scripts to files.
- `write_file` with POSIX paths on Windows resolves to `C:\c\...` (WRONG). Always use native Windows backslash paths.
- TMX API `style` filter may not always work reliably — fetch without filter and group by `Style` field if needed.
- **Circular imports**: `tmx_client.py` and `gbx_carver.py` must NEVER import from `cli.py` or `generator.py`. Only `cli.py` imports from others (one-way dependency).
- **Hermes Python version**: Hermes runs a venv (Python 3.14 at `AppData/Local/hermes/hermes-agent/venv/`). Packages installed via `pip` go to system Python (3.14 at `AppData/Local/Programs/Python/Python314/`). Use the full path to the correct Python when running scripts.

### 🐍 Python Project Import Pattern (Windows)

For projects with a `tools/` subpackage (or similar), Python imports fail with `ModuleNotFoundError` because `sys.path` doesn't include the project root. Fix:

```python
# At the top of every entry-point file (app.py, agent.py):
import os, sys
_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if _PROJECT_DIR not in sys.path:
    sys.path.insert(0, _PROJECT_DIR)
```

Key rules:
- Use `from tools.module import func` (absolute) in files that have the sys.path fix
- Use `from .module import func` (relative) inside the package itself (`__init__.py`)
- **Do NOT mix** — either all absolute with sys.path fix, or all relative with `python -m package`
- Test imports with: `cd /project && python -c "from tools import X; print('ok')"`
- **Do NOT rely on `PYTHONPATH`** — it's not set in git-bash by default; use the code fix instead

Also: `# -*- coding: utf-8 -*-` shebangs and `from __future__ import annotations` go BEFORE the sys.path fix (imports at very top).
- **Game version naming**: Use `--game mp` for ManiaPlanet, `--game tm` for Trackmania 2020.

## 🔧 Template Patching (No Openplanet)

See `references/gbx-template-patching.md` for full details on generating playable .Map.Gbx files.

Quick steps:
1. Create empty map in editor → save as `template.Map.Gbx`
2. `python -m tm_mapgen gbx --template template.Map.Gbx -o output.Map.Gbx -s tech -l 60`
3. Open `output.Map.Gbx` in game → playable!

### How it works internally
- `generator_gbx.py` does raw byte patching — finds `0x0304301F` chunk, replaces block data
- `gbx_patcher.py` uses LZO decompression for templates with compressed body
- `CollisionGrid3D` in `generator.py` prevents blocks overlapping in 3D space
- `validate_next_block()` ensures each block connects properly to the previous one

## 🎮 Collision Validation

`generator.py` includes `CollisionGrid3D` and `validate_next_block()` to prevent blocks from overlapping in 3D space. The `gbx` command uses these to generate valid, non-colliding tracks.

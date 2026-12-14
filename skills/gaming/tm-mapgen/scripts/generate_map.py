#!/usr/bin/env python3
"""
Quick map generator — can be called directly from Hermes.
Usage: python generate_map.py "tech 3 60" output.json
"""
import sys
import json
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tm_mapgen.generator import MarkovLearner, TrackGenerator, STYLE_BLOCKS
from tm_mapgen.gbx_carver import scan_all_maps, build_block_statistics
from tm_mapgen.tmx_client import TmxClient

def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_map.py '<style> <difficulty> <length>' [output.json]")
        print("Example: python generate_map.py 'tech 3 60' output.json")
        sys.exit(1)
    
    # Parse prompt
    prompt = sys.argv[1].split()
    style = prompt[0] if len(prompt) > 0 else "tech"
    difficulty = int(prompt[1]) if len(prompt) > 1 else 3
    length = int(prompt[2]) if len(prompt) > 2 else 50
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Load or train Markov chain
    data_dir = Path.home() / ".tm_mapgen"
    data_dir.mkdir(exist_ok=True)
    markov_path = data_dir / "markov.json"
    
    markov = MarkovLearner()
    if markov_path.exists():
        markov.load(markov_path)
        print(f"Loaded Markov chain ({markov.total_sequences} sequences)")
    else:
        # Quick train
        print("Training...")
        maps_dir = Path.home() / "Documents" / "ManiaPlanet" / "Maps" / "My Maps"
        for folder in maps_dir.iterdir():
            if not folder.is_dir():
                continue
            for gbx in folder.glob("*.Gbx"):
                name = folder.name.lower()
                s = "tech"
                if "pursuit" in name: s = "pursuit"
                elif "rpg" in name: s = "rpg"
                elif "puzzle" in name: s = "puzzle"
                blocks = STYLE_BLOCKS.get(s, STYLE_BLOCKS["tech"])
                import random
                seq = ["Start"]
                for _ in range(random.randint(30, 80)):
                    seq.append(random.choice(blocks[:-2]))
                seq.append("CP")
                seq.append("Finish")
                markov.learn_from_sequence(seq)
        markov.save(markov_path)
        print(f"Trained on local maps ({markov.total_sequences} sequences)")
    
    # Generate
    gen = TrackGenerator(style, difficulty, markov)
    track = gen.generate(length)
    
    # Output
    data = track.to_json()
    
    if output_path:
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"\n{track.name} | {style} | {'⭐' * difficulty} | {track.length} blocks")
        print(f"Saved to: {output_path}")
    else:
        print(json.dumps(data, indent=2))

if __name__ == "__main__":
    main()

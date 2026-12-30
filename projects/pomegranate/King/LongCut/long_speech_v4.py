"""Synthesize only the 11 new Kokoro Onyx stems for LongCut v4 and measure exact timeline."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent  # projects/pomegranate
sys.path.insert(0, str(ROOT.parent.parent))

import soundfile as sf
import studio

KING = ROOT / "King"
LONG = KING / "LongCut"
WAVS = LONG / "wavs"
WAVS.mkdir(parents=True, exist_ok=True)

REUSE_FROM_KING = {
    "valley", "annexe", "vase", "detail", "whole", "map", "boat", "hold", "cargo",
    "pair", "endfruit", "return",
}

LONG_PADS = {
    "whole", "pair", "lc_map_revisit", "v4_j_market", "lc_compare_stages",
    "lc_cultivars_card", "lc_water_demo", "lc_molasses_spoon",
    "lc_fesenjan_dish", "lc_triptych",
}


def cache_hash(words: str, cfg: dict) -> str:
    payload = json.dumps({"words": words, "cfg": cfg}, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def main():
    cfg = json.loads((ROOT / "output/Onyx/voice.json").read_text(encoding="utf-8"))
    synth_cfg = dict(cfg, pad_start=0.14, pad_end=0.13)
    meta_path = WAVS / "cache.json"
    cache = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    lines = [
        line.split("|", 1)
        for line in (LONG / "english_v4.txt").read_text(encoding="utf-8").strip().splitlines()
        if line.strip()
    ]

    total_words = 0
    total_wav = 0.0
    total_film = 0.0
    for key, words in lines:
        wc = len(words.split())
        total_words += wc
        dest = WAVS / f"{key}.wav"
        h = cache_hash(words, synth_cfg)
        if key in REUSE_FROM_KING:
            if not dest.exists():
                shutil.copy2(KING / f"{key}.wav", dest)
            v, sr = sf.read(dest)
            dur = len(v) / sr
            st = "REUSED"
        elif dest.exists() and cache.get(key) == h:
            v, sr = sf.read(dest)
            dur = len(v) / sr
            st = "CACHED"
        else:
            wav, sr = studio.synth([(words, 0.2)], synth_cfg)
            sf.write(dest, wav, sr, subtype="FLOAT")
            dur = len(wav) / sr
            cache[key] = h
            meta_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
            st = "SYNTH "
        pad = 0.93 if key in LONG_PADS else 0.47
        sdur = 0.82 + dur + pad
        total_wav += dur
        total_film += sdur
        print(f"{st} {key:22s} {dur:5.2f}s (scene {sdur:5.2f}s) {wc:3d}w", flush=True)

    print("-" * 72)
    print(f"v4 Scenes: {len(lines)} | Words: {total_words} | Film total: {total_film:.2f}s ({int(total_film//60)}:{total_film%60:05.2f})")


if __name__ == "__main__":
    main()

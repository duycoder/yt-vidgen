"""Synthesize Kokoro Onyx WAV stems for King/LongCut without modifying King/."""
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

# Keys whose exact approved WAVs from King/ must be preserved verbatim
REUSE_FROM_KING = {
    "valley", "annexe", "vase", "detail", "whole", "map", "boat", "hold", "cargo",
    "pair", "endfruit", "return",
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
        for line in (LONG / "english.txt").read_text(encoding="utf-8").strip().splitlines()
        if line.strip()
    ]

    total_words = 0
    total_wav_sec = 0.0
    total_padded_sec = 0.0

    # Extra breathing pauses at natural section boundaries (matching v2 pad logic)
    LONG_PADS = {
        "whole", "pair", "lc_map_revisit", "lc_compare_stages", "lc_bowl_light",
        "lc_cultivars_card", "lc_water_demo", "lc_molasses_spoon", "lc_fesenjan_dish",
        "lc_triptych",
    }

    for key, words in lines:
        wc = len(words.split())
        total_words += wc
        dest = WAVS / f"{key}.wav"
        h = cache_hash(words, synth_cfg)

        if key in REUSE_FROM_KING:
            src = KING / f"{key}.wav"
            assert src.exists(), f"Missing approved WAV: {src}"
            if not dest.exists():
                shutil.copy2(src, dest)
            v, sr = sf.read(dest)
            dur = len(v) / sr
            status = "REUSED"
        elif dest.exists() and cache.get(key) == h:
            v, sr = sf.read(dest)
            dur = len(v) / sr
            status = "CACHED"
        else:
            wav, sr = studio.synth([(words, 0.2)], synth_cfg)
            sf.write(dest, wav, sr, subtype="FLOAT")
            dur = len(wav) / sr
            cache[key] = h
            meta_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
            status = "SYNTH "

        pad = 0.93 if key in LONG_PADS else 0.47
        scene_dur = 0.82 + dur + pad
        total_wav_sec += dur
        total_padded_sec += scene_dur
        print(f"{status} {key:20s} {dur:6.2f}s (scene {scene_dur:5.2f}s) {wc:3d}w", flush=True)

    credits_sec = 16.0
    grand_total = total_padded_sec + credits_sec
    print("-" * 72)
    print(f"Scenes:       {len(lines)}")
    print(f"Total words:  {total_words}")
    print(f"Raw WAV dur:  {total_wav_sec:.2f}s ({total_wav_sec/60:.2f} min)")
    print(f"Film body:    {total_padded_sec:.2f}s ({int(total_padded_sec//60)}:{total_padded_sec%60:05.2f})")
    print(f"With credits: {grand_total:.2f}s ({int(grand_total//60)}:{grand_total%60:05.2f})")


if __name__ == "__main__":
    main()

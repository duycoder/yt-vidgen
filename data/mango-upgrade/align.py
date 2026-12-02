"""
align.py - Exact timeline and speech-segment timing inspection for projects/mango.
Finds exact micro-pauses (commas, sentences, [pause] markers) in the Kokoro voice
tracks so every pop-in text card, animated route leg, checkmark, SFX cue, and
ending cut lands on the exact spoken syllable.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
MANGO = ROOT / "projects" / "mango"


def ffprobe_dur(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def load_mono(audio_path: Path, sr: int = 16000) -> tuple[np.ndarray, int]:
    """Decode any audio/video file to float32 mono numpy array via ffmpeg."""
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(audio_path),
         "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(r.stdout, dtype=np.float32), sr


def speech_chunks(audio_path: Path, thresh_db: float = -36.0, min_sil: float = 0.075, min_sp: float = 0.08):
    """Return list of (start_s, end_s) voiced segments using 10ms RMS envelope."""
    y, sr = load_mono(audio_path, 16000)
    hop = int(sr * 0.01)  # 10ms
    n_frames = len(y) // hop
    frames = y[:n_frames * hop].reshape(n_frames, hop)
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    db = 20.0 * np.log10(rms)
    voiced = db > thresh_db

    # Close tiny non-voiced dips shorter than min_sil
    min_sil_f = max(1, int(round(min_sil / 0.01)))
    min_sp_f = max(1, int(round(min_sp / 0.01)))

    # Smooth gaps
    i = 0
    while i < len(voiced):
        if not voiced[i]:
            j = i
            while j < len(voiced) and not voiced[j]:
                j += 1
            if (j - i) < min_sil_f and i > 0 and j < len(voiced):
                voiced[i:j] = True
            i = j
        else:
            i += 1

    # Extract spans
    spans = []
    i = 0
    while i < len(voiced):
        if voiced[i]:
            j = i
            while j < len(voiced) and voiced[j]:
                j += 1
            if (j - i) >= min_sp_f:
                spans.append((round(i * 0.01, 3), round(j * 0.01, 3)))
            i = j
        else:
            i += 1
    return spans


def part_offsets() -> list[dict]:
    """Exact global start/end of every rendered part in projects/mango/output/parts/."""
    plan = json.loads((MANGO / "output" / "plan.json").read_text(encoding="utf-8"))
    out, t = [], 0.0
    for pt in plan["parts"]:
        f = MANGO / "output" / "parts" / f"part_{pt['num']:02d}.mp4"
        d = ffprobe_dur(f) if f.exists() else pt["duration"] + 0.5
        out.append({"num": pt["num"], "title": pt["title"], "start": round(t, 3), "end": round(t + d, 3),
                    "dur": round(d, 3), "voice": MANGO / "voices" / pt["voice"], "part_mp4": f})
        t += d
    return out


if __name__ == "__main__":
    parts = part_offsets()
    for pt in parts:
        print(f"Part {pt['num']:02d}: global {pt['start']:6.2f}s - {pt['end']:6.2f}s (dur {pt['dur']:5.2f}s) | {pt['title']}")
    print("\n--- Detailed voiced chunks for target parts (1, 3, 6, 7, 8, 9, 10) ---")
    for num in (1, 3, 6, 7, 8, 9, 10):
        pt = parts[num - 1]
        sp = speech_chunks(pt["voice"], thresh_db=-36.0, min_sil=0.075)
        print(f"\n=== PART {num:02d} (global offset +{pt['start']:.2f}s) ===")
        for idx, (a, b) in enumerate(sp):
            gap = round(a - sp[idx - 1][1], 2) if idx else a
            ga, gb = pt["start"] + a, pt["start"] + b
            print(f"  [{idx:02d}] local {a:5.2f}-{b:5.2f}s (dur {b-a:4.2f}s, gap {gap:4.2f}s) | global {int(ga//60):02d}:{ga%60:05.2f}-{int(gb//60):02d}:{gb%60:05.2f}")

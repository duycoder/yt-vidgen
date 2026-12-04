import json, subprocess, os
import numpy as np
from PIL import Image

SHORT_DIR = r"D:\Vibes\MMO\YT\vidgen\projects\yuzu\shorts\01-did-you-know-did-you-know-japan-puts-fruit-in-its-bat"
VOICE = os.path.join(SHORT_DIR, "voice.m4a")
TIMINGS = os.path.join(SHORT_DIR, "timings.json")
PICS_DIR = r"D:\Vibes\MMO\YT\vidgen\projects\yuzu\pics"
MUSIC_DIR = r"D:\Vibes\MMO\YT\vidgen\music"

# 1. Check p06_s01_2.jpg size
img = Image.open(os.path.join(PICS_DIR, "p06_s01_2.jpg"))
print("p06_s01_2.jpg size:", img.size, img.mode)

# 2. Decode voice.m4a to mono 16kHz float32 PCM via ffmpeg
cmd = ["ffmpeg", "-v", "error", "-i", VOICE, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
raw = subprocess.check_output(cmd)
samples = np.frombuffer(raw, dtype=np.float32)
sr = 16000
print(f"Voice samples: {len(samples)}, duration: {len(samples)/sr:.3f}s")

# Measure voice loudness (mean_volume)
vol_out = subprocess.run(
    ["ffmpeg", "-i", VOICE, "-af", "volumedetect", "-f", "null", "-"],
    capture_output=True, text=True
).stderr
for line in vol_out.splitlines():
    if "mean_volume" in line or "max_volume" in line:
        print("Voice:", line.strip())

# 3. Find pauses inside each scene
with open(TIMINGS, "r", encoding="utf-8") as f:
    timings = json.load(f)

win = int(0.02 * sr)  # 20ms frames
rms = np.sqrt(np.mean(samples[:len(samples)//win*win].reshape(-1, win)**2, axis=1))
db = 20 * np.log10(rms + 1e-9)

for sc in timings:
    s0, s1 = sc["start"], sc["end"]
    i0, i1 = int(s0 / 0.02), min(len(db), int(s1 / 0.02))
    seg = db[i0:i1]
    # Find silent runs (< -35 dB) of at least 120ms (6 frames)
    silent = seg < -35.0
    pauses = []
    run_start = None
    for idx, is_sil in enumerate(silent):
        if is_sil and run_start is None:
            run_start = idx
        elif not is_sil and run_start is not None:
            run_len = idx - run_start
            if run_len >= 5:  # >= 100ms
                t_start = s0 + run_start * 0.02
                t_end = s0 + idx * 0.02
                pauses.append((round(t_start, 2), round(t_end, 2), round(run_len * 0.02, 2)))
            run_start = None
    print(f"\nScene {sc['scene']} ({s0:.2f}-{s1:.2f}s): {sc['voice']}")
    print("  Pauses (>=100ms, <-35dB):", pauses)

# 4. Inspect licensed music tracks
print("\n--- Music tracks ---")
for rel in [
    r"Ambient\Heartwarming.mp3",
    r"Ambient\Healing.mp3",
    r"Ambient\Dreamy Flashback.mp3",
    r"Ambient\Lasting Hope.mp3",
]:
    p = os.path.join(MUSIC_DIR, rel)
    dur = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", p],
        text=True
    ).strip()
    v = subprocess.run(
        ["ffmpeg", "-t", "55", "-i", p, "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True
    ).stderr
    mean_v = [l.strip() for l in v.splitlines() if "mean_volume" in l]
    print(f"{rel}: duration={float(dur):.1f}s, {mean_v[0] if mean_v else ''}")

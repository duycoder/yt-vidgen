"""
verify.py - Automated visual & audio verification of data/mango-upgrade/video-v2.mp4.
Extracts frames at every upgraded timestamp, builds a labeled contact sheet, and
checks codec integrity, loudness, and SFX/bridge audio levels.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
VIDEO = HERE / "video-v2.mp4"

CHECKS = [
    (19.0,  "00:19.0 Hook: New York + Zoom"),
    (21.2,  "00:21.2 Hook: NY / London / Singapore"),
    (94.0,  "01:34.0 Portuguese Ship + Ocean SFX"),
    (246.2, "04:06.2 Labeled 5-Mango Variety Grid"),
    (285.0, "04:45.0 Map: India -> SE Asia"),
    (293.5, "04:53.5 Map: Portugal -> Africa/Brazil"),
    (305.0, "05:05.0 Map: Global Tropics Finale"),
    (312.2, "05:12.2 Fixed Carabao Mango + Label"),
    (333.5, "05:33.5 Tommy Atkins Title Card"),
    (344.2, "05:44.2 Checklist: 3 Checkmarks"),
    (346.2, "05:46.2 Checklist: + Bright Red Skin"),
    (476.0, "07:56.0 Watch Next: Persimmon End Card"),
]


def _font(sz: int):
    for p in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/georgia.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def vol_stats(video: Path, start: float | None = None, dur: float | None = None) -> tuple[float, float]:
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if start is not None:
        cmd += ["-ss", f"{start:.2f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.2f}"]
    cmd += ["-i", str(video), "-vn", "-af", "volumedetect", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True).stderr
    m_mean = re.search(r"mean_volume:\s*(-?[\d.]+) dB", err)
    m_max = re.search(r"max_volume:\s*(-?[\d.]+) dB", err)
    return (float(m_mean.group(1)) if m_mean else -99.0,
            float(m_max.group(1)) if m_max else -99.0)


def main():
    if not VIDEO.exists():
        raise FileNotFoundError(f"Missing {VIDEO} — run build.py first")

    # 1) Stream & duration check
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
         "-of", "json", str(VIDEO)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(probe.stdout)
    dur = float(info["format"]["duration"])
    size_mb = int(info["format"]["size"]) / (1024 * 1024)
    print(f"Video: {VIDEO.name} | {dur:.2f}s ({int(dur//60)}:{dur%60:05.2f}) | {size_mb:.1f} MB")
    for st in info["streams"]:
        print("  stream:", st)

    # 2) Loudness checks across full video & key audio windows
    full_mean, full_max = vol_stats(VIDEO)
    print(f"Full audio: mean={full_mean:.1f} dB, peak={full_max:.1f} dB")
    for label, a, d in [
        ("Opening knife slice (0:00-0:04)", 0.0, 4.0),
        ("Portuguese ship ocean (1:32-1:40)", 92.0, 8.0),
        ("Market chatter (6:38-6:46)", 398.0, 8.0),
        ("Ending bridge (7:51-7:58)", 471.0, 7.0),
        ("End-screen music hold (7:58-8:03)", 478.0, 5.0),
    ]:
        mn, mx = vol_stats(VIDEO, a, d)
        print(f"  {label:38s}: mean={mn:5.1f} dB, peak={mx:5.1f} dB")

    # 3) Extract frames & build contact sheet (3 columns x 4 rows)
    fdir = BUILD / "verify_frames"
    fdir.mkdir(parents=True, exist_ok=True)
    tw, th = 640, 360
    cols, rows = 3, 4
    sheet = Image.new("RGB", (tw * cols, th * rows), (14, 14, 14))
    fnt = _font(22)

    for idx, (sec, title) in enumerate(CHECKS):
        png = fdir / f"f_{idx:02d}_{int(sec):03d}s.png"
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
             "-ss", f"{sec:.2f}", "-i", str(VIDEO), "-frames:v", "1", str(png)],
            check=True,
        )
        im = Image.open(png).convert("RGB").resize((tw, th), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, tw, 34], fill=(12, 12, 12))
        d.text((10, 5), title, font=fnt, fill=(242, 194, 102))
        r, c = divmod(idx, cols)
        sheet.paste(im, (c * tw, r * th))

    sheet_path = HERE / "verify_sheet.jpg"
    sheet.save(sheet_path, "JPEG", quality=92)
    print(f"Contact sheet -> {sheet_path}")


if __name__ == "__main__":
    main()

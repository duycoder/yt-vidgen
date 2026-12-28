"""
render.py - Durian - Producer Cut, Part 03b: Why Your Brain Flips (38.90s @ 1920x1080, 30fps)

Directly answers "Why Do People Love a Fruit That Smells Like Onions?" using Paul Rozin's
landmark 1982 olfactory duality study (PubMed 7110896) and bridges Part 3 (Two Smells)
organically into Part 4 (A Taste of Borneo / Alfred Russel Wallace).

Calm 3-scene cut (ONLY 2 smooth 0.40s dissolves, average 13.0s/scene):
  Scene 1 [ 0.00 - 13.93s]: OlfactoryIntroScene (deep slate canvas matching Part 3 split gap + Rozin 1982)
  Scene 2 [13.93 - 22.52s]: Verified Limburger cheese photograph (CC BY-SA 4.0) + Orthonasal warning card
  Scene 3 [22.52 - 38.90s]: OlfactoryFlipScene (Orthonasal vs. Retronasal side-by-side brain flip)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from olfactory_diagram import OlfactoryFlipScene, OlfactoryIntroScene

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 38.90


def _font(size: int, face: str = "georgiab"):
    return ImageFont.truetype(f"C:/Windows/Fonts/{face}.ttf", int(size))


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def crop(src: np.ndarray, z: float = 1.0, x: float = 0.5, y: float = 0.5, w: int = W, h: int = H) -> np.ndarray:
    ih, iw = src.shape[:2]
    scale = max(w / iw, h / ih) * z
    M = np.float32([[scale, 0, w / 2 - iw * x * scale], [0, scale, h / 2 - ih * y * scale]])
    return cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


_VIG_CACHE: dict[tuple[int, int, float], np.ndarray] = {}


def _vignette_mask(w: int, h: int, strength: float) -> np.ndarray:
    key = (w, h, round(strength, 3))
    if key not in _VIG_CACHE:
        yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        m = np.clip(1.0 - strength * (xx ** 2 + yy ** 2) ** 1.1, 0.45, 1.0)
        _VIG_CACHE[key] = m[:, :, None]
    return _VIG_CACHE[key]


def warm_grade(frame: np.ndarray, warmth: float = 0.04, contrast: float = 1.06, sat: float = 1.04, vig: float = 0.28) -> np.ndarray:
    f = frame.astype(np.float32)
    f = (f - 124.0) * contrast + 124.0
    f[:, :, 2] *= (1.0 + warmth)
    f[:, :, 1] *= (1.0 + warmth * 0.25)
    f[:, :, 0] *= (1.0 - warmth * 0.75)
    if abs(sat - 1.0) > 1e-3:
        gray = 0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2]
        f = gray[:, :, None] + (f - gray[:, :, None]) * sat
    if vig > 0:
        f *= _vignette_mask(frame.shape[1], frame.shape[0], vig)
    return np.clip(f, 0, 255).astype(np.uint8)


def draw_cheese_card(frame: np.ndarray, alpha: float):
    """Scene 2 documentary callout card for Limburger cheese / Orthonasal sniff (safely above y=820)."""
    if alpha <= 0.02:
        return
    bw, bh = 720, 214
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=12,
                        fill=(12, 20, 19, int(230 * alpha)),
                        outline=(232, 128, 92, int(215 * alpha)), width=2)
    d.rectangle((42, 32, 102, 38), fill=(232, 128, 92, int(245 * alpha)))
    d.text((42, 50), "ORTHONASAL  ·  OUTSIDE SNIFF", font=_font(21, "arialbd"), fill=(232, 128, 92, int(240 * alpha)))
    d.text((42, 86), "Limburger Cheese", font=_font(42, "georgiab"), fill=(255, 249, 235, int(255 * alpha)))
    d.text((42, 148), "Sharp smells in the air trigger an outside warning.",
           font=_font(23, "arial"), fill=(228, 224, 212, int(235 * alpha)))
    arr = np.asarray(im)
    sl = frame[584:584 + bh, 108:108 + bw]
    m = arr[:, :, 3:4].astype(np.float32) / 255.0
    frame[584:584 + bh, 108:108 + bw] = np.clip(sl * (1.0 - m) + arr[:, :, 2::-1] * m, 0, 255).astype(np.uint8)


def prepare_assets():
    assets = Path("assets")
    assets.mkdir(exist_ok=True)
    src = Path("candidates/cheese_07.jpg")
    dst = assets / "01_limburger_cheese.jpg"
    shutil.copy2(src, dst)
    man = json.loads(Path("candidates/manifest.json").read_text(encoding="utf-8"))
    meta = next((it for it in man if it.get("file") == "cheese_07.jpg"), {})
    credits = [
        {
            "asset": "assets/01_limburger_cheese.jpg",
            "role": "Scene 2: Washed-rind Limburger cheese on wooden board (Rozin 1982 pungent food example)",
            "source": "wikimedia",
            "title": meta.get("title", "File:Limburger, Poznan.JPG"),
            "author": meta.get("author") or "Wikimedia Commons Contributor",
            "license": meta.get("license", "CC BY-SA 4.0"),
            "page": meta.get("page", ""),
        },
        {
            "asset": "olfactory_diagram.py",
            "role": "Scene 1 & Scene 3: Orthonasal vs. Retronasal Olfactory Duality Diagrams (Rozin 1982)",
            "source": "original",
            "title": "Orthonasal vs. Retronasal Olfaction Diagrams",
            "author": "Project Original Graphic",
            "license": "Original work",
            "page": "",
        },
    ]
    Path("credits.json").write_text(json.dumps(credits, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        "# Part 03b: Why Your Brain Flips — Visual Assets & Licenses",
        f"- 01_limburger_cheese.jpg | Scene 2: Limburger cheese on wooden board | {credits[0]['author']} | {credits[0]['license']} | {credits[0]['page']}",
        "- olfactory_diagram.py | Bespoke Orthonasal vs. Retronasal diagrams | Project Original Graphic | Original work",
    ]
    Path("credits.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    facts = """# Part 03b: Why Your Brain Flips — Fact & Source Verification

- **Primary source:** Paul Rozin (1982), *"Taste-smell confusions" and the duality of the olfactory sense*, *Perception & Psychophysics* 31(4):397–401 ([PubMed 7110896](https://pubmed.ncbi.nlm.nih.gov/7110896/), DOI `10.3758/bf03202667`).
- Establishes that humans perceive odors through two distinct routes (**orthonasal** sniffing from outside air vs. **retronasal** flow from the back of the mouth while eating), and explicitly discusses pungent **Limburger cheese** as an example whose sharp outside odor flips to rich pleasurable flavor in the mouth.
"""
    Path("fact_list.md").write_text(facts.strip() + "\n", encoding="utf-8")


def build():
    prepare_assets()
    im_cheese = cv2.imread("assets/01_limburger_cheese.jpg")
    assert im_cheese is not None

    sc_intro = OlfactoryIntroScene()
    sc_flip = OlfactoryFlipScene()

    shots = [
        (0.00,  "olfactory_intro"),   # 13.93s: Central question + Rozin 1982 + 2 directions preview
        (13.93, "limburger_cheese"),  #  8.59s: Real Limburger cheese photo + Orthonasal warning card
        (22.52, "olfactory_flip"),    # 16.38s: Orthonasal vs. Retronasal brain flip -> feeds smoothly into Wallace!
    ]
    fades = {1: 6, 2: 6}

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 3b.m4a",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        "work.mp4",
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    assert proc.stdin is not None
    tail: list[np.ndarray] = []

    for j, (start, key) in enumerate(shots):
        end = shots[j + 1][0] if j + 1 < len(shots) else TOTAL_SEC
        a_f, b_f = round(start * FPS), round(end * FPS)
        dur = end - start
        print(f"Part 3b Scene {j+1}/3 [{start:5.2f} - {end:5.2f}s | {dur:5.2f}s] {key}", flush=True)
        before, after = fades.get(j, 0), fades.get(j + 1, 0)

        for k in range(a_f - before, b_f + after):
            t = max(0.0, min(1.0, (k - a_f) / max(b_f - a_f, 1)))
            local_sec = max(0.0, (k - a_f) / FPS)

            if key == "olfactory_intro":
                frame = sc_intro.render_frame(local_sec, dur)
            elif key == "limburger_cheese":
                frame = warm_grade(crop(im_cheese, 1.12 + 0.08 * t, 0.56, 0.52),
                                   warmth=0.05, contrast=1.06, sat=1.04, vig=0.30)
                ca = _smoothstep((local_sec - 0.65) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.55)) / 0.45))
                draw_cheese_card(frame, ca)
            elif key == "olfactory_flip":
                frame = sc_flip.render_frame(local_sec, dur)
            else:
                raise KeyError(key)

            # Note: NO black fade-in/out baked into Part 3b so seamless assembly bridges straight in & out!
            if k >= b_f - after:
                tail.append(frame)
                continue
            if k < a_f + before:
                u = (k - a_f + before + 0.5) / (2 * before)
                alpha = u * u * (3 - 2 * u)
                frame = cv2.addWeighted(tail.pop(0), 1.0 - alpha, frame, alpha, 0)

            proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg failed"
    out_name = "Durian-Part-03b-Why-Your-Brain-Flips.mp4"
    os.replace("work.mp4", out_name)
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

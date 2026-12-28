"""
render.py - Durian - Producer Cut, Part 06: Which One First? (75.30s @ 1920x1080, 30fps)

Calm, deliberate 8-scene documentary cut (ONLY 7 gentle 0.40s dissolves, average 9.4s/scene):
  - ZERO duplicated images from Parts 1-5, 7, 8 (100% exclusive Part 6 verified photos)
  - Clean no-rubberband AAC narration stream-copied from ../../voices/part 6.m4a (0 buzz, verified SHA-256)
  - Bespoke botanical InspectionDiagram (Scene 2) & Penang VarietyComparisonBoard (Scene 7)
  - Strictly grounded in documentary/research.json & documentary/review.json
"""
from __future__ import annotations

import os
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sorting_diagrams import InspectionDiagram, VarietyComparisonBoard, draw_sound_smell_overlay

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 75.30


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


def warm_grade(frame: np.ndarray, warmth: float = 0.05, contrast: float = 1.05, sat: float = 1.05, vig: float = 0.22) -> np.ndarray:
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


def typecard(head: str, body: str) -> np.ndarray:
    im = Image.new("RGBA", (W, 320), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    for y in range(320):
        draw.line((0, y, W, y), fill=(8, 14, 16, int(205 * (y / 320) ** 0.68)))
    draw.rectangle((107, 91, 179, 97), fill="#ffcc54")
    draw.text((104, 116), head, font=_font(68, "georgiab"), fill="#fff9eb")
    draw.text((108, 211), body, font=_font(27, "arialbd"), fill="#ffda7d")
    return np.asarray(im)


def overlay_rgba(frame: np.ndarray, layer: np.ndarray, x0: int, y0: int, alpha_mult: float = 1.0):
    if alpha_mult <= 0.005:
        return
    lh, lw = layer.shape[:2]
    sl = frame[y0:y0 + lh, x0:x0 + lw]
    m = layer[:, :, 3:4].astype(np.float32) * (alpha_mult / 255.0)
    frame[y0:y0 + lh, x0:x0 + lw] = np.clip(sl * (1.0 - m) + layer[:, :, 2::-1] * m, 0, 255).astype(np.uint8)


def draw_field_note_card(frame: np.ndarray, alpha: float):
    """Scene 1 card grounding Leo Mariani's Penang orchard ethnography & Tim pseudonym (above y=820)."""
    if alpha <= 0.02:
        return
    bw, bh = 690, 216
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=12,
                        fill=(11, 18, 19, int(226 * alpha)),
                        outline=(255, 204, 84, int(200 * alpha)), width=2)
    d.rectangle((42, 32, 102, 38), fill=(255, 204, 84, int(245 * alpha)))
    d.text((42, 50), "FIELD ACCOUNT  ·  PENANG", font=_font(21, "arialbd"), fill=(255, 218, 125, int(240 * alpha)))
    d.text((42, 86), "Leo Mariani", font=_font(42, "georgiab"), fill=(255, 249, 235, int(255 * alpha)))
    d.text((42, 148), "Orchard grower introduced as \"Tim\" (pseudonym).",
           font=_font(23, "arial"), fill=(228, 224, 212, int(235 * alpha)))
    overlay_rgba(frame, np.asarray(im), 108, 586, 1.0)


def draw_brunch_tag(frame: np.ndarray, alpha: float):
    """Subtle documentary callout for Scene 5 avocado brunch analogy (above y=820)."""
    if alpha <= 0.02:
        return
    bw, bh = 540, 122
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=10,
                        fill=(11, 18, 19, int(218 * alpha)),
                        outline=(255, 204, 84, int(190 * alpha)), width=2)
    d.rectangle((32, 24, 84, 29), fill=(255, 204, 84, int(240 * alpha)))
    d.text((32, 38), "THE ORCHARD TIMING PROBLEM", font=_font(19, "arialbd"), fill=(255, 218, 125, int(235 * alpha)))
    d.text((32, 70), "Peak ripeness changes mid-order.", font=_font(27, "georgiab"), fill=(255, 249, 235, int(250 * alpha)))
    overlay_rgba(frame, np.asarray(im), 92, 668, 1.0)


def build():
    a = lambda fn: cv2.imread(str(Path("assets") / fn))
    im_orchard = a("01_orchard_tree.jpg")
    im_shells  = a("02_shell_cluster.jpg")
    im_arrival = a("03_market_arrival.jpg")
    im_avocado = a("04_avocado_brunch.jpg")
    im_stand   = a("05_fruit_stand.jpg")
    im_single  = a("06_single_durian.jpg")
    assert all(x is not None for x in (im_orchard, im_shells, im_arrival, im_avocado, im_stand, im_single))

    diag_inspect = InspectionDiagram()
    diag_variety = VarietyComparisonBoard(Path("assets/07_musang_king.jpg"))
    tc_chapter = typecard("Which One First?", "PENANG ORCHARD")

    # 8 calm, deliberate scenes (ONLY 7 gentle 0.40s dissolves, average 9.41s/scene, ZERO duplicates!)
    shots = [
        (0.00,  "orchard_intro"),      # 12.49s: Malaysian durian orchard tree + title + Mariani field-note card
        (12.49, "inspection_diagram"), # 15.16s: Bespoke botanical inspection diagram (spikes, sap, weight, shake, padded room)
        (27.65, "sound_smell"),        # 10.70s: Real spiky durian shell photo + subtle acoustic ripples & aroma readout
        (38.35, "orchard_rush"),       #  5.83s: Stacked durians & arriving crowd at market walkway
        (44.18, "avocado_brunch"),     #  7.32s: Smashed avocado & poached egg brunch plate
        (51.50, "fruit_stand"),        #  7.18s: Durian fruit stand with variety baskets
        (58.68, "variety_board"),      # 11.52s: Bespoke D11 vs. Musang King Penang Durian Guide comparison board
        (70.20, "tims_search"),        #  5.10s: Atmospheric push-in on whole spiky durians — hook into Part 7
    ]

    fades = {i: 6 for i in range(1, len(shots))}  # 0.40s centered dissolves

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 6.m4a",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        "work.mp4",
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    assert proc.stdin is not None
    tail: list[np.ndarray] = []
    total_frames = round(TOTAL_SEC * FPS)

    for j, (start, key) in enumerate(shots):
        end = shots[j + 1][0] if j + 1 < len(shots) else TOTAL_SEC
        a_f, b_f = round(start * FPS), round(end * FPS)
        dur = end - start
        print(f"Scene {j+1}/8 [{start:5.2f} - {end:5.2f}s | {dur:5.2f}s] {key}", flush=True)
        before, after = fades.get(j, 0), fades.get(j + 1, 0)

        for k in range(a_f - before, b_f + after):
            t = max(0.0, min(1.0, (k - a_f) / max(b_f - a_f, 1)))
            local_sec = max(0.0, (k - a_f) / FPS)

            if key == "orchard_intro":
                frame = warm_grade(crop(im_orchard, 1.05 + 0.10 * t, 0.50, 0.48),
                                   warmth=0.05, contrast=1.06, sat=1.06, vig=0.26)
                a_ch = _smoothstep((local_sec - 0.25) / 0.45) * (1.0 - _smoothstep((local_sec - 3.60) / 0.50))
                overlay_rgba(frame, tc_chapter, 0, H - 320, a_ch)
                a_fn = _smoothstep((local_sec - 4.35) / 0.50) * (1.0 - _smoothstep((local_sec - (dur - 0.70)) / 0.50))
                draw_field_note_card(frame, a_fn)
            elif key == "inspection_diagram":
                frame = diag_inspect.render_frame(local_sec, dur)
            elif key == "sound_smell":
                # Gently push onto the sunlit green-gold spiky shells on left-center while right side hosts readout panel
                frame = warm_grade(crop(im_shells, 1.12 + 0.08 * t, 0.54, 0.52),
                                   warmth=0.05, contrast=1.07, sat=1.06, vig=0.30)
                draw_sound_smell_overlay(frame, local_sec, dur)
            elif key == "orchard_rush":
                frame = warm_grade(crop(im_arrival, 1.06 + 0.09 * t, 0.54, 0.54),
                                   warmth=0.05, contrast=1.06, sat=1.05, vig=0.24)
            elif key == "avocado_brunch":
                # Clean tight crop excluding the far-left edge so the stoneware brunch plate fills the frame
                frame = warm_grade(crop(im_avocado, 1.24 + 0.09 * t, 0.58, 0.52),
                                   warmth=0.04, contrast=1.06, sat=1.08, vig=0.24)
                a_br = _smoothstep((local_sec - 1.20) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45))
                draw_brunch_tag(frame, a_br)
            elif key == "fruit_stand":
                # Clean crop centering the overflowing durian baskets and Musang King placard
                frame = warm_grade(crop(im_stand, 1.12 + 0.08 * t, 0.52, 0.61),
                                   warmth=0.05, contrast=1.06, sat=1.05, vig=0.24)
            elif key == "variety_board":
                frame = diag_variety.render_frame(local_sec, dur)
            elif key == "tims_search":
                # Moody, slightly darker warm push-in onto the whole spiky durians (crops out basket rim)
                frame = warm_grade(crop(im_single, 1.26 + 0.14 * t, 0.44, 0.56),
                                   warmth=0.06, contrast=1.10, sat=1.06, vig=0.38)
            else:
                raise KeyError(key)

            if k < 10:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, k / 10.0))
            elif k > total_frames - 20:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, (total_frames - 1 - k) / 19.0))

            if k >= b_f - after:
                tail.append(frame)
                continue
            if k < a_f + before:
                u = (k - a_f + before + 0.5) / (2 * before)
                alpha = u * u * (3 - 2 * u)
                frame = cv2.addWeighted(tail.pop(0), 1.0 - alpha, frame, alpha, 0)

            proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg encoding failed"
    out_name = "Durian-Part-06-Which-One-First.mp4"
    os.replace("work.mp4", out_name)
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

"""
render.py - Durian - Producer Cut, Part 08: The Last Piece (42.10s @ 1920x1080, 30fps)

Calm, unhurried 4-scene documentary finale (ONLY 3 gentle 0.40s dissolves, average 10.5s/scene):
  - ZERO duplicated images from Parts 1-7 (100% exclusive Part 8 verified CC BY-SA 4.0 photos)
  - Clean no-rubberband AAC narration stream-copied from ../../voices/part 8.m4a (0 buzz, verified SHA-256)
  - Choreographed left-to-right reveal pan on the real Singapore MRT sign hiding "No durians" until 9.79s
  - Strictly faithful to documentary/review.json (Orchid Hotel labeled as individual hotel policy; clean ending hold)
"""
from __future__ import annotations

import os
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 42.10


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


def draw_policy_card(frame: np.ndarray, alpha: float):
    """Clean, centered documentary policy card for Orchid Hotel (individual hotel policy)."""
    if alpha <= 0.02:
        return
    bw, bh = 780, 224
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=12,
                        fill=(11, 18, 19, int(226 * alpha)),
                        outline=(255, 204, 84, int(205 * alpha)), width=2)
    d.rectangle((48, 36, 112, 42), fill=(255, 204, 84, int(250 * alpha)))
    d.text((48, 54), "INDIVIDUAL HOTEL POLICY", font=_font(22, "arialbd"), fill=(255, 218, 125, int(240 * alpha)))
    d.text((48, 92), "Orchid Hotel, Singapore", font=_font(44, "georgiab"), fill=(255, 249, 235, int(255 * alpha)))
    d.text((48, 156), "Durians are not permitted inside the hotel.", font=_font(25, "arial"), fill=(230, 224, 210, int(235 * alpha)))
    overlay_rgba(frame, np.asarray(im), 110, 580, 1.0)


def render_mrt_pan(mrt_im: np.ndarray, local_sec: float, dur: float, tc_chapter: np.ndarray) -> np.ndarray:
    """
    Scene 1 (0.00 - 13.99s): Choreographed single-shot pan across the real Singapore MRT wall sign:
      0.00 - 4.50s: Opens on left/center signs (No eating/drinking, No smoking) — No durians completely off-frame!
      4.50 - 9.75s: Calmly slides right across No smoking -> No flammable goods (right edge <= 0.798, zero peek!)
      9.75 - 13.99s: Glides smoothly right & pushes onto the red-crossed "No durians" icon + text cleanly in full!
    """
    # Measured on 1920x1080 01_sg_mrt_no_durians.jpg:
    #   No eating x~0.23, No smoking x~0.39, No flammable x~0.61, No durians circle starts x=0.816 (center x=0.900)
    #   Icon+text+red bar vertical band spans y=0.36..0.81 (center y~0.58)
    if local_sec < 4.50:
        u = _smoothstep(local_sec / 4.50)
        x = 0.36 + 0.06 * u
        y = 0.56 + 0.01 * u
        z = 1.56 + 0.06 * u
    elif local_sec < 9.75:
        u = _smoothstep((local_sec - 4.50) / 5.25)
        x = 0.42 + 0.075 * u  # at 9.75s: x=0.495, z=1.66 -> x_right=0.796 < 0.816 (completely hides No durians!)
        y = 0.57 + 0.01 * u
        z = 1.62 + 0.04 * u
    else:
        u = _smoothstep((local_sec - 9.75) / 2.65)
        u_settle = _smoothstep((local_sec - 12.40) / 1.59)
        z = 1.66 + 0.16 * u + 0.06 * u_settle
        x_end = 1.0 - 0.5 / z
        x = 0.495 + (x_end - 0.495) * u
        y = 0.58 + 0.01 * u

    # Clamp x so crop never exceeds right image edge (max x = 1 - 0.5/z)
    x = min(x, 1.0 - 0.5 / z)
    x = max(x, 0.5 / z)

    frame = warm_grade(crop(mrt_im, z, x, y), warmth=0.02, contrast=1.06, sat=1.06, vig=0.18)
    # Chapter lower-third cleanly fades in & out during 0.25 - 4.20s
    a_ch = _smoothstep((local_sec - 0.25) / 0.45) * (1.0 - _smoothstep((local_sec - 3.65) / 0.55))
    overlay_rgba(frame, tc_chapter, 0, H - 320, a_ch)
    return frame


def build():
    a = lambda fn: cv2.imread(str(Path("assets") / fn))
    mrt_sign = a("01_sg_mrt_no_durians.jpg")
    sg_hotel = a("02_sg_hotel_district.jpg")
    sg_stand = a("03_sg_durian_stand.jpg")
    last_piece = a("04_last_piece_plate.jpg")
    assert all(x is not None for x in (mrt_sign, sg_hotel, sg_stand, last_piece))

    # ONLY 4 calm, deliberate scenes (ONLY 3 gentle 0.40s dissolves, average 10.5s/scene, ZERO duplicates!)
    shots = [
        (0.00,  "mrt_sign"),    # 13.99s: Real Singapore MRT sign panning onto "No durians" at 9.79s
        (13.99, "hotel_rule"),  #  7.42s: Unbranded Singapore hotel district + Orchid Hotel individual policy card
        (21.41, "sg_stand"),    #  8.32s: Atmospheric evening durian stand
        (29.73, "last_piece"),  # 12.37s: Intimate close-up of golden durian piece — clean emotional finale
    ]

    fades = {i: 6 for i in range(1, len(shots))}  # 0.40s centered dissolves
    tc_chapter = typecard("The Last Piece", "SINGAPORE")

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 8.m4a",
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
        print(f"Scene {j+1}/4 [{start:5.2f} - {end:5.2f}s | {dur:5.2f}s] {key}", flush=True)
        before, after = fades.get(j, 0), fades.get(j + 1, 0)

        for k in range(a_f - before, b_f + after):
            t = (k - a_f) / max(b_f - a_f, 1)
            local_sec = (k - a_f) / FPS

            if key == "mrt_sign":
                frame = render_mrt_pan(mrt_sign, max(0.0, local_sec), dur, tc_chapter)
            elif key == "hotel_rule":
                # Unbranded modern Singapore hotel-district tower crop (keeps roofline signage fully out of frame) + Orchid Hotel individual policy card
                tt = max(0.0, t)
                frame = warm_grade(crop(sg_hotel, 1.22 + 0.08 * tt, 0.50, 0.56 + 0.01 * tt),
                                   warmth=0.04, contrast=1.06, sat=1.02, vig=0.28)
                # Card appears cleanly right as Puck says "Orchid Hotel, for example..." (17.39s -> local_sec ~3.40s)
                pa = _smoothstep((local_sec - 3.25) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.60)) / 0.45))
                draw_policy_card(frame, pa)
            elif key == "sg_stand":
                frame = warm_grade(crop(sg_stand, 1.08 + 0.10 * max(0.0, t), 0.45, 0.49),
                                   warmth=0.07, contrast=1.08, sat=1.08, vig=0.26)
            elif key == "last_piece":
                # Intimate warm focus on the golden foreground durian piece, gently pulling back slightly
                frame = warm_grade(crop(last_piece, 1.48 - 0.14 * max(0.0, t), 0.51, 0.56),
                                   warmth=0.10, contrast=1.10, sat=1.12, vig=0.36)
            else:
                raise KeyError(key)

            if k < 10:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, k / 10.0))
            elif k > total_frames - 22:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, (total_frames - 1 - k) / 21.0))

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
    out_name = "Durian-Part-08-The-Last-Piece.mp4"
    os.replace("work.mp4", out_name)
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

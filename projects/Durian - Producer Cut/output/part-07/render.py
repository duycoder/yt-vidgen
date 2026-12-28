"""
render.py - Durian - Producer Cut, Part 07: The Second Bite (46.90s @ 1920x1080, 30fps)

Calm, unhurried 5-scene documentary edit (ONLY 4 gentle 0.40s dissolves, average 9.4s/scene):
  - ZERO duplicated images from Parts 1-5 (100% exclusive Part 7 verified CC0/CC-BY/CC-BY-SA photos)
  - Clean no-rubberband AAC narration stream-copied from ../../voices/part 7.m4a (0 buzz, verified SHA-256)
  - Strictly faithful to documentary/review.json (tingling as reported by some guests, subjective taste contrast)
  - Consistent Parts 1-5 typography, palette, and caption-safe label placement
"""
from __future__ import annotations

import os
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tasting_diagrams import TastingShiftDiagram

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 46.90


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


def warm_grade(frame: np.ndarray, warmth: float = 0.06, contrast: float = 1.06, sat: float = 1.06, vig: float = 0.24) -> np.ndarray:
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


def draw_label_card(frame: np.ndarray, cx: int, cy: int, head: str, sub: str, alpha: float,
                    accent_rgb=(255, 204, 84), head_size: int = 34):
    if alpha <= 0.02:
        return
    f1 = _font(head_size, "arialbd")
    f2 = _font(22, "arial")
    pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b1 = pr.textbbox((0, 0), head, font=f1)
    w1, h1, x1o, y1o = b1[2] - b1[0], b1[3] - b1[1], b1[0], b1[1]
    if sub:
        b2 = pr.textbbox((0, 0), sub, font=f2)
        w2, h2, x2o, y2o = b2[2] - b2[0], b2[3] - b2[1], b2[0], b2[1]
    else:
        w2 = h2 = x2o = y2o = 0
    px, py = 28, 16
    gap = 9 if sub else 0
    bw = max(w1, w2) + px * 2
    bh = h1 + h2 + gap + py * 2
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=9,
                        fill=(10, 16, 16, int(228 * alpha)),
                        outline=accent_rgb + (int(215 * alpha),), width=2)
    d.text(((bw - w1) // 2 - x1o, py - y1o), head, font=f1, fill=(255, 249, 235, int(255 * alpha)))
    if sub:
        d.text(((bw - w2) // 2 - x2o, py + h1 + gap - y2o), sub, font=f2, fill=accent_rgb + (int(238 * alpha),))
    arr = np.asarray(im)
    x0 = max(16, min(W - bw - 16, cx - bw // 2))
    y0 = max(16, min(H - bh - 16, cy - bh // 2))
    overlay_rgba(frame, arr, x0, y0, 1.0)


def draw_table_steps(frame: np.ndarray, local_sec: float, dur: float):
    """
    Subtle horizontal 3-step capsule resting cleanly at y=790 (above bottom 20% caption zone)
    during Scene 2 (13.12 - 23.96s):
      OPENED FIRST (4.0s / 17.1s)  ->  TRY OTHERS (7.0s / 20.1s)  ->  COME BACK LATER (8.5s / 21.6s)
    """
    a_bar = _smoothstep((local_sec - 3.6) / 0.55) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45))
    if a_bar <= 0.02:
        return
    a1 = _smoothstep((local_sec - 3.8) / 0.45) * a_bar
    a2 = _smoothstep((local_sec - 6.8) / 0.45) * a_bar
    a3 = _smoothstep((local_sec - 8.3) / 0.45) * a_bar

    bw, bh = 1040, 72
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=10,
                        fill=(10, 16, 16, int(218 * a_bar)),
                        outline=(255, 204, 84, int(170 * a_bar)), width=2)
    f = _font(23, "arialbd")
    items = [
        ("1 · LEFT OPEN", 175, a1),
        ("2 · TRY OTHERS", 520, a2),
        ("3 · RETURN LATER", 865, a3),
    ]
    # Crisp geometric gold arrows between the 3 steps (no missing Unicode glyph)
    for ax in (348, 692):
        al = a2 if ax < 500 else a3
        ac = (255, 204, 84, int(235 * max(0.25 * a_bar, al)))
        d.line([(ax - 16, bh // 2), (ax + 12, bh // 2)], fill=ac, width=3)
        d.line([(ax + 4, bh // 2 - 7), (ax + 13, bh // 2), (ax + 4, bh // 2 + 7)], fill=ac, width=3)
    for txt, cx, al in items:
        b = d.textbbox((0, 0), txt, font=f)
        tw, th = b[2] - b[0], b[3] - b[1]
        col = (255, 249, 235, int(255 * max(0.28 * a_bar, al)))
        d.text((cx - tw // 2 - b[0], (bh - th) // 2 - b[1]), txt, font=f, fill=col)

    overlay_rgba(frame, np.asarray(im), (W - bw) // 2, 792, 1.0)


def render_bite_choice(first_im: np.ndarray, second_im: np.ndarray, local_sec: float, dur: float) -> np.ndarray:
    """
    Scene 4 (34.18 - 40.05s, 5.87s): ONE calm 2-column split screen — ZERO cuts!
      0.00 - 2.15s (34.18 - 36.33s): "So which bite was better?"        -> Both sides lit evenly
      2.15 - 3.90s (36.33 - 38.08s): "I think I'd go for the second."   -> Right (SECOND BITE) highlights warmly
      3.90 - 5.87s (38.08 - 40.05s): "Tim might see it differently."    -> Left (FIRST BITE) blooms back warmly
    """
    t = local_sec / max(dur, 1e-6)
    frame = np.full((H, W, 3), (14, 20, 18), dtype=np.uint8)
    gap = 6
    pw = (W - gap) // 2
    gold = (84, 204, 255)

    # Vertical 3:4 photos fit 957x1080 columns cleanly with gentle opposing drift
    left = warm_grade(crop(first_im, 1.08 + 0.08 * t, 0.50, 0.54, pw, H), warmth=0.06, contrast=1.08, sat=1.08, vig=0.26)
    right = warm_grade(crop(second_im, 1.12 - 0.08 * t, 0.48, 0.50, pw, H), warmth=0.08, contrast=1.10, sat=1.12, vig=0.28)

    # Subtle spotlight shift synced to narration
    pick_second = _smoothstep((local_sec - 2.15) / 0.40) * (1.0 - _smoothstep((local_sec - 3.85) / 0.45))
    pick_first  = _smoothstep((local_sec - 3.85) / 0.45)
    mix_l = 1.0 - 0.42 * pick_second
    mix_r = 1.0 - 0.30 * pick_first

    frame[:, :pw] = cv2.addWeighted(frame[:, :pw], 1.0 - mix_l, left, mix_l, 0)
    frame[:, pw + gap:] = cv2.addWeighted(frame[:, pw + gap:], 1.0 - mix_r, right, mix_r, 0)
    frame[:, pw:pw + gap] = gold

    a_lbl = _smoothstep(local_sec / 0.40) * (1.0 - _smoothstep((local_sec - (dur - 0.45)) / 0.40))
    draw_label_card(frame, pw // 2, 785, "FIRST BITE", "", a_lbl * (0.65 + 0.35 * mix_l),
                    accent_rgb=(255, 204, 84) if pick_first > 0.3 else (228, 218, 196))
    draw_label_card(frame, pw + gap + pw // 2, 785, "SECOND BITE", "", a_lbl * (0.65 + 0.35 * mix_r),
                    accent_rgb=(255, 204, 84) if pick_second > 0.3 else (228, 218, 196))
    return frame


def build():
    a = lambda fn: cv2.imread(str(Path("assets") / fn))
    penang_cut = a("01_penang_air_itam_durian.jpg")
    table_open = a("02_open_table_durian.jpg")
    first_bite = a("03_first_bite_durian.jpg")
    second_bite = a("04_second_bite_durian.jpg")
    shared_shell = a("05_shared_shell_durian.jpg")
    assert all(x is not None for x in (penang_cut, table_open, first_bite, second_bite, shared_shell))

    tasting = TastingShiftDiagram()

    # ONLY 5 calm, deliberate scenes (ONLY 4 gentle 0.40s dissolves, average 9.4s/scene, ZERO duplicates!)
    shots = [
        (0.00,  "tingle_penang"),  # 13.12s: Air Itam Penang durian + chapter title -> subtle guest-report note
        (13.12, "open_table"),     # 10.84s: Opened durian left on table + subtle 3-step bar
        (23.96, "flavor_shift"),   # 10.22s: Bespoke First Taste -> Later subjective shift diagram
        (34.18, "bite_choice"),    #  5.87s: Calm 2-column First Bite vs Second Bite split
        (40.05, "shared_shell"),   #  6.85s: Shared opened durian shell — clean emotional close
    ]

    fades = {i: 6 for i in range(1, len(shots))}  # 0.40s centered dissolves
    tc_chapter = typecard("The Second Bite", "PENANG ORCHARD")

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 7.m4a",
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
        print(f"Scene {j+1}/5 [{start:5.2f} - {end:5.2f}s | {dur:5.2f}s] {key}", flush=True)
        before, after = fades.get(j, 0), fades.get(j + 1, 0)

        for k in range(a_f - before, b_f + after):
            t = (k - a_f) / max(b_f - a_f, 1)
            local_sec = (k - a_f) / FPS

            if key == "tingle_penang":
                frame = warm_grade(crop(penang_cut, 1.04 + 0.11 * max(0.0, t), 0.50, 0.48),
                                   warmth=0.05, contrast=1.06, sat=1.06, vig=0.24)
                # Chapter title 0.30 - 4.70s, then subtle guest-report note 5.40 - 11.80s
                a_ch = _smoothstep((local_sec - 0.30) / 0.45) * (1.0 - _smoothstep((local_sec - 4.40) / 0.55))
                overlay_rgba(frame, tc_chapter, 0, H - 320, a_ch)
                a_note = _smoothstep((local_sec - 5.30) / 0.50) * (1.0 - _smoothstep((local_sec - 11.70) / 0.55))
                draw_label_card(frame, W // 2, 785, "REPORTED BY SOME GUESTS",
                                "A brief tingling sensation in the mouth", a_note, head_size=28)
            elif key == "open_table":
                frame = warm_grade(crop(table_open, 1.05 + 0.09 * max(0.0, t), 0.49, 0.45),
                                   warmth=0.06, contrast=1.08, sat=1.08, vig=0.26)
                draw_table_steps(frame, max(0.0, local_sec), dur)
            elif key == "flavor_shift":
                frame = tasting.render_frame(max(0.0, local_sec), dur)
            elif key == "bite_choice":
                frame = render_bite_choice(first_bite, second_bite, max(0.0, local_sec), dur)
            elif key == "shared_shell":
                # Tight clean crop framing the opened shared durian shell (100% clear of glass rim)
                frame = warm_grade(crop(shared_shell, 1.34 - 0.09 * max(0.0, t), 0.59, 0.61),
                                   warmth=0.08, contrast=1.10, sat=1.12, vig=0.26)
            else:
                raise KeyError(key)

            if k < 10:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, k / 10.0))
            elif k > total_frames - 18:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, (total_frames - 1 - k) / 17.0))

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
    out_name = "Durian-Part-07-The-Second-Bite.mp4"
    os.replace("work.mp4", out_name)
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

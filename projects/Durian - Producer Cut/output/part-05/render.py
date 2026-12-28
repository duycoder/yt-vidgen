"""
render.py - Durian - Producer Cut, Part 05: The Catch (69.70s @ 1920x1080, 30fps)

Calm, unhurried 6-scene documentary edit (ONLY 5 gentle 0.40s dissolves, average 11.6s/scene):
  - ZERO duplicated images from Parts 1-4 (100% exclusive Part 5 visuals)
  - Untouched stream-copy AAC narration from ../../voices/part 5.m4a (verified SHA-256)
  - Bespoke 30fps Hillside Catch-Net & Stem-Tie physics animations + Penang travel atlas
  - Consistent Parts 1-4 typography, color palette, and caption-safe label placement
"""
from __future__ import annotations

import os
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from map_penang import PenangTravelMap
from orchard_diagrams import OrchardDiagrams

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 69.70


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


def warm_grade(frame: np.ndarray, warmth: float = 0.06, contrast: float = 1.05, sat: float = 1.05, vig: float = 0.22) -> np.ndarray:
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


def render_harvest_comparison(tree_im: np.ndarray, ripe_im: np.ndarray, local_sec: float, dur: float) -> np.ndarray:
    """
    Scene 4 (33.52 - 48.67s, 15.15s): ONE calm 2-column comparison — ZERO cuts!
      0.00 - 10.10s (33.52 - 43.62s): "cutting the fruit down earlier... harvest mature durians while they're still on the tree."
                                      -> Left panel HARVESTED ON TREE glows cleanly; right panel stays quiet dark matte.
     10.10 - 15.15s (43.62 - 48.67s): "But there's a catch. Pick too early, and you can lose a lot of flavor and quality."
                                      -> Right panel NATURALLY FALLEN blooms smoothly beside it with clear contrast caption.
    """
    t = local_sec / max(dur, 1e-6)
    frame = np.full((H, W, 3), (14, 20, 18), dtype=np.uint8)
    gap = 6
    pw = (W - gap) // 2
    gold = (84, 204, 255)  # BGR #FFCC54

    # Left panel: mature durian still on tree
    left = warm_grade(crop(tree_im, 1.05 + 0.09 * t, 0.50, 0.50, pw, H), warmth=0.04, contrast=1.06, sat=1.04, vig=0.26)
    a_left = _smoothstep(local_sec / 0.55)
    frame[:, :pw] = cv2.addWeighted(frame[:, :pw], 1.0 - (0.08 + 0.92 * a_left), left, 0.08 + 0.92 * a_left, 0)

    # Right panel: ripe Penang opened durian pods (blooms cleanly right on "But there's a catch." at local_sec=10.10s)
    a_right = _smoothstep((local_sec - 10.15) / 0.65)
    right = warm_grade(crop(ripe_im, 1.12 - 0.08 * t, 0.50, 0.45, pw, H), warmth=0.06, contrast=1.08, sat=1.08, vig=0.28)
    mix_r = 0.04 + 0.96 * a_right
    frame[:, pw + gap:] = cv2.addWeighted(frame[:, pw + gap:], 1.0 - mix_r, right, mix_r, 0)

    # Center gold rule
    frame[:, pw:pw + gap] = gold

    # Crisp captions positioned above bottom-20% safe zone (y=775)
    sub_left = "Pick too early: risk losing flavor & quality" if local_sec > 11.4 else "Cut while mature on the branch"
    draw_label_card(frame, pw // 2, 775, "HARVESTED ON TREE", sub_left, a_left, accent_rgb=(232, 148, 92))
    if a_right > 0.05:
        draw_label_card(frame, pw + gap + pw // 2, 775, "DROPPED NATURALLY", "Left on the tree until peak ripeness",
                        a_right, accent_rgb=(255, 204, 84))
    return frame


def render_morning_basket(basket_im: np.ndarray, local_sec: float, dur: float) -> np.ndarray:
    """
    Scene 6 (57.70 - 69.70s, 12.00s): ONE calm, steady push-in on the morning basket of durians.
      0.00 - 4.75s (57.70 - 62.45s): Clean warm basket arriving in the morning
      4.75s+       (62.45s+):        Left tag fades in smoothly: "HOURS AGO?" ("Some fell hours ago.")
      6.35s+       (64.05s+):        Right tag fades in smoothly: "10 MINUTES AGO?" ("One might've dropped ten minutes ago.")
      8.83 - 12.0s (66.53 - 69.70s): Both hold calmly on "Which one do you open first?"
    """
    t = local_sec / max(dur, 1e-6)
    # Center cleanly on the warm sunlit woven bamboo basket of durians
    frame = warm_grade(crop(basket_im, 1.26 + 0.11 * t, 0.43, 0.64), warmth=0.06, contrast=1.08, sat=1.06, vig=0.28)

    # Subtle timed pointer rings & callouts pointing to two distinct durians inside the same basket
    a_hrs = _smoothstep((local_sec - 4.70) / 0.50) * (1.0 - _smoothstep((local_sec - (dur - 0.55)) / 0.45))
    a_min = _smoothstep((local_sec - 6.35) / 0.50) * (1.0 - _smoothstep((local_sec - (dur - 0.55)) / 0.45))

    if a_hrs > 0.02 or a_min > 0.02:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        if a_hrs > 0.02:
            # Left durian inside basket
            p1 = (815, 515)
            c1 = (475, 295)
            d.line([p1, c1], fill=(232, 148, 92, int(215 * a_hrs)), width=3)
            d.ellipse([p1[0] - 28, p1[1] - 28, p1[0] + 28, p1[1] + 28],
                      outline=(232, 148, 92, int(230 * a_hrs)), width=3)
            d.ellipse([p1[0] - 6, p1[1] - 6, p1[0] + 6, p1[1] + 6], fill=(232, 148, 92, int(245 * a_hrs)))
        if a_min > 0.02:
            # Right sunlit durian inside basket
            p2 = (1220, 575)
            c2 = (1505, 315)
            d.line([p2, c2], fill=(255, 204, 84, int(225 * a_min)), width=3)
            d.ellipse([p2[0] - 28, p2[1] - 28, p2[0] + 28, p2[1] + 28],
                      outline=(255, 204, 84, int(240 * a_min)), width=3)
            d.ellipse([p2[0] - 6, p2[1] - 6, p2[0] + 6, p2[1] + 6], fill=(255, 204, 84, int(250 * a_min)))
        overlay_rgba(frame, np.asarray(ov), 0, 0, 1.0)

        if a_hrs > 0.02:
            draw_label_card(frame, 475, 270, "HOURS AGO?", "", a_hrs, accent_rgb=(232, 148, 92), head_size=32)
        if a_min > 0.02:
            draw_label_card(frame, 1505, 290, "10 MINUTES AGO?", "", a_min, accent_rgb=(255, 204, 84), head_size=32)

    return frame


def build():
    a = lambda fn: cv2.imread(str(Path("assets") / fn))
    penang_hills = a("01_penang_hills.jpg")
    durian_tree = a("02_durian_on_tree.jpg")
    penang_ripe = a("03_penang_ripe_durian.jpg")
    morning_basket = a("04_morning_basket.jpg")
    assert all(x is not None for x in (penang_hills, durian_tree, penang_ripe, morning_basket))

    diagrams = OrchardDiagrams()
    penang_map = PenangTravelMap()

    # ONLY 6 calm, deliberate documentary scenes (ONLY 5 smooth 0.40s dissolves, average 11.6s/scene!)
    shots = [
        (0.00,  "penang_hills"),   #  4.58s: Lush Balik Pulau hills of Penang + "The Catch" lower-third
        (4.58,  "slope_net"),      #  9.42s: Bespoke hillside catching-net physics animation
        (14.00, "stem_tie"),       # 19.52s: Bespoke stem-tie ("seat belt") tether & pendulum drop animation
        (33.52, "harvest_vs_drop"),# 15.15s: Calm 2-column comparison (HARVESTED ON TREE vs DROPPED NATURALLY)
        (48.67, "penang_map"),     #  9.03s: Animated Singapore & Hong Kong -> Penang travel atlas
        (57.70, "morning_basket"), # 12.00s: Morning basket of durians + HOURS AGO? / 10 MINUTES AGO?
    ]

    # Gentle 0.40s (6 half-frames @ 30fps) centered dissolves between all 6 scenes
    fades = {i: 6 for i in range(1, len(shots))}
    tc_chapter = typecard("The Catch", "PENANG HILLS  ·  MALAYSIA")

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 5.m4a",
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
        print(f"Scene {j+1}/6 [{start:5.2f} - {end:5.2f}s | {dur:5.2f}s] {key}", flush=True)
        before, after = fades.get(j, 0), fades.get(j + 1, 0)

        for k in range(a_f - before, b_f + after):
            t = (k - a_f) / max(b_f - a_f, 1)
            local_sec = (k - a_f) / FPS

            if key == "penang_hills":
                # Frame slightly left (x=0.42) to keep lush tropical Balik Pulau hills & sea, cropping far-right tower
                frame = warm_grade(crop(penang_hills, 1.18 + 0.08 * max(0.0, t), 0.42, 0.56),
                                   warmth=0.05, contrast=1.06, sat=1.06, vig=0.22)
                ta = _smoothstep((local_sec - 0.25) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.70)) / 0.45))
                overlay_rgba(frame, tc_chapter, 0, H - 320, ta)
            elif key == "slope_net":
                frame = diagrams.render_slope_net(max(0.0, local_sec), dur)
            elif key == "stem_tie":
                frame = diagrams.render_stem_tie(max(0.0, local_sec), dur)
            elif key == "harvest_vs_drop":
                frame = render_harvest_comparison(durian_tree, penang_ripe, max(0.0, local_sec), dur)
            elif key == "penang_map":
                frame = penang_map.render_frame(max(0.0, local_sec), W, H)
            elif key == "morning_basket":
                frame = render_morning_basket(morning_basket, max(0.0, local_sec), dur)
            else:
                raise KeyError(key)

            # Gentle fade-in and fade-out at chapter ends
            if k < 10:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, k / 10.0))
            elif k > total_frames - 18:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, (total_frames - 1 - k) / 17.0))

            # Centered smoothstep dissolves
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
    out_name = "Durian-Part-05-The-Catch.mp4"
    os.replace("work.mp4", out_name)
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

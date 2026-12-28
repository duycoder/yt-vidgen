"""
render_v2.py - Durian - Producer Cut, Part 04 v2: A Taste of Borneo (77.30s @ 1920x1080, 30fps)

Redesigned directly from user review of v1:
- Calm, unhurried documentary pacing: ONLY 9 scenes and 8 gentle 0.40s dissolves (avg 8.6s/scene, shortest 4.15s)
- ZERO duplicated images from Parts 1, 2, or 3 (100% exclusive Part 4 verified PD/CC0/CC-BY/CC-BY-SA visuals)
- Multi-item beats happen smoothly INSIDE one continuous visual space (2x2 Preservation Grid, 4-column Tasting Board)
  instead of rapid-fire cuts
- Untouched stream-copy AAC narration from ../../voices/part 4.m4a
"""
from __future__ import annotations

import os
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from book_1869 import BookPlate1869
from map_borneo import BorneoMapRenderer

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 77.30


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


def warm_grade(frame: np.ndarray, warmth: float = 0.06, contrast: float = 1.04, sat: float = 1.04, vig: float = 0.22) -> np.ndarray:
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


def archive_badge(text: str) -> np.ndarray:
    f = _font(22, "arialbd")
    pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b = pr.textbbox((0, 0), text, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    bw, bh = tw + 38, th + 22
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=5, fill=(14, 21, 20, 195), outline=(255, 204, 84, 125), width=1)
    d.text((19 - b[0], 11 - b[1]), text, font=f, fill=(242, 234, 212, 240))
    return np.asarray(im)


def overlay_rgba(frame: np.ndarray, layer: np.ndarray, x0: int, y0: int, alpha_mult: float = 1.0):
    if alpha_mult <= 0.005:
        return
    lh, lw = layer.shape[:2]
    sl = frame[y0:y0 + lh, x0:x0 + lw]
    m = layer[:, :, 3:4].astype(np.float32) * (alpha_mult / 255.0)
    frame[y0:y0 + lh, x0:x0 + lw] = np.clip(sl * (1.0 - m) + layer[:, :, 2::-1] * m, 0, 255).astype(np.uint8)


def draw_pill(frame: np.ndarray, cx: int, cy: int, label: str, alpha: float = 1.0, font_size: int = 32):
    if alpha <= 0.02:
        return
    f = _font(font_size, "arialbd")
    pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b = pr.textbbox((0, 0), label, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    bw, bh = tw + 46, th + 26
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=8,
                        fill=(10, 16, 16, int(228 * alpha)),
                        outline=(255, 204, 84, int(215 * alpha)), width=2)
    d.text((23 - b[0], 13 - b[1]), label, font=f, fill=(255, 249, 235, int(255 * alpha)))
    arr = np.asarray(im)
    px = max(12, min(W - bw - 12, cx - bw // 2))
    py = max(12, min(H - bh - 12, cy - bh // 2))
    overlay_rgba(frame, arr, px, py, 1.0)


def build_wallace_gallery(p1862: np.ndarray, p1869: np.ndarray, map1869: np.ndarray) -> np.ndarray:
    """Museum-grade archival diptych pairing Wallace's 1862 Singapore & c.1869 NHM portraits."""
    cw, ch = 2240, 1260
    bg = crop(map1869, 1.05, 0.35, 0.45, cw, ch).astype(np.float32)
    slate = np.full((ch, cw, 3), (22, 26, 23), dtype=np.float32)
    canvas = np.clip(slate * 0.86 + bg * 0.14, 0, 255).astype(np.uint8)
    canvas = (canvas.astype(np.float32) * _vignette_mask(cw, ch, 0.35)).astype(np.uint8)

    h2, w2 = p1862.shape[:2]
    crop1862 = p1862[int(h2 * 0.04):int(h2 * 0.83), int(w2 * 0.14):int(w2 * 0.87)]
    ph = 670
    w_left = int(crop1862.shape[1] * ph / crop1862.shape[0])
    w_right = int(p1869.shape[1] * ph / p1869.shape[0])
    im_left = cv2.resize(crop1862, (w_left, ph), interpolation=cv2.INTER_AREA)
    im_right = warm_grade(cv2.resize(p1869, (w_right, ph), interpolation=cv2.INTER_CUBIC),
                          warmth=0.05, contrast=1.04, sat=0.90, vig=0.12)

    gap = 68
    total_w = w_left + gap + w_right
    x_left = (cw - total_w) // 2
    x_right = x_left + w_left + gap
    y_top = (ch - ph) // 2 - 110

    def paste_framed(im: np.ndarray, x: int, y: int, cap: str):
        ih, iw = im.shape[:2]
        mat = 18
        cv2.rectangle(canvas, (x - mat + 10, y - mat + 14), (x + iw + mat + 14, y + ih + mat + 46), (8, 10, 10), -1)
        cv2.rectangle(canvas, (x - mat, y - mat), (x + iw + mat, y + ih + mat + 32), (218, 226, 232), -1)
        cv2.rectangle(canvas, (x - mat, y - mat), (x + iw + mat, y + ih + mat + 32), (105, 148, 178), 2)
        canvas[y:y + ih, x:x + iw] = im
        pil = Image.fromarray(canvas[y + ih + 2:y + ih + 46, x - mat:x + iw + mat][:, :, ::-1])
        d = ImageDraw.Draw(pil)
        f = _font(21, "arialbd")
        b = d.textbbox((0, 0), cap, font=f)
        d.text(((pil.width - (b[2] - b[0])) // 2, 10), cap, font=f, fill=(52, 48, 42))
        canvas[y + ih + 2:y + ih + 46, x - mat:x + iw + mat] = np.asarray(pil)[:, :, ::-1]

    paste_framed(im_left, x_left, y_top, "SINGAPORE  ·  1862")
    paste_framed(im_right, x_right, y_top, "PORTRAIT  ·  c. 1869")
    return canvas


def render_preservation_2x2(salt: np.ndarray, jar: np.ndarray, bamboo: np.ndarray, rice: np.ndarray,
                            local_sec: float, dur: float) -> np.ndarray:
    """
    Shot 5 (32.28 - 40.72s, 8.44s): ONE calm 2x2 editorial grid with ZERO camera cuts.
      0.00s (32.28s): Q1 SALT illuminates ("They salted the fruit")
      1.75s (34.03s): Q2 JARS illuminates ("and stored it in jars")
      2.60s (34.88s): Q3 BAMBOO illuminates ("and bamboo containers.")
      5.05s (37.33s): Q4 RICE illuminates ("That way, they could eat it with rice...")
    """
    t = local_sec / max(dur, 1e-6)
    frame = np.full((H, W, 3), (14, 20, 18), dtype=np.uint8)
    gap = 6
    qw = (W - gap) // 2
    qh = (H - gap) // 2

    quads = [
        # (src, label, x0, y0, reveal_sec, z0, z1, cx, cy, warmth)
        (salt,   "SALT",   0,        0,        0.00, 1.06, 1.13, 0.50, 0.50, 0.05),
        (jar,    "JARS",   qw + gap, 0,        1.75, 1.06, 1.14, 0.56, 0.37, 0.07),
        (bamboo, "BAMBOO", 0,        qh + gap, 2.60, 1.05, 1.13, 0.50, 0.48, 0.04),
        (rice,   "RICE",   qw + gap, qh + gap, 5.05, 1.12, 1.04, 0.50, 0.50, 0.08),
    ]
    gold = (84, 204, 255)  # BGR #FFCC54

    for src, label, x0, y0, r_sec, z0, z1, cx, cy, warm in quads:
        al = _smoothstep((local_sec - r_sec) / 0.55)
        z = z0 + (z1 - z0) * t
        tile = warm_grade(crop(src, z, cx, cy, qw, qh), warmth=warm, contrast=1.06, sat=1.02, vig=0.26)
        # Quiet 14% silhouette before cue, blooming calmly to 100% on cue
        mix = 0.14 + 0.86 * al
        roi = frame[y0:y0 + qh, x0:x0 + qw]
        frame[y0:y0 + qh, x0:x0 + qw] = cv2.addWeighted(roi, 1.0 - mix, tile, mix, 0)
        if al > 0.05:
            # Place pill cleanly inside each quadrant (bottom-row pills safely above YouTube caption band!)
            py = y0 + qh - 58 if y0 == 0 else y0 + qh - 148
            draw_pill(frame, x0 + qw // 2, py, label, al, font_size=32)

    # Crisp gold cross dividers
    frame[:, qw:qw + gap] = gold
    frame[qh:qh + gap, :] = gold
    return frame


def render_tasting_board(custard: np.ndarray, cheese: np.ndarray, onion: np.ndarray, sherry: np.ndarray,
                         local_sec: float, dur: float) -> np.ndarray:
    """
    Shot 7 (47.78 - 66.93s, 19.15s): ONE continuous, calm 4-column tasting board — ZERO cuts!
      0.00s (47.78s): Col 1 ALMOND CUSTARD opens ("rich custard flavored with almonds... Okay, I'd order that.")
      5.07s (52.85s): Col 2 CREAM CHEESE opens ("Then he added cream cheese. Still with you.")
      8.78s (56.56s): Col 3 ONION SAUCE opens ("Onion sauce.")
     10.41s (58.19s): Col 4 SHERRY opens ("And a little sherry.")
     12.20s (59.98s): Cols 2-4 gently dim down ("He could've stopped at custard.")
     14.35s (62.13s): All 4 bloom softly back together ("Everybody back home would've had a lovely, completely misleading picture...")
    """
    t = local_sec / max(dur, 1e-6)
    frame = np.full((H, W, 3), (14, 20, 18), dtype=np.uint8)
    gap = 6
    pw = (W - gap * 3) // 4
    xs = [i * (pw + gap) for i in range(4)]
    gold = (84, 204, 255)

    cols = [
        (custard, "ALMOND CUSTARD", 1.06, 1.15, 0.50, 0.53,  0.00, 0.07),
        (cheese,  "CREAM CHEESE",   1.46, 1.56, 0.52, 0.65,  5.07, 0.05),
        (onion,   "ONION SAUCE",    1.16, 1.06, 0.50, 0.50,  8.78, 0.09),
        (sherry,  "SHERRY",         1.03, 1.12, 0.50, 0.46, 10.41, 0.14),
    ]

    # Dim cols 2-4 calmly during "He could've stopped at custard." (12.15 - 14.30s)
    dim_down = _smoothstep((local_sec - 12.15) / 0.45)
    bloom_back = _smoothstep((local_sec - 14.30) / 0.60)
    joke_dim = dim_down * (1.0 - bloom_back)  # 0 -> 1 -> 0

    for idx, (src, label, z0, z1, cx, cy, start_s, warm) in enumerate(cols):
        reveal = _smoothstep((local_sec - start_s) / 0.50)
        # Keep unrevealed columns dark slate (0.03) so punchlines stay a surprise;
        # during the "stopped at custard" beat, dim already-revealed cols 2-4 to a subtle 0.22 reminder
        vis = reveal * (1.0 if idx == 0 else (1.0 - 0.78 * joke_dim))
        z = z0 + (z1 - z0) * t
        tile = warm_grade(crop(src, z, cx, cy, pw, H), warmth=warm, contrast=1.08, sat=1.08, vig=0.30)
        mix = 0.03 + 0.97 * vis
        x0 = xs[idx]
        frame[:, x0:x0 + pw] = cv2.addWeighted(frame[:, x0:x0 + pw], 1.0 - mix, tile, mix, 0)
        if idx > 0:
            frame[:, x0 - gap:x0] = gold
        if vis > 0.06:
            draw_pill(frame, x0 + pw // 2, 796, label, vis, font_size=28)

    return frame


def build():
    a = lambda fn: cv2.imread(str(Path("assets") / fn))
    wallace_gallery = build_wallace_gallery(a("02_wallace_1862.jpg"), a("03_wallace_1869.jpg"), a("04_wallace_map_1869.jpg"))
    marianne_sarawak = a("20_marianne_north_sarawak.jpg")
    dayak_1861 = a("06_dayak_village_1861.jpg")
    salt_im = a("08_salt_crystals.jpg")
    jar_im = a("09_borneo_jar.jpg")
    bamboo_im = a("10_bamboo_stalks.jpg")
    rice_im = a("11_white_rice.jpg")
    custard_im = a("12_custard.jpg")
    cheese_im = a("15_cream_cheese.jpg")
    onion_im = a("16_onion_sauce.jpg")
    sherry_raw = a("17_sherry_copita.jpg")
    durian_canopy = a("19_durian_canopy.jpg")

    assert all(x is not None for x in (
        wallace_gallery, marianne_sarawak, dayak_1861,
        salt_im, jar_im, bamboo_im, rice_im,
        custard_im, cheese_im, onion_im, sherry_raw, durian_canopy
    ))

    borneo_map = BorneoMapRenderer()
    book = BookPlate1869()

    # ONLY 9 calm, unhurried scenes (average 8.6s/scene, shortest 4.15s, ZERO Part 1-3 duplicates!)
    shots = [
        (0.00,  "wallace"),       # 8.55s: Chapter title -> Alfred Russel Wallace (1862 + c.1869 archival diptych)
        (8.55,  "map"),           # 9.22s: Southeast Asia (1800s) -> Malacca -> golden sea route to Borneo
        (17.77, "sarawak_art"),   # 5.42s: Marianne North (1876) Sarawak, Borneo durian oil painting
        (23.19, "dayak_1861"),    # 9.09s: 1861 Borneo Dayak riverside village lithograph
        (32.28, "preserve_2x2"),  # 8.44s: Continuous 2x2 board: SALT -> JARS -> BAMBOO -> RICE
        (40.72, "book_desc"),     # 7.06s: Wallace's 1869 The Malay Archipelago page
        (47.78, "tasting_board"), # 19.15s: Continuous 4-column Tasting Board (ALMOND CUSTARD -> CREAM CHEESE -> ONION SAUCE -> SHERRY)
        (66.93, "book_verdict"),  # 4.15s: 1869 Book Verdict ("worth a voyage to the East to experience")
        (71.08, "canopy"),        # 6.22s: Durians hanging high overhead (leads calmly into Part 5 "The Catch")
    ]

    # Gentle 0.40s (6 half-frames @ 30fps) centered dissolves between all 9 scenes (ONLY 8 transitions total!)
    fades = {i: 6 for i in range(1, len(shots))}

    tc_chapter = typecard("A Taste of Borneo", "ALFRED RUSSEL WALLACE  ·  1869")
    tc_wallace = typecard("Alfred Russel Wallace", "BRITISH NATURALIST")
    tc_dayak   = typecard("Dayak Tradition", "BORNEO")

    badge_sarawak = archive_badge("OIL PAINTING  ·  SARAWAK, BORNEO, 1876")
    badge_dayak   = archive_badge("LITHOGRAPH  ·  BORNEO, 1861")

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 4.m4a",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        "work_v2.mp4",
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    assert proc.stdin is not None
    tail: list[np.ndarray] = []
    total_frames = round(TOTAL_SEC * FPS)

    for j, (start, key) in enumerate(shots):
        end = shots[j + 1][0] if j + 1 < len(shots) else TOTAL_SEC
        a_f, b_f = round(start * FPS), round(end * FPS)
        dur = end - start
        print(f"Scene {j+1}/9 [{start:5.2f} - {end:5.2f}s | {dur:5.2f}s] {key}", flush=True)
        before, after = fades.get(j, 0), fades.get(j + 1, 0)

        for k in range(a_f - before, b_f + after):
            t = (k - a_f) / max(b_f - a_f, 1)
            local_sec = (k - a_f) / FPS

            if key == "wallace":
                frame = crop(wallace_gallery, 1.00 + 0.065 * max(0.0, t), 0.50, 0.50)
                # Calm two-stage lower-third inside one continuous shot:
                #   0.35 - 5.15s: "A Taste of Borneo"
                #   5.85 - 8.20s: "Alfred Russel Wallace" (right as Puck says "His name was Alfred Russel Wallace.")
                a_ch = _smoothstep((local_sec - 0.30) / 0.50) * (1.0 - _smoothstep((local_sec - 4.85) / 0.55))
                a_wa = _smoothstep((local_sec - 5.80) / 0.45) * (1.0 - _smoothstep((local_sec - 7.90) / 0.45))
                overlay_rgba(frame, tc_chapter, 0, H - 320, a_ch)
                overlay_rgba(frame, tc_wallace, 0, H - 320, a_wa)
            elif key == "map":
                frame = borneo_map.render_frame(max(0.0, local_sec), W, H)
            elif key == "sarawak_art":
                frame = warm_grade(crop(marianne_sarawak, 1.02 + 0.09 * max(0.0, t), 0.50, 0.50),
                                   warmth=0.04, contrast=1.05, sat=1.04, vig=0.22)
                ba = _smoothstep((local_sec - 0.25) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45))
                overlay_rgba(frame, badge_sarawak, 88, 66, ba)
            elif key == "dayak_1861":
                frame = warm_grade(crop(dayak_1861, 1.08 + 0.08 * max(0.0, t), 0.46 + 0.07 * max(0.0, t), 0.50),
                                   warmth=0.05, contrast=1.04, sat=0.96, vig=0.22)
                ta = _smoothstep((local_sec - 0.35) / 0.50) * (1.0 - _smoothstep((local_sec - 4.90) / 0.55))
                ba = _smoothstep((local_sec - 0.30) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.65)) / 0.45))
                overlay_rgba(frame, tc_dayak, 0, H - 320, ta)
                overlay_rgba(frame, badge_dayak, 88, 66, ba)
            elif key == "preserve_2x2":
                frame = render_preservation_2x2(salt_im, jar_im, bamboo_im, rice_im, max(0.0, local_sec), dur)
            elif key == "book_desc":
                frame = book.render_description(max(0.0, min(1.0, t)))
            elif key == "tasting_board":
                frame = render_tasting_board(custard_im, cheese_im, onion_im, sherry_raw, max(0.0, local_sec), dur)
            elif key == "book_verdict":
                frame = book.render_verdict(max(0.0, min(1.0, t)))
            elif key == "canopy":
                frame = warm_grade(crop(durian_canopy, 1.03 + 0.11 * max(0.0, t), 0.50, 0.53 - 0.05 * max(0.0, t)),
                                   warmth=0.05, contrast=1.06, sat=1.05, vig=0.24)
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
    out_name = "Durian-Part-04-A-Taste-of-Borneo-v2.mp4"
    os.replace("work_v2.mp4", out_name)
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

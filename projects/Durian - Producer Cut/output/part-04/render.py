"""
render.py - Durian - Producer Cut, Part 04: A Taste of Borneo (77.30s @ 1920x1080, 30fps)

Modeled directly on output/part-03/render.py:
- Exact stream-copy AAC narration from ../../voices/part 4.m4a (77.30s, untouched)
- Smooth centered cubic-Hermite dissolves (0.27-0.33s) across changes of idea; crisp hard cuts on reveals & humor
- Verified Public Domain / CC0 / CC BY / CC BY-SA archival & photographic visuals (zero paid credits, zero AI portraits)
- Bespoke animated Maritime Southeast Asia Atlas (Malacca -> Borneo) + verified 1869 book plates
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


def crop(src: np.ndarray, z: float = 1.0, x: float = 0.5, y: float = 0.5, w: int = W, h: int = H) -> np.ndarray:
    ih, iw = src.shape[:2]
    scale = max(w / iw, h / ih) * z
    M = np.float32([[scale, 0, w / 2 - iw * x * scale], [0, scale, h / 2 - ih * y * scale]])
    return cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def warm_grade(frame: np.ndarray, warmth: float = 0.08, contrast: float = 1.04, sat: float = 1.04, vig: float = 0.22) -> np.ndarray:
    """Subtle editorial documentary color grade harmonizing diverse real photos with Parts 1-3."""
    f = frame.astype(np.float32)
    # Contrast around midpoint 124
    f = (f - 124.0) * contrast + 124.0
    # Warmth (gentle lift to R, slight dip to B)
    f[:, :, 2] *= (1.0 + warmth)
    f[:, :, 1] *= (1.0 + warmth * 0.25)
    f[:, :, 0] *= (1.0 - warmth * 0.75)
    # Subtle saturation tweak
    if abs(sat - 1.0) > 1e-3:
        gray = 0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2]
        f = gray[:, :, None] + (f - gray[:, :, None]) * sat
    if vig > 0:
        f *= _vignette_mask(frame.shape[1], frame.shape[0], vig)
    return np.clip(f, 0, 255).astype(np.uint8)


_VIG_CACHE: dict[tuple[int, int, float], np.ndarray] = {}


def _vignette_mask(w: int, h: int, strength: float) -> np.ndarray:
    key = (w, h, round(strength, 3))
    if key not in _VIG_CACHE:
        yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        m = np.clip(1.0 - strength * (xx ** 2 + yy ** 2) ** 1.1, 0.45, 1.0)
        _VIG_CACHE[key] = m[:, :, None]
    return _VIG_CACHE[key]


def parchment_tint(src: np.ndarray) -> np.ndarray:
    """Turn high-contrast B&W 1869 engraving into warm cream archival ink plate."""
    gray = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    # Map black ink -> deep warm espresso (34, 28, 22), white paper -> warm cream (238, 228, 206)
    out = np.empty((src.shape[0], src.shape[1], 3), dtype=np.float32)
    ink_bgr = (22.0, 28.0, 36.0)
    pap_bgr = (204.0, 226.0, 238.0)
    for c in range(3):
        out[:, :, c] = ink_bgr[c] + (pap_bgr[c] - ink_bgr[c]) * gray
    return np.clip(out, 0, 255).astype(np.uint8)


def typecard(head: str, body: str) -> np.ndarray:
    """Exact Durian Parts 1-3 lower-third chapter/subject card (RGBA)."""
    im = Image.new("RGBA", (W, 320), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    for y in range(320):
        draw.line((0, y, W, y), fill=(8, 14, 16, int(205 * (y / 320) ** 0.68)))
    draw.rectangle((107, 91, 179, 97), fill="#ffcc54")
    draw.text((104, 116), head, font=_font(68, "georgiab"), fill="#fff9eb")
    draw.text((108, 211), body, font=_font(27, "arialbd"), fill="#ffda7d")
    return np.asarray(im)


def archive_badge(text: str) -> np.ndarray:
    """Subtle top-left archival provenance tag matching Part 1/3 badge placement."""
    f = _font(22, "arialbd")
    pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b = pr.textbbox((0, 0), text, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    bw, bh = tw + 38, th + 22
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=5, fill=(14, 21, 20, 195), outline=(255, 204, 84, 120), width=1)
    d.text((19 - b[0], 11 - b[1]), text, font=f, fill=(242, 234, 212, 240))
    return np.asarray(im)


def overlay_rgba(frame: np.ndarray, layer: np.ndarray, x0: int, y0: int, alpha_mult: float = 1.0):
    if alpha_mult <= 0.005:
        return
    lh, lw = layer.shape[:2]
    sl = frame[y0:y0 + lh, x0:x0 + lw]
    m = layer[:, :, 3:4].astype(np.float32) * (alpha_mult / 255.0)
    frame[y0:y0 + lh, x0:x0 + lw] = np.clip(sl * (1.0 - m) + layer[:, :, 2::-1] * m, 0, 255).astype(np.uint8)


def build_farquhar_plate(img_bgr: np.ndarray) -> np.ndarray:
    """Frame the 1819-1823 William Farquhar durian watercolor on a deep museum archival canvas."""
    cw, ch = 2240, 1260
    canvas = np.full((ch, cw, 3), (20, 24, 22), dtype=np.uint8)
    # Soft warm gallery radial glow
    yy = np.linspace(-1, 1, ch, dtype=np.float32)[:, None]
    xx = np.linspace(-1, 1, cw, dtype=np.float32)[None, :]
    glow = np.exp(-(xx ** 2 * 1.1 + yy ** 2 * 1.4)) * 20.0
    canvas = np.clip(canvas.astype(np.float32) + glow[:, :, None], 0, 255).astype(np.uint8)

    # Fit watercolor plate inside subtle cream border with generous breathing room
    ih, iw = img_bgr.shape[:2]
    target_h = 1090
    target_w = int(iw * (target_h / ih))
    plate = cv2.resize(img_bgr, (target_w, target_h), interpolation=cv2.INTER_CUBIC)
    x0 = (cw - target_w) // 2
    y0 = (ch - target_h) // 2 - 12
    # Drop shadow + hairline gold mat
    cv2.rectangle(canvas, (x0 - 6, y0 - 6), (x0 + target_w + 6, y0 + target_h + 6), (8, 10, 10), -1)
    cv2.rectangle(canvas, (x0 - 2, y0 - 2), (x0 + target_w + 2, y0 + target_h + 2), (112, 168, 205), 2)
    canvas[y0:y0 + target_h, x0:x0 + target_w] = plate
    return canvas


def build_wallace_gallery(p1862: np.ndarray, p1869: np.ndarray, map1869: np.ndarray) -> np.ndarray:
    """Museum-grade archival gallery diptych pairing Wallace's 1862 Singapore & c.1869 NHM portraits."""
    cw, ch = 2240, 1260
    # Subtle faded 1869 map texture behind deep dark slate
    bg = crop(map1869, 1.05, 0.35, 0.45, cw, ch).astype(np.float32)
    slate = np.full((ch, cw, 3), (22, 26, 23), dtype=np.float32)
    canvas = np.clip(slate * 0.86 + bg * 0.14, 0, 255).astype(np.uint8)
    canvas = (canvas.astype(np.float32) * _vignette_mask(cw, ch, 0.35)).astype(np.uint8)

    # Crop p1862 cleanly around the mounted 1862 photograph (removing wide blank margins)
    h2, w2 = p1862.shape[:2]
    crop1862 = p1862[int(h2 * 0.04):int(h2 * 0.83), int(w2 * 0.14):int(w2 * 0.87)]
    # Resize both portraits to harmonizing museum gallery heights (native sharp res!)
    ph = 670
    w_left = int(crop1862.shape[1] * ph / crop1862.shape[0])
    w_right = int(p1869.shape[1] * ph / p1869.shape[0])
    im_left = cv2.resize(crop1862, (w_left, ph), interpolation=cv2.INTER_AREA)
    im_right = cv2.resize(p1869, (w_right, ph), interpolation=cv2.INTER_CUBIC)
    # Harmonize slightly warm archival tone on right portrait
    im_right = warm_grade(im_right, warmth=0.05, contrast=1.04, sat=0.90, vig=0.12)

    gap = 68
    total_w = w_left + gap + w_right
    x_left = (cw - total_w) // 2
    x_right = x_left + w_left + gap
    y_top = (ch - ph) // 2 - 110

    def paste_framed(im: np.ndarray, x: int, y: int, cap: str):
        ih, iw = im.shape[:2]
        mat = 18
        # Soft drop shadow
        cv2.rectangle(canvas, (x - mat + 10, y - mat + 14), (x + iw + mat + 14, y + ih + mat + 46), (8, 10, 10), -1)
        # Warm cream archival mat
        cv2.rectangle(canvas, (x - mat, y - mat), (x + iw + mat, y + ih + mat + 32), (218, 226, 232), -1)
        cv2.rectangle(canvas, (x - mat, y - mat), (x + iw + mat, y + ih + mat + 32), (105, 148, 178), 2)
        canvas[y:y + ih, x:x + iw] = im
        # Caption on bottom archival mat
        pil = Image.fromarray(canvas[y + ih + 2:y + ih + 46, x - mat:x + iw + mat][:, :, ::-1])
        d = ImageDraw.Draw(pil)
        f = _font(21, "arialbd")
        b = d.textbbox((0, 0), cap, font=f)
        tw = b[2] - b[0]
        d.text(((pil.width - tw) // 2, 10), cap, font=f, fill=(52, 48, 42))
        canvas[y + ih + 2:y + ih + 46, x - mat:x + iw + mat] = np.asarray(pil)[:, :, ::-1]

    paste_framed(im_left, x_left, y_top, "SINGAPORE  ·  1862")
    paste_framed(im_right, x_right, y_top, "PORTRAIT  ·  c. 1869")
    return canvas


def build_sherry_canvas(copita_bgr: np.ndarray) -> np.ndarray:
    """Create a rich, moody editorial 16:9 frame around the crystal copita of amber sherry."""
    # Deepen bright studio background gently into a warm candlelight backdrop while keeping the amber glass glowing
    ih, iw = copita_bgr.shape[:2]
    # Center-zoom onto the glowing amber bowl + upper stem (avoiding harsh top/bottom edges)
    crop_im = crop(copita_bgr, z=1.18, x=0.50, y=0.45, w=W, h=H)
    # Warm candlelight grade + stronger radial vignette so the bright studio sides melt into moody amber-brown
    graded = warm_grade(crop_im, warmth=0.14, contrast=1.12, sat=1.18, vig=0.52)
    return graded


def draw_panel_label(frame: np.ndarray, x0: int, pw: int, label: str, alpha: float = 1.0, font_size: int = 34):
    """Crisp uppercase documentary label pill positioned cleanly above the bottom 20% caption zone."""
    if alpha <= 0.02:
        return
    f = _font(font_size, "arialbd")
    pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b = pr.textbbox((0, 0), label, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    bw, bh = tw + 48, th + 28
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=8,
                        fill=(10, 16, 16, int(226 * alpha)),
                        outline=(255, 204, 84, int(215 * alpha)), width=2)
    d.text((24 - b[0], 14 - b[1]), label, font=f, fill=(255, 249, 235, int(255 * alpha)))
    arr = np.asarray(im)
    px = x0 + (pw - bw) // 2
    py = 782  # Safely above the bottom 20% (y=864) YouTube caption safe area
    overlay_rgba(frame, arr, px, py, 1.0)


def render_three_panel(salt: np.ndarray, jar: np.ndarray, bamboo: np.ndarray, local_sec: float, dur: float) -> np.ndarray:
    """
    32.28 - 36.34s: "They salted the fruit and stored it in jars and bamboo containers."
      0.00s+: Panel 1 SALT illuminates immediately
      1.65s+ (~33.93s, right before 'jars'): Panel 2 JARS reveals smoothly
      2.45s+ (~34.73s, right before 'bamboo'): Panel 3 BAMBOO reveals smoothly
    """
    t = local_sec / max(dur, 1e-6)
    frame = np.full((H, W, 3), (15, 21, 18), dtype=np.uint8)
    gap = 6
    pw = (W - gap * 2) // 3
    xs = [0, pw + gap, (pw + gap) * 2]

    # Panel 1: Salt (active from start)
    p1 = crop(salt, 1.10 + 0.08 * t, 0.50, 0.50, pw, H)
    p1 = warm_grade(p1, warmth=0.06, contrast=1.10, sat=0.95, vig=0.25)

    # Panel 2: Borneo Tempayan Jar (tight frame focused cleanly on clay vessel, cropping museum shelf)
    a2 = max(0.0, min(1.0, (local_sec - 1.55) / 0.35))
    p2 = crop(jar, 1.24 + 0.07 * t, 0.56, 0.54, pw, H)
    p2 = warm_grade(p2, warmth=0.08, contrast=1.06, sat=1.05, vig=0.28)

    # Panel 3: Tropical Bamboo (vertical 3:4 fits 636x1080 cleanly!)
    a3 = max(0.0, min(1.0, (local_sec - 2.38) / 0.35))
    p3 = crop(bamboo, 1.06 + 0.08 * t, 0.50, 0.50, pw, H)
    p3 = warm_grade(p3, warmth=0.04, contrast=1.05, sat=1.06, vig=0.28)

    # Dim unrevealed panels subtly to 16% slate-silhouette, then bloom into full brightness on cue!
    frame[:, xs[0]:xs[0] + pw] = p1
    frame[:, xs[1]:xs[1] + pw] = cv2.addWeighted(frame[:, xs[1]:xs[1] + pw], 1.0 - (0.14 + 0.86 * a2), p2, 0.14 + 0.86 * a2, 0)
    frame[:, xs[2]:xs[2] + pw] = cv2.addWeighted(frame[:, xs[2]:xs[2] + pw], 1.0 - (0.14 + 0.86 * a3), p3, 0.14 + 0.86 * a3, 0)

    # Thin gold dividers matching Part 3 split-screen accent
    gold = (84, 204, 255)  # BGR for #FFCC54
    frame[:, pw:pw + gap] = gold
    frame[:, pw * 2 + gap:pw * 2 + gap * 2] = gold

    draw_panel_label(frame, xs[0], pw, "SALT", min(1.0, local_sec / 0.28))
    if a2 > 0.05:
        draw_panel_label(frame, xs[1], pw, "JARS", a2)
    if a3 > 0.05:
        draw_panel_label(frame, xs[2], pw, "BAMBOO", a3)
    return frame


def render_four_flavors(custard: np.ndarray, cheese: np.ndarray, onion: np.ndarray, sherry: np.ndarray, local_sec: float, dur: float) -> np.ndarray:
    """
    61.95 - 66.93s: "Everybody back home would've had a lovely, completely misleading picture of what he'd eaten."
    4 vertical columns revealing Wallace's 4 contrasting flavors side by side (matches Part 3 split-screen grammar!).
    """
    t = local_sec / max(dur, 1e-6)
    frame = np.full((H, W, 3), (15, 21, 18), dtype=np.uint8)
    gap = 6
    pw = (W - gap * 3) // 4
    xs = [i * (pw + gap) for i in range(4)]

    panels = [
        (custard, "CUSTARD",      1.08 + 0.07 * t, 0.50, 0.52, 0.00, 0.06),
        (cheese,  "CREAM CHEESE", 1.48 + 0.08 * t, 0.52, 0.65, 0.55, 0.05),
        (onion,   "ONION SAUCE",  1.15 - 0.07 * t, 0.50, 0.50, 1.15, 0.08),
        (sherry,  "SHERRY",       1.04 + 0.07 * t, 0.50, 0.46, 1.75, 0.14),
    ]
    gold = (84, 204, 255)

    for idx, (src, label, z, cx, cy, start_s, warm) in enumerate(panels):
        al = max(0.0, min(1.0, (local_sec - start_s) / 0.35))
        tile = crop(src, z, cx, cy, pw, H)
        tile = warm_grade(tile, warmth=warm, contrast=1.08, sat=1.08, vig=0.32)
        bg_mix = 0.18 + 0.82 * al
        x0 = xs[idx]
        frame[:, x0:x0 + pw] = cv2.addWeighted(frame[:, x0:x0 + pw], 1.0 - bg_mix, tile, bg_mix, 0)
        if idx > 0:
            frame[:, x0 - gap:x0] = gold
        if al > 0.05:
            draw_panel_label(frame, x0, pw, label, al, font_size=30)

    return frame


def build():
    # Preload verified curated assets
    a = lambda fn: cv2.imread(str(Path("assets") / fn))
    farquhar = build_farquhar_plate(a("01_farquhar_durian.jpg"))
    wallace_gallery = build_wallace_gallery(a("02_wallace_1862.jpg"), a("03_wallace_1869.jpg"), a("04_wallace_map_1869.jpg"))
    borneo_forest = a("05_borneo_forest.jpg")
    dayak_1861 = a("06_dayak_village_1861.jpg")
    dayak_1869 = parchment_tint(a("07_dayak_bamboo_1869.jpg"))
    salt_im = a("08_salt_crystals.jpg")
    jar_im = a("09_borneo_jar.jpg")
    bamboo_im = a("10_bamboo_stalks.jpg")
    rice_im = a("11_white_rice.jpg")
    custard_im = a("12_custard.jpg")
    almonds_im = a("13_almonds.jpg")
    anglaise_im = a("14_creme_anglaise.jpg")
    cheese_im = a("15_cream_cheese.jpg")
    onion_im = a("16_onion_sauce.jpg")
    sherry_raw = a("17_sherry_copita.jpg")
    sherry_169 = build_sherry_canvas(sherry_raw)
    durian_branch = a("18_durian_branch.jpg")
    durian_canopy = a("19_durian_canopy.jpg")

    # Reusable local fruit assets from Part 2
    durian_whole = cv2.imread("../part-02/asset15.jpg")
    durian_lift = cv2.imread("../part-02/asset25.jpg")
    durian_open = cv2.imread("../part-02/asset16.jpg")
    assert all(x is not None for x in (
        farquhar, wallace_gallery, borneo_forest, dayak_1861, dayak_1869,
        salt_im, jar_im, bamboo_im, rice_im, custard_im, almonds_im, anglaise_im,
        cheese_im, onion_im, sherry_raw, durian_branch, durian_canopy, durian_whole, durian_lift, durian_open
    ))

    # Procedural documentary modules
    borneo_map = BorneoMapRenderer()
    book = BookPlate1869()

    # Master shot timeline synced to Puck's measured pauses in voices/part 4.m4a
    shots = [
        (0.00,  "farquhar"),     # "One of my favorite durian reviews comes from a man who couldn't bring himself to eat it at first."
        (5.92,  "wallace"),      # "His name was Alfred Russel Wallace."
        (8.55,  "map"),          # "He was a British naturalist traveling through Southeast Asia... In Malacca... But in Borneo..."
        (17.77, "forest"),       # "...he found a ripe durian on the ground."
        (19.65, "outdoors"),     # "Outdoors, he finally gave it a try."
        (21.50, "sold"),         # "And he was sold."
        (23.19, "dayak_1861"),   # "But Wallace also recorded something interesting about the Dayak people in Borneo."
        (28.35, "dayak_1869"),   # "They had their own way of enjoying durian beyond the harvest season."
        (32.28, "preserve3"),    # "They salted the fruit and stored it in jars and bamboo containers."
        (36.34, "rice"),         # "That way, they could eat it with rice long after fresh durian disappeared."
        (40.72, "fresh"),        # "Wallace preferred his fresh."
        (43.09, "book_desc"),    # "In eighteen sixty-nine, he tried to explain its flavor to readers back home."
        (47.78, "custard"),      # "He started with a rich custard..."
        (49.55, "almonds"),      # "...flavored with almonds."
        (51.20, "order_that"),   # "Okay. I'd order that."
        (52.85, "cheese"),       # "Then he added cream cheese. Still with you."
        (56.56, "onion"),        # "Onion sauce."
        (58.19, "sherry"),       # "And a little sherry."
        (59.98, "custard_back"), # "He could've stopped at custard."
        (61.95, "flavors4"),     # "Everybody back home would've had a lovely, completely misleading picture of what he'd eaten."
        (66.93, "book_verdict"), # "His final verdict? Eating durian was worth the voyage."
        (71.08, "branch"),       # "And he had a very specific idea about when to eat one."
        (74.94, "canopy"),       # "You wanted to be there when it fell."
    ]

    # Half-lengths in frames (at 30fps: 4 = 0.27s dissolve, 5 = 0.33s dissolve; omitted = crisp hard cut)
    # Crisp hard cuts at: 5 ('sold' payoff), 14 ('order_that' joke), 15 ('cheese'), 16 ('onion' punchline),
    # 17 ('sherry' punchline), 19 ('flavors4' punchline), 22 ('canopy' dramatic hook into Part 5)
    fades = {
        1: 5, 2: 5, 3: 4, 4: 4,
        6: 5, 7: 5, 8: 4, 9: 5, 10: 5, 11: 5, 12: 4, 13: 3,
        18: 4, 20: 5, 21: 5,
    }

    titles = {
        "farquhar":   typecard("A Taste of Borneo", "ALFRED RUSSEL WALLACE  ·  1869"),
        "wallace":    typecard("Alfred Russel Wallace", "BRITISH NATURALIST"),
        "dayak_1861": typecard("Dayak Tradition", "BORNEO"),
    }
    badges = {
        "farquhar":   archive_badge("BOTANICAL PLATE  ·  MALACCA, c. 1820"),
        "dayak_1861": archive_badge("LITHOGRAPH  ·  BORNEO, 1861"),
        "dayak_1869": archive_badge("THE MALAY ARCHIPELAGO  ·  1869"),
    }

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 4.m4a",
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
        print(f"Shot {j:02d} [{start:5.2f} - {end:5.2f}s] {key}", flush=True)
        before, after = fades.get(j, 0), fades.get(j + 1, 0)

        for k in range(a_f - before, b_f + after):
            t = (k - a_f) / max(b_f - a_f, 1)
            local_sec = (k - a_f) / FPS

            if key == "farquhar":
                frame = crop(farquhar, 1.00 + 0.08 * t, 0.50, 0.50)
            elif key == "wallace":
                frame = crop(wallace_gallery, 1.00 + 0.07 * t, 0.50, 0.50)
            elif key == "map":
                frame = borneo_map.render_frame(max(0.0, local_sec), W, H)
            elif key == "forest":
                frame = warm_grade(crop(borneo_forest, 1.04 + 0.08 * t, 0.48 + 0.04 * t, 0.52), warmth=0.05, contrast=1.05, sat=1.06, vig=0.22)
            elif key == "outdoors":
                # Tight lush crop centered on whole ripe spiky durian (minimizing tabletop edges)
                frame = warm_grade(crop(durian_whole, 1.24 + 0.09 * t, 0.44, 0.48), warmth=0.03, contrast=1.03, sat=1.02, vig=0.18)
            elif key == "sold":
                frame = warm_grade(crop(durian_lift, 1.06 + 0.08 * t, 0.50, 0.52), warmth=0.04, contrast=1.05, sat=1.06, vig=0.18)
            elif key == "dayak_1861":
                frame = warm_grade(crop(dayak_1861, 1.08 + 0.09 * t, 0.47 + 0.06 * t, 0.50), warmth=0.05, contrast=1.04, sat=0.96, vig=0.22)
            elif key == "dayak_1869":
                frame = warm_grade(crop(dayak_1869, 1.04 + 0.09 * t, 0.51, 0.49), warmth=0.04, contrast=1.06, sat=0.95, vig=0.26)
            elif key == "preserve3":
                frame = render_three_panel(salt_im, jar_im, bamboo_im, max(0.0, local_sec), dur)
            elif key == "rice":
                frame = warm_grade(crop(rice_im, 1.20 - 0.12 * t, 0.50, 0.50), warmth=0.08, contrast=1.08, sat=1.00, vig=0.30)
            elif key == "fresh":
                frame = warm_grade(crop(durian_open, 1.18 - 0.10 * t, 0.52, 0.50), warmth=0.04, contrast=1.05, sat=1.06, vig=0.18)
            elif key == "book_desc":
                frame = book.render_description(max(0.0, min(1.0, t)))
            elif key == "custard":
                frame = warm_grade(crop(custard_im, 1.08 + 0.10 * t, 0.50, 0.54), warmth=0.07, contrast=1.08, sat=1.08, vig=0.24)
            elif key == "almonds":
                frame = warm_grade(crop(almonds_im, 1.08 + 0.09 * t, 0.50, 0.50), warmth=0.08, contrast=1.08, sat=1.06, vig=0.28)
            elif key == "order_that":
                frame = warm_grade(crop(anglaise_im, 1.14 - 0.08 * t, 0.50, 0.50), warmth=0.08, contrast=1.08, sat=1.06, vig=0.26)
            elif key == "cheese":
                frame = warm_grade(crop(cheese_im, 1.38 + 0.14 * t, 0.51, 0.64), warmth=0.05, contrast=1.08, sat=1.02, vig=0.28)
            elif key == "onion":
                frame = warm_grade(crop(onion_im, 1.10 + 0.10 * t, 0.50, 0.50), warmth=0.10, contrast=1.10, sat=1.10, vig=0.26)
            elif key == "sherry":
                frame = crop(sherry_169, 1.02 + 0.09 * t, 0.50, 0.50)
            elif key == "custard_back":
                frame = warm_grade(crop(custard_im, 1.16 - 0.08 * t, 0.50, 0.54), warmth=0.07, contrast=1.08, sat=1.08, vig=0.24)
            elif key == "flavors4":
                frame = render_four_flavors(custard_im, cheese_im, onion_im, sherry_raw, max(0.0, local_sec), dur)
            elif key == "book_verdict":
                frame = book.render_verdict(max(0.0, min(1.0, t)))
            elif key == "branch":
                frame = warm_grade(crop(durian_branch, 1.04 + 0.12 * t, 0.52, 0.50), warmth=0.04, contrast=1.06, sat=1.05, vig=0.22)
            elif key == "canopy":
                frame = warm_grade(crop(durian_canopy, 1.04 + 0.10 * t, 0.50, 0.52 - 0.04 * t), warmth=0.05, contrast=1.07, sat=1.06, vig=0.24)
            else:
                raise KeyError(key)

            # Apply lower-third title cards (fading smoothly inside the shot)
            if key in titles:
                t_clamped = max(0.0, min(1.0, t))
                fade_t = min(1.0, t_clamped * 7.0, (1.0 - t_clamped) * 7.0)
                if key == "farquhar":
                    # Hold chapter title for first ~4.2s then let watercolor breathe
                    fade_t = min(1.0, max(0.0, (local_sec - 0.25) / 0.45)) * min(1.0, max(0.0, (4.65 - local_sec) / 0.55))
                overlay_rgba(frame, titles[key], 0, H - 320, fade_t)

            # Subtle top-left archival provenance tag
            if key in badges:
                t_clamped = max(0.0, min(1.0, t))
                overlay_rgba(frame, badges[key], 88, 66, min(1.0, t_clamped * 6.0, (1.0 - t_clamped) * 6.0))

            # Gentle fade-in at frame 0..7 and fade-out at final 15 frames (matches Parts 1-3 standalone exports)
            if k < 8:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, k / 8.0))
            elif k > total_frames - 16:
                frame = cv2.convertScaleAbs(frame, alpha=max(0.0, (total_frames - 1 - k) / 15.0))

            # Centered smoothstep dissolve handling (exact Part 3 convention)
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
    out_name = "Durian-Part-04-A-Taste-of-Borneo.mp4"
    os.replace("work.mp4", out_name)
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

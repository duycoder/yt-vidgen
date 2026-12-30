"""Visual engine, photo loader, maps, and 2D scientific demonstrations for King/LongCut.

Preserves all approved v2 visuals (00:00-01:20.85, including the corrected silver_art(),
vessel(), and card()) while adding bespoke 2D botanical, archaeological, postharvest,
and kitchen diagrams in the same warm ivory, botanical ink, muted red, and gold palette.
"""
from functools import lru_cache
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

LONG_DIR = Path(__file__).resolve().parent
KING_DIR = LONG_DIR.parent
PHOTOS_DIR = LONG_DIR / "photos"

cv.setNumThreads(4)
W, H = 1280, 720

# Approved v2 palette
PAPER = (247, 242, 228)
PAPER_DARK = (237, 230, 212)
INK = (40, 56, 47)
INK_MUTED = (96, 108, 99)
RED = (151, 39, 51)
RED_BRIGHT = (196, 56, 66)
RED_DARK = (104, 22, 34)
GOLD = (184, 127, 55)
GREEN = (74, 112, 74)
GREEN_LIGHT = (138, 168, 112)
WATER_BG = (193, 222, 220)
WATER_EDGE = (87, 138, 137)


def ease(z: float) -> float:
    v = max(0.0, min(1.0, float(z)))
    return v * v * (3.0 - 2.0 * v)


@lru_cache(48)
def font(size: int, serif: bool = True, bold: bool = False):
    if serif:
        name = "georgiab.ttf" if bold else "georgia.ttf"
    else:
        name = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)


def txt(g, x, y, s, size, c=INK, serif=True, anchor="la", bold=False):
    g.text((x, y), s, font=font(size, serif, bold), fill=c, anchor=anchor)


def wrap(img: Image.Image) -> np.ndarray:
    return cv.cvtColor(np.array(img), cv.COLOR_RGB2BGR)


def base(kicker: str, heading: str):
    im = Image.new("RGB", (W, H), PAPER)
    g = ImageDraw.Draw(im)
    txt(g, 72, 55, kicker, 21, RED, False)
    txt(g, 70, 98, heading, 45, INK, True)
    return im, g


# Original 12 approved photos in King/
KING_PHOTOS = dict(
    valley="Thebes",
    annexe="The_Tomb",
    whole="Pomegranate_fruit",
    boat="Bodrum",
    orchard="Pomegranate_tree",
    flower="Punica_",
    branch="Cracked_",
    still="Pomegranate_tree",
    inside="Pomegranate_fruit",
    macro="Pomegranate_seed",
    bowl="Pomegranate_seed",
    plate="Salad_",
    juice="Pomegranate_juice",
    spoon="Pomegranate_mol",
    endfruit="Pomegranate_crown",
)

# 16 curated new photos in King/LongCut/photos/
NEW_PHOTOS = {
    "uluburun_ingot",
    "uluburun_glass",
    "uluburun_hold_close",
    "uluburun_jars",
    "flower_buds",
    "flower_forming",
    "fruit_setting",
    "young_fruit",
    "opened_chambers",
    "half_cut",
    "orchard_rows",
    "orchard_autumn",
    "mollar_elche",
    "arils_bowl",
    "juice_backlit",
    "fesenjan",
}

ALL_PHOTO_KEYS = set(KING_PHOTOS.keys()) | NEW_PHOTOS | {"hold"}


@lru_cache(10)
def photo(key: str) -> np.ndarray:
    if key == "hold":
        key = "boat"
    if key in NEW_PHOTOS:
        matches = [f for f in PHOTOS_DIR.glob(f"{key}.*") if f.suffix.lower() in (".jpg", ".jpeg", ".png")]
        if not matches:
            raise FileNotFoundError(f"Missing LongCut photo for {key}")
        path = matches[0]
    else:
        prefix = KING_PHOTOS.get(key, key)
        path = next(
            f
            for f in KING_DIR.glob(prefix + "*")
            if f.suffix.lower() in (".jpg", ".png") and not f.name.startswith("photo")
        )
    a = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    a.thumbnail((3100, 2200), Image.Resampling.LANCZOS)
    return wrap(a)


def crop(key: str, w: int, h: int, z: float, x: float, y: float) -> np.ndarray:
    im = photo(key)
    ih, iw = im.shape[:2]
    scale = max(w / iw, h / ih) * z
    mx = min(0.0, max(w - iw * scale, w / 2 - x * iw * scale))
    my = min(0.0, max(h - ih * scale, h / 2 - y * ih * scale))
    return cv.warpAffine(
        im,
        np.float32([[scale, 0, mx], [0, scale, my]]),
        (w, h),
        flags=cv.INTER_LINEAR,
        borderMode=cv.BORDER_REFLECT,
    )


def crop_pil(key: str, w: int, h: int, z: float, x: float, y: float) -> Image.Image:
    return Image.fromarray(crop(key, w, h, z, x, y)[:, :, ::-1])


# ---------------------------------------------------------------------------
# Approved v2 Silver Vase artwork (copied verbatim from king_art.py)
# ---------------------------------------------------------------------------
@lru_cache(1)
def silver_art() -> Image.Image:
    S = 5
    img = Image.new("RGB", (400 * S, 440 * S), PAPER)
    draw = ImageDraw.Draw(img)

    def point(x, y):
        return round((200 + x) * S), round((229 + y) * S)

    def path(pts, color, width=1):
        draw.line([point(x, y) for x, y in pts], fill=color, width=round(width * S), joint="curve")

    def oval(x, y, a, b, color):
        draw.ellipse([point(x - a, y - b), point(x + a, y + b)], fill=color)

    def curve(a, b, c, d):
        t = np.linspace(0, 1, 72)[:, None]
        return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d

    oval(0, 187, 122, 9, (229, 220, 201))
    oval(0, 186, 87, 5, (197, 189, 172))
    profile = curve(np.array([60, -65]), np.array([60, -42]), np.array([160, -63]), np.array([160, 52]))
    bottom = curve(np.array([160, 52]), np.array([160, 142]), np.array([95, 186]), np.array([0, 186]))
    side = np.vstack([profile, bottom])
    body = np.vstack([side, side[::-1] * [-1, 1]])
    crown = [
        (-60, -55), (-61, -125), (-72, -158), (-96, -188), (-63, -171), (-42, -151),
        (-48, -211), (-22, -183), (-5, -152), (5, -215), (25, -185), (32, -153),
        (58, -207), (54, -157), (92, -188), (69, -144), (60, -115), (60, -55),
    ]

    def silver(points, radius, high):
        mask = Image.new("L", img.size)
        ImageDraw.Draw(mask).polygon([point(x, y) for x, y in points], fill=255)
        stops = [-1, -0.88, -0.64, -0.47, -0.28, 0.01, 0.35, 0.61, 0.87, 1]
        values = [98, 155, 204, 244, 211, 171, 152, 103, 69, 123]
        x = (np.arange(img.width) / S - 200) / radius
        lum = np.interp(x, stops, values)
        y = np.arange(img.height)[:, None] / S - 229
        level = lum + high * np.exp(-((y - 24) / 78) ** 2) - 30 * np.clip((y - 83) / 95, 0, 1)
        metal = np.stack([level - 2, level + 3, level + 2], axis=2)
        img.paste(Image.fromarray(np.clip(metal, 0, 255).astype("uint8")), mask=mask)
        path(points, (96, 103, 98), 0.8)
        return mask

    silver(body, 160, 11)
    neck = silver(crown, 65, 0)
    plain = img.copy()
    for sign in [-1, 1]:
        for x0, y0, x1, y1 in [(5, -215, 0, -117), (58, -207, 31, -121), (92, -188, 55, -123)]:
            path([(x0 * sign, y0 + 2), (x1 * sign, y1)], (110, 117, 110), 0.8)
    img.paste(plain, mask=ImageOps.invert(neck))
    for y0 in (-120, -112, -66, -60):
        path([(x, y0 + 5 * (1 - (x / 60) ** 2)) for x in range(-59, 60)], (86, 92, 86), 1)
    for j in range(8):
        path([(x, -56 + 7 * (1 - (x / 61) ** 2) + j) for x in range(-60, 61)], (97 + j * 9, 103 + j * 9, 99 + j * 9), 1.3)

    def bend(x):
        return 19 - 23 * (x / 160) ** 2

    for shift in [-23, -19, 19, 23]:
        w = 133 if shift == -23 else 137 if shift == -19 else 155
        path([(x, bend(x) + shift) for x in range(-w, w + 1)], (72, 80, 78), 1.1)
    for k in range(-4, 5):
        x = 32 * k
        y = bend(x)
        width = 1 - 0.42 * (x / 140) ** 2
        for j in range(6):
            a = j * math.pi / 3
            cx = x + 7 * width * math.cos(a)
            cy = y + 7 * math.sin(a)
            oval(cx, cy, 4 * width, 4, (73, 85, 82))
            oval(cx, cy, 3.1 * width, 3.1, (223, 223, 211))
        oval(x, y, 3.5 * width, 3.5, (95, 104, 94))
        if k < 4:
            for sign in [1, -1]:
                m = x + 16
                path(
                    [(m - 5, bend(m)), (m, bend(m) + 7 * sign), (m + 5, bend(m)), (m, bend(m) + sign * 3), (m - 5, bend(m))],
                    (93, 101, 95),
                    1,
                )
    return img


def vessel(im: Image.Image, cx: float, cy: float, s: float, reveal: float = 1.0):
    w, h = round(400 * s), round(440 * s)
    art = silver_art().resize((w, h), Image.Resampling.LANCZOS)
    if reveal < 1:
        y = max(0, round((425 - 418 * reveal) * s))
        art = art.crop((0, y, w, h))
    else:
        y = 0
    im.paste(art, (round(cx - 200 * s), round(cy - 229 * s) + y))


def card(key: str, u: float) -> np.ndarray:
    """Exact approved v2 cards for vase, detail, and return."""
    im, g = base(
        "EGYPT    /    VALLEY OF THE KINGS",
        "Object 469" if key == "vase" else "Silverwork" if key == "detail" else "A familiar outline",
    )
    if key == "return":
        vessel(im, 360, 399, 1.05)
        art = crop_pil("whole", 561, 480, 1.44, 0.698, 0.45)
        im.paste(art, (642, 145))
        txt(g, 361, 642, "Silver vessel", 24, INK, True, "ma")
        txt(g, 917, 642, "Fresh pomegranate", 24, INK, True, "ma")
    else:
        vessel(im, 901, 401, 1.09 + 0.04 * u, ease(u * 1.8) if key == "vase" else 1)
        if key == "vase":
            txt(g, 74, 251, "Tutankhamun’s tomb", 36)
            txt(g, 74, 314, "Annexe   /   1927–28 season", 26, INK, False)
            txt(g, 74, 407, "Silver vase in the form", 34, RED)
            txt(g, 74, 454, "of a pomegranate", 34, RED)
        else:
            for y, label, delay, x in [(413, "Floral band", 0, 774), (220, "Crown", 0.48, 855)]:
                a = ease((u - delay) * 5)
                if a:
                    txt(g, 74, y, label, 32, RED, True, "lm")
                    left = g.textbbox((74, y), label, font=font(32, True), anchor="lm")[2] + 28
                    tip = round(left + (x - left) * a)
                    g.line((left, y, tip, y), fill=GOLD, width=2)
                    if a > 0.99:
                        g.ellipse((x - 5, y - 5, x + 5, y + 5), fill=GOLD, outline=PAPER, width=2)
    txt(g, 74, 666, "Interpretive drawing   /   H. Carter, vol. III, plate LXXIII A", 19, INK, False)
    return wrap(im)


# ---------------------------------------------------------------------------
# Approved v2 Map (Natural Earth land.json) + Revisit Map
# ---------------------------------------------------------------------------
def xy(x: float, y: float):
    return (round(640 + (x - 31) * 40), round(360 - (y - 30.6) * 46))


@lru_cache(1)
def mapbase() -> Image.Image:
    im = Image.new("RGB", (W, H), (158, 192, 191))
    g = ImageDraw.Draw(im)
    for f in json.loads((KING_DIR / "land.json").read_text(encoding="utf-8"))["features"]:
        geo = f["geometry"]
        for ring in geo["coordinates"]:
            if geo["type"] == "MultiPolygon":
                ring = ring[0]
            if not any(15 < x < 49 and 19 < y < 43 for x, y in ring):
                continue
            g.polygon([xy(x, y) for x, y in ring], fill=(235, 222, 185), outline=(188, 166, 126))
    txt(g, 398, 308, "MEDITERRANEAN  SEA", 20, (40, 90, 91), False, "mm")
    txt(g, 450, 540, "E G Y P T", 22, INK, False, "mm")
    txt(g, 636, 74, "T Ü R K I Y E", 23, INK, False, "mm")
    return im


def mapshot(u: float) -> np.ndarray:
    """Exact approved v2 map shot."""
    im = mapbase().copy()
    g = ImageDraw.Draw(im)
    for lon, lat, title, k in [(32.6, 25.74, "Luxor", 0), (29.69, 36.13, "Uluburun", 0.49)]:
        if u < k:
            continue
        x, y = xy(lon, lat)
        r = round(10 + 20 * (1 - ease((u - k) * 4)))
        g.ellipse((x - r, y - r, x + r, y + r), fill=RED, outline=PAPER, width=3)
        txt(g, x + 23, y - 21, title, 30, INK)
    return wrap(im)


def map_revisit(u: float) -> np.ndarray:
    """Revisit both sites calmly without implying a route between them."""
    im = mapbase().copy()
    g = ImageDraw.Draw(im)
    # Clean cream card in lower-left open area below E G Y P T so all map labels stay unobstructed
    g.rounded_rectangle((46, 566, 578, 688), 10, fill=PAPER, outline=(196, 182, 152), width=2)
    txt(g, 70, 582, "EASTERN MEDITERRANEAN   /   c. 1300 BCE", 17, RED, False)
    txt(g, 70, 610, "Two separate finds", 31, INK, True)
    txt(g, 70, 650, "Sites shown for location only — no proven route between them", 15, INK_MUTED, False)

    sites = [
        (32.6, 25.74, "Luxor", "Silver vessel (Carter 469)", 0.08, 22, -24),
        (29.69, 36.13, "Uluburun", "Preserved pomegranate seeds", 0.35, 22, 14),
    ]
    for lon, lat, title, sub, delay, dx, dy in sites:
        x, y = xy(lon, lat)
        a = ease((u - delay) * 3.5)
        if a > 0:
            hr = round(10 + 13 * a)
            g.ellipse((x - hr, y - hr, x + hr, y + hr), outline=RED, width=2)
        g.ellipse((x - 9, y - 9, x + 9, y + 9), fill=RED, outline=PAPER, width=3)
        txt(g, x + dx, y + dy, title, 28, INK, True)
        if a > 0.25:
            txt(g, x + dx, y + dy + 33, sub, 18, RED, False)
    return wrap(im)


# ---------------------------------------------------------------------------
# Helper drawing primitives for clean editorial cards & 2D science diagrams
# ---------------------------------------------------------------------------
def h_leader(g, x_label, y, label, x_target, a, size=28, color=RED, anchor="lm", sub=None):
    """Horizontal gold leader with crisp dot endpoint (matches Silverwork-v2.png)."""
    if a <= 0.01:
        return
    txt(g, x_label, y, label, size, color, True, anchor)
    bbox = g.textbbox((x_label, y), label, font=font(size, True), anchor=anchor)
    if x_target >= x_label:
        start = bbox[2] + 20
        tip = round(start + (x_target - start) * a)
        g.line((start, y, tip, y), fill=GOLD, width=2)
    else:
        start = bbox[0] - 20
        tip = round(start + (x_target - start) * a)
        g.line((start, y, tip, y), fill=GOLD, width=2)
    if a > 0.96:
        g.ellipse((x_target - 5, y - 5, x_target + 5, y + 5), fill=GOLD, outline=PAPER, width=2)
    if sub and a > 0.5:
        txt(g, x_label, y + 26, sub, 18, INK_MUTED, False, anchor)


def grain(g, x, y, r):
    g.ellipse((x - r, y - r, x + r, y + r), fill=(163, 29, 51), outline=(124, 18, 37), width=2)
    g.ellipse((x - r * 0.64, y - r * 0.7, x - r * 0.09, y - r * 0.12), fill=(248, 159, 138))


def frame_photo(im: Image.Image, g, pil_img: Image.Image, x: int, y: int):
    g.rectangle((x - 2, y - 2, x + pil_img.width + 1, y + pil_img.height + 1), outline=(205, 194, 170), width=2)
    im.paste(pil_img, (x, y))


# ---------------------------------------------------------------------------
# Chapter 2: Archaeology & Evidence Cards
# ---------------------------------------------------------------------------
def card_carter_dims(u: float) -> np.ndarray:
    im, g = base("EGYPT   /   CARTER OBJECT 469", "Scale and dimensions")
    cx, cy, s = 895, 402, 1.02
    vessel(im, cx, cy, s, 1.0)

    # Left column calm catalog facts
    txt(g, 74, 212, "Tutankhamun’s tomb  /  Annexe", 26, INK, True)
    txt(g, 74, 250, "Catalogued in the 1927–28 season", 20, INK_MUTED, False)
    g.line((74, 292, 468, 292), fill=GOLD, width=2)

    rows = [
        ("Maximum height", "13.4 cm  (5.3 in)", 0.05),
        ("Bowl diameter", "10.8 cm  (4.3 in)", 0.28),
        ("Neck diameter", "4.9 cm  (1.9 in)", 0.50),
    ]
    for idx, (k, val, delay) in enumerate(rows):
        a = ease((u - delay) * 4.5)
        if a > 0.05:
            yy = 326 + idx * 78
            txt(g, 74, yy, k, 20, INK_MUTED, False)
            txt(g, 74, yy + 28, val, 29, RED if idx < 2 else INK, True)

    # Architectural dimension brackets on the silver vessel
    # Vessel top ≈ cy - 215*s = 183, bottom ≈ cy + 186*s = 592; bowl left/right ≈ cx ± 160*s
    top_y = round(cy - 215 * s)
    bot_y = round(cy + 186 * s)
    left_x = round(cx - 160 * s)
    right_x = round(cx + 160 * s)

    a_h = ease((u - 0.10) * 4.0)
    if a_h > 0.02:
        bx = right_x + 42
        cur_top = round(bot_y - (bot_y - top_y) * a_h)
        g.line((bx, bot_y, bx, cur_top), fill=GOLD, width=2)
        g.line((bx - 8, bot_y, bx + 8, bot_y), fill=GOLD, width=2)
        if a_h > 0.95:
            g.line((bx - 8, top_y, bx + 8, top_y), fill=GOLD, width=2)
            txt(g, bx + 16, (top_y + bot_y) // 2, "13.4 cm", 24, RED, True, "lm")

    a_w = ease((u - 0.34) * 4.0)
    if a_w > 0.02:
        by = bot_y + 28
        mid = (left_x + right_x) // 2
        half = round(((right_x - left_x) // 2) * a_w)
        g.line((mid - half, by, mid + half, by), fill=GOLD, width=2)
        if a_w > 0.95:
            g.line((left_x, by - 7, left_x, by + 7), fill=GOLD, width=2)
            g.line((right_x, by - 7, right_x, by + 7), fill=GOLD, width=2)
            txt(g, mid, by + 18, "10.8 cm", 22, INK, True, "ma")

    txt(g, 74, 666, "Dimensions: Griffith Institute, University of Oxford  /  Drawing after H. Carter, vol. III, plate LXXIII A", 18, INK_MUTED, False)
    return wrap(im)


def card_uluburun_depth(u: float) -> np.ndarray:
    im, g = base("TÜRKIYE   /   ULUBURUN EXCAVATION (1984–1994)", "A wreck on a steep seabed")
    # Diagram box: x=140..1200, y=180..610
    x0, y0, x1, y1 = 150, 185, 1190, 600
    # Water fill
    g.rectangle((x0, y0, x1, y1), fill=(208, 228, 229))
    # Subtle depth bands
    for step in range(1, 4):
        yy = y0 + step * ((y1 - y0) // 4)
        g.rectangle((x0, yy, x1, y1), fill=(208 - step * 11, 228 - step * 10, 229 - step * 8))

    # Steep rocky seabed polygon
    slope = [
        (x0, y0 + 25), (x0 + 130, y0 + 48), (x0 + 270, y0 + 120),
        (x0 + 460, y0 + 215), (x0 + 670, y0 + 288), (x0 + 880, y0 + 360),
        (x1, y1), (x0, y1),
    ]
    g.polygon(slope, fill=(214, 198, 162), outline=(162, 142, 106))

    # Depth scale lines on left
    depths = [(0, "0 m  (surface)"), (20, "20 m"), (44, "44 m"), (51, "51 m")]
    for m, label in depths:
        yy = round(y0 + (m / 62.0) * (y1 - y0))
        g.line((x0 - 12, yy, x1, yy), fill=(138, 166, 168), width=1)
        txt(g, x0 - 20, yy, label, 18, INK_MUTED if m < 44 else RED, False, "rm")

    # Highlighted wreck zone along 44-51 m slope
    a_zone = ease((u - 0.15) * 3.0)
    if a_zone > 0.05:
        # Simplified hull silhouette resting on slope
        hull = [
            (x0 + 575, y0 + 266), (x0 + 660, y0 + 295), (x0 + 755, y0 + 325),
            (x0 + 772, y0 + 306), (x0 + 675, y0 + 272), (x0 + 595, y0 + 247),
        ]
        g.polygon(hull, fill=(116, 84, 54), outline=(76, 52, 32))
        # Cargo dots on hull
        for cx, cy in [(x0 + 635, y0 + 272), (x0 + 670, y0 + 284), (x0 + 708, y0 + 296)]:
            g.ellipse((cx - 8, cy - 5, cx + 8, cy + 5), fill=GOLD, outline=PAPER, width=1)

        # Horizontal leader from right-top open water (well inside x1=1190)
        lx, ly = 890, y0 + 178
        tx, ty = x0 + 688, y0 + 282
        txt(g, lx, ly - 16, "Main artifact deposit", 25, RED, True, "lm")
        txt(g, lx, ly + 18, "44 to 51 meters deep", 20, INK, False, "lm")
        txt(g, lx, ly + 46, "11 excavation seasons", 18, INK_MUTED, False, "lm")
        mid_x = tx
        g.line((lx - 18, ly, mid_x, ly), fill=GOLD, width=2)
        g.line((mid_x, ly, mid_x, round(ly + (ty - ly) * a_zone)), fill=GOLD, width=2)
        if a_zone > 0.95:
            g.ellipse((tx - 5, ty - 5, tx + 5, ty + 5), fill=GOLD, outline=PAPER, width=2)

    g.rectangle((x0, y0, x1, y1), outline=(170, 165, 148), width=2)
    txt(g, 74, 650, "Schematic depth profile off Uluburun near Kaş, southwestern Türkiye  /  INA excavation directed by Cemal Pulak", 18, INK_MUTED, False)
    return wrap(im)


def card_hold_labelled(u: float) -> np.ndarray:
    im, g = base("ULUBURUN   /   MUSEUM RECONSTRUCTION", "Stowage below deck")
    pic = crop_pil("uluburun_hold_close", 720, 448, 1.03 + 0.04 * u, 0.50, 0.52)
    px, py = 492, 174
    frame_photo(im, g, pic, px, py)

    # Clean horizontal leaders from left margin into the photo features:
    # Bodrum 3711: beige sacks (~px+255, y=292), stacked bun ingots (~px+412, y=384), rows of copper oxhide ingots (~px+405, y=468)
    h_leader(g, 74, 292, "Cargo sacks & jars", px + 255, ease((u - 0.08) * 4.5), size=26, sub="Provisions & organic goods")
    h_leader(g, 74, 384, "Bun ingots", px + 412, ease((u - 0.34) * 4.5), size=26, sub="Stacked metal discs")
    h_leader(g, 74, 468, "Copper oxhide ingots", px + 405, ease((u - 0.56) * 4.5), size=26, sub="Neat ballast rows below deck")

    txt(g, 74, 656, "Bodrum Museum of Underwater Archaeology reconstruction  /  Model of cargo layout", 19, INK_MUTED, False)
    return wrap(im)


def card_three_records(u: float) -> np.ndarray:
    im, g = base("ARCHAEOLOGY   /   EVIDENCE AND INTERPRETATION", "Three kinds of record")
    cols = [
        (72, "1. Tomb catalogue", "Carter 469  •  Egypt", "Records shape, dimensions,", "and chased silverwork.", "Does not record contents.", 0.0),
        (464, "2. Reconstruction", "Bodrum Museum  •  Türkiye", "Models cargo layout and", "hull stowage from survey", "measurements.", 0.32),
        (856, "3. Plant remains", "Uluburun seabed sediment", "Preserved seeds and rind", "prove real pomegranates", "were physically aboard.", 0.62),
    ]
    for idx, (x, title, loc, l1, l2, l3, delay) in enumerate(cols):
        a = ease((u - delay) * 4.2)
        if a <= 0.02:
            continue
        cw = 352
        g.rounded_rectangle((x, 182, x + cw, 616), 10, fill=PAPER_DARK, outline=(210, 198, 174), width=2)
        g.line((x + 18, 184, x + round((cw - 18) * a), 184), fill=RED if idx == 2 else GOLD, width=4)
        # Visual inset at top of card
        if idx == 0:
            sub = Image.new("RGB", (312, 176), PAPER)
            vessel(sub, 156, 94, 0.37, 1.0)
            frame_photo(im, g, sub, x + 20, 204)
        elif idx == 1:
            sub = crop_pil("boat", 312, 176, 1.06, 0.48, 0.56)
            frame_photo(im, g, sub, x + 20, 204)
        else:
            sub = crop_pil("macro", 312, 176, 1.15, 0.52, 0.50)
            frame_photo(im, g, sub, x + 20, 204)

        txt(g, x + 22, 404, title, 26, RED if idx == 2 else INK, True)
        txt(g, x + 22, 440, loc, 18, INK_MUTED, False)
        g.line((x + 22, 472, x + cw - 22, 472), fill=(208, 196, 172), width=1)
        txt(g, x + 22, 490, l1, 21, INK, False)
        txt(g, x + 22, 520, l2, 21, INK, False)
        txt(g, x + 22, 550, l3, 21, RED if idx == 2 else INK, False)
    txt(g, 74, 656, "Each source answers a different question  /  Modern seeds pictured on right for reference", 18, INK_MUTED, False)
    return wrap(im)


def card_archbotany(u: float) -> np.ndarray:
    im, g = base("ULUBURUN   /   ARCHAEOBOTANY", "Preserved plant remains")
    items = [
        ("Pomegranate seeds & rind", RED, 0.0),
        ("Figs & almonds", INK, 0.22),
        ("Olives & grapes", INK, 0.44),
        ("Coriander & sumac", INK, 0.64),
    ]
    for j, (word, col, delay) in enumerate(items):
        yy = 226 + j * 82
        a = ease((u - delay) * 4.5)
        if a > 0.02:
            txt(g, 76, yy, word, 30, col, True)
            g.line((76, yy + 44, 76 + round(395 * a), yy + 44), fill=GOLD, width=2)
    txt(g, 76, 566, "Recovered from seabed sediment", 21, INK_MUTED, False)
    txt(g, 76, 594, "and inside broken Canaanite jars", 21, INK_MUTED, False)

    pic = crop_pil("uluburun_jars", 620, 424, 1.04 + 0.06 * u, 0.50, 0.65)
    frame_photo(im, g, pic, 588, 184)
    txt(g, 588, 626, "Canaanite storage jars in the Bodrum reconstruction", 19, INK_MUTED, False)
    return wrap(im)


# ---------------------------------------------------------------------------
# Chapter 3: Botany (Calyx, Two Flower Types, Persistent Calyx Progression)
# ---------------------------------------------------------------------------
def card_calyx_parts(u: float) -> np.ndarray:
    im, g = base("BOTANY   /   THE FLOWER", "Petals, sepals, and calyx")
    # SaatPilot flower photo: open blossom with orange petals around center, pointed red sepals behind
    pic = crop_pil("flower", 716, 444, 1.32, 0.50, 0.49)
    px, py = 496, 174
    frame_photo(im, g, pic, px, py)

    # Verified target coordinates within cropped 716x444 SaatPilot frame:
    # Glossy red calyx cup on the left bud (~px+250, y=282)
    # Bright orange-red crinkled petal on open blossom (~px+338, y=354)
    # Pointed sepal tip of open blossom (~px+388, y=428)
    h_leader(g, 74, 282, "Calyx cup", px + 245, ease((u - 0.05) * 4.5), size=28, sub="Thick, leathery outer tube")
    h_leader(g, 74, 354, "Petals", px + 342, ease((u - 0.30) * 4.5), size=28, sub="Thin crinkled tissue; drops later")
    h_leader(g, 74, 428, "Pointed sepals", px + 392, ease((u - 0.55) * 4.5), size=28, sub="5 to 8 stiff tips form the crown")

    txt(g, 74, 656, "Punica granatum  /  Photo: Steffen Bauer SaatPilot (CC BY 4.0)", 18, INK_MUTED, False)
    return wrap(im)


def _draw_flower_diagram(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, bisexual: bool):
    """Supersampled botanical profile of bell-shaped (male) vs vase-shaped (bisexual) flower."""
    def pt(x, y):
        return (round(cx + x * scale), round(cy + y * scale))

    # Stem
    draw.line([pt(0, 125), pt(0, 75)], fill=(96, 124, 68), width=max(2, round(6 * scale)))

    # Petals peeking out top
    for dx, dy, rx, ry in [(-34, -84, 30, 26), (34, -84, 30, 26), (0, -96, 36, 28)]:
        draw.ellipse([pt(dx - rx, dy - ry), pt(dx + rx, dy + ry)], fill=(232, 92, 54), outline=(182, 56, 32), width=max(1, round(2 * scale)))

    # Calyx / receptacle profile
    if bisexual:
        # Swollen urn / vase-shaped ovary base
        vase = [
            pt(-14, 78), pt(-46, 56), pt(-56, 18), pt(-44, -22), pt(-38, -48),
            pt(-58, -76), pt(-30, -56), pt(-14, -86), pt(0, -58),
            pt(14, -86), pt(30, -56), pt(58, -76), pt(38, -48),
            pt(44, -22), pt(56, 18), pt(46, 56), pt(14, 78),
        ]
        draw.polygon(vase, fill=(184, 48, 46), outline=(122, 26, 28), width=max(1, round(2 * scale)))
        # Inner cutaway showing swollen ovary & ovule chambers
        draw.ellipse([pt(-34, -8), pt(34, 56)], fill=(244, 224, 184), outline=(156, 120, 74), width=max(1, round(2 * scale)))
        for ox, oy in [(-14, 16), (14, 16), (-14, 36), (14, 36)]:
            draw.ellipse([pt(ox - 8, oy - 6), pt(ox + 8, oy + 6)], fill=(214, 118, 98))
        # Tall style & stigma rising above anthers
        draw.line([pt(0, -8), pt(0, -98)], fill=(248, 226, 148), width=max(2, round(5 * scale)))
        draw.ellipse([pt(-9, -106), pt(9, -92)], fill=(238, 198, 76), outline=(168, 124, 36), width=max(1, round(1.5 * scale)))
    else:
        # Narrow, tapered bell-shaped base
        bell = [
            pt(-8, 78), pt(-18, 42), pt(-28, 0), pt(-34, -46),
            pt(-54, -74), pt(-26, -54), pt(-12, -82), pt(0, -56),
            pt(12, -82), pt(26, -54), pt(54, -74), pt(34, -46),
            pt(28, 0), pt(18, 42), pt(8, 78),
        ]
        draw.polygon(bell, fill=(184, 48, 46), outline=(122, 26, 28), width=max(1, round(2 * scale)))
        # Small underdeveloped ovary & short pistil
        draw.ellipse([pt(-14, 18), pt(14, 48)], fill=(232, 214, 178), outline=(156, 120, 74), width=max(1, round(1.5 * scale)))
        draw.line([pt(0, 18), pt(0, -28)], fill=(244, 216, 142), width=max(2, round(4 * scale)))
        draw.ellipse([pt(-6, -34), pt(6, -24)], fill=(224, 184, 72))

    # Stamens on both
    for dx in (-26, -18, 18, 26):
        draw.line([pt(dx * 0.7, -38), pt(dx, -84)], fill=(244, 186, 86), width=max(1, round(2 * scale)))
        draw.ellipse([pt(dx - 4, -89), pt(dx + 4, -81)], fill=(248, 214, 82))


@lru_cache(1)
def _flower_types_art() -> Image.Image:
    S = 3
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(img)
    _draw_flower_diagram(d, 355 * S, 375 * S, 1.45 * S, bisexual=False)
    _draw_flower_diagram(d, 925 * S, 375 * S, 1.45 * S, bisexual=True)
    return img.resize((W, H), Image.Resampling.LANCZOS)


def card_flower_types(u: float) -> np.ndarray:
    im = _flower_types_art().copy()
    g = ImageDraw.Draw(im)
    txt(g, 72, 55, "BOTANY   /   FLOWER MORPHOLOGY", 21, RED, False)
    txt(g, 70, 98, "Two flower types on one tree", 45, INK, True)

    # Vertical divider
    g.line((640, 188, 640, 595), fill=(214, 204, 182), width=2)

    # Left panel: Bell-shaped (Male)
    a1 = ease((u - 0.04) * 4.0)
    if a1 > 0.02:
        txt(g, 355, 574, "Bell-shaped  (male)", 28, INK, True, "ma")
        txt(g, 355, 610, "Sheds pollen, then drops off the tree", 20, INK_MUTED, False, "ma")
        h_leader(g, 74, 418, "Narrow base", 320, a1, size=24, color=INK)

    # Right panel: Vase-shaped (Bisexual)
    a2 = ease((u - 0.42) * 4.0)
    if a2 > 0.02:
        txt(g, 925, 574, "Vase-shaped  (bisexual)", 28, RED, True, "ma")
        txt(g, 925, 610, "Pollinated ovary swells into fruit", 20, INK_MUTED, False, "ma")
        h_leader(g, 672, 418, "Swollen ovary", 856, a2, size=24, color=RED)
        h_leader(g, 672, 238, "Tall style", 916, ease((u - 0.58) * 4.5), size=24, color=INK)

    txt(g, 74, 666, "Schematic longitudinal sections  /  Punica granatum produces both flower forms", 18, INK_MUTED, False)
    return wrap(im)


@lru_cache(1)
def _calyx_track_art() -> Image.Image:
    S = 3
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(img)

    def poly(pts, fill, outline):
        d.polygon([(round(x * S), round(y * S)) for x, y in pts], fill=fill, outline=outline)

    def ell(x0, y0, x1, y1, fill, outline=None):
        d.ellipse((round(x0 * S), round(y0 * S), round(x1 * S), round(y1 * S)), fill=fill, outline=outline, width=2 * S if outline else 0)

    crown_y = 314  # Aligned calyx crown level with generous top clearance!

    # Stage 1: Closed bud (cx=195)
    cx = 195
    d.line((cx * S, 415 * S, cx * S, 468 * S), fill=(96, 124, 68), width=5 * S)
    ell(cx - 32, crown_y + 18, cx + 32, crown_y + 128, (186, 46, 46), (126, 26, 28))
    poly([(cx - 18, crown_y + 26), (cx - 8, crown_y), (cx, crown_y + 18), (cx + 8, crown_y), (cx + 18, crown_y + 26)], (196, 54, 48), (126, 26, 28))

    # Stage 2: Open flower (cx=475)
    cx = 475
    d.line((cx * S, 430 * S, cx * S, 478 * S), fill=(96, 124, 68), width=5 * S)
    for dx, dy, rx, ry in [(-32, -26, 24, 20), (32, -26, 24, 20), (0, -34, 28, 22)]:
        ell(cx + dx - rx, crown_y + dy - ry, cx + dx + rx, crown_y + dy + ry, (234, 94, 54), (178, 56, 34))
    ell(cx - 42, crown_y + 28, cx + 42, crown_y + 142, (186, 46, 46), (126, 26, 28))
    poly([
        (cx - 34, crown_y + 42), (cx - 48, crown_y - 4), (cx - 22, crown_y + 16),
        (cx - 8, crown_y - 10), (cx, crown_y + 16), (cx + 8, crown_y - 10),
        (cx + 22, crown_y + 16), (cx + 48, crown_y - 4), (cx + 34, crown_y + 42),
    ], (188, 50, 46), (126, 26, 28))

    # Stage 3: Swelling young fruit (cx=765)
    cx = 765
    d.line((cx * S, 470 * S, cx * S, 514 * S), fill=(96, 124, 68), width=5 * S)
    ell(cx - 66, crown_y + 38, cx + 66, crown_y + 184, (162, 166, 98), (110, 116, 68))
    # Subtle warm blush
    ell(cx - 52, crown_y + 52, cx + 18, crown_y + 150, (182, 146, 98))
    poly([
        (cx - 26, crown_y + 48), (cx - 40, crown_y), (cx - 18, crown_y + 20),
        (cx - 6, crown_y - 6), (cx + 2, crown_y + 20), (cx + 14, crown_y - 4),
        (cx + 24, crown_y + 22), (cx + 40, crown_y + 2), (cx + 26, crown_y + 48),
    ], (166, 122, 74), (110, 78, 48))

    # Stage 4: Mature fruit (cx=1070)
    cx = 1070
    ell(cx - 98, crown_y + 42, cx + 98, crown_y + 228, (162, 36, 48), (108, 20, 30))
    ell(cx - 72, crown_y + 62, cx - 18, crown_y + 122, (206, 86, 86))
    poly([
        (cx - 32, crown_y + 48), (cx - 46, crown_y - 4), (cx - 20, crown_y + 20),
        (cx - 6, crown_y - 10), (cx + 4, crown_y + 20), (cx + 16, crown_y - 8),
        (cx + 26, crown_y + 22), (cx + 46, crown_y - 2), (cx + 32, crown_y + 48),
    ], (148, 34, 44), (96, 18, 26))

    return img.resize((W, H), Image.Resampling.LANCZOS)


def card_calyx_track(u: float) -> np.ndarray:
    im = _calyx_track_art().copy()
    g = ImageDraw.Draw(im)
    txt(g, 72, 55, "BOTANY   /   PERSISTENT CALYX", 21, RED, False)
    txt(g, 70, 98, "One structure across the season", 45, INK, True)

    # Animated horizontal gold guide tracking the aligned calyx across all 4 stages
    prog = ease(u * 1.15)
    gx0, gx1, gy = 140, 1140, 294
    cur_x = round(gx0 + (gx1 - gx0) * prog)
    g.line((gx0, gy, cur_x, gy), fill=GOLD, width=2)
    txt(g, 74, 192, "Persistent calyx stays anchored at the apex", 23, RED, True)

    stages = [
        (195, "1. Closed bud", 0.0),
        (475, "2. Open flower", 0.25),
        (765, "3. Young fruit", 0.52),
        (1070, "4. Mature fruit", 0.76),
    ]
    for cx, lbl, delay in stages:
        a = ease((u - delay) * 4.5)
        if a > 0.05:
            g.ellipse((cx - 5, gy - 5, cx + 5, gy + 5), fill=GOLD, outline=PAPER, width=2)
            txt(g, cx, 574, lbl, 24, RED if cx == 1070 else INK, True, "ma")

    txt(g, 74, 650, "Schematic developmental sequence  /  Only pollinated bisexual flowers complete this transition", 18, INK_MUTED, False)
    return wrap(im)


def card_compare_stages(u: float) -> np.ndarray:
    im, g = base("BOTANY   /   THE CALYX", "The same structure, months apart")
    p1 = crop_pil("flower", 550, 405, 1.24 + 0.06 * u, 0.56, 0.46)
    p2 = crop_pil("endfruit", 550, 405, 1.16 + 0.08 * u, 0.44, 0.50)
    frame_photo(im, g, p1, 68, 184)
    frame_photo(im, g, p2, 662, 184)
    txt(g, 343, 610, "Flower calyx", 26, INK, True, "ma")
    txt(g, 937, 610, "Mature fruit crown", 26, RED, True, "ma")
    txt(g, 72, 660, "Different specimens illustrate the stages", 18, INK_MUTED, False)
    return wrap(im)


# ---------------------------------------------------------------------------
# Chapter 4: Inside the Fruit & Seed Anatomy
# ---------------------------------------------------------------------------
@lru_cache(1)
def _chambers_art() -> Image.Image:
    S = 3
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(img)

    # LEFT: Horizontal cross-section (cx=355, cy=388, R=165)
    cx, cy, R = 355, 388, 165
    d.ellipse(((cx - R) * S, (cy - R) * S, (cx + R) * S, (cy + R) * S), fill=(166, 36, 48), outline=(112, 22, 32), width=3 * S)
    d.ellipse(((cx - R + 16) * S, (cy - R + 16) * S, (cx + R - 16) * S, (cy + R - 16) * S), fill=(242, 228, 188))
    # 5 chambers separated by pale septa
    for k in range(5):
        ang = k * 2 * math.pi / 5 - math.pi / 2
        a0, a1 = ang + 0.14, ang + 2 * math.pi / 5 - 0.14
        pts = [(cx * S, cy * S)]
        for t in np.linspace(a0, a1, 14):
            pts.append(((cx + (R - 24) * math.cos(t)) * S, (cy + (R - 24) * math.sin(t)) * S))
        d.polygon(pts, fill=(228, 198, 152))
        # Pack seeds in each chamber
        for rad in (52, 92, 126):
            n_s = 2 if rad == 52 else 3 if rad == 92 else 4
            for j in range(n_s):
                tt = a0 + (a1 - a0) * (j + 0.5) / n_s
                sx = cx + rad * math.cos(tt)
                sy = cy + rad * math.sin(tt)
                d.ellipse(((sx - 13) * S, (sy - 13) * S, (sx + 13) * S, (sy + 13) * S), fill=(172, 26, 48), outline=(124, 16, 34), width=2 * S)
                d.ellipse(((sx - 7) * S, (sy - 8) * S, (sx - 1) * S, (sy - 2) * S), fill=(248, 162, 142))
    # Septa walls & center column
    for k in range(5):
        ang = k * 2 * math.pi / 5 - math.pi / 2
        d.line((cx * S, cy * S, (cx + (R - 14) * math.cos(ang)) * S, (cy + (R - 14) * math.sin(ang)) * S), fill=(246, 234, 198), width=8 * S)
    d.ellipse(((cx - 18) * S, (cy - 18) * S, (cx + 18) * S, (cy + 18) * S), fill=(246, 234, 198))

    # RIGHT: Vertical cross-section showing two offset tiers (cx=885, cy=400)
    vx, vy = 885, 405
    # Persistent crown at top
    crown = [
        (vx - 30, vy - 135), (vx - 42, vy - 185), (vx - 18, vy - 160),
        (vx - 5, vy - 190), (vx + 6, vy - 160), (vx + 20, vy - 186),
        (vx + 42, vy - 180), (vx + 30, vy - 135),
    ]
    d.polygon([(x * S, y * S) for x, y in crown], fill=(154, 34, 46), outline=(104, 20, 30))
    d.ellipse(((vx - 155) * S, (vy - 142) * S, (vx + 155) * S, (vy + 148) * S), fill=(166, 36, 48), outline=(112, 22, 32), width=3 * S)
    d.ellipse(((vx - 139) * S, (vy - 126) * S, (vx + 139) * S, (vy + 132) * S), fill=(244, 230, 190))

    # Upper tier (left & right upper chambers) and lower tier (lower chambers)
    chambers = [
        (vx - 118, vy - 95, vx - 12, vy - 10),
        (vx + 12, vy - 95, vx + 118, vy - 10),
        (vx - 105, vy + 10, vx - 12, vy + 108),
        (vx + 12, vy + 10, vx + 105, vy + 108),
    ]
    for x0, y0, x1, y1 in chambers:
        d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), 26 * S, fill=(228, 198, 152), outline=(246, 236, 204), width=3 * S)
        for rx in np.linspace(x0 + 22, x1 - 22, 3):
            for ry in np.linspace(y0 + 22, y1 - 22, 3):
                d.ellipse(((rx - 12) * S, (ry - 12) * S, (rx + 12) * S, (ry + 12) * S), fill=(172, 26, 48), outline=(124, 16, 34), width=2 * S)
                d.ellipse(((rx - 6) * S, (ry - 7) * S, (rx - 1) * S, (ry - 2) * S), fill=(248, 162, 142))

    # Horizontal pith septum separating upper & lower tier
    d.rectangle(((vx - 132) * S, (vy - 7) * S, (vx + 132) * S, (vy + 7) * S), fill=(246, 234, 198))
    return img.resize((W, H), Image.Resampling.LANCZOS)


def card_chambers_diagram(u: float) -> np.ndarray:
    im = _chambers_art().copy()
    g = ImageDraw.Draw(im)
    txt(g, 72, 55, "BOTANY   /   INTERNAL ARCHITECTURE", 21, RED, False)
    txt(g, 70, 98, "Chambers and offset tiers", 45, INK, True)

    txt(g, 355, 586, "Horizontal cross-section", 25, INK, True, "ma")
    txt(g, 885, 586, "Vertical section  (two tiers)", 25, INK, True, "ma")

    # Clean non-overlapping horizontal callouts
    h_leader(g, 74, 240, "Leathery rind", 242, ease((u - 0.08) * 4.5), size=22, color=INK)
    h_leader(g, 74, 514, "Septa (walls)", 260, ease((u - 0.28) * 4.5), size=22, color=RED)

    h_leader(g, 1086, 352, "Upper tier", 1005, ease((u - 0.48) * 4.5), size=22, color=RED, anchor="lm")
    h_leader(g, 1086, 464, "Lower tier", 994, ease((u - 0.66) * 4.5), size=22, color=INK, anchor="lm")

    txt(g, 74, 656, "Botanically a balausta  /  Schematic section showing pale septa and stacked seed chambers", 18, INK_MUTED, False)
    return wrap(im)


@lru_cache(1)
def _seed_section_art() -> Image.Image:
    S = 3
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(img)
    cx, cy = 385, 395
    layers = [
        (192, 174, (148, 28, 44)),
        (182, 164, (226, 78, 82)),
        (164, 146, (238, 108, 106)),
        (96, 84, (226, 178, 122)),
        (70, 58, (252, 236, 192)),
    ]
    for rx, ry, col in layers:
        d.ellipse(((cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S), fill=col)
    # Soft glossy specular highlight on outer sarcotesta
    d.ellipse(((cx - 135) * S, (cy - 125) * S, (cx - 48) * S, (cy - 58) * S), fill=(248, 164, 156))
    return img.resize((W, H), Image.Resampling.LANCZOS)


def card_seed_anatomy(mode: str, u: float) -> np.ndarray:
    im = _seed_section_art().copy()
    g = ImageDraw.Draw(im)
    txt(g, 72, 55, "BOTANY   /   SEED ANATOMY", 21, RED, False)
    txt(g, 70, 98, "A closer look at one bead", 45, INK, True)

    if mode == "sarcotesta":
        h_leader(g, 690, 272, "Sarcotesta  (juicy outer coat)", 515, ease((u - 0.08) * 4.0), size=27, color=RED,
                 sub="Elongated cells filled with juice & anthocyanin pigments")
        h_leader(g, 690, 398, "Inner seed coat", 464, ease((u - 0.45) * 4.0), size=25, color=INK_MUTED)
        h_leader(g, 690, 496, "Seed interior", 412, ease((u - 0.65) * 4.0), size=25, color=INK_MUTED)
    else:
        h_leader(g, 690, 272, "Sarcotesta  (juicy outer coat)", 515, 1.0, size=25, color=INK_MUTED)
        h_leader(g, 690, 398, "Firm inner coat  (lignified)", 464, ease((u - 0.08) * 4.0), size=27, color=RED,
                 sub="Woody layer that creates crunch when bitten")
        h_leader(g, 690, 508, "Seed interior  (embryo)", 412, ease((u - 0.45) * 4.0), size=27, color=INK,
                 sub="Living core protected inside")

    txt(g, 74, 656, "Schematic cross-section  /  The edible juice layer develops from the outer seed coat", 18, INK_MUTED, False)
    return wrap(im)


def card_seed_hardness(u: float) -> np.ndarray:
    im, g = base("BOTANY   /   CULTIVAR TRAITS", "Why seed crunch varies")
    g.line((640, 195, 640, 595), fill=(214, 204, 182), width=2)

    # Left: Soft-seeded (thin inner coat)
    for idx, (cx, title, sub1, sub2, inner_rx, inner_ry, delay) in enumerate([
        (345, "Soft-seeded cultivar", "Thin inner lignified coat", "Easy to chew whole", 72, 62, 0.05),
        (935, "Hard-seeded cultivar", "Thicker woody inner coat", "Pronounced crisp crunch", 112, 98, 0.35),
    ]):
        a = ease((u - delay) * 4.0)
        if a <= 0.02:
            continue
        cy = 376
        # Outer ruby sarcotesta
        g.ellipse((cx - 148, cy - 132, cx + 148, cy + 132), fill=(154, 30, 46))
        g.ellipse((cx - 138, cy - 122, cx + 138, cy + 122), fill=(232, 90, 92))
        # Lignified inner coat (thickness varies!)
        g.ellipse((cx - inner_rx, cy - inner_ry, cx + inner_rx, cy + inner_ry), fill=(216, 166, 108), outline=(156, 108, 62), width=2)
        # Embryo core (same size)
        g.ellipse((cx - 56, cy - 48, cx + 56, cy + 48), fill=(252, 236, 192))

        txt(g, cx, 538, title, 28, RED if idx == 1 else INK, True, "ma")
        txt(g, cx, 574, sub1, 21, INK, False, "ma")
        txt(g, cx, 604, sub2, 19, INK_MUTED, False, "ma")

    txt(g, 74, 658, "Schematic comparison  /  Seed hardness is a genetic trait of the cultivar, not a sign of ripeness", 18, INK_MUTED, False)
    return wrap(im)


# ---------------------------------------------------------------------------
# Chapter 5: Harvest Timing, Maturity Benchmarks & Cultivars
# ---------------------------------------------------------------------------
def card_nonclimacteric(u: float) -> np.ndarray:
    im, g = base("POSTHARVEST   /   RIPENING", "Ripening stops at harvest")
    x0, y0, x1, y1 = 155, 200, 1140, 540
    # Axes
    g.line((x0, y1, x1, y1), fill=INK, width=2)
    g.line((x0, y0, x0, y1), fill=INK, width=2)
    txt(g, x0 - 16, y0 + 8, "Sweetness /", 19, INK_MUTED, False, "rm")
    txt(g, x0 - 16, y0 + 32, "Ripeness", 19, INK_MUTED, False, "rm")
    txt(g, (x0 + x1) // 2, y1 + 26, "Time  (on the tree  →  after harvest)", 21, INK_MUTED, False, "ma")

    # Vertical dashed harvest line
    hx = 610
    for yy in range(y0 + 6, y1, 14):
        g.line((hx, yy, hx, min(y1, yy + 7)), fill=GOLD, width=2)
    txt(g, hx, y0 - 26, "Picked from tree", 22, RED, True, "ma")

    # Curves animated from left to right
    prog = ease(u * 1.15)
    xs = np.linspace(x0 + 10, x1 - 40, 140)
    n_draw = max(2, round(len(xs) * prog))

    # Climacteric curve (keeps rising after harvest)
    clim_pts = []
    pom_pts = []
    for x in xs[:n_draw]:
        t = (x - x0) / (x1 - x0)
        ht = (hx - x0) / (x1 - x0)
        # Climacteric: rises smoothly past harvest
        cy = y1 - 35 - 265 * (1 - math.exp(-2.6 * t))
        clim_pts.append((x, cy))
        # Pomegranate: rises to harvest, then stays flat!
        if t <= ht:
            py = y1 - 35 - 210 * (t / ht) ** 1.15
        else:
            py = y1 - 35 - 210
        pom_pts.append((x, py))

    # Draw climacteric as warm muted gold
    for k in range(0, len(clim_pts) - 1, 2):
        g.line((clim_pts[k], clim_pts[min(k + 1, len(clim_pts) - 1)]), fill=GOLD, width=4)
    # Draw pomegranate as bold red
    g.line(pom_pts, fill=RED, width=5, joint="curve")

    if prog > 0.65:
        txt(g, x1 - 30, round(clim_pts[-1][1]) - 30, "Climacteric fruit (e.g. pear, banana)", 22, GOLD, True, "rm")
        txt(g, x1 - 30, round(pom_pts[-1][1]) + 28, "Pomegranate (non-climacteric — plateaus)", 24, RED, True, "rm")

    txt(g, 74, 650, "Schematic postharvest curve  /  Source: UC Davis Postharvest Produce Facts", 18, INK_MUTED, False)
    return wrap(im)


def card_brix_acidity(u: float) -> np.ndarray:
    im, g = base("POSTHARVEST   /   MATURITY INDICES", "Measuring readiness on the tree")
    # Gauge 1: Soluble solids (Brix)
    bx, bw = 110, 1020
    a1 = ease((u - 0.05) * 3.5)
    txt(g, bx, 202, "Dissolved sugars  (Soluble solids)", 27, INK, True)
    g.rounded_rectangle((bx, 246, bx + bw, 294), 10, fill=PAPER_DARK, outline=(202, 190, 168), width=2)
    # Target band 15-17 out of 22
    t0, t1 = bx + round(bw * 15 / 22), bx + round(bw * 17 / 22)
    g.rectangle((t0, 248, t1, 292), fill=(238, 210, 204))
    fill_w = round(bw * (16.2 / 22) * a1)
    if fill_w > 4:
        g.rounded_rectangle((bx + 2, 250, bx + fill_w, 290), 8, fill=RED)
    txt(g, (t0 + t1) // 2, 306, "Typical harvest range: 15–17° Brix", 22, RED, True, "ma")

    # Gauge 2: Titratable acidity
    a2 = ease((u - 0.35) * 3.5)
    txt(g, bx, 376, "Titratable acidity  (drops as fruit matures)", 27, INK, True)
    g.rounded_rectangle((bx, 420, bx + bw, 468), 10, fill=PAPER_DARK, outline=(202, 190, 168), width=2)
    # Drop from right toward < 1.85%
    acid_w = round(bw * (0.78 - 0.34 * a2))
    g.rounded_rectangle((bx + 2, 424, bx + acid_w, 464), 8, fill=GREEN)
    mark_x = bx + round(bw * 0.52)
    g.line((mark_x, 412, mark_x, 476), fill=GOLD, width=3)
    txt(g, mark_x, 484, "Standard benchmark: below ~1.85% acidity", 22, INK, True, "ma")

    # Visual field checks row
    a3 = ease((u - 0.60) * 4.0)
    if a3 > 0.05:
        g.rounded_rectangle((bx, 548, bx + bw, 616), 10, fill=PAPER_DARK, outline=(208, 196, 174), width=2)
        txt(g, bx + 28, 568, "Field cues on the branch:", 22, RED, True)
        txt(g, bx + 315, 568, "Cultivar skin color   •   Slightly flattened sides   •   Sugar-to-acid ratio", 22, INK, False)

    txt(g, 74, 656, "Benchmarks vary by cultivar  /  Source: UC Davis Postharvest Technology Center", 18, INK_MUTED, False)
    return wrap(im)


def card_cultivars(u: float) -> np.ndarray:
    im, g = base("CULTIVARS   /   DOCUMENTED VARIETIES", "Three contrasting pomegranates")
    cards = [
        (72, "Wonderful", "California commercial benchmark", (152, 28, 44), (206, 82, 82),
         [("Skin", "Deep crimson red"), ("Flavor", "Crisp, tart-sweet"), ("Seeds", "Firmer woody core")], 0.0),
        (464, "Mollar de Elche", "Traditional Spanish cultivar (DOP)", (234, 196, 162), (244, 168, 148),
         [("Skin", "Pale cream to blush"), ("Flavor", "Very sweet, low acid"), ("Seeds", "Exceptionally soft")], 0.30),
        (856, "Parfianka", "Bred in Turkmenistan", (184, 42, 52), (232, 108, 98),
         [("Skin", "Bright ruby red"), ("Flavor", "Balanced sweet-tart"), ("Seeds", "Moderately soft")], 0.58),
    ]
    for x, name, origin, base_c, hi_c, rows, delay in cards:
        a = ease((u - delay) * 4.2)
        if a <= 0.02:
            continue
        cw = 352
        g.rounded_rectangle((x, 182, x + cw, 616), 10, fill=PAPER_DARK, outline=(210, 198, 174), width=2)
        # Clean stylized fruit swatch with tiny crown
        cx, cy = x + cw // 2, 272
        g.polygon([(cx - 14, cy - 52), (cx - 18, cy - 72), (cx - 6, cy - 60), (cx, cy - 74), (cx + 6, cy - 60), (cx + 18, cy - 72), (cx + 14, cy - 52)], fill=base_c)
        g.ellipse((cx - 56, cy - 56, cx + 56, cy + 56), fill=base_c, outline=(136, 98, 76), width=2)
        g.ellipse((cx - 34, cy - 38, cx - 6, cy - 12), fill=hi_c)

        txt(g, cx, 354, name, 30, RED, True, "ma")
        txt(g, cx, 392, origin, 17, INK_MUTED, False, "ma")
        g.line((x + 26, 424, x + cw - 26, 424), fill=GOLD, width=2)
        for j, (k, v) in enumerate(rows):
            yy = 446 + j * 50
            txt(g, x + 28, yy, k, 18, INK_MUTED, False)
            txt(g, x + 114, yy - 2, v, 21, INK, True)

    txt(g, 74, 656, "Documented cultivar traits  /  Sources: UC Davis Postharvest & Horticulturae cultivar studies", 18, INK_MUTED, False)
    return wrap(im)


# ---------------------------------------------------------------------------
# Chapter 6: Kitchen Demonstrations (Scoring, Prying, Water Bowl, Pressing, Reduction)
# ---------------------------------------------------------------------------
def card_score_demo(mode: str, u: float) -> np.ndarray:
    im, g = base("KITCHEN   /   STEP 1", "Follow the natural ridges" if mode == "crown" else "Shallow cuts along the walls")
    # Left schematic: Top-down pomegranate with 6 subtle outer ridges aligned with internal septa
    cx, cy = 365, 395
    R = 165
    # 6-lobed gently scalloped outline
    pts = []
    for k in range(120):
        ang = k * 2 * math.pi / 120
        r = R + 6 * math.cos(6 * ang)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    g.polygon(pts, fill=(166, 36, 48), outline=(108, 20, 30))
    # Faint internal membrane alignment lines
    for k in range(6):
        ang = k * math.pi / 3
        ex, ey = cx + (R + 4) * math.cos(ang), cy + (R + 4) * math.sin(ang)
        g.line((cx, cy, ex, ey), fill=(240, 214, 178), width=2)
        # Highlight outer ridge dots
        if mode == "crown":
            a = ease((u - 0.1 * k * 0.5) * 3.5)
            if a > 0.1:
                g.ellipse((ex - 7, ey - 7, ex + 7, ey + 7), fill=GOLD, outline=PAPER, width=2)
        else:
            # Animated cut lines radiating outward along each ridge
            cut_a = ease((u - 0.28) * 2.2)
            sx, sy = cx + 46 * math.cos(ang), cy + 46 * math.sin(ang)
            tx = sx + (ex - sx) * cut_a
            ty = sy + (ey - sy) * cut_a
            g.line((sx, sy, tx, ty), fill=(255, 244, 210), width=4)

    # Crown center (lifts off slightly in 'cuts' mode)
    lift = round(26 * ease(u * 2.5)) if mode == "cuts" else 0
    g.ellipse((cx - 42, cy - 42 - lift, cx + 42, cy + 42 - lift), fill=(138, 28, 38), outline=GOLD if mode == "cuts" else (96, 18, 26), width=3)
    # 6-point star calyx in center
    star = []
    for k in range(12):
        ang = k * math.pi / 6
        rr = 28 if k % 2 == 0 else 13
        star.append((cx + rr * math.cos(ang), cy - lift + rr * math.sin(ang)))
    g.polygon(star, fill=(214, 168, 92), outline=(146, 102, 48))

    # Right explanation column
    rx = 650
    if mode == "crown":
        txt(g, rx, 232, "Read the outer shape first", 32, RED, True)
        txt(g, rx, 286, "Subtle ridges along the skin sit", 24, INK, False)
        txt(g, rx, 320, "directly above the pale inner walls.", 24, INK, False)
        g.line((rx, 378, rx + 520, 378), fill=GOLD, width=2)
        txt(g, rx, 408, "Cutting between chambers keeps", 24, INK, False)
        txt(g, rx, 442, "the juicy seed coats intact.", 24, INK, False)
        h_leader(g, rx, 541, "Ridge aligns with membrane", round(cx + (R + 4) * math.cos(math.pi / 3)), ease((u - 0.35) * 4.0), size=24, color=RED)
    else:
        txt(g, rx, 224, "1. Cut a shallow circle around the crown", 26, RED, True)
        txt(g, rx, 260, "Lift the cap off to reveal the pale white walls.", 21, INK_MUTED, False)
        g.line((rx, 314, rx + 540, 314), fill=(214, 204, 182), width=2)
        a2 = ease((u - 0.32) * 3.5)
        if a2 > 0.05:
            txt(g, rx, 344, "2. Score lightly down each ridge", 26, RED, True)
            txt(g, rx, 380, "Slice only through the leathery outer rind—", 21, INK, False)
            txt(g, rx, 410, "just deep enough to reach the white pith.", 21, INK, False)
        # Depth cross-section mini indicator
        g.rounded_rectangle((rx, 476, rx + 510, 560), 10, fill=PAPER_DARK, outline=(205, 194, 170), width=2)
        g.rectangle((rx + 24, 496, rx + 120, 512), fill=(166, 36, 48))
        g.rectangle((rx + 24, 512, rx + 120, 526), fill=(244, 232, 196))
        g.rectangle((rx + 24, 526, rx + 120, 542), fill=(224, 68, 76))
        g.line((rx + 72, 488, rx + 72, 516), fill=INK, width=3)
        txt(g, rx + 144, 498, "Stop at the white pith layer", 22, INK, True)
        txt(g, rx + 144, 528, "Avoid cutting deep into the ruby beads", 18, INK_MUTED, False)

    txt(g, 74, 656, "Schematic kitchen guide  /  Following the fruit’s natural chambers reduces mess", 18, INK_MUTED, False)
    return wrap(im)


def card_pry_open(u: float) -> np.ndarray:
    im, g = base("KITCHEN   /   STEP 2", "Pry open along the walls")
    cx, cy = 435, 398
    spread = ease(u * 1.25) * 44
    R = 148
    for k in range(5):
        ang0 = k * 2 * math.pi / 5 - math.pi / 2
        ang_mid = ang0 + math.pi / 5
        ox = cx + spread * math.cos(ang_mid)
        oy = cy + spread * math.sin(ang_mid)
        a0, a1 = ang0 + 0.06, ang0 + 2 * math.pi / 5 - 0.06
        # Outer red wedge skin
        pts_outer = [(ox, oy)] + [(ox + R * math.cos(t), oy + R * math.sin(t)) for t in np.linspace(a0, a1, 14)]
        g.polygon(pts_outer, fill=(166, 36, 48), outline=(108, 20, 30))
        # Inner pale pith & seeds
        pts_in = [(ox + 12 * math.cos(ang_mid), oy + 12 * math.sin(ang_mid))] + [
            (ox + (R - 14) * math.cos(t), oy + (R - 14) * math.sin(t)) for t in np.linspace(a0 + 0.04, a1 - 0.04, 12)
        ]
        g.polygon(pts_in, fill=(244, 232, 196))
        for rad in (48, 86, 114):
            ns = 2 if rad == 48 else 3
            for j in range(ns):
                tt = a0 + 0.14 + (a1 - a0 - 0.28) * (j + 0.5) / ns
                grain(g, ox + rad * math.cos(tt), oy + rad * math.sin(tt), 11)

    rx = 720
    txt(g, rx, 240, "Open like a flower", 34, RED, True)
    txt(g, rx, 298, "Press both thumbs into the open", 24, INK, False)
    txt(g, rx, 332, "center and pull the scored sections", 24, INK, False)
    txt(g, rx, 366, "gently outward.", 24, INK, False)
    g.line((rx, 424, rx + 470, 424), fill=GOLD, width=2)
    txt(g, rx, 454, "The fruit separates cleanly along", 24, INK, False)
    txt(g, rx, 488, "its papery membranes, keeping", 24, INK, False)
    txt(g, rx, 522, "the juice inside each bead.", 24, RED, True)

    txt(g, 74, 656, "Schematic demonstration  /  Based on University of Illinois Extension kitchen method", 18, INK_MUTED, False)
    return wrap(im)


def card_water_demo(u: float) -> np.ndarray:
    im, g = base("KITCHEN   /   STEP 3", "Water separates the loose pieces")
    g.pieslice((249, -51, 1031, 592), 0, 180, fill="#c1dedc", outline="#578a89", width=4)
    g.line((249, 270, 1031, 270), fill="#598d91", width=2)
    for j in range(18):
        x = 405 + (j * 89) % 456
        y = 295 + j % 3 * 50 + (266 - ((x - 640) / 25) ** 2 - j % 3 * 49 - j % 4 * 19) * ease(u * 1.65 - j * 0.018)
        grain(g, x, y, 16)
    for j in range(5):
        x = 425 + 89 * j
        y = 402 - 131 * ease(u * 1.8 - j * 0.1)
        g.polygon([(x - 27, y), (x - 14, y - 17), (x + 12, y - 10), (x + 23, y + 6), (x, y + 13)], fill="#fffcde", outline="#cbb793")
    txt(g, 52, 210, "Pith floats", 28, INK, True)
    txt(g, 52, 246, "Traps tiny air pockets", 17, INK_MUTED, False)
    txt(g, 920, 520, "Seeds sink", 28, RED, True)
    txt(g, 920, 556, "Dense, juice-filled coats", 19, INK_MUTED, False)
    txt(g, 74, 656, "Skim floating pith from the surface, then drain the sunken seeds through a fine sieve", 18, INK_MUTED, False)
    return wrap(im)


def card_press_gentle(u: float) -> np.ndarray:
    im, g = base("KITCHEN   /   PRESSING JUICE", "Gentle pressure avoids bitter tannins")
    g.line((640, 190, 640, 595), fill=(214, 204, 182), width=2)

    # LEFT: Gentle mesh press (clean ruby juice)
    lx = 340
    txt(g, lx, 194, "Gentle press or fine sieve", 26, INK, True, "ma")
    # Strainer arc
    g.arc((lx - 145, 250, lx + 145, 390), 0, 180, fill=(112, 118, 112), width=4)
    g.line((lx - 145, 320, lx + 145, 320), fill=(112, 118, 112), width=3)
    # Intact seeds resting inside sieve
    for sx, sy in [(lx - 72, 338), (lx - 26, 352), (lx + 22, 350), (lx + 68, 336), (lx, 334)]:
        grain(g, sx, sy, 15)
    # Falling clean ruby droplets
    drop_t = (u * 2.4) % 1.0
    for dx in (-36, 0, 36):
        dy = 398 + round(96 * ((drop_t + (dx + 36) / 140.0) % 1.0))
        g.ellipse((lx + dx - 6, dy - 8, lx + dx + 6, dy + 8), fill=RED_BRIGHT)
    # Glass below filling smoothly
    g.rounded_rectangle((lx - 86, 476, lx + 86, 588), 10, fill=(238, 232, 218), outline=(140, 148, 146), width=3)
    fill_h = round(24 + 62 * ease(u))
    g.rectangle((lx - 82, 584 - fill_h, lx + 82, 584), fill=(176, 30, 50))
    txt(g, lx, 608, "Sweet-tart outer juice; seeds stay intact", 20, RED, True, "ma")

    # RIGHT: High-speed crushing (pith + shattered seeds -> bitter tannins)
    rx = 940
    a2 = ease((u - 0.25) * 3.5)
    if a2 > 0.05:
        txt(g, rx, 194, "High-speed blending or heavy crush", 26, INK_MUTED, True, "ma")
        g.rounded_rectangle((rx - 120, 270, rx + 120, 442), 18, fill=(235, 226, 206), outline=(168, 158, 140), width=3)
        # Crushed pith + seed fragments inside
        for j in range(10):
            ang = j * 0.65 + u * 2.2
            fx = rx + round(65 * math.cos(ang))
            fy = 356 + round(44 * math.sin(ang * 1.3))
            g.polygon([(fx - 12, fy), (fx, fy - 10), (fx + 14, fy + 4), (fx - 4, fy + 10)], fill=(246, 236, 198), outline=(182, 162, 126))
            g.ellipse((fx + 16, fy - 6, fx + 28, fy + 6), fill=(138, 94, 58))
        # Cloudy dark brownish-red glass below
        g.rounded_rectangle((rx - 86, 476, rx + 86, 588), 10, fill=(238, 232, 218), outline=(140, 148, 146), width=3)
        g.rectangle((rx - 82, 514, rx + 82, 584), fill=(136, 58, 54))
        txt(g, rx, 608, "Releases astringent tannins from pith & cores", 20, INK_MUTED, False, "ma")

    txt(g, 74, 658, "Source: UC Master Food Preserver Program  /  Strain juice through fine mesh or cloth before heating", 18, INK_MUTED, False)
    return wrap(im)


def card_reduce_anim(u: float) -> np.ndarray:
    im, g = base("KITCHEN   /   STEP 4", "Slow reduction to pomegranate molasses")
    prog = ease(u)
    y_top = 310
    y_bot = 500
    # Liquid drops smoothly from 4-cup level (330) to 1-cup level (454)
    y_liq = round(330 + 124 * prog)

    # Pan outer body + handle
    g.rounded_rectangle((245, 304, 965, 536), 44, fill="#9e9991", outline="#7d7870", width=2)
    g.rounded_rectangle((952, 318, 1175, 344), 12, fill="#785e46")
    # Pan interior
    g.rectangle((260, y_top, 950, y_bot), fill="#ebe5d6")
    # Liquid darkens from bright ruby to glossy mahogany as it concentrates
    liq_col = (round(186 - 92 * prog), round(30 - 12 * prog), round(52 - 18 * prog))
    g.rectangle((260, y_liq, 950, y_bot), fill=liq_col)
    # Subtle sheen on thickening syrup
    g.line((282, y_liq + 6, 928, y_liq + 6), fill=(round(224 - 72 * prog), round(84 - 38 * prog), round(92 - 38 * prog)), width=3)

    # Rising gentle steam arcs
    for j in range(8):
        x = 318 + j * 76
        t = (u * 1.8 + j * 0.31) % 1.0
        col = tuple(int(a + (b - a) * t) for a, b in zip((142, 145, 136), PAPER))
        g.arc((x + 18 * t, y_liq - 36 - 110 * t, x + 56 + 18 * t, y_liq + 16 - 110 * t), 65, 188, fill=col, width=3)

    # Volume scale ticks on left of pan
    for lbl, yy, active in [("4 cups juice", 330, prog < 0.5), ("2 cups", 392, 0.35 <= prog <= 0.78), ("~1 cup syrup", 454, prog > 0.65)]:
        g.line((224, yy, 245, yy), fill=RED if active else GOLD, width=2)
        txt(g, 214, yy, lbl, 21, RED if active else INK_MUTED, True, "rm")

    # Gentle flame dots beneath pan
    for fx in range(360, 860, 82):
        g.ellipse((fx - 12, 548, fx + 12, 560), fill=(214, 132, 62))

    txt(g, 74, 594, "Water leaves as vapor; natural sugars and citric acid concentrate.", 26, INK, True)
    txt(g, 74, 652, "Typical ratio: roughly 4 cups fresh juice reduced gently to ~1 cup over 45–90 minutes (UC ANR)", 18, INK_MUTED, False)
    return wrap(im)


# ---------------------------------------------------------------------------
# Chapter 7: Return Triptych (Flower Calyx -> Fresh Crown -> Silver Rim)
# ---------------------------------------------------------------------------
def card_triptych(u: float) -> np.ndarray:
    im, g = base("THE VISUAL THREAD   /   THREE THOUSAND YEARS", "One outline across three stages")
    pw, ph = 356, 360
    ys = 186
    xs = [72, 462, 852]

    # Panel 1: Flower calyx
    p1 = crop_pil("flower", pw, ph, 1.38 + 0.05 * u, 0.54, 0.48)
    frame_photo(im, g, p1, xs[0], ys)

    # Panel 2: Fresh pomegranate crown
    p2 = crop_pil("endfruit", pw, ph, 1.18 + 0.05 * u, 0.43, 0.50)
    frame_photo(im, g, p2, xs[1], ys)

    # Panel 3: Corrected Silver Vase
    p3 = Image.new("RGB", (pw, ph), PAPER)
    vessel(p3, pw // 2, ph // 2 + 12, 0.78 + 0.02 * u, 1.0)
    frame_photo(im, g, p3, xs[2], ys)

    labels = [
        ("The flower’s calyx", "Pointed sepals behind the petals", 0.05),
        ("The fresh crown", "Persistent calyx on ripe fruit", 0.34),
        ("The silver rim", "Carter 469, Tutankhamun’s tomb", 0.62),
    ]
    for idx, (title, sub, delay) in enumerate(labels):
        a = ease((u - delay) * 4.2)
        if a > 0.02:
            cx = xs[idx] + pw // 2
            txt(g, cx, 566, title, 26, RED if idx == 2 else INK, True, "ma")
            txt(g, cx, 602, sub, 18, INK_MUTED, False, "ma")

    # Subtle gold rule connecting all three panels
    prog = ease(u * 1.1)
    g.line((72, 636, round(72 + 1136 * prog), 636), fill=GOLD, width=2)
    txt(g, 74, 654, "Visual comparison across botany and metalwork  /  Silver vase: interpretive drawing after H. Carter, vol. III, plate LXXIII A", 17, INK_MUTED, False)
    return wrap(im)

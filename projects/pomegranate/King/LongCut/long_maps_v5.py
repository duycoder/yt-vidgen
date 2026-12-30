"""Rich Natural Earth II physical atlas maps (shaded relief mountains, vegetation, deserts,
rivers, lakes, national borders, graticule & compass rose) for LongCut v5.
"""
from functools import lru_cache
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import long_art as la

MAP_DIR = la.LONG_DIR / "map_assets"
Image.MAX_IMAGE_PIXELS = None  # Allow 10800x5400 Natural Earth raster


@lru_cache(1)
def _terrain_raster() -> Image.Image:
    """Load the 10800x5400 Natural Earth II shaded relief + vegetation + water raster once."""
    im = Image.open(MAP_DIR / "terrain_50m.tif").convert("RGB")
    # Gently warm & refine contrast so mountains, green valleys/forests, and oceans look like a classic atlas
    im = ImageEnhance.Color(im).enhance(1.12)
    im = ImageEnhance.Contrast(im).enhance(1.14)
    arr = np.array(im, dtype=np.float32)
    # Subtle warm ivory atlas tint (keeps greens lush, mountains crisp, oceans rich teal-blue)
    arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.03 + 4, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] * 1.01 + 2, 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.94, 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


@lru_cache(4)
def _load_lines(filename: str):
    data = json.loads((MAP_DIR / filename).read_text(encoding="utf-8"))
    lines = []
    for feat in data["features"]:
        geo = feat["geometry"]
        if not geo:
            continue
        props = feat.get("properties") or {}
        if geo["type"] == "LineString":
            lines.append((geo["coordinates"], props))
        elif geo["type"] == "MultiLineString":
            for part in geo["coordinates"]:
                lines.append((part, props))
    return lines


@lru_cache(1)
def _load_lakes():
    data = json.loads((MAP_DIR / "lakes_50m.geojson").read_text(encoding="utf-8"))
    polys = []
    for feat in data["features"]:
        geo = feat["geometry"]
        if not geo:
            continue
        if geo["type"] == "Polygon":
            polys.append(geo["coordinates"][0])
        elif geo["type"] == "MultiPolygon":
            for poly in geo["coordinates"]:
                polys.append(poly[0])
    return polys


def _proj(lon: float, lat: float, lon0: float, lon1: float, lat0: float, lat1: float):
    x = (lon - lon0) / (lon1 - lon0) * la.W
    y = (lat1 - lat) / (lat1 - lat0) * la.H
    return (round(x), round(y))


def halo_txt(g, x: int, y: int, s: str, size: int, fill=la.INK, serif: bool = True, anchor: str = "la",
             halo=(247, 242, 228), bold: bool = False):
    """Crisp cartographic label with soft warm parchment halo for effortless legibility over terrain."""
    f = la.font(size, serif, bold)
    for dx, dy in [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)]:
        g.text((x + dx, y + dy), s, font=f, fill=halo, anchor=anchor)
    g.text((x, y), s, font=f, fill=fill, anchor=anchor)


def draw_compass(g, cx: int, cy: int, r: int = 24):
    """Subtle vintage atlas compass rose in top-right corner."""
    g.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(247, 242, 228, 210), outline=(128, 114, 88), width=2)
    # 4-point star
    g.polygon([(cx, cy - r + 4), (cx + 5, cy), (cx, cy - 3), (cx - 5, cy)], fill=la.RED)
    g.polygon([(cx, cy + r - 4), (cx + 5, cy), (cx, cy + 3), (cx - 5, cy)], fill=(120, 112, 96))
    g.polygon([(cx - r + 4, cy), (cx, cy - 4), (cx - 3, cy), (cx, cy + 4)], fill=(140, 132, 116))
    g.polygon([(cx + r - 4, cy), (cx, cy - 4), (cx + 3, cy), (cx, cy + 4)], fill=(140, 132, 116))
    halo_txt(g, cx, cy - r - 12, "N", 16, la.INK, True, "mm", bold=True)


@lru_cache(8)
def render_atlas_bg(lon0: float, lon1: float, lat0: float, lat1: float, grid_step: int = 10) -> Image.Image:
    """Crop shaded relief + forests/deserts + mountains from NE2_50M_SR_W, overlay rivers, lakes, borders & graticule."""
    src = _terrain_raster()
    sw, sh = src.size  # 10800 x 5400 (lon -180..180, lat 90..-90)
    x0 = max(0, round((lon0 + 180.0) / 360.0 * sw))
    x1 = min(sw, round((lon1 + 180.0) / 360.0 * sw))
    y0 = max(0, round((90.0 - lat1) / 180.0 * sh))
    y1 = min(sh, round((90.0 - lat0) / 180.0 * sh))

    crop_im = src.crop((x0, y0, x1, y1)).resize((la.W, la.H), Image.Resampling.LANCZOS).convert("RGBA")

    # 1. Subtle translucent lat/lon graticule grid
    ov_grid = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(ov_grid)
    first_lon = math.ceil(lon0 / grid_step) * grid_step
    for lo in range(int(first_lon), int(lon1) + 1, grid_step):
        px = _proj(lo, lat0, lon0, lon1, lat0, lat1)[0]
        dg.line((px, 0, px, la.H), fill=(95, 90, 75, 42), width=1)
    first_lat = math.ceil(lat0 / grid_step) * grid_step
    for la_ in range(int(first_lat), int(lat1) + 1, grid_step):
        py = _proj(lon0, la_, lon0, lon1, lat0, lat1)[1]
        dg.line((0, py, la.W, py), fill=(95, 90, 75, 42), width=1)
    crop_im = Image.alpha_composite(crop_im, ov_grid)

    # 2. Crisp lakes & inland seas + rivers
    ov_water = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
    dw = ImageDraw.Draw(ov_water)
    pad = 4.0
    for ring in _load_lakes():
        if not any(lon0 - pad <= x <= lon1 + pad and lat0 - pad <= y <= lat1 + pad for x, y in ring):
            continue
        pts = [_proj(x, y, lon0, lon1, lat0, lat1) for x, y in ring]
        if len(pts) >= 3:
            dw.polygon(pts, fill=(138, 178, 186, 175), outline=(92, 134, 146, 200))

    for coords, props in _load_lines("rivers_50m.geojson"):
        if not any(lon0 - pad <= x <= lon1 + pad and lat0 - pad <= y <= lat1 + pad for x, y in coords):
            continue
        scalerank = props.get("scalerank", 6)
        w = 2 if scalerank <= 4 else 1
        pts = [_proj(x, y, lon0, lon1, lat0, lat1) for x, y in coords]
        if len(pts) >= 2:
            dw.line(pts, fill=(72, 128, 152, 205), width=w, joint="curve")
    crop_im = Image.alpha_composite(crop_im, ov_water)

    # 3. Crisp coastlines & national borders
    ov_b = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
    db = ImageDraw.Draw(ov_b)
    for coords, _ in _load_lines("coastline_50m.geojson"):
        if not any(lon0 - pad <= x <= lon1 + pad and lat0 - pad <= y <= lat1 + pad for x, y in coords):
            continue
        pts = [_proj(x, y, lon0, lon1, lat0, lat1) for x, y in coords]
        if len(pts) >= 2:
            db.line(pts, fill=(116, 118, 104, 150), width=1)

    for coords, _ in _load_lines("borders_50m.geojson"):
        if not any(lon0 - pad <= x <= lon1 + pad and lat0 - pad <= y <= lat1 + pad for x, y in coords):
            continue
        pts = [_proj(x, y, lon0, lon1, lat0, lat1) for x, y in coords]
        if len(pts) >= 2:
            # Subtle bright casing + crisp sepia-charcoal country border
            db.line(pts, fill=(248, 243, 230, 120), width=3)
            db.line(pts, fill=(92, 78, 62, 195), width=1)
    crop_im = Image.alpha_composite(crop_im, ov_b).convert("RGB")

    # Subtle vintage atlas compass rose in top-right
    g = ImageDraw.Draw(crop_im)
    draw_compass(g, la.W - 56, 62, r=22)
    return crop_im


def draw_curved_arc(g, p0, p1, progress: float, bend: float = -40.0, color=la.RED, width: int = 4):
    if progress <= 0.01:
        return
    mx = (p0[0] + p1[0]) / 2.0
    my = (p0[1] + p1[1]) / 2.0 + bend
    n = 48
    k = max(2, round(n * progress))
    pts = []
    for i in range(k):
        t = i / (n - 1)
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * mx + t ** 2 * p1[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * my + t ** 2 * p1[1]
        pts.append((round(x), round(y)))
    # Crisp light casing so arcs read cleanly over dark green forests & shaded mountains!
    g.line(pts, fill=la.PAPER, width=width + 3, joint="curve")
    g.line(pts, fill=color, width=width, joint="curve")
    tip = pts[-1]
    g.ellipse((tip[0] - 6, tip[1] - 6, tip[0] + 6, tip[1] + 6), fill=color, outline=la.PAPER, width=2)


def draw_pin(g, pt, title: str, sub: str, a: float, dx: int = 16, dy: int = -18, anchor: str = "la", col=la.RED):
    if a <= 0.02:
        return
    x, y = pt
    r = round(8 + 9 * (1 - a))
    g.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), fill=la.PAPER)
    g.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=la.PAPER, width=2)
    halo_txt(g, x + dx, y + dy, title, 22, la.INK, True, anchor, bold=True)
    if sub and a > 0.35:
        halo_txt(g, x + dx, y + dy + 25, sub, 16, la.RED if col == la.RED else la.INK, False, anchor, bold=True)


def draw_map_badge(g, x0: int, y0: int, x1: int, y1: int, kicker: str, title: str, note: str):
    g.rounded_rectangle((x0 + 3, y0 + 3, x1 + 3, y1 + 3), 10, fill=(108, 102, 88))
    g.rounded_rectangle((x0, y0, x1, y1), 10, fill=la.PAPER, outline=(176, 162, 132), width=2)
    la.txt(g, x0 + 22, y0 + 15, kicker, 16, la.RED, False, bold=True)
    la.txt(g, x0 + 22, y0 + 40, title, 28, la.INK, True)
    la.txt(g, x0 + 22, y0 + 80, note, 15, la.INK_MUTED, False)


# ---------------------------------------------------------------------------
# 0. lc_map_revisit (02:34 - 02:48) — Rich Eastern Mediterranean Atlas (NO trade route line!)
# ---------------------------------------------------------------------------
def map_revisit_v5(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 20.0, 42.0, 22.5, 41.5
    im = render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=5).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    halo_txt(g, *P(26.2, 33.4), "MEDITERRANEAN  SEA", 18, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    halo_txt(g, *P(27.5, 27.6), "E G Y P T", 18, (76, 68, 56), False, "mm", bold=True)
    halo_txt(g, *P(33.5, 39.1), "T Ü R K I Y E", 18, (76, 68, 56), False, "mm", bold=True)
    halo_txt(g, *P(31.2, 28.9), "Nile River", 14, (44, 96, 118), True, "rm")
    halo_txt(g, *P(33.0, 37.3), "Taurus Mts.", 14, (86, 74, 58), True, "mm")

    sites = [
        (32.6, 25.74, "Luxor", "Silver vessel (Carter 469)", 0.08, 18, -22),
        (29.69, 36.13, "Uluburun", "Preserved pomegranate seeds", 0.35, 18, 12),
    ]
    for lon, lat, title, sub, delay, dx, dy in sites:
        pt = P(lon, lat)
        a = la.ease((u - delay) * 3.5)
        if a > 0.05:
            hr = round(10 + 13 * a)
            g.ellipse((pt[0] - hr, pt[1] - hr, pt[0] + hr, pt[1] + hr), outline=la.RED, width=2)
        draw_pin(g, pt, title, sub, max(0.3, a), dx=dx, dy=dy, col=la.RED)

    draw_map_badge(g, 42, 568, 598, 686, "EASTERN MEDITERRANEAN   /   c. 1300 BCE", "Two separate finds", "Sites shown for location only — no proven route between them")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 1. v4_j_origin_map (03:00 - 03:18) — Native Range (Feathered Terrain Wash) + Mountains & Rivers
# ---------------------------------------------------------------------------
def map_origin_v5(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 22.0, 86.0, 14.0, 48.0
    im = render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=10).copy()
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    # Organic feathered crimson wash over Iranian Plateau, Caucasus & N. Indian foothills (mountains shine through!)
    a_nat = la.ease(u * 2.6)
    if a_nat > 0.02:
        ov = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        poly = [
            P(43.5, 42.2), P(49.0, 41.0), P(55.0, 39.0), P(63.0, 37.5),
            P(71.0, 35.8), P(77.5, 32.0), P(75.0, 28.0), P(66.5, 26.5),
            P(57.5, 27.5), P(49.5, 30.2), P(45.5, 35.5), P(43.0, 39.5),
        ]
        od.polygon(poly, fill=(168, 42, 52, round(78 * a_nat)))
        ov = ov.filter(ImageFilter.GaussianBlur(14))
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

    g = ImageDraw.Draw(im)
    # Natural geographic landmarks & country labels
    halo_txt(g, *P(51.2, 42.5), "Caspian Sea", 14, (40, 92, 114), True, "lm", halo=(215, 232, 236))
    halo_txt(g, *P(45.8, 42.2), "Caucasus Mts.", 14, (86, 72, 56), True, "rm")
    halo_txt(g, *P(49.5, 32.4), "Zagros Mts.", 14, (86, 72, 56), True, "mm")
    halo_txt(g, *P(78.5, 33.8), "Himalayas", 15, (86, 72, 56), True, "lm")
    halo_txt(g, *P(46.2, 30.8), "Tigris & Euphrates", 13, (44, 96, 118), True, "ma")
    halo_txt(g, *P(29.2, 24.4), "E G Y P T", 16, (76, 68, 56), False, "mm", bold=True)
    halo_txt(g, *P(55.5, 30.4), "I R A N", 16, (86, 48, 48), False, "mm", bold=True)
    halo_txt(g, *P(77.5, 22.5), "I N D I A", 17, (62, 74, 56), False, "mm", bold=True)

    halo_txt(g, *P(60.5, 36.2), "NATIVE WILD RANGE", 18, la.RED, False, "mm", bold=True)
    halo_txt(g, *P(60.5, 33.8), "Iranian Plateau • Caucasus • N. India", 15, la.INK, False, "mm", bold=True)

    p_iran = P(53.0, 33.5)
    p_meso = P(44.4, 32.5)
    p_jericho = P(35.4, 31.9)
    p_egypt = P(31.5, 29.8)

    draw_curved_arc(g, p_iran, p_meso, la.ease((u - 0.25) * 3.5), bend=-18, color=la.GOLD, width=4)
    draw_curved_arc(g, p_meso, p_jericho, la.ease((u - 0.45) * 3.5), bend=-16, color=la.GOLD, width=4)
    draw_curved_arc(g, p_jericho, p_egypt, la.ease((u - 0.65) * 3.5), bend=14, color=la.GOLD, width=3)

    draw_pin(g, p_meso, "Mesopotamia", "", la.ease((u - 0.35) * 4.5), dx=-10, dy=-40, anchor="ma", col=la.GOLD)
    draw_pin(g, p_jericho, "Jericho", "Early Bronze Age", la.ease((u - 0.55) * 4.5), dx=-16, dy=-50, anchor="ra", col=la.RED)
    draw_pin(g, p_egypt, "Nile Valley", "New Kingdom Egypt", la.ease((u - 0.72) * 4.5), dx=-14, dy=14, anchor="ra", col=la.GOLD)

    draw_map_badge(g, 42, 568, 608, 686, "ORIGINS   /   c. 3000 BCE", "Native home & early spread", "Natural Earth 1:50m physical terrain, rivers & modern borders")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 2. v4_j_med_map (03:36 - 03:52) — Full Mediterranean Physical Atlas
# ---------------------------------------------------------------------------
def map_mediterranean_v5(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = -12.0, 39.0, 26.0, 47.0
    im = render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=10).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    halo_txt(g, *P(17.5, 34.4), "MEDITERRANEAN  SEA", 17, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    halo_txt(g, *P(-4.0, 40.4), "S P A I N", 15, (74, 68, 56), False, "mm", bold=True)
    halo_txt(g, *P(1.5, 33.4), "Atlas Mts.", 14, (86, 72, 56), True, "mm")
    halo_txt(g, *P(10.0, 46.0), "Alps", 14, (86, 72, 56), True, "mm")
    halo_txt(g, *P(32.0, 39.4), "T Ü R K I Y E", 15, (74, 68, 56), False, "mm", bold=True)
    halo_txt(g, *P(29.0, 28.5), "E G Y P T", 15, (74, 68, 56), False, "mm", bold=True)

    p_levant = P(35.5, 33.8)
    p_greece = P(23.7, 37.9)
    p_carthage = P(10.3, 36.85)
    p_rome = P(12.5, 41.9)
    p_elche = P(-0.7, 38.27)
    p_granada = P(-3.6, 37.18)

    draw_curved_arc(g, p_levant, p_greece, la.ease((u - 0.05) * 3.2), bend=-26, color=la.GOLD, width=4)
    draw_curved_arc(g, p_levant, p_carthage, la.ease((u - 0.16) * 2.8), bend=48, color=la.RED, width=4)
    draw_curved_arc(g, p_carthage, p_rome, la.ease((u - 0.44) * 3.4), bend=-18, color=la.GOLD, width=3)
    draw_curved_arc(g, p_carthage, p_elche, la.ease((u - 0.54) * 3.2), bend=-24, color=la.RED, width=4)

    draw_pin(g, p_levant, "Levant", "Phoenician ports", la.ease(u * 4.0), dx=-14, dy=14, anchor="ra", col=la.GOLD)
    draw_pin(g, p_greece, "Greece", "", la.ease((u - 0.20) * 4.0), dx=14, dy=-24, anchor="la", col=la.GOLD)
    draw_pin(g, p_carthage, "Carthage", "malum punicum", la.ease((u - 0.36) * 4.0), dx=-16, dy=14, anchor="ra", col=la.RED)
    draw_pin(g, p_rome, "Rome", "", la.ease((u - 0.52) * 4.0), dx=16, dy=-16, anchor="la", col=la.GOLD)
    draw_pin(g, p_elche, "Elche & Granada", "Al-Andalus orchards", la.ease((u - 0.66) * 4.0), dx=-18, dy=-30, anchor="ra", col=la.RED)
    g.ellipse((p_granada[0] - 5, p_granada[1] - 5, p_granada[0] + 5, p_granada[1] + 5), fill=la.RED, outline=la.PAPER, width=2)

    draw_map_badge(g, 42, 568, 614, 686, "MEDITERRANEAN   /   ANTIQUITY TO AL-ANDALUS", "Westward by sea and canal", "Natural Earth 1:50m physical terrain, rivers & borders")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 3. v4_j_silk_map (04:25 - 04:42) — Eurasian Physical Atlas (Iran -> Central Asia -> Han China)
# ---------------------------------------------------------------------------
def map_silk_road_v5(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 40.0, 122.0, 18.0, 50.0
    im = render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=15).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    halo_txt(g, *P(80.5, 25.0), "I N D I A", 17, (62, 74, 56), False, "mm", bold=True)
    halo_txt(g, *P(105.0, 26.8), "C H I N A", 17, (62, 74, 56), False, "mm", bold=True)
    halo_txt(g, *P(84.0, 30.8), "Himalayas & Tibetan Plateau", 14, (86, 72, 56), True, "mm")
    halo_txt(g, *P(83.0, 39.2), "Taklamakan", 13, (108, 86, 58), True, "mm")
    halo_txt(g, *P(77.5, 42.6), "Tian Shan Mts.", 13, (86, 72, 56), True, "lm")
    halo_txt(g, *P(51.5, 42.0), "Caspian", 13, (40, 92, 114), True, "mm", halo=(215, 232, 236))

    p_parthia = P(54.0, 35.5)
    p_fergana = P(71.0, 40.5)
    p_tarim = P(86.0, 40.8)
    p_changan = P(108.9, 34.3)

    draw_curved_arc(g, p_parthia, p_fergana, la.ease((u - 0.06) * 3.0), bend=-28, color=la.RED, width=4)
    draw_curved_arc(g, p_fergana, p_tarim, la.ease((u - 0.30) * 3.2), bend=-18, color=la.RED, width=4)
    draw_curved_arc(g, p_tarim, p_changan, la.ease((u - 0.52) * 3.0), bend=-22, color=la.RED, width=4)

    draw_pin(g, p_parthia, "Parthia (Iran)", "Native region", la.ease(u * 4.0), dx=-14, dy=14, anchor="ra", col=la.GOLD)
    draw_pin(g, p_fergana, "Oasis routes", "Central Asia", la.ease((u - 0.28) * 4.0), dx=0, dy=-64, anchor="ma", col=la.GOLD)
    draw_pin(g, p_changan, "Chang’an (Xi’an)", "Han China • c. 2nd c. BCE", la.ease((u - 0.60) * 4.0), dx=-18, dy=16, anchor="ra", col=la.RED)
    if la.ease((u - 0.72) * 4.0) > 0.3:
        halo_txt(g, p_changan[0] - 18, p_changan[1] + 64, "Early name: anshiliu (from Parthia)", 15, la.INK, False, "ra", bold=True)

    draw_map_badge(g, 42, 568, 616, 686, "EASTWARD SPREAD   /   c. 2nd CENTURY BCE", "Across Central Asia to Han China", "Natural Earth 1:50m physical terrain, rivers & borders")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 4. v4_j_atlantic_map (04:42 - 04:56) — Atlantic & Americas Physical Atlas
# ---------------------------------------------------------------------------
def map_atlantic_v5(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = -128.0, 12.0, 8.0, 52.0
    im = render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=15).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    halo_txt(g, *P(-44.0, 32.5), "ATLANTIC  OCEAN", 18, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    halo_txt(g, *P(-98.0, 41.2), "UNITED  STATES", 16, (66, 72, 58), False, "mm", bold=True)
    halo_txt(g, *P(-109.0, 43.8), "Rocky Mts.", 14, (86, 72, 56), True, "mm")
    halo_txt(g, *P(-90.5, 34.5), "Mississippi", 13, (44, 96, 118), True, "lm")

    p_spain = P(-4.5, 37.5)
    p_mexico = P(-99.1, 19.4)
    p_calif = P(-120.5, 36.8)
    p_florida = P(-81.8, 28.5)

    draw_curved_arc(g, p_spain, p_mexico, la.ease((u - 0.05) * 2.5), bend=52, color=la.RED, width=4)
    draw_curved_arc(g, p_mexico, p_calif, la.ease((u - 0.42) * 3.0), bend=-28, color=la.RED, width=4)
    draw_curved_arc(g, p_florida, p_calif, la.ease((u - 0.68) * 3.2), bend=-34, color=la.GOLD, width=3)

    draw_pin(g, p_spain, "Spain", "Cuttings carried west", la.ease(u * 4.0), dx=-16, dy=-44, anchor="ra", col=la.GOLD)
    draw_pin(g, p_mexico, "Mexico", "1500s", la.ease((u - 0.34) * 4.0), dx=20, dy=-34, anchor="la", col=la.RED)
    draw_pin(g, p_calif, "California", "Missions 1769 • ‘Wonderful’ 1896", la.ease((u - 0.56) * 4.0), dx=16, dy=-46, anchor="la", col=la.RED)
    draw_pin(g, p_florida, "Florida", "1896 cutting", la.ease((u - 0.68) * 4.0), dx=14, dy=6, anchor="la", col=la.GOLD)

    draw_map_badge(g, 42, 568, 616, 686, "ACROSS THE ATLANTIC   /   1500s–1896", "From Spanish orchards to California", "Natural Earth 1:50m physical terrain, rivers & borders")
    return la.wrap(im)

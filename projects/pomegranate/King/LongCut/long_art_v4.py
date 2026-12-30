"""Animated Natural Earth journey maps and editorial plates for LongCut v4."""
from functools import lru_cache
import json
import math

import numpy as np
from PIL import Image, ImageDraw

import long_art as la
import long_art_v3 as v3

V4_NEW_PHOTOS = {"california_orchard", "market_pomegranates"}
la.NEW_PHOTOS.update(V4_NEW_PHOTOS)
la.ALL_PHOTO_KEYS.update(V4_NEW_PHOTOS)

OCEAN = (158, 192, 191)
LAND = (235, 222, 185)
COAST = (188, 166, 126)


@lru_cache(1)
def _world_rings():
    """Load all Natural Earth 1:50m land rings once."""
    data = json.loads((la.KING_DIR / "land.json").read_text(encoding="utf-8"))
    rings = []
    for feat in data["features"]:
        geo = feat["geometry"]
        if geo["type"] == "Polygon":
            rings.append(geo["coordinates"][0])
        elif geo["type"] == "MultiPolygon":
            for poly in geo["coordinates"]:
                rings.append(poly[0])
    return rings


def _proj(lon: float, lat: float, lon0: float, lon1: float, lat0: float, lat1: float):
    x = (lon - lon0) / (lon1 - lon0) * la.W
    y = (lat1 - lat) / (lat1 - lat0) * la.H
    return (round(x), round(y))


@lru_cache(8)
def render_map_bg(lon0: float, lon1: float, lat0: float, lat1: float) -> Image.Image:
    im = Image.new("RGB", (la.W, la.H), OCEAN)
    g = ImageDraw.Draw(im)
    pad_lon = 6.0
    pad_lat = 4.0
    for ring in _world_rings():
        if not any((lon0 - pad_lon) <= x <= (lon1 + pad_lon) and (lat0 - pad_lat) <= y <= (lat1 + pad_lat) for x, y in ring):
            continue
        pts = [_proj(x, y, lon0, lon1, lat0, lat1) for x, y in ring]
        if len(pts) >= 3:
            g.polygon(pts, fill=LAND, outline=COAST)
    return im


def draw_curved_arc(g, p0, p1, progress: float, bend: float = -40.0, color=la.RED, width: int = 4):
    """Draw a smooth quadratic Bezier arc from p0 to p1 animated by progress in [0, 1]."""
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
    g.line(pts, fill=color, width=width, joint="curve")
    # Small crisp arrowhead dot at the moving tip
    tip = pts[-1]
    g.ellipse((tip[0] - 5, tip[1] - 5, tip[0] + 5, tip[1] + 5), fill=color, outline=la.PAPER, width=2)


def draw_pin(g, pt, title: str, sub: str, a: float, dx: int = 16, dy: int = -18, anchor: str = "la", col=la.RED):
    if a <= 0.02:
        return
    x, y = pt
    r = round(8 + 10 * (1 - a))
    g.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=la.PAPER, width=3)
    la.txt(g, x + dx, y + dy, title, 23, la.INK, True, anchor)
    if sub and a > 0.35:
        la.txt(g, x + dx, y + dy + 27, sub, 16, la.RED if col == la.RED else la.INK_MUTED, False, anchor)


def draw_map_badge(g, x0: int, y0: int, x1: int, y1: int, kicker: str, title: str, note: str):
    g.rounded_rectangle((x0, y0, x1, y1), 10, fill=la.PAPER, outline=(196, 182, 152), width=2)
    la.txt(g, x0 + 22, y0 + 16, kicker, 16, la.RED, False)
    la.txt(g, x0 + 22, y0 + 42, title, 29, la.INK, True)
    la.txt(g, x0 + 22, y0 + 82, note, 15, la.INK_MUTED, False)


# ---------------------------------------------------------------------------
# Map 1: Native Range (Iranian Plateau, Caucasus -> Northern India) & Early Bronze Age Spread
# ---------------------------------------------------------------------------
def map_origin_v4(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 22.0, 86.0, 14.0, 48.0
    im = render_map_bg(lon0, lon1, lat0, lat1).copy()
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    # Soft semi-transparent native-range highlight over Iranian Plateau -> Caucasus -> N. India
    a_nat = la.ease(u * 2.8)
    if a_nat > 0.02:
        ov = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        poly = [P(44, 42), P(55, 40), P(68, 36), P(77, 32), P(74, 27), P(62, 26), P(51, 29), P(44, 36)]
        od.polygon(poly, fill=(151, 39, 51, round(68 * a_nat)), outline=(151, 39, 51, round(170 * a_nat)))
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

    g = ImageDraw.Draw(im)
    la.txt(g, *P(59.5, 34.5), "NATIVE  WILD  RANGE", 18, la.RED, False, "mm")
    la.txt(g, *P(59.5, 31.8), "Iranian Plateau  •  Caucasus  •  N. India", 16, la.INK, False, "mm")

    # Country/region orientation labels
    la.txt(g, *P(29.5, 24.2), "E G Y P T", 17, la.INK_MUTED, False, "mm")
    la.txt(g, *P(76, 22.0), "I N D I A", 17, la.INK_MUTED, False, "mm")
    la.txt(g, *P(43, 24.0), "ARABIAN PENINSULA", 15, la.INK_MUTED, False, "mm")

    p_iran = P(53.0, 33.5)
    p_meso = P(44.4, 32.5)
    p_jericho = P(35.4, 31.9)
    p_egypt = P(31.5, 29.8)

    # Smooth westward Early Bronze Age spread arcs
    draw_curved_arc(g, p_iran, p_meso, la.ease((u - 0.25) * 3.5), bend=-18, color=la.GOLD, width=4)
    draw_curved_arc(g, p_meso, p_jericho, la.ease((u - 0.45) * 3.5), bend=-16, color=la.GOLD, width=4)
    draw_curved_arc(g, p_jericho, p_egypt, la.ease((u - 0.65) * 3.5), bend=14, color=la.GOLD, width=3)

    draw_pin(g, p_meso, "Mesopotamia", "", la.ease((u - 0.35) * 4.5), dx=-14, dy=-46, anchor="ma", col=la.GOLD)
    draw_pin(g, p_jericho, "Jericho", "Early Bronze Age finds", la.ease((u - 0.55) * 4.5), dx=-16, dy=-52, anchor="ra")
    draw_pin(g, p_egypt, "Nile Valley", "New Kingdom Egypt", la.ease((u - 0.72) * 4.5), dx=-14, dy=12, anchor="ra", col=la.GOLD)

    draw_map_badge(g, 42, 566, 598, 684, "ORIGINS   /   c. 3000 BCE", "Native home & early spread", "Natural Earth 1:50m  •  Archaeobotanical spread from Southwest Asia")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# Map 2: Across the Mediterranean (Levant/Egypt -> Carthage -> Al-Andalus / Spain)
# ---------------------------------------------------------------------------
def map_mediterranean_v4(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = -12.0, 39.0, 26.0, 47.0
    im = render_map_bg(lon0, lon1, lat0, lat1).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    la.txt(g, *P(17.5, 34.5), "MEDITERRANEAN  SEA", 18, (40, 90, 91), False, "mm")
    la.txt(g, *P(2.5, 31.0), "NORTH  AFRICA", 16, la.INK_MUTED, False, "mm")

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

    draw_pin(g, p_levant, "Levant", "Phoenician ports", la.ease(u * 4.0), dx=-16, dy=16, anchor="ra", col=la.GOLD)
    draw_pin(g, p_greece, "Greece", "", la.ease((u - 0.20) * 4.0), dx=14, dy=-24, anchor="la", col=la.GOLD)
    draw_pin(g, p_carthage, "Carthage", "malum punicum", la.ease((u - 0.36) * 4.0), dx=-16, dy=14, anchor="ra", col=la.RED)
    draw_pin(g, p_rome, "Rome", "", la.ease((u - 0.52) * 4.0), dx=16, dy=-16, anchor="la", col=la.GOLD)
    draw_pin(g, p_elche, "Elche & Granada", "Al-Andalus orchards", la.ease((u - 0.66) * 4.0), dx=-18, dy=-26, anchor="ra", col=la.RED)
    g.ellipse((p_granada[0] - 5, p_granada[1] - 5, p_granada[0] + 5, p_granada[1] + 5), fill=la.RED, outline=la.PAPER, width=2)

    draw_map_badge(g, 42, 566, 614, 684, "MEDITERRANEAN   /   ANTIQUITY TO AL-ANDALUS", "Westward by sea and canal", "Natural Earth 1:50m  •  Broad historical regions, not a single voyage")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# Etymology Plate: Punica granatum (Real fruit + clean 3-step word lineage)
# ---------------------------------------------------------------------------
def card_etymology_v4(u: float) -> np.ndarray:
    im, g = la.base("LANGUAGE   /   NAME AND HISTORY", "How the pomegranate got its name")
    v3.paste_circle(im, "opened_chambers", 315, 396, 356, 1.08 + 0.05 * u, 0.50, 0.50, border_col=(182, 166, 138))

    steps = [
        ("malum punicum", "Roman Latin:  “Punic (Carthaginian) apple”", "Named for the Phoenician & Carthaginian ports that traded it", 0.04),
        ("granatum", "Latin:  “many-seeded”", "Describing the hundreds of ruby seed beads packed inside", 0.34),
        ("Punica granatum", "Modern botanical name", "Echoed in English “pomegranate” and Spanish “granada”", 0.64),
    ]
    rx = 568
    for idx, (term, trans, detail, delay) in enumerate(steps):
        a = la.ease((u - delay) * 3.8)
        if a <= 0.02:
            continue
        yy = 210 + idx * 140
        la.txt(g, rx, yy, term, 33, la.RED if idx != 1 else la.INK, True)
        g.line((rx, yy + 44, rx + round(610 * a), yy + 44), fill=la.GOLD, width=2)
        la.txt(g, rx, yy + 56, trans, 22, la.INK, False)
        la.txt(g, rx, yy + 88, detail, 18, la.INK_MUTED, False)

    la.txt(g, 74, 656, "Botanical binomial formalized by Carl Linnaeus from classical Latin terms  /  Photo: Ivar Leidus (CC BY-SA 4.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# Map 3: Eastward Along Central Asia to Han Dynasty China (2nd c. BCE)
# ---------------------------------------------------------------------------
def map_silk_road_v4(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 40.0, 122.0, 18.0, 50.0
    im = render_map_bg(lon0, lon1, lat0, lat1).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    la.txt(g, *P(80.5, 26.0), "I N D I A", 18, la.INK_MUTED, False, "mm")
    la.txt(g, *P(104.0, 27.0), "C H I N A", 18, la.INK_MUTED, False, "mm")
    la.txt(g, *P(66.0, 45.5), "CENTRAL  ASIA", 17, la.INK_MUTED, False, "mm")

    p_parthia = P(54.0, 35.5)
    p_fergana = P(71.0, 40.5)
    p_tarim = P(86.0, 40.8)
    p_changan = P(108.9, 34.3)

    draw_curved_arc(g, p_parthia, p_fergana, la.ease((u - 0.06) * 3.0), bend=-28, color=la.RED, width=4)
    draw_curved_arc(g, p_fergana, p_tarim, la.ease((u - 0.30) * 3.2), bend=-18, color=la.RED, width=4)
    draw_curved_arc(g, p_tarim, p_changan, la.ease((u - 0.52) * 3.0), bend=-22, color=la.RED, width=4)

    draw_pin(g, p_parthia, "Parthia (Iran)", "Native region", la.ease(u * 4.0), dx=-14, dy=14, anchor="ra", col=la.GOLD)
    draw_pin(g, p_fergana, "Oasis routes", "Central Asia", la.ease((u - 0.28) * 4.0), dx=0, dy=-64, anchor="ma", col=la.GOLD)
    draw_pin(g, p_changan, "Chang’an (Xi’an)", "Han China  •  c. 2nd c. BCE", la.ease((u - 0.60) * 4.0), dx=-18, dy=16, anchor="ra", col=la.RED)
    if la.ease((u - 0.72) * 4.0) > 0.3:
        la.txt(g, p_changan[0] - 18, p_changan[1] + 66, "Early name: anshiliu (from Parthia)", 16, la.INK, False, "ra")

    draw_map_badge(g, 42, 566, 616, 684, "EASTWARD SPREAD   /   c. 2nd CENTURY BCE", "Across Central Asia to Han China", "Natural Earth 1:50m  •  Historical Silk Road oasis corridors")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# Map 4: Across the Atlantic (Spain -> Mexico 1500s -> California 1769 -> Wonderful 1896)
# ---------------------------------------------------------------------------
def map_atlantic_v4(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = -128.0, 12.0, 8.0, 52.0
    im = render_map_bg(lon0, lon1, lat0, lat1).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: _proj(lo, la_, lon0, lon1, lat0, lat1)

    la.txt(g, *P(-44.0, 32.0), "ATLANTIC  OCEAN", 19, (40, 90, 91), False, "mm")
    la.txt(g, *P(-98.0, 41.0), "NORTH  AMERICA", 17, la.INK_MUTED, False, "mm")

    p_spain = P(-4.5, 37.5)
    p_mexico = P(-99.1, 19.4)
    p_calif = P(-120.5, 36.8)
    p_florida = P(-81.8, 28.5)

    draw_curved_arc(g, p_spain, p_mexico, la.ease((u - 0.05) * 2.5), bend=52, color=la.RED, width=4)
    draw_curved_arc(g, p_mexico, p_calif, la.ease((u - 0.42) * 3.0), bend=-28, color=la.RED, width=4)
    draw_curved_arc(g, p_florida, p_calif, la.ease((u - 0.68) * 3.2), bend=-34, color=la.GOLD, width=3)

    draw_pin(g, p_spain, "Spain", "Cuttings carried west", la.ease(u * 4.0), dx=-16, dy=-44, anchor="ra", col=la.GOLD)
    draw_pin(g, p_mexico, "Mexico", "1500s", la.ease((u - 0.34) * 4.0), dx=20, dy=-34, anchor="la", col=la.RED)
    draw_pin(g, p_calif, "California", "Missions 1769  •  ‘Wonderful’ 1896", la.ease((u - 0.56) * 4.0), dx=16, dy=-46, anchor="la", col=la.RED)
    draw_pin(g, p_florida, "Florida", "1896 cutting", la.ease((u - 0.68) * 4.0), dx=14, dy=6, anchor="la", col=la.GOLD)

    draw_map_badge(g, 42, 566, 616, 684, "ACROSS THE ATLANTIC   /   1500s–1896", "From Spanish orchards to California", "Natural Earth 1:50m  •  Documented introduction to North America")
    return la.wrap(im)

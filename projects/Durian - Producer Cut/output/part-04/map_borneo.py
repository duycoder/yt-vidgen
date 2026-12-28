"""
map_borneo.py - High-detail regional Maritime Southeast Asia animated documentary map
for Durian - Producer Cut, Part 4 (A Taste of Borneo).

Covers 08.55s - 17.77s (duration 9.22s + bleed margin for smooth dissolves):
  Beat 1 (0.00 - 5.04s): Wide Southeast Asia archipelago ("traveling through Southeast Asia in the eighteen hundreds")
  Beat 2 (5.04 - 7.50s): Glide & push-in to Malacca ("In Malacca, the smell put him off.")
  Beat 3 (7.50 - 9.45s): Curved maritime route draws from Malacca to Borneo ("But in Borneo...")

Matches Durian - Producer Cut visual identity:
- Deep maritime slate ocean, earthy olive-parchment landmasses, antique gold borders (#FFCC54)
- Georgia Bold + Arial Bold typography matching Parts 1-3 typecards
- Strictly script-grounded labels only (Southeast Asia, 1800s, Malacca, Borneo)
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Regional Southeast Asia bounds (lon 88..132, lat -12..22)
LON_MIN, LON_MAX = 88.0, 132.0
LAT_MIN, LAT_MAX = -12.0, 22.0
MAP_W, MAP_H = 3840, 2960

# Palette aligned with Durian Parts 1-3 (deep slate-teal, earthy olive, #FFCC54 warm gold)
OCEAN_DEEP = (13, 24, 30)
OCEAN_MID = (20, 38, 45)
OCEAN_COAST = (34, 62, 70)
LAND_FILL = (59, 66, 54)
LAND_BORNEO = (72, 79, 58)
LAND_STROKE = (176, 158, 118)
GRID_COLOR = (255, 255, 255, 18)
EQUATOR_COLOR = (255, 204, 84, 52)
ROUTE_GOLD = (255, 204, 84)
PIN_CORAL = (232, 132, 82)
TEXT_MAIN = (255, 249, 235)
TEXT_GOLD = (255, 218, 125)

# Detailed Southeast Asia coastline polygons (lon, lat)
SEA_POLYGONS: list[tuple[str, list[tuple[float, float]]]] = [
    ("Mainland", [
        (88.0, 22.5), (90.5, 22.0), (92.2, 20.8), (93.0, 19.6), (94.3, 18.2),
        (94.4, 16.0), (95.4, 15.8), (96.4, 16.6), (97.3, 16.4), (97.8, 15.2),
        (98.0, 13.6), (98.6, 11.8), (98.5, 9.9), (98.3, 8.2), (98.9, 7.6),
        (99.7, 6.5), (100.25, 5.4), (100.55, 4.1), (101.25, 3.1), (101.85, 2.55),
        (102.25, 2.19), (102.75, 1.78), (103.5, 1.32), (104.22, 1.4), (104.3, 2.1),
        (103.5, 3.0), (103.4, 3.9), (103.3, 4.8), (102.7, 5.7), (101.7, 6.6),
        (100.5, 7.3), (100.1, 8.5), (99.4, 9.6), (99.9, 11.5), (100.0, 13.3),
        (100.9, 13.4), (101.7, 12.6), (102.7, 12.0), (103.5, 10.6), (104.5, 10.4),
        (105.0, 8.6), (106.3, 9.7), (107.2, 10.5), (108.4, 11.1), (109.3, 12.4),
        (109.2, 14.3), (108.8, 15.6), (107.7, 16.6), (106.4, 18.0), (105.7, 19.6),
        (106.8, 20.8), (108.2, 21.5), (110.3, 20.3), (112.0, 21.6), (114.2, 22.3),
        (117.5, 23.0), (132.5, 23.0), (132.5, 23.5), (88.0, 23.5),
    ]),
    ("Hainan", [
        (109.1, 19.9), (110.2, 20.1), (111.0, 19.7), (110.5, 18.7),
        (109.5, 18.2), (108.7, 18.8), (108.9, 19.5),
    ]),
    ("Singapore", [
        (103.62, 1.32), (103.85, 1.46), (104.03, 1.36), (103.85, 1.25),
    ]),
    ("Sumatra", [
        (95.3, 5.55), (96.6, 5.2), (97.6, 5.0), (98.5, 4.0), (99.5, 3.2),
        (100.7, 2.2), (101.8, 1.6), (102.8, 0.9), (103.6, 0.0), (104.3, -1.1),
        (104.9, -2.2), (105.8, -3.5), (105.9, -5.0), (105.7, -5.85),
        (104.7, -5.8), (103.8, -5.1), (102.6, -4.2), (101.8, -3.3),
        (100.8, -2.0), (100.1, -0.8), (99.1, 0.6), (98.4, 1.7),
        (97.3, 2.8), (96.2, 4.0), (95.4, 4.9),
    ]),
    ("Bangka", [
        (105.15, -2.0), (105.85, -1.55), (106.15, -2.1), (106.7, -2.95),
        (106.1, -3.05), (105.55, -2.5),
    ]),
    ("Belitung", [
        (107.6, -2.6), (108.2, -2.65), (108.25, -3.2), (107.65, -3.25),
    ]),
    ("Java", [
        (105.35, -6.4), (106.4, -6.05), (107.6, -6.25), (108.6, -6.7),
        (109.9, -6.85), (111.1, -6.65), (112.6, -7.0), (113.8, -7.7),
        (114.45, -7.95), (114.35, -8.65), (113.2, -8.4), (111.8, -8.3),
        (110.2, -8.0), (108.7, -7.75), (107.2, -7.45), (105.8, -6.95),
    ]),
    ("Madura", [(112.75, -6.95), (114.0, -6.95), (113.9, -7.25), (112.8, -7.2)]),
    ("Bali", [(114.45, -8.15), (115.2, -8.1), (115.65, -8.4), (115.2, -8.8), (114.6, -8.4)]),
    ("Lombok", [(115.95, -8.25), (116.65, -8.3), (116.6, -8.9), (115.9, -8.85)]),
    ("Sumbawa", [(116.8, -8.45), (118.0, -8.2), (119.1, -8.55), (118.9, -9.0), (117.3, -9.05), (116.75, -8.9)]),
    ("Flores", [(119.8, -8.45), (121.4, -8.45), (122.9, -8.25), (122.7, -8.65), (121.0, -8.85), (119.85, -8.8)]),
    ("Sumba", [(119.0, -9.4), (120.2, -9.35), (120.8, -10.1), (120.1, -10.25), (119.1, -9.75)]),
    ("Timor", [(123.5, -10.2), (125.0, -9.0), (127.2, -8.4), (127.1, -8.8), (125.1, -9.6), (123.7, -10.35)]),
    ("Borneo", [
        # West & Sarawak (NW) coast -> Tanjung Datu -> Kuching/Sarawak -> Rajang -> Bintulu -> Miri -> Brunei -> Sabah
        (108.9, 0.25), (109.1, 1.1), (109.65, 2.05), (110.1, 1.75), (110.45, 1.55),
        (110.95, 1.65), (111.3, 2.1), (111.35, 2.65), (112.2, 2.95), (113.1, 3.25),
        (113.95, 4.35), (114.9, 4.95), (115.5, 5.25), (116.1, 6.05), (116.8, 7.0),
        (117.5, 6.65), (118.1, 5.9), (119.15, 5.25), (118.6, 4.6), (118.0, 4.2),
        # East Kalimantan coast
        (117.7, 3.2), (117.9, 2.2), (118.95, 1.0), (117.9, 0.7), (117.5, -0.3),
        (117.2, -1.0), (116.45, -1.8), (116.25, -3.1), (116.0, -4.0),
        # South Kalimantan coast
        (114.6, -4.15), (114.2, -3.5), (113.4, -3.3), (112.5, -3.45), (111.6, -3.4),
        (110.7, -3.05), (110.1, -2.7), (109.9, -1.6), (109.3, -0.8), (108.95, -0.1),
    ]),
    ("Sulawesi", [
        (119.3, -5.6), (119.5, -4.2), (118.9, -3.4), (118.85, -2.5), (119.65, -1.1),
        (119.95, 0.2), (120.7, 1.2), (122.4, 0.9), (124.2, 1.2), (125.2, 1.5),
        (124.6, 0.6), (122.8, 0.4), (121.0, 0.4), (120.2, -0.5), (120.9, -1.3),
        (122.1, -0.8), (123.3, -0.8), (122.8, -1.6), (121.6, -2.1), (122.3, -3.2),
        (122.9, -4.5), (122.2, -4.9), (121.4, -4.2), (120.9, -2.8), (120.3, -3.4),
        (120.4, -4.8), (120.2, -5.6),
    ]),
    ("Palawan", [
        (117.1, 8.4), (118.1, 9.2), (119.0, 10.1), (119.65, 11.3),
        (119.3, 11.45), (118.5, 10.3), (117.7, 9.3), (116.95, 8.6),
    ]),
    ("Mindanao", [
        (122.0, 6.9), (123.0, 7.9), (124.2, 8.6), (125.5, 9.7), (126.3, 9.0),
        (126.5, 7.4), (126.1, 6.2), (125.4, 5.6), (124.2, 6.3), (123.3, 7.4),
        (122.2, 7.1),
    ]),
    ("Visayas", [
        (122.1, 11.8), (123.2, 11.5), (124.2, 12.2), (125.4, 12.5), (125.6, 11.1),
        (124.9, 10.0), (123.5, 9.2), (122.4, 9.7), (121.9, 10.7),
    ]),
    ("Luzon", [
        (120.4, 18.6), (122.2, 18.5), (122.5, 16.5), (121.6, 14.8), (123.0, 14.2),
        (124.1, 13.0), (123.7, 12.5), (122.4, 13.4), (121.0, 13.7), (120.2, 14.6),
        (119.8, 16.0), (120.3, 17.4),
    ]),
    ("Mindoro", [(120.4, 13.5), (121.4, 13.3), (121.5, 12.2), (120.8, 12.3), (120.3, 13.0)]),
    ("Halmahera", [(127.5, 1.9), (128.6, 1.5), (128.4, 0.3), (128.8, -0.3), (127.9, -0.8), (127.4, 0.4)]),
    ("Seram", [(127.9, -3.1), (129.5, -2.8), (130.8, -3.5), (130.4, -3.8), (128.5, -3.4)]),
    ("Buru", [(126.0, -3.1), (127.1, -3.2), (127.0, -3.8), (126.1, -3.7)]),
]


def _smooth_ring(pts: list[tuple[float, float]], iters: int = 2) -> list[tuple[float, float]]:
    cur = list(pts)
    for _ in range(iters):
        nxt = []
        n = len(cur)
        for i in range(n):
            x0, y0 = cur[i]
            x1, y1 = cur[(i + 1) % n]
            nxt.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            nxt.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        cur = nxt
    return cur


def _font(size: int, face: str = "georgiab"):
    p = Path(f"C:/Windows/Fonts/{face}.ttf")
    return ImageFont.truetype(str(p if p.exists() else Path("C:/Windows/Fonts/arial.ttf")), max(10, int(size)))


def lonlat_to_px(lon: float, lat: float) -> tuple[float, float]:
    x = (lon - LON_MIN) / (LON_MAX - LON_MIN) * MAP_W
    y = (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * MAP_H
    return x, y


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _eval_route(waypoints: list[tuple[float, float]], samples: int = 160) -> tuple[list[tuple[float, float]], list[float]]:
    pts = [lonlat_to_px(lo, la) for lo, la in waypoints]
    ext = [pts[0]] + pts + [pts[-1]]
    segs = len(pts) - 1
    per = max(12, samples // segs)
    out = []
    for s in range(segs):
        p0, p1, p2, p3 = ext[s], ext[s + 1], ext[s + 2], ext[s + 3]
        for k in range(per):
            u = k / per
            u2, u3 = u * u, u * u * u
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)
            out.append((x, y))
    out.append(pts[-1])
    lens = [0.0]
    for i in range(1, len(out)):
        lens.append(lens[-1] + math.hypot(out[i][0] - out[i - 1][0], out[i][1] - out[i - 1][1]))
    return out, lens


def _sample_dist(pts: list[tuple[float, float]], lens: list[float], d: float) -> tuple[float, float]:
    if d <= 0:
        return pts[0]
    if d >= lens[-1]:
        return pts[-1]
    lo, hi = 0, len(lens) - 1
    while lo + 1 < hi:
        m = (lo + hi) // 2
        if lens[m] <= d:
            lo = m
        else:
            hi = m
    u = (d - lens[lo]) / max(lens[hi] - lens[lo], 1e-6)
    return (pts[lo][0] + (pts[hi][0] - pts[lo][0]) * u,
            pts[lo][1] + (pts[hi][1] - pts[lo][1]) * u)


class BorneoMapRenderer:
    """Renders individual 1920x1080 BGR frames of the Southeast Asia / Malacca -> Borneo map."""

    def __init__(self):
        self.base = self._build_base()
        # Maritime route: Malacca -> down Strait of Malacca past Singapore -> South China Sea -> Sarawak, Borneo
        self.route_pts, self.route_lens = _eval_route([
            (102.25, 2.19),   # Malacca
            (103.40, 1.18),   # Strait of Malacca / south tip of peninsula
            (104.70, 1.35),   # South China Sea entry
            (107.60, 1.80),   # Across Natuna Sea
            (110.35, 1.55),   # Borneo (Sarawak coast)
        ], samples=200)
        self.route_total = self.route_lens[-1]

        # Key geographic points
        self.pt_malacca = lonlat_to_px(102.28, 2.26)
        self.pt_borneo = lonlat_to_px(110.35, 1.55)
        self.pt_borneo_label = lonlat_to_px(114.2, 0.8)
        self.pt_sea_label = lonlat_to_px(108.5, 8.8)

        # Camera keyframes (t_sec relative to map start at 8.55s):
        #   0.00 - 5.04s: Wide Southeast Asia (8.55 - 13.59s)
        #   5.04 - 7.50s: Focus on Malacca (13.59 - 16.05s)
        #   7.50 - 9.22s+: Sweep east along route to Borneo (16.05 - 17.77s+)
        self.cam_keys = [
            (0.00, 109.2,  1.2, 34.5),
            (4.60, 108.2,  1.4, 30.0),
            (5.65, 103.8,  2.3, 18.0),
            (7.25, 104.5,  2.2, 17.5),
            (8.95, 109.2,  1.8, 17.5),
            (10.50, 110.5, 1.7, 16.0),
        ]

    def _build_base(self) -> Image.Image:
        yy = np.linspace(-1.0, 1.0, MAP_H, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, MAP_W, dtype=np.float32)[None, :]
        glow_f = np.exp(-((yy - 0.1) * 1.25) ** 2 - (xx * 0.75) ** 2)
        bg = np.zeros((MAP_H, MAP_W, 3), dtype=np.uint8)
        for c in range(3):
            v = OCEAN_DEEP[c] + (OCEAN_MID[c] - OCEAN_DEEP[c]) * glow_f
            bg[:, :, c] = np.clip(v, 0, 255).astype(np.uint8)
        rng = np.random.default_rng(1869)
        grain = rng.integers(-3, 4, size=(MAP_H // 2, MAP_W // 2, 1), dtype=np.int16)
        grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
        bg = np.clip(bg.astype(np.int16) + grain, 0, 255).astype(np.uint8)
        base = Image.fromarray(bg, mode="RGB").convert("RGBA")

        smoothed = [(name, [lonlat_to_px(lo, la) for lo, la in _smooth_ring(ring, 2)]) for name, ring in SEA_POLYGONS]

        # Soft bathymetric halo around islands
        halo = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo)
        for _, pts in smoothed:
            hd.polygon(pts, fill=OCEAN_COAST + (210,))
        halo = halo.filter(ImageFilter.GaussianBlur(radius=28))
        base.alpha_composite(halo)

        # Graticule & Equator
        grid = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grid)
        for lon in range(90, 131, 5):
            x, _ = lonlat_to_px(lon, 0)
            gd.line([(x, 0), (x, MAP_H)], fill=GRID_COLOR, width=2)
        for lat in range(-10, 21, 5):
            _, y = lonlat_to_px(100, lat)
            gd.line([(0, y), (MAP_W, y)], fill=GRID_COLOR, width=2)
        _, y_eq = lonlat_to_px(100, 0.0)
        for x in range(0, MAP_W, 44):
            gd.line([(x, y_eq), (min(MAP_W, x + 22), y_eq)], fill=EQUATOR_COLOR, width=2)
        base.alpha_composite(grid)

        # Landmasses
        land = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(land)
        for name, pts in smoothed:
            fill = LAND_BORNEO if name == "Borneo" else LAND_FILL
            ld.polygon(pts, fill=fill + (255,), outline=LAND_STROKE + (210,), width=3)
        base.alpha_composite(land)
        return base.convert("RGB")

    def _interp_cam(self, t: float) -> tuple[float, float, float]:
        ks = self.cam_keys
        if t <= ks[0][0]:
            return ks[0][1], ks[0][2], ks[0][3]
        if t >= ks[-1][0]:
            return ks[-1][1], ks[-1][2], ks[-1][3]
        for i in range(len(ks) - 1):
            t0, lo0, la0, sp0 = ks[i]
            t1, lo1, la1, sp1 = ks[i + 1]
            if t0 <= t <= t1:
                u = _smoothstep((t - t0) / max(t1 - t0, 1e-6))
                return lo0 + (lo1 - lo0) * u, la0 + (la1 - la0) * u, sp0 + (sp1 - sp0) * u
        return ks[-1][1], ks[-1][2], ks[-1][3]

    def _draw_compass(self, draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int):
        c1 = (232, 206, 152, 130)
        c2 = (232, 206, 152, 65)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c2, width=2)
        draw.ellipse([cx - int(r * 0.8), cy - int(r * 0.8), cx + int(r * 0.8), cy + int(r * 0.8)], outline=c2, width=1)
        for ang, sc in ((0, 1.0), (90, 0.85), (180, 0.85), (270, 0.85), (45, 0.55), (135, 0.55), (225, 0.55), (315, 0.55)):
            rad = math.radians(ang - 90)
            draw.line([(cx, cy), (cx + math.cos(rad) * r * sc, cy + math.sin(rad) * r * sc)],
                      fill=c1 if sc > 0.7 else c2, width=2 if sc > 0.7 else 1)
        tip = [(cx, cy - r), (cx - r * 0.16, cy - r * 0.3), (cx, cy - r * 0.44), (cx + r * 0.16, cy - r * 0.3)]
        draw.polygon(tip, fill=(255, 204, 84, 195))
        f = _font(15, "arialbd")
        b = draw.textbbox((0, 0), "N", font=f)
        draw.text((cx - (b[2] - b[0]) // 2, cy - r - (b[3] - b[1]) - 8), "N", font=f, fill=(255, 218, 125, 185))

    def _draw_pill(self, img: Image.Image, x: float, y: float, title: str, sub: str,
                   alpha: float, accent: tuple[int, int, int]):
        if alpha <= 0.02:
            return
        f1 = _font(30, "georgiab")
        f2 = _font(19, "arialbd")
        pr = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        b1 = pr.textbbox((0, 0), title, font=f1)
        w1, h1, x1o, y1o = b1[2] - b1[0], b1[3] - b1[1], b1[0], b1[1]
        if sub:
            b2 = pr.textbbox((0, 0), sub, font=f2)
            w2, h2, x2o, y2o = b2[2] - b2[0], b2[3] - b2[1], b2[0], b2[1]
        else:
            w2 = h2 = x2o = y2o = 0
        px, py = 20, 11
        gap = 7 if sub else 0
        bw = max(w1, w2) + px * 2
        bh = h1 + h2 + gap + py * 2
        lx = max(32, min(img.width - bw - 32, int(x - bw / 2)))
        ly = max(32, min(img.height - bh - 32, int(y - bh / 2)))
        ov = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], radius=8,
                            fill=(12, 20, 22, int(218 * alpha)),
                            outline=accent + (int(195 * alpha),), width=2)
        d.text((4 + (bw - w1) // 2 - x1o, 4 + py - y1o), title, font=f1, fill=TEXT_MAIN + (int(255 * alpha),))
        if sub:
            d.text((4 + (bw - w2) // 2 - x2o, 4 + py + h1 + gap - y2o), sub, font=f2, fill=accent + (int(235 * alpha),))
        img.alpha_composite(ov, (lx - 4, ly - 4))

    def render_frame(self, t: float, W: int = 1920, H: int = 1080) -> np.ndarray:
        """Return 1920x1080 BGR uint8 frame at local map time t (seconds from 8.55s)."""
        clo, cla, lon_span = self._interp_cam(t)
        deg_x = (LON_MAX - LON_MIN) / MAP_W
        vw = min(MAP_W, lon_span / deg_x)
        vh = vw / (W / H)
        if vh > MAP_H:
            vh = MAP_H
            vw = vh * (W / H)
        cx, cy = lonlat_to_px(clo, cla)
        x0 = max(0.0, min(MAP_W - vw, cx - vw / 2))
        y0 = max(0.0, min(MAP_H - vh, cy - vh / 2))

        crop = self.base.crop((x0, y0, x0 + vw, y0 + vh)).resize((W, H), Image.BILINEAR).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        sx, sy = W / vw, H / vh

        def to_scr(pt: tuple[float, float]) -> tuple[float, float]:
            return (pt[0] - x0) * sx, (pt[1] - y0) * sy

        # Subtle regional island labels in wide view
        wide_alpha = min(1.0, max(0.0, t / 0.6)) * min(1.0, max(0.0, (5.4 - t) / 0.8))
        if wide_alpha > 0.02:
            f_reg = _font(22, "arialbd")
            for name, lon, lat in (
                ("SUMATRA", 100.6, -0.5),
                ("BORNEO", 114.6, 1.0),
                ("JAVA", 110.2, -7.2),
                ("SULAWESI", 121.2, -2.0),
                ("MALAY PENINSULA", 103.5, 5.6),
            ):
                px, py = to_scr(lonlat_to_px(lon, lat))
                b = d.textbbox((0, 0), name, font=f_reg)
                tw, th = b[2] - b[0], b[3] - b[1]
                d.text((px - tw / 2, py - th / 2), name, font=f_reg, fill=(238, 228, 200, int(150 * wide_alpha)))

        # Animated sea route from Malacca -> Borneo starting at t=7.30s ("But in Borneo...")
        if t >= 7.25:
            prog = _smoothstep((t - 7.25) / 1.55)
            drawn = self.route_total * prog
            step_m = max(6.0, 15.0 / max(sx, 0.25))
            dist = 0.0
            while dist <= drawn:
                mx, my = _sample_dist(self.route_pts, self.route_lens, dist)
                px, py = to_scr((mx, my))
                d.ellipse([px - 5.5, py - 5.5, px + 5.5, py + 5.5], fill=ROUTE_GOLD + (75,))
                d.ellipse([px - 3.2, py - 3.2, px + 3.2, py + 3.2], fill=ROUTE_GOLD + (245,))
                dist += step_m
            if 0.02 < prog < 0.995:
                mx, my = _sample_dist(self.route_pts, self.route_lens, drawn)
                px, py = to_scr((mx, my))
                for rad, al in ((18, 55), (11, 130), (6, 255)):
                    d.ellipse([px - rad, py - rad, px + rad, py + rad],
                              fill=(255, 250, 228, al) if al == 255 else ROUTE_GOLD + (al,))

        # Malacca pin (appears at t=5.00s: "In Malacca, the smell put him off.")
        if t >= 4.95:
            age = t - 4.95
            pa = min(1.0, age / 0.35)
            mx, my = to_scr(self.pt_malacca)
            if age < 1.6:
                u = age / 1.6
                rr = 10 + 44 * u
                d.ellipse([mx - rr, my - rr, mx + rr, my + rr],
                          outline=PIN_CORAL + (int(215 * (1 - u) ** 1.4),), width=3)
            d.ellipse([mx - 14, my - 14, mx + 14, my + 14], fill=PIN_CORAL + (int(85 * pa),))
            d.ellipse([mx - 7.5, my - 7.5, mx + 7.5, my + 7.5],
                      fill=PIN_CORAL + (int(255 * pa),), outline=(255, 250, 238, int(240 * pa)), width=2)

        # Borneo pin (arrives at t=8.55s as route lands on Borneo)
        if t >= 8.35:
            age = t - 8.35
            pa = min(1.0, age / 0.35)
            bx, by = to_scr(self.pt_borneo)
            if age < 1.6:
                u = age / 1.6
                rr = 12 + 52 * u
                d.ellipse([bx - rr, by - rr, bx + rr, by + rr],
                          outline=ROUTE_GOLD + (int(230 * (1 - u) ** 1.4),), width=3)
            d.ellipse([bx - 16, by - 16, bx + 16, by + 16], fill=ROUTE_GOLD + (int(95 * pa),))
            d.ellipse([bx - 8.5, by - 8.5, bx + 8.5, by + 8.5],
                      fill=ROUTE_GOLD + (int(255 * pa),), outline=(255, 250, 238, int(245 * pa)), width=2)

        # Compass rose in bottom-right (away from lower-third left typecard)
        self._draw_compass(d, W - 94, H - 96, 44)
        crop.alpha_composite(ov)

        # Pills
        if t >= 5.05:
            pa = min(1.0, (t - 5.05) / 0.35)
            mx, my = to_scr(self.pt_malacca)
            self._draw_pill(crop, mx - 35, my - 72, "Malacca", "", pa, PIN_CORAL)

        if t >= 8.45:
            pa = min(1.0, (t - 8.45) / 0.35)
            bx, by = to_scr(self.pt_borneo)
            self._draw_pill(crop, bx + 95, by - 68, "Borneo", "", pa, ROUTE_GOLD)

        # Bottom-left documentary location/era lower-third during wide Southeast Asia beat
        if t < 4.95:
            la = min(1.0, t / 0.45) * min(1.0, max(0.0, (4.95 - t) / 0.45))
            if la > 0.02:
                card = Image.new("RGBA", (W, 320), (0, 0, 0, 0))
                cd = ImageDraw.Draw(card)
                for y in range(320):
                    cd.line((0, y, W, y), fill=(8, 14, 16, int(190 * la * (y / 320) ** 0.7)))
                cd.rectangle((107, 91, 179, 97), fill=(255, 204, 84, int(255 * la)))
                cd.text((104, 116), "Southeast Asia", font=_font(66, "georgiab"), fill=(255, 249, 235, int(255 * la)))
                cd.text((108, 211), "1 8 0 0 s", font=_font(26, "arialbd"), fill=(255, 218, 125, int(245 * la)))
                crop.alpha_composite(card, (0, H - 320))

        rgb = np.asarray(crop.convert("RGB"))
        return rgb[:, :, ::-1].copy()  # BGR for OpenCV/FFmpeg


if __name__ == "__main__":
    import cv2
    r = BorneoMapRenderer()
    out = Path(__file__).resolve().parent / "map_preview.jpg"
    imgs = [cv2.resize(r.render_frame(t), (640, 360)) for t in (1.0, 4.2, 6.2, 8.8)]
    grid = np.vstack([np.hstack(imgs[:2]), np.hstack(imgs[2:])])
    cv2.imwrite(str(out), grid)
    print("Saved", out)

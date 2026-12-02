"""
map_routes.py - Animated historical documentary trade-route map renderer.

Renders a warm maritime-atlas 1920x1080@30fps MP4 with:
- Smooth camera pan & zoom choreography following the geographical narration
- Animated curved dotted/dashed maritime trade routes with glowing beacon tips
- Pulsing origin/destination pins with expanding ripple rings & crisp serif labels
- Subtle graticule, Tropics of Cancer/Capricorn, compass rose, dynamic era banner

Reusable for any fruit documentary: pass a RouteSpec (or use MANGO_ROUTE_SPEC).
"""
from __future__ import annotations

import math
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from world_geom import LAND_POLYGONS, ORIGIN_HIGHLIGHT, smooth_ring

# Map projection bounds: Plate Carree centered around Africa/Indian Ocean so Americas,
# Africa, India, Southeast Asia, and Philippines all appear cleanly.
LON_MIN, LON_MAX = -130.0, 155.0
LAT_MIN, LAT_MAX = -56.0, 68.0
MAP_W, MAP_H = 3840, 2160

# Documentary Atlas Palette
OCEAN_DEEP = (15, 26, 38)
OCEAN_MID = (21, 37, 53)
OCEAN_COAST = (32, 57, 78)
LAND_FILL = (62, 68, 56)
LAND_STROKE = (164, 148, 114)
ORIGIN_FILL = (122, 89, 44, 150)
ORIGIN_STROKE = (232, 178, 92, 230)
GRID_COLOR = (255, 255, 255, 22)
TROPIC_COLOR = (232, 178, 92, 62)

ROUTE_GOLD = (242, 186, 86)
ROUTE_PORTUGAL = (236, 128, 76)
ROUTE_SPAIN = (114, 208, 214)
TEXT_MAIN = (252, 248, 240, 255)
TEXT_SUB = (224, 212, 188, 240)
CARD_BG = (16, 20, 24, 218)
CARD_BORDER = (224, 168, 90, 175)


def _font(size: int, variant: str = "regular"):
    base = Path("C:/Windows/Fonts/georgia.ttf")
    tag = {"bold": "b", "italic": "i", "regular": ""}.get(variant, "")
    cand = base.with_name(base.stem + tag + base.suffix) if tag else base
    for p in (cand, base, Path("C:/Windows/Fonts/arial.ttf")):
        if p.exists():
            try:
                return ImageFont.truetype(str(p), max(10, int(size)))
            except OSError:
                pass
    return ImageFont.load_default()


def lonlat_to_map(lon: float, lat: float) -> tuple[float, float]:
    x = (lon - LON_MIN) / (LON_MAX - LON_MIN) * MAP_W
    y = (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * MAP_H
    return x, y


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _eval_polycurve(waypoints: list[tuple[float, float]], samples: int = 120) -> list[tuple[float, float]]:
    """Interpolate smooth Catmull-Rom spline in map pixel space through geographic (lon, lat) waypoints."""
    pts = [lonlat_to_map(lon, lat) for lon, lat in waypoints]
    if len(pts) < 2:
        return pts
    if len(pts) == 2:
        # Gentle natural arc bowing slightly southward/outward
        (x0, y0), (x1, y1) = pts
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        nx, ny = -dy / max(dist, 1.0), dx / max(dist, 1.0)
        bow = min(dist * 0.14, 110.0)
        # Prefer slight downward/equatorial bow for sea arcs
        cx, cy = mx + nx * bow * (1 if ny >= 0 else -1), my + ny * bow * (1 if ny >= 0 else -1)
        out = []
        for i in range(samples + 1):
            u = i / samples
            x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u ** 2 * x1
            y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u ** 2 * y1
            out.append((x, y))
        return out

    # Multi-point Catmull-Rom spline
    ext = [pts[0]] + pts + [pts[-1]]
    segs = len(pts) - 1
    per_seg = max(8, samples // segs)
    out = []
    for s in range(segs):
        p0, p1, p2, p3 = ext[s], ext[s + 1], ext[s + 2], ext[s + 3]
        for k in range(per_seg):
            u = k / per_seg
            u2, u3 = u * u, u * u * u
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)
            out.append((x, y))
    out.append(pts[-1])
    return out


def _arc_lengths(pts: list[tuple[float, float]]) -> list[float]:
    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    return lens


def _sample_at_dist(pts: list[tuple[float, float]], lens: list[float], d: float) -> tuple[float, float]:
    if d <= 0:
        return pts[0]
    if d >= lens[-1]:
        return pts[-1]
    lo, hi = 0, len(lens) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if lens[mid] <= d:
            lo = mid
        else:
            hi = mid
    span = max(lens[hi] - lens[lo], 1e-6)
    u = (d - lens[lo]) / span
    return (pts[lo][0] + (pts[hi][0] - pts[lo][0]) * u,
            pts[lo][1] + (pts[hi][1] - pts[lo][1]) * u)


def build_base_map() -> Image.Image:
    """Pre-render crisp 3840x2160 documentary atlas base (ocean, tropics, land, origin glow)."""
    # Smooth ocean gradient (lighter near tropics, deeper near poles/edges)
    yy = np.linspace(-1.0, 1.0, MAP_H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, MAP_W, dtype=np.float32)[None, :]
    trop = np.exp(-((yy + 0.05) * 1.45) ** 2) * (1.0 - 0.25 * xx ** 2)
    bg = np.zeros((MAP_H, MAP_W, 3), dtype=np.uint8)
    for c in range(3):
        val = OCEAN_DEEP[c] + (OCEAN_MID[c] - OCEAN_DEEP[c]) * trop
        bg[:, :, c] = np.clip(val, 0, 255).astype(np.uint8)
    # Subtle vintage cartography paper grain
    rng = np.random.default_rng(42)
    grain = rng.integers(-3, 4, size=(MAP_H // 2, MAP_W // 2, 1), dtype=np.int16)
    grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
    bg = np.clip(bg.astype(np.int16) + grain, 0, 255).astype(np.uint8)
    base = Image.fromarray(bg, mode="RGB").convert("RGBA")

    # Subtle bathymetric coastal glow around landmasses
    glow = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    smoothed = [(name, [lonlat_to_map(lo, la) for lo, la in smooth_ring(ring, 2)]) for name, ring in LAND_POLYGONS]
    for _, pts in smoothed:
        gd.polygon(pts, fill=OCEAN_COAST + (210,))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=22))
    base.alpha_composite(glow)

    # Graticule & Tropics
    ov = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for lon in range(-120, 151, 30):
        x, _ = lonlat_to_map(lon, 0)
        od.line([(x, 0), (x, MAP_H)], fill=GRID_COLOR, width=2)
    for lat in range(-45, 61, 15):
        _, y = lonlat_to_map(0, lat)
        od.line([(0, y), (MAP_W, y)], fill=GRID_COLOR, width=2)

    # Dashed Tropics of Cancer (23.5N) and Capricorn (-23.5S) + Equator
    for lat, dash_len, col in ((23.5, 22, TROPIC_COLOR), (-23.5, 22, TROPIC_COLOR), (0.0, 36, (255, 255, 255, 34))):
        _, y = lonlat_to_map(0, lat)
        for x in range(0, MAP_W, dash_len * 2):
            od.line([(x, y), (min(MAP_W, x + dash_len), y)], fill=col, width=2)
    base.alpha_composite(ov)

    # Landmasses + crisp antique coastlines
    land_layer = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(land_layer)
    for _, pts in smoothed:
        ld.polygon(pts, fill=LAND_FILL + (255,), outline=LAND_STROKE + (215,), width=3)

    # Warm amber highlight over South Asia / India mango origin
    orig_pts = [lonlat_to_map(lo, la) for lo, la in smooth_ring(ORIGIN_HIGHLIGHT, 2)]
    hl = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.polygon(orig_pts, fill=ORIGIN_FILL)
    hl = hl.filter(ImageFilter.GaussianBlur(radius=14))
    # Mask origin glow to landmass silhouette so it doesn't bleed heavily into the sea
    land_alpha = land_layer.split()[3]
    hl_r, hl_g, hl_b, hl_a = hl.split()
    hl_a = Image.fromarray(np.minimum(np.array(hl_a), np.array(land_alpha)))
    hl = Image.merge("RGBA", (hl_r, hl_g, hl_b, hl_a))
    land_layer.alpha_composite(hl)
    base.alpha_composite(land_layer)
    return base.convert("RGB")


def _draw_compass(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int):
    """Subtle vintage cartographic compass rose."""
    col_main = (224, 198, 148, 145)
    col_dim = (224, 198, 148, 70)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col_dim, width=2)
    draw.ellipse([cx - int(r * 0.82), cy - int(r * 0.82), cx + int(r * 0.82), cy + int(r * 0.82)], outline=col_dim, width=1)
    for ang, scale in ((0, 1.0), (90, 0.85), (180, 0.85), (270, 0.85), (45, 0.55), (135, 0.55), (225, 0.55), (315, 0.55)):
        rad = math.radians(ang - 90)
        ex, ey = cx + math.cos(rad) * r * scale, cy + math.sin(rad) * r * scale
        draw.line([(cx, cy), (ex, ey)], fill=col_main if scale > 0.7 else col_dim, width=2 if scale > 0.7 else 1)
    # North arrow tip
    tip = [(cx, cy - r), (cx - r * 0.16, cy - r * 0.28), (cx, cy - r * 0.42), (cx + r * 0.16, cy - r * 0.28)]
    draw.polygon(tip, fill=(232, 178, 92, 190))
    f = _font(max(14, int(r * 0.34)), "bold")
    b = draw.textbbox((0, 0), "N", font=f)
    draw.text((cx - (b[2] - b[0]) // 2, cy - r - (b[3] - b[1]) - 8), "N", font=f, fill=(232, 178, 92, 185))


def _draw_label_pill(img: Image.Image, x: float, y: float, title: str, sub: str,
                     alpha: float, accent_rgb: tuple[int, int, int], align: str = "center", sc: float = 1.0):
    if alpha <= 0.02:
        return
    f1 = _font(round(27 * sc), "bold")
    f2 = _font(round(18 * sc), "italic")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b1 = probe.textbbox((0, 0), title, font=f1)
    w1, h1, x1o, y1o = b1[2] - b1[0], b1[3] - b1[1], b1[0], b1[1]
    if sub:
        b2 = probe.textbbox((0, 0), sub, font=f2)
        w2, h2, x2o, y2o = b2[2] - b2[0], b2[3] - b2[1], b2[0], b2[1]
    else:
        w2 = h2 = x2o = y2o = 0
    pad_x, pad_y = round(16 * sc), round(9 * sc)
    gap = round(5 * sc) if sub else 0
    bw = max(w1, w2) + pad_x * 2
    bh = h1 + h2 + gap + pad_y * 2

    if align == "left":
        px = int(x)
    elif align == "right":
        px = int(x - bw)
    else:
        px = int(x - bw / 2)
    py = int(y - bh / 2)
    px = max(14, min(img.width - bw - 14, px))
    py = max(14, min(img.height - bh - 14, py))

    ov = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a_bg = int(218 * alpha)
    a_bd = int(195 * alpha)
    a_tx = int(252 * alpha)
    a_sb = int(225 * alpha)
    d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], radius=round(9 * sc),
                        fill=(14, 18, 22, a_bg), outline=accent_rgb + (a_bd,), width=2)
    d.text((4 + (bw - w1) // 2 - x1o, 4 + pad_y - y1o), title, font=f1, fill=(252, 248, 240, a_tx))
    if sub:
        d.text((4 + (bw - w2) // 2 - x2o, 4 + pad_y + h1 + gap - y2o), sub, font=f2, fill=accent_rgb + (a_sb,))
    img.alpha_composite(ov, (px - 4, py - 4))


def _draw_top_banner(img: Image.Image, main_title: str, era_text: str, era_color: tuple[int, int, int],
                     alpha: float, sc: float):
    if alpha <= 0.02:
        return
    f1 = _font(round(32 * sc), "bold")
    f2 = _font(round(22 * sc), "italic")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b1 = probe.textbbox((0, 0), main_title, font=f1)
    w1, h1, x1o, y1o = b1[2] - b1[0], b1[3] - b1[1], b1[0], b1[1]
    b2 = probe.textbbox((0, 0), era_text, font=f2) if era_text else (0, 0, 0, 0)
    w2, h2, x2o, y2o = b2[2] - b2[0], b2[3] - b2[1], b2[0], b2[1]
    pad_x, pad_y = round(24 * sc), round(14 * sc)
    acc = round(6 * sc)
    gap = round(7 * sc) if era_text else 0
    bw = max(w1, w2) + pad_x * 2 + acc + round(16 * sc)
    bh = h1 + h2 + gap + pad_y * 2
    ov = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], radius=round(12 * sc),
                        fill=(14, 18, 22, int(218 * alpha)), outline=(224, 168, 90, int(155 * alpha)), width=2)
    d.rounded_rectangle([4 + round(10 * sc), 4 + round(10 * sc), 4 + round(10 * sc) + acc, 4 + bh - round(10 * sc)],
                        radius=3, fill=era_color + (int(255 * alpha),))
    tx = 4 + round(10 * sc) + acc + round(16 * sc)
    d.text((tx - x1o, 4 + pad_y - y1o), main_title, font=f1, fill=(252, 248, 240, int(252 * alpha)))
    if era_text:
        d.text((tx - x2o, 4 + pad_y + h1 + gap - y2o), era_text, font=f2, fill=era_color + (int(240 * alpha),))
    img.alpha_composite(ov, (round(38 * sc), round(34 * sc)))


def _interp_camera(keyframes: list[tuple[float, float, float, float]], t: float) -> tuple[float, float, float]:
    """Interpolate (center_lon, center_lat, lon_span) smoothly across timed keyframes."""
    if t <= keyframes[0][0]:
        return keyframes[0][1], keyframes[0][2], keyframes[0][3]
    if t >= keyframes[-1][0]:
        return keyframes[-1][1], keyframes[-1][2], keyframes[-1][3]
    for i in range(len(keyframes) - 1):
        t0, lo0, la0, sp0 = keyframes[i]
        t1, lo1, la1, sp1 = keyframes[i + 1]
        if t0 <= t <= t1:
            u = _smoothstep((t - t0) / max(t1 - t0, 1e-6))
            return lo0 + (lo1 - lo0) * u, la0 + (la1 - la0) * u, sp0 + (sp1 - sp0) * u
    return keyframes[-1][1], keyframes[-1][2], keyframes[-1][3]


def MANGO_ROUTE_SPEC(duration: float = 25.0) -> dict:
    """
    Exact narration-synced animated global trade route map for mango Part 7 scene p07_s02
    (global 04:41.6 - 05:06.6, local 6.3s - 31.3s of part 7.m4a):
      0.0 -  6.8s: "They reached Southeast Asia, where local farmers developed..."
      6.8 - 12.6s: "Later, Portuguese traders helped spread mango cultivation to parts of Africa and Brazil."
     12.6 - 16.2s: "From there, the fruit travelled further across tropical regions."
     16.2 - 21.8s: "Spanish traders also helped introduce mangoes to the Philippines and other parts of the Americas."
     21.8 - 25.0s: "Each region adapted the fruit to local conditions."
    """
    return {
        "title": "HOW MANGOES SPREAD ACROSS THE WORLD",
        "duration": duration,
        "camera": [
            # (t_sec, center_lon, center_lat, lon_span_degrees)
            (0.0,   88.0,  14.0, 118.0),   # Start focused on South Asia & Southeast Asia
            (6.5,   84.0,  12.0, 125.0),   # Gentle drift across Indian Ocean
            (10.5,  22.0,  -4.0, 180.0),   # Glide west to embrace India + Africa + Brazil
            (15.5,  14.0,   2.0, 215.0),   # Widen toward tropical Americas & Caribbean
            (19.5,  14.0,   5.0, 265.0),   # Full tropical globe: Americas + Africa + India + Philippines
            (25.0,  14.0,   4.0, 275.0),   # Grand wide global finale
        ],
        "eras": [
            (0.0,  6.8,  "Indian Ocean & Southeast Asian Trade", ROUTE_GOLD),
            (6.8,  15.8, "Portuguese Maritime Routes · 1500s–1600s", ROUTE_PORTUGAL),
            (15.8, 22.0, "Spanish Galleon Routes · 1600s", ROUTE_SPAIN),
            (22.0, 25.5, "Adapted Across the Global Tropics", ROUTE_GOLD),
        ],
        "pins": [
            {"name": "South Asia", "sub": "Wild Origin", "lon": 79.0, "lat": 21.5, "at": 0.2,
             "color": ROUTE_GOLD, "dx": -14, "dy": -56, "origin": True},
            {"name": "Southeast Asia", "sub": "New local varieties", "lon": 102.5, "lat": 14.0, "at": 2.4,
             "color": ROUTE_GOLD, "dx": -26, "dy": 88},
            {"name": "East Africa", "sub": "Indian Ocean ports", "lon": 39.5, "lat": -6.5, "at": 8.8,
             "color": ROUTE_PORTUGAL, "dx": 18, "dy": 52},
            {"name": "West Africa", "sub": "Portuguese outposts", "lon": -15.5, "lat": 11.5, "at": 10.2,
             "color": ROUTE_PORTUGAL, "dx": 10, "dy": -52},
            {"name": "Brazil", "sub": "16th–17th Century", "lon": -38.5, "lat": -12.5, "at": 11.4,
             "color": ROUTE_PORTUGAL, "dx": -12, "dy": 56},
            {"name": "Philippines", "sub": "Manila Galleon", "lon": 121.5, "lat": 14.5, "at": 17.6,
             "color": ROUTE_SPAIN, "dx": 28, "dy": -58},
            {"name": "The Americas", "sub": "Mexico & Caribbean", "lon": -96.5, "lat": 18.5, "at": 19.6,
             "color": ROUTE_SPAIN, "dx": 12, "dy": -54},
        ],
        "routes": [
            # 1) India -> Southeast Asia (Bay of Bengal & Malacca)
            {"waypoints": [(79.0, 21.0), (85.0, 15.0), (93.0, 11.5), (101.0, 13.5)],
             "t0": 0.8, "t1": 2.8, "color": ROUTE_GOLD},
            {"waypoints": [(101.0, 13.5), (104.5, 4.0), (110.0, -5.5)],
             "t0": 2.6, "t1": 4.8, "color": ROUTE_GOLD},
            # 2) Portuguese route: Goa/India -> East Africa -> around Cape -> West Africa -> Brazil
            {"waypoints": [(74.0, 15.5), (60.0, 7.0), (46.0, -2.0), (39.5, -6.5)],
             "t0": 7.0, "t1": 9.1, "color": ROUTE_PORTUGAL},
            {"waypoints": [(39.5, -6.5), (41.0, -22.0), (24.0, -37.5), (6.0, -22.0), (-15.5, 11.5)],
             "t0": 8.8, "t1": 10.7, "color": ROUTE_PORTUGAL},
            {"waypoints": [(-15.5, 11.5), (-25.0, -1.0), (-38.5, -12.5)],
             "t0": 10.2, "t1": 11.9, "color": ROUTE_PORTUGAL},
            # 3) Brazil -> Caribbean & broader tropical belt
            {"waypoints": [(-38.5, -12.5), (-48.0, 2.0), (-64.0, 14.0), (-77.0, 18.5)],
             "t0": 12.6, "t1": 15.0, "color": ROUTE_PORTUGAL},
            # 4) Spanish route: Southeast Asia -> Philippines -> Pacific -> Mexico / Americas
            {"waypoints": [(105.0, 11.0), (114.0, 12.5), (121.5, 14.5)],
             "t0": 16.3, "t1": 18.0, "color": ROUTE_SPAIN},
            {"waypoints": [(121.5, 14.5), (138.0, 17.5), (154.0, 20.0)],
             "t0": 17.9, "t1": 19.3, "color": ROUTE_SPAIN},
            {"waypoints": [(-129.0, 20.5), (-113.0, 18.5), (-96.5, 18.5)],
             "t0": 18.7, "t1": 20.4, "color": ROUTE_SPAIN},
            {"waypoints": [(-77.0, 18.5), (-87.0, 19.5), (-96.5, 18.5)],
             "t0": 19.5, "t1": 21.0, "color": ROUTE_SPAIN},
        ],
    }


def render_route_video(spec: dict, out_mp4: Path, W: int = 1920, H: int = 1080, fps: int = 30) -> Path:
    """Render the animated route map directly to an H.264 MP4 via FFmpeg pipe."""
    t_start = time.time()
    dur = float(spec["duration"])
    total_frames = max(2, round(dur * fps))
    sc = H / 1080.0
    base = build_base_map()

    # Precompute route curves & cumulative arc lengths in map coordinates
    routes = []
    for rt in spec["routes"]:
        pts = _eval_polycurve(rt["waypoints"], samples=140)
        lens = _arc_lengths(pts)
        routes.append({**rt, "pts": pts, "lens": lens, "total": lens[-1]})

    pins = [{**p, "mx": lonlat_to_map(p["lon"], p["lat"])[0], "my": lonlat_to_map(p["lon"], p["lat"])[1]}
            for p in spec["pins"]]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    aspect = W / H
    deg_per_px_x = (LON_MAX - LON_MIN) / MAP_W
    deg_per_px_y = (LAT_MAX - LAT_MIN) / MAP_H

    try:
        for fi in range(total_frames):
            t = fi / fps
            clo, cla, lon_span = _interp_camera(spec["camera"], t)
            # Viewport box in base-map coordinates
            vw = min(MAP_W, lon_span / deg_per_px_x)
            vh = vw / aspect
            if vh > MAP_H:
                vh = MAP_H
                vw = vh * aspect
            cx, cy = lonlat_to_map(clo, cla)
            x0 = max(0.0, min(MAP_W - vw, cx - vw / 2))
            y0 = max(0.0, min(MAP_H - vh, cy - vh / 2))

            crop = base.crop((x0, y0, x0 + vw, y0 + vh)).resize((W, H), Image.BILINEAR).convert("RGBA")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            sx, sy = W / vw, H / vh
            def to_scr(mx: float, my: float) -> tuple[float, float]:
                return (mx - x0) * sx, (my - y0) * sy

            # 1) Draw animated dotted trade routes
            dot_step_scr = 14.0 * sc
            for rt in routes:
                if t < rt["t0"]:
                    continue
                prog = _smoothstep((t - rt["t0"]) / max(rt["t1"] - rt["t0"], 0.1))
                drawn_len = rt["total"] * prog
                col = rt["color"]
                # Subtle glow rail underneath the dots
                step_m = max(6.0, dot_step_scr / max(sx, 0.2))
                # Gentle marching phase once route is drawn
                march = (t * 22.0) % step_m if prog >= 1.0 else 0.0
                dist = march
                while dist <= drawn_len:
                    mx, my = _sample_at_dist(rt["pts"], rt["lens"], dist)
                    px, py = to_scr(mx, my)
                    if -20 <= px <= W + 20 and -20 <= py <= H + 20:
                        r_out = max(3.5, 5.2 * sc)
                        r_in = max(2.2, 3.2 * sc)
                        d.ellipse([px - r_out, py - r_out, px + r_out, py + r_out], fill=col + (70,))
                        d.ellipse([px - r_in, py - r_in, px + r_in, py + r_in], fill=col + (240,))
                    dist += step_m
                # Glowing leading beacon while actively animating
                if 0.02 < prog < 0.995:
                    mx, my = _sample_at_dist(rt["pts"], rt["lens"], drawn_len)
                    px, py = to_scr(mx, my)
                    for rad, al in ((16 * sc, 55), (10 * sc, 130), (5.5 * sc, 255)):
                        d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(255, 246, 210, al) if al == 255 else col + (al,))

            # 2) Draw pulsing pins & expanding ripples
            for pin in pins:
                if t < pin["at"]:
                    continue
                age = t - pin["at"]
                pa = min(1.0, age / 0.35)
                px, py = to_scr(pin["mx"], pin["my"])
                if not (-40 <= px <= W + 40 and -40 <= py <= H + 40):
                    continue
                col = pin["color"]
                # Expanding arrival ripple ring
                if age < 1.8:
                    u = age / 1.8
                    rr = (10 + 38 * u) * sc
                    d.ellipse([px - rr, py - rr, px + rr, py + rr], outline=col + (int(210 * (1 - u) ** 1.5),), width=max(2, round(3 * sc)))
                # Subtle heartbeat halo on origin / active pins
                pulse = 0.5 + 0.5 * math.sin(t * 3.2 + pin["lon"] * 0.1)
                hr = (12 + 5 * pulse) * sc if pin.get("origin") else (9 + 3 * pulse) * sc
                d.ellipse([px - hr, py - hr, px + hr, py + hr], fill=col + (int(85 * pa),))
                pr = (7.5 if pin.get("origin") else 6.0) * sc
                d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=col + (int(255 * pa),), outline=(255, 252, 240, int(240 * pa)), width=2)

            # 3) Subtle compass rose & vignette border
            _draw_compass(d, round(78 * sc), H - round(84 * sc), round(44 * sc))
            crop.alpha_composite(ov)

            # 4) Crisp serif region labels
            for pin in pins:
                if t < pin["at"] + 0.12:
                    continue
                la = min(1.0, (t - pin["at"] - 0.12) / 0.38)
                px, py = to_scr(pin["mx"], pin["my"])
                if 20 <= px <= W - 20 and 20 <= py <= H - 20:
                    _draw_label_pill(crop, px + pin.get("dx", 0) * sc, py + pin.get("dy", -48) * sc,
                                     pin["name"], pin.get("sub", ""), la, pin["color"], sc=sc)

            # 5) Dynamic documentary era banner at top-left
            era_txt, era_col = "", ROUTE_GOLD
            for ea, eb, txt, col in spec["eras"]:
                if ea <= t < eb:
                    era_txt, era_col = txt, col
                    break
            ba = min(1.0, t / 0.5) * min(1.0, max(0.0, (dur - t) / 0.45))
            _draw_top_banner(crop, spec["title"], era_txt, era_col, ba, sc)

            proc.stdin.write(crop.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg route map failed: {err[-1000:]}")
    print(f"Rendered route map -> {out_mp4} ({dur:.1f}s @ {W}x{H} in {time.time() - t_start:.1f}s)")
    return out_mp4


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "build" / "mango_routes.mp4"
    render_route_video(MANGO_ROUTE_SPEC(25.0), out)

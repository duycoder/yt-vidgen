"""
map_penang.py - Regional Southeast & South China Sea travel atlas for Durian - Producer Cut Part 5.

Covers Scene 5 (48.67 - 57.70s, duration 9.03s):
  0.00 - 4.97s: "People travel from Singapore and Hong Kong to eat durian in Penang."
                -> Dotted golden travel arcs launch from Singapore and Hong Kong, converging on Penang.
  4.97 - 9.03s: "At this orchard, the grower wants the fruit to come off on its own."
                -> Smooth calm camera glide zooming gently into Penang, Malaysia.

Exact visual sibling of Part 4's map_borneo.py (deep maritime slate, olive-parchment land, #FFCC54 gold).
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Regional bounds with generous margin so HK (22.3N), Penang (5.4N), and SG (1.35N) all frame comfortably
LON_MIN, LON_MAX = 82.0, 134.0
LAT_MIN, LAT_MAX = -8.0, 32.0
MAP_W, MAP_H = 3840, 2954

OCEAN_DEEP = (13, 24, 30)
OCEAN_MID = (20, 38, 45)
OCEAN_COAST = (34, 62, 70)
LAND_FILL = (59, 66, 54)
LAND_STROKE = (176, 158, 118)
GRID_COLOR = (255, 255, 255, 18)
ROUTE_GOLD = (255, 204, 84)
PIN_CORAL = (232, 132, 82)
PIN_TEAL = (118, 212, 218)
TEXT_MAIN = (255, 249, 235)

POLYGONS: list[tuple[str, list[tuple[float, float]]]] = [
    ("Mainland", [
        (89.5, 28.5), (89.5, 22.0), (92.2, 20.8), (94.3, 18.2), (94.4, 16.0),
        (96.4, 16.6), (97.8, 15.2), (98.6, 11.8), (98.3, 8.2), (99.7, 6.5),
        (100.3, 5.4), (100.6, 4.1), (101.25, 3.1), (102.25, 2.19), (103.5, 1.32),
        (104.22, 1.4), (104.3, 2.1), (103.4, 3.9), (102.7, 5.7), (100.5, 7.3),
        (99.4, 9.6), (100.0, 13.3), (101.7, 12.6), (103.5, 10.6), (105.0, 8.6),
        (107.2, 10.5), (109.3, 12.4), (109.2, 14.3), (107.7, 16.6), (105.7, 19.6),
        (106.8, 20.8), (108.2, 21.5), (110.3, 20.3), (112.0, 21.6), (113.6, 22.2),
        (114.25, 22.32), (115.6, 22.7), (117.5, 23.6), (119.5, 25.4), (121.6, 28.5),
    ]),
    ("Hainan", [
        (109.1, 19.9), (110.2, 20.1), (111.0, 19.7), (110.5, 18.7),
        (109.5, 18.2), (108.7, 18.8), (108.9, 19.5),
    ]),
    ("Taiwan", [
        (121.5, 25.3), (122.0, 24.4), (121.4, 22.7), (120.8, 21.9),
        (120.2, 22.8), (120.3, 24.2), (121.0, 25.1),
    ]),
    ("Penang", [
        (100.18, 5.47), (100.34, 5.46), (100.33, 5.26), (100.19, 5.28),
    ]),
    ("Singapore", [
        (103.62, 1.32), (103.85, 1.46), (104.03, 1.36), (103.85, 1.25),
    ]),
    ("Sumatra", [
        (95.3, 5.55), (97.6, 5.0), (99.5, 3.2), (101.8, 1.6), (103.6, 0.0),
        (105.0, -2.5), (105.8, -4.5), (102.0, -4.5), (100.1, -0.8), (98.4, 1.7), (96.2, 4.0),
    ]),
    ("Borneo", [
        (108.9, 0.25), (109.65, 2.05), (111.35, 2.65), (113.1, 3.25), (114.9, 4.95),
        (116.8, 7.0), (119.15, 5.25), (117.7, 3.2), (118.95, 1.0), (117.2, -1.0),
        (116.0, -4.2), (109.8, -4.2), (108.95, -0.1),
    ]),
    ("Palawan", [
        (117.1, 8.4), (118.5, 9.7), (119.65, 11.3), (119.3, 11.45), (117.7, 9.3), (116.95, 8.6),
    ]),
    ("Luzon", [
        (120.4, 18.6), (122.2, 18.5), (122.5, 16.5), (121.6, 14.8), (124.1, 13.0),
        (122.4, 13.4), (120.2, 14.6), (119.8, 16.0), (120.3, 17.4),
    ]),
    ("Visayas", [
        (122.1, 11.8), (124.2, 12.2), (125.6, 11.1), (123.5, 9.2), (121.9, 10.7),
    ]),
    ("Mindanao", [
        (122.0, 6.9), (124.2, 8.6), (126.3, 9.0), (126.1, 6.2), (124.2, 6.3), (122.2, 7.1),
    ]),
]


def _smooth_ring(pts, iters=2):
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
    return ((lon - LON_MIN) / (LON_MAX - LON_MIN) * MAP_W,
            (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * MAP_H)


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _eval_arc(p0_ll: tuple[float, float], p1_ll: tuple[float, float], bow_frac: float = 0.16, samples: int = 160):
    x0, y0 = lonlat_to_px(*p0_ll)
    x1, y1 = lonlat_to_px(*p1_ll)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    nx, ny = -dy / max(dist, 1.0), dx / max(dist, 1.0)
    cx, cy = mx + nx * dist * bow_frac, my + ny * dist * bow_frac
    pts = []
    for i in range(samples + 1):
        u = i / samples
        x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u ** 2 * x1
        y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u ** 2 * y1
        pts.append((x, y))
    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    return pts, lens


def _sample_dist(pts, lens, d: float):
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


class PenangTravelMap:
    """Renders 1920x1080 BGR frames of Singapore & Hong Kong -> Penang travel map."""

    def __init__(self):
        self.base = self._build_base()
        self.ll_sg = (103.82, 1.35)
        self.ll_hk = (114.17, 22.32)
        self.ll_pg = (100.28, 5.40)

        self.pt_sg = lonlat_to_px(*self.ll_sg)
        self.pt_hk = lonlat_to_px(*self.ll_hk)
        self.pt_pg = lonlat_to_px(*self.ll_pg)

        # Curved travel arcs into Penang
        self.arc_sg, self.len_sg = _eval_arc(self.ll_sg, self.ll_pg, bow_frac=0.14)
        self.arc_hk, self.len_hk = _eval_arc(self.ll_hk, self.ll_pg, bow_frac=-0.16)

        # Smooth camera: wide view comfortably framing HK (22.3N) + SG (1.35N) + Penang (5.4N), then calm glide into Penang
        self.cam_keys = [
            (0.00, 107.4, 11.4, 46.5),
            (4.70, 106.4, 10.8, 43.0),
            (7.40, 101.6,  5.6, 17.5),
            (9.80, 100.8,  5.4, 15.0),
        ]

    def _build_base(self) -> Image.Image:
        yy = np.linspace(-1.0, 1.0, MAP_H, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, MAP_W, dtype=np.float32)[None, :]
        glow_f = np.exp(-((yy * 1.1) ** 2 + (xx * 0.8) ** 2))
        bg = np.zeros((MAP_H, MAP_W, 3), dtype=np.uint8)
        for c in range(3):
            v = OCEAN_DEEP[c] + (OCEAN_MID[c] - OCEAN_DEEP[c]) * glow_f
            bg[:, :, c] = np.clip(v, 0, 255).astype(np.uint8)
        rng = np.random.default_rng(2026)
        grain = rng.integers(-3, 4, size=(MAP_H // 2, MAP_W // 2, 1), dtype=np.int16)
        grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
        bg = np.clip(bg.astype(np.int16) + grain, 0, 255).astype(np.uint8)
        base = Image.fromarray(bg, mode="RGB").convert("RGBA")

        smoothed = [(name, [lonlat_to_px(lo, la) for lo, la in _smooth_ring(ring, 2)]) for name, ring in POLYGONS]
        halo = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo)
        for _, pts in smoothed:
            hd.polygon(pts, fill=OCEAN_COAST + (210,))
        halo = halo.filter(ImageFilter.GaussianBlur(radius=26))
        base.alpha_composite(halo)

        grid = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grid)
        for lon in range(95, 126, 5):
            x, _ = lonlat_to_px(lon, 0)
            gd.line([(x, 0), (x, MAP_H)], fill=GRID_COLOR, width=2)
        for lat in range(0, 26, 5):
            _, y = lonlat_to_px(100, lat)
            gd.line([(0, y), (MAP_W, y)], fill=GRID_COLOR, width=2)
        base.alpha_composite(grid)

        land = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(land)
        for _, pts in smoothed:
            ld.polygon(pts, fill=LAND_FILL + (255,), outline=LAND_STROKE + (210,), width=3)
        base.alpha_composite(land)
        return base.convert("RGB")

    def _interp_cam(self, t: float):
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
                            fill=(12, 20, 22, int(222 * alpha)),
                            outline=accent + (int(205 * alpha),), width=2)
        d.text((4 + (bw - w1) // 2 - x1o, 4 + py - y1o), title, font=f1, fill=TEXT_MAIN + (int(255 * alpha),))
        if sub:
            d.text((4 + (bw - w2) // 2 - x2o, 4 + py + h1 + gap - y2o), sub, font=f2, fill=accent + (int(238 * alpha),))
        img.alpha_composite(ov, (lx - 4, ly - 4))

    def _draw_arc(self, d: ImageDraw.ImageDraw, pts, lens, prog: float, col, to_scr, sx: float):
        if prog <= 0.01:
            return
        drawn = lens[-1] * prog
        step_m = max(6.0, 15.0 / max(sx, 0.25))
        dist = 0.0
        while dist <= drawn:
            px, py = to_scr(_sample_dist(pts, lens, dist))
            d.ellipse([px - 5.5, py - 5.5, px + 5.5, py + 5.5], fill=col + (75,))
            d.ellipse([px - 3.2, py - 3.2, px + 3.2, py + 3.2], fill=col + (245,))
            dist += step_m
        if 0.02 < prog < 0.995:
            px, py = to_scr(_sample_dist(pts, lens, drawn))
            for rad, al in ((17, 55), (10, 130), (5.5, 255)):
                d.ellipse([px - rad, py - rad, px + rad, py + rad],
                          fill=(255, 250, 228, al) if al == 255 else col + (al,))

    def render_frame(self, t: float, W: int = 1920, H: int = 1080) -> np.ndarray:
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

        def to_scr(pt):
            return (pt[0] - x0) * sx, (pt[1] - y0) * sy

        # Singapore -> Penang (starts t=0.85s right on "Singapore")
        self._draw_arc(d, self.arc_sg, self.len_sg, _smoothstep((t - 0.95) / 2.2), ROUTE_GOLD, to_scr, sx)
        # Hong Kong -> Penang (starts t=1.65s right on "Hong Kong")
        self._draw_arc(d, self.arc_hk, self.len_hk, _smoothstep((t - 1.75) / 2.3), PIN_TEAL, to_scr, sx)

        def draw_pin(pt, at_s: float, col, big: bool = False):
            if t < at_s:
                return
            age = t - at_s
            pa = min(1.0, age / 0.35)
            px, py = to_scr(pt)
            if not (-60 <= px <= W + 60 and -60 <= py <= H + 60):
                return
            if age < 1.8:
                u = age / 1.8
                rr = (12 + (54 if big else 38) * u)
                d.ellipse([px - rr, py - rr, px + rr, py + rr],
                          outline=col + (int(220 * (1 - u) ** 1.4),), width=3)
            r1 = 16 if big else 13
            r2 = 8.5 if big else 7.0
            d.ellipse([px - r1, py - r1, px + r1, py + r1], fill=col + (int(90 * pa),))
            d.ellipse([px - r2, py - r2, px + r2, py + r2],
                      fill=col + (int(255 * pa),), outline=(255, 250, 238, int(245 * pa)), width=2)

        draw_pin(self.pt_sg, 0.70, ROUTE_GOLD)
        draw_pin(self.pt_hk, 1.50, PIN_TEAL)
        draw_pin(self.pt_pg, 3.10, ROUTE_GOLD, big=True)

        crop.alpha_composite(ov)

        # Labels (fading out HK/SG cleanly as camera glides closely into Penang)
        far_fade = 1.0 - _smoothstep((t - 5.2) / 1.1)
        if t >= 0.80 and far_fade > 0.03:
            px, py = to_scr(self.pt_sg)
            self._draw_pill(crop, px + 115, py + 38, "Singapore", "", min(1.0, (t - 0.80) / 0.35) * far_fade, ROUTE_GOLD)
        if t >= 1.60 and far_fade > 0.03:
            px, py = to_scr(self.pt_hk)
            self._draw_pill(crop, px + 125, py - 40, "Hong Kong", "", min(1.0, (t - 1.60) / 0.35) * far_fade, PIN_TEAL)
        if t >= 3.20:
            px, py = to_scr(self.pt_pg)
            self._draw_pill(crop, px - 105, py - 58, "Penang", "MALAYSIA" if t > 5.8 else "",
                            min(1.0, (t - 3.20) / 0.35), ROUTE_GOLD)

        rgb = np.asarray(crop.convert("RGB"))
        return rgb[:, :, ::-1].copy()


if __name__ == "__main__":
    import cv2
    m = PenangTravelMap()
    imgs = [cv2.resize(m.render_frame(t), (640, 360)) for t in (1.2, 2.8, 4.4, 7.8)]
    grid = np.vstack([np.hstack(imgs[:2]), np.hstack(imgs[2:])])
    out = Path(__file__).resolve().parent / "map_p5_preview.jpg"
    cv2.imwrite(str(out), grid)
    print("Saved", out)

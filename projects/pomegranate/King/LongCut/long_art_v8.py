"""LongCut-v8 visual & icon upgrades:
1. img1 (lc_cultivars_card): Exact WAV-measured speech cues (Wonderful @ 5.05s, Mollar @ 9.65s, Parfianka @ 13.10s).
2. img2 (00:24 detail): Replaces crawling silverwork lines with crisp instant/fade whole-callout reveals on exact spoken words.
3. img3 (lc_uluburun_depth): Crisp CSS-style show/hide reveal of wreck + orthogonal leader + label on exact spoken cue (7.5s).
4. img4-img7 (ALL 6 maps): Replaces plain dots with 4x-supersampled themed place-pin icons AND adds smooth
   sub-pixel moving period-accurate transportation-with-pomegranate badges (Early Bronze Age pack cart,
   Phoenician square-sail galley, Silk Road Bactrian camel, 16th-c. Spanish galleon, overland mission wagon).
"""
from functools import lru_cache
import math

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import long_art as la
import long_art_v3 as v3
import long_art_v6 as v6
import long_art_v7 as v7
import long_maps_v5 as m5


# ---------------------------------------------------------------------------
# 4x Supersampled Museum-Style Map Place Pin Icons & Moving Transport Icons
# ---------------------------------------------------------------------------
def _mini_pomegranate(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, S: int):
    """Tiny unmistakable crimson crowned pomegranate emblem."""
    # Crown points
    d.polygon([
        (cx - round(r * 0.42), cy - round(r * 0.72)),
        (cx - round(r * 0.56), cy - round(r * 1.25)),
        (cx - round(r * 0.16), cy - round(r * 0.92)),
        (cx, cy - round(r * 1.32)),
        (cx + round(r * 0.16), cy - round(r * 0.92)),
        (cx + round(r * 0.56), cy - round(r * 1.25)),
        (cx + round(r * 0.42), cy - round(r * 0.72)),
    ], fill=(166, 30, 44))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(176, 32, 48), outline=(247, 242, 228), width=max(1, S))
    d.ellipse((cx - round(r * 0.52), cy - round(r * 0.55), cx - round(r * 0.12), cy - round(r * 0.15)), fill=(246, 152, 140))


@lru_cache(24)
def place_pin_icon(kind: str, size: int = 38, accent=la.RED) -> Image.Image:
    """Return RGBA teardrop/medallion map pin with custom 4x-supersampled icon; anchor is bottom-center tip."""
    S = 4
    w, h = size * S, round(size * 1.25) * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    cx, cy = w // 2, round(size * 0.48) * S
    R = round(size * 0.44) * S
    tip_y = h - 3 * S

    # Seamless teardrop pin silhouette with full cream outer halo
    tip_tri_outer = [(cx - round(R * 0.70), cy + round(R * 0.56)), (cx + round(R * 0.70), cy + round(R * 0.56)), (cx, tip_y + 2 * S)]
    d.polygon(tip_tri_outer, fill=(247, 242, 228, 248))
    d.ellipse((cx - R - 2 * S, cy - R - 2 * S, cx + R + 2 * S, cy + R + 2 * S), fill=(247, 242, 228, 248))
    tip_tri = [(cx - round(R * 0.62), cy + round(R * 0.52)), (cx + round(R * 0.62), cy + round(R * 0.52)), (cx, tip_y - S)]
    d.polygon(tip_tri, fill=accent)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=accent)
    inner_r = round(R * 0.78)
    d.ellipse((cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r), fill=(250, 246, 234))

    ink = (42, 54, 46)
    gold = (176, 122, 46)
    red = (158, 36, 48)
    green = (62, 108, 66)
    teal = (46, 104, 118)
    u = inner_r  # unit radius

    if kind == "tomb":
        # Egyptian pyramid silhouette + sun accent
        d.polygon([(cx, cy - round(u * 0.58)), (cx - round(u * 0.68), cy + round(u * 0.48)), (cx + round(u * 0.68), cy + round(u * 0.48))], fill=gold)
        d.polygon([(cx, cy - round(u * 0.58)), (cx + round(u * 0.16), cy + round(u * 0.48)), (cx + round(u * 0.68), cy + round(u * 0.48))], fill=(142, 94, 34))
        d.line([(cx - round(u * 0.72), cy + round(u * 0.50)), (cx + round(u * 0.72), cy + round(u * 0.50))], fill=ink, width=2 * S)
    elif kind == "wreck":
        # Crisp anchor icon
        d.ellipse((cx - round(u * 0.18), cy - round(u * 0.62), cx + round(u * 0.18), cy - round(u * 0.26)), outline=teal, width=round(2.4 * S))
        d.line([(cx, cy - round(u * 0.26)), (cx, cy + round(u * 0.52))], fill=teal, width=round(2.6 * S))
        d.line([(cx - round(u * 0.36), cy - round(u * 0.08)), (cx + round(u * 0.36), cy - round(u * 0.08))], fill=teal, width=round(2.2 * S))
        d.arc((cx - round(u * 0.54), cy - round(u * 0.06), cx + round(u * 0.54), cy + round(u * 0.56)), 15, 165, fill=teal, width=round(2.6 * S))
    elif kind == "tree":
        # Pomegranate fruit with crown
        _mini_pomegranate(d, cx, cy + round(u * 0.12), round(u * 0.48), S)
    elif kind == "city":
        # Stepped Mesopotamian ziggurat / ancient settlement
        d.rectangle((cx - round(u * 0.62), cy + round(u * 0.16), cx + round(u * 0.62), cy + round(u * 0.48)), fill=gold)
        d.rectangle((cx - round(u * 0.44), cy - round(u * 0.16), cx + round(u * 0.44), cy + round(u * 0.18)), fill=(154, 102, 38))
        d.rectangle((cx - round(u * 0.24), cy - round(u * 0.46), cx + round(u * 0.24), cy - round(u * 0.14)), fill=red)
    elif kind == "classical":
        # Greek / Roman temple columns + pediment
        d.polygon([(cx, cy - round(u * 0.58)), (cx - round(u * 0.66), cy - round(u * 0.24)), (cx + round(u * 0.66), cy - round(u * 0.24))], fill=ink)
        for dx in (-0.42, -0.14, 0.14, 0.42):
            x = cx + round(u * dx)
            d.rectangle((x - round(u * 0.07), cy - round(u * 0.22), x + round(u * 0.07), cy + round(u * 0.36)), fill=ink)
        d.rectangle((cx - round(u * 0.68), cy + round(u * 0.36), cx + round(u * 0.68), cy + round(u * 0.50)), fill=ink)
    elif kind == "port":
        # Mediterranean coastal harbor sail / port arch
        d.polygon([(cx - round(u * 0.56), cy + round(u * 0.16)), (cx + round(u * 0.56), cy + round(u * 0.16)), (cx + round(u * 0.36), cy + round(u * 0.46)), (cx - round(u * 0.36), cy + round(u * 0.46))], fill=ink)
        d.line([(cx, cy - round(u * 0.54)), (cx, cy + round(u * 0.16))], fill=ink, width=round(2.0 * S))
        d.polygon([(cx + round(u * 0.04), cy - round(u * 0.50)), (cx + round(u * 0.50), cy + round(u * 0.06)), (cx + round(u * 0.04), cy + round(u * 0.06))], fill=red)
    elif kind == "orchard":
        # Lush orchard tree with tiny red pomegranates
        d.rectangle((cx - round(u * 0.11), cy + round(u * 0.08), cx + round(u * 0.11), cy + round(u * 0.52)), fill=(122, 82, 46))
        d.ellipse((cx - round(u * 0.56), cy - round(u * 0.54), cx + round(u * 0.56), cy + round(u * 0.24)), fill=green)
        for dx, dy in [(-0.24, -0.18), (0.22, -0.24), (0.04, 0.04)]:
            px, py = cx + round(u * dx), cy + round(u * dy)
            pr = round(u * 0.13)
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(214, 46, 56))
    elif kind == "oasis":
        # Palm fronds over blue desert oasis pool
        d.ellipse((cx - round(u * 0.58), cy + round(u * 0.24), cx + round(u * 0.58), cy + round(u * 0.52)), fill=(78, 152, 174))
        d.line([(cx - round(u * 0.06), cy + round(u * 0.30)), (cx + round(u * 0.08), cy - round(u * 0.26))], fill=(128, 86, 46), width=round(2.4 * S))
        for ang in (-2.5, -1.8, -0.9, -0.2):
            ex, ey = cx + round(u * (0.08 + 0.46 * math.cos(ang))), cy + round(u * (-0.26 + 0.42 * math.sin(ang)))
            d.line([(cx + round(u * 0.08), cy - round(u * 0.26)), (ex, ey)], fill=green, width=round(2.4 * S))
    elif kind == "pagoda":
        # Han Chinese curved-eave gate / pagoda
        d.polygon([(cx - round(u * 0.64), cy - round(u * 0.16)), (cx, cy - round(u * 0.58)), (cx + round(u * 0.64), cy - round(u * 0.16))], fill=red)
        d.rectangle((cx - round(u * 0.42), cy - round(u * 0.16), cx + round(u * 0.42), cy + round(u * 0.44)), fill=gold)
        d.rectangle((cx - round(u * 0.16), cy + round(u * 0.04), cx + round(u * 0.16), cy + round(u * 0.44)), fill=ink)
        d.rectangle((cx - round(u * 0.58), cy + round(u * 0.42), cx + round(u * 0.58), cy + round(u * 0.52)), fill=ink)
    elif kind == "mission":
        # Spanish colonial bell-tower mission arch
        d.rectangle((cx - round(u * 0.48), cy - round(u * 0.18), cx + round(u * 0.48), cy + round(u * 0.48)), fill=(196, 134, 78))
        d.pieslice((cx - round(u * 0.42), cy - round(u * 0.58), cx + round(u * 0.42), cy + round(u * 0.18)), 180, 360, fill=(196, 134, 78))
        d.pieslice((cx - round(u * 0.18), cy - round(u * 0.02), cx + round(u * 0.18), cy + round(u * 0.48)), 180, 360, fill=ink)
        d.rectangle((cx - round(u * 0.18), cy + round(u * 0.22), cx + round(u * 0.18), cy + round(u * 0.48)), fill=ink)
        d.line([(cx, cy - round(u * 0.72)), (cx, cy - round(u * 0.48))], fill=ink, width=round(2.0 * S))
        d.line([(cx - round(u * 0.14), cy - round(u * 0.62)), (cx + round(u * 0.14), cy - round(u * 0.62))], fill=ink, width=round(2.0 * S))

    return im.resize((size, round(size * 1.25)), Image.Resampling.LANCZOS)


@lru_cache(12)
def transport_badge(kind: str, size: int = 50, flip: bool = False) -> Image.Image:
    """4x-supersampled circular medallion showing period transportation carrying a pomegranate."""
    S = 4
    pad = 8 * S
    D = size * S
    W_ = D + pad * 2
    im = Image.new("RGBA", (W_, W_), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    cx = cy = W_ // 2
    R = D // 2
    # Soft drop shadow
    sh = Image.new("RGBA", (W_, W_), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((cx - R, cy - R + 3 * S, cx + R, cy + R + 3 * S), fill=(35, 30, 24, 95))
    sh = sh.filter(ImageFilter.GaussianBlur(3 * S))
    im.alpha_composite(sh)

    # Ivory medallion with crimson ring
    d = ImageDraw.Draw(im)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(252, 248, 236, 252), outline=la.RED, width=round(2.6 * S))

    ink = (42, 54, 46)
    wood = (128, 82, 42)
    sail = (232, 212, 174)
    gold = (176, 122, 46)
    u = round(R * 0.78)

    if kind == "cart":
        # Early Bronze Age wooden merchant pack-cart carrying pomegranates!
        d.rectangle((cx - round(u * 0.56), cy - round(u * 0.10), cx + round(u * 0.42), cy + round(u * 0.26)), fill=wood, outline=ink, width=S)
        # Pull shafts on right
        d.line([(cx + round(u * 0.42), cy + round(u * 0.12)), (cx + round(u * 0.76), cy + round(u * 0.04))], fill=wood, width=round(2.4 * S))
        # Spoked wooden wheel
        wr = round(u * 0.24)
        wx, wy = cx - round(u * 0.08), cy + round(u * 0.34)
        d.ellipse((wx - wr, wy - wr, wx + wr, wy + wr), fill=(248, 242, 228), outline=ink, width=round(2.2 * S))
        d.line([(wx - wr, wy), (wx + wr, wy)], fill=ink, width=S)
        d.line([(wx, wy - wr), (wx, wy + wr)], fill=ink, width=S)
        # Pomegranates piled inside cart!
        for dx, dy in [(-0.28, -0.24), (0.04, -0.28), (0.24, -0.18)]:
            _mini_pomegranate(d, cx + round(u * dx), cy + round(u * dy), round(u * 0.18), S)

    elif kind == "galley":
        # Ancient Phoenician / Mediterranean square-sail merchant ship
        hull = [
            (cx - round(u * 0.68), cy + round(u * 0.14)), (cx + round(u * 0.68), cy + round(u * 0.14)),
            (cx + round(u * 0.46), cy + round(u * 0.46)), (cx - round(u * 0.46), cy + round(u * 0.46)),
        ]
        d.polygon(hull, fill=wood, outline=ink)
        # Curved prow ornament
        d.line([(cx + round(u * 0.64), cy + round(u * 0.16)), (cx + round(u * 0.74), cy - round(u * 0.10))], fill=wood, width=round(2.4 * S))
        # Mast + billowing square sail
        d.line([(cx, cy - round(u * 0.64)), (cx, cy + round(u * 0.16))], fill=ink, width=round(2.2 * S))
        sail_pts = [
            (cx - round(u * 0.44), cy - round(u * 0.52)), (cx + round(u * 0.46), cy - round(u * 0.52)),
            (cx + round(u * 0.54), cy - round(u * 0.04)), (cx - round(u * 0.36), cy - round(u * 0.04)),
        ]
        d.polygon(sail_pts, fill=sail, outline=ink)
        # Subtle water ripple
        d.line([(cx - round(u * 0.58), cy + round(u * 0.54)), (cx + round(u * 0.58), cy + round(u * 0.54))], fill=(64, 134, 156), width=round(1.8 * S))

    elif kind == "camel":
        # Silk Road two-humped Bactrian camel caravan silhouette!
        # Body + two humps
        d.ellipse((cx - round(u * 0.52), cy - round(u * 0.12), cx + round(u * 0.34), cy + round(u * 0.28)), fill=gold)
        d.ellipse((cx - round(u * 0.38), cy - round(u * 0.36), cx - round(u * 0.06), cy + round(u * 0.04)), fill=gold)
        d.ellipse((cx - round(u * 0.04), cy - round(u * 0.38), cx + round(u * 0.26), cy + round(u * 0.04)), fill=gold)
        # Neck & head facing right
        d.line([(cx + round(u * 0.26), cy + round(u * 0.04)), (cx + round(u * 0.54), cy - round(u * 0.28))], fill=gold, width=round(4.0 * S))
        d.ellipse((cx + round(u * 0.44), cy - round(u * 0.44), cx + round(u * 0.72), cy - round(u * 0.22)), fill=gold)
        # Four legs
        for lx in (-0.36, -0.22, 0.12, 0.24):
            x = cx + round(u * lx)
            d.line([(x, cy + round(u * 0.20)), (x, cy + round(u * 0.58))], fill=(142, 92, 34), width=round(2.4 * S))
        # Red saddle pack between humps
        d.rectangle((cx - round(u * 0.20), cy - round(u * 0.16), cx + round(u * 0.10), cy + round(u * 0.10)), fill=la.RED, outline=la.PAPER, width=S)

    elif kind == "galleon":
        # 16th-century Spanish sailing galleon (high stern, twin masts & sails)
        hull = [
            (cx - round(u * 0.68), cy + round(u * 0.02)), (cx - round(u * 0.66), cy + round(u * 0.44)),
            (cx + round(u * 0.48), cy + round(u * 0.44)), (cx + round(u * 0.72), cy + round(u * 0.16)),
            (cx + round(u * 0.36), cy + round(u * 0.18)), (cx - round(u * 0.34), cy + round(u * 0.16)),
            (cx - round(u * 0.46), cy + round(u * 0.00)),
        ]
        d.polygon(hull, fill=wood, outline=ink)
        # Two masts + billowing white sails
        for mx, mh, sw in [(-0.18, 0.66, 0.32), (0.24, 0.56, 0.26)]:
            x = cx + round(u * mx)
            d.line([(x, cy - round(u * mh)), (x, cy + round(u * 0.18))], fill=ink, width=round(2.0 * S))
            d.polygon([
                (x - round(u * sw * 0.6), cy - round(u * (mh - 0.10))),
                (x + round(u * sw * 0.8), cy - round(u * (mh - 0.10))),
                (x + round(u * sw * 1.0), cy - round(u * 0.02)),
                (x - round(u * sw * 0.4), cy - round(u * 0.02)),
            ], fill=sail, outline=ink)
        d.line([(cx - round(u * 0.60), cy + round(u * 0.54)), (cx + round(u * 0.60), cy + round(u * 0.54))], fill=(64, 134, 156), width=round(1.8 * S))

    elif kind == "wagon":
        # Overland Spanish/mission covered wagon
        d.pieslice((cx - round(u * 0.56), cy - round(u * 0.48), cx + round(u * 0.44), cy + round(u * 0.24)), 180, 360, fill=sail, outline=ink, width=round(1.6 * S))
        d.rectangle((cx - round(u * 0.56), cy - round(u * 0.06), cx + round(u * 0.44), cy + round(u * 0.24)), fill=wood, outline=ink, width=S)
        for wx_off in (-0.34, 0.22):
            wx, wy, wr = cx + round(u * wx_off), cy + round(u * 0.32), round(u * 0.20)
            d.ellipse((wx - wr, wy - wr, wx + wr, wy + wr), fill=(248, 242, 228), outline=ink, width=round(2.0 * S))

    if flip:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        d = ImageDraw.Draw(im)

    # Miniature crimson pomegranate cargo badge tucked cleanly at top-right rim of every transport medallion!
    if kind != "cart":
        _mini_pomegranate(d, cx + round(R * 0.64), cy - round(R * 0.58), round(R * 0.28), S)

    out_w = size + 16
    return im.resize((out_w, out_w), Image.Resampling.LANCZOS)


def paste_pin_icon(im: Image.Image, pt, kind: str, title: str, sub: str, alpha: float,
                   dx: int = 24, dy: int = -26, anchor: str = "la", accent=la.RED, size: int = 38):
    """Paste crisp custom place-pin icon + halo label cleanly faded by alpha."""
    if alpha <= 0.01:
        return im
    icon = place_pin_icon(kind, size=size, accent=accent)
    x, y = pt
    layer = im.copy()
    rgba = layer.convert("RGBA")
    # Pin tip sits exactly on (x, y)
    rgba.alpha_composite(icon, (round(x - icon.width / 2), round(y - icon.height + 2)))
    layer = rgba.convert("RGB")
    g = ImageDraw.Draw(layer)
    if title:
        m5.halo_txt(g, x + dx, y + dy, title, 21, la.INK, True, anchor, bold=True)
    if sub:
        m5.halo_txt(g, x + dx, y + dy + 24, sub, 15, la.RED if accent == la.RED else la.INK, False, anchor, bold=True)
    if alpha >= 0.995:
        return layer
    return Image.blend(im, layer, alpha)


def sample_bezier(p0, p1, bend: float, n: int = 64):
    mx = (p0[0] + p1[0]) / 2.0
    my = (p0[1] + p1[1]) / 2.0 + bend
    pts = []
    for i in range(n):
        t = i / (n - 1)
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * mx + t ** 2 * p1[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * my + t ** 2 * p1[1]
        pts.append((x, y))
    return pts


def draw_route_and_transport(canvas_bgr: np.ndarray, pts, progress: float, transport_kind: str,
                             color=la.RED, width: int = 4, flip: bool = False, badge_size: int = 48):
    """Draw smooth progress polyline + sub-pixel gliding transport-with-pomegranate medallion at tip!"""
    if progress <= 0.01 or len(pts) < 2:
        return canvas_bgr

    seg_lens = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    tot = sum(seg_lens)
    target = tot * min(1.0, progress)
    out = [pts[0]]
    acc = 0.0
    tip = pts[-1]
    for i, sl in enumerate(seg_lens):
        if acc + sl <= target:
            out.append(pts[i + 1])
            acc += sl
            tip = pts[i + 1]
        else:
            frac = (target - acc) / max(sl, 1e-6)
            tx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * frac
            ty = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * frac
            tip = (tx, ty)
            out.append(tip)
            break

    # Draw crisp cased route polyline via PIL onto canvas
    im = Image.fromarray(canvas_bgr[:, :, ::-1])
    g = ImageDraw.Draw(im)
    ipts = [(round(x), round(y)) for x, y in out]
    if len(ipts) >= 2:
        g.line(ipts, fill=la.PAPER, width=width + 3, joint="curve")
        g.line(ipts, fill=color, width=width, joint="curve")
    canvas_bgr = la.wrap(im)

    # Glide transport badge smoothly with sub-pixel cv2.warpAffine (fades in/out smoothly at route start & end)
    if 0.02 < progress < 0.99:
        fade = min(1.0, progress / 0.10, (1.0 - progress) / 0.10)
        badge = transport_badge(transport_kind, size=badge_size, flip=flip)
        arr = np.asarray(badge, dtype=np.float32)
        bgr = arr[:, :, 2::-1]
        alp = (arr[:, :, 3:4] / 255.0) * fade
        bw, bh = badge.size
        M = np.float32([[1.0, 0.0, tip[0] - bw / 2.0], [0.0, 1.0, tip[1] - bh / 2.0]])
        wbgr = cv.warpAffine(bgr, M, (la.W, la.H), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_CONSTANT, borderValue=(0, 0, 0))
        walp = cv.warpAffine(alp, M, (la.W, la.H), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT, borderValue=0.0)
        if walp.ndim == 2:
            walp = walp[:, :, None]
        canvas_bgr = np.clip(canvas_bgr.astype(np.float32) * (1.0 - walp) + wbgr * walp, 0, 255).astype(np.uint8)
    return canvas_bgr


# ---------------------------------------------------------------------------
# img1: lc_cultivars_card — EXACT WAV-measured speech timing (5.05s / 9.65s / 13.10s)
# ---------------------------------------------------------------------------
def card_cultivars_v8(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("CULTIVARS   /   DOCUMENTED VARIETIES", "Three contrasting pomegranates")
    la.txt(g, 74, 656, "Documented cultivar traits (UC Davis & Horticulturae)  /  Flags indicate country of cultivar origin", 17, la.INK_MUTED, False)
    canvas = la.wrap(im)

    # Exact WAV silence boundaries measured from lc_cultivars_card.wav!
    # 5.05s: "California's Wonderful..." | 9.65s: "Spain's Mollar de Elche..." | 13.10s: "Parfianka, bred in Turkmenistan..."
    cards = [
        (72, "Wonderful", "United States  •  California", "us", "whole", 1.52, 0.70, 0.45,
         [("Skin", "Deep crimson red"), ("Flavor", "Crisp, tart-sweet"), ("Seeds", "Firmer woody core")], 5.00),
        (464, "Mollar de Elche", "Spain  •  DOP Elche", "es", "mollar_elche", 1.55, 0.62, 0.66,
         [("Skin", "Pale cream to blush"), ("Flavor", "Very sweet, low acid"), ("Seeds", "Exceptionally soft")], 9.60),
        (856, "Parfianka", "Turkmenistan", "tm", "three_ruby", 1.55, 0.50, 0.34,
         [("Skin", "Bright ruby red"), ("Flavor", "Balanced sweet-tart"), ("Seeds", "Moderately soft")], 13.05),
    ]
    cw, ch = 352, 436
    for x, name, origin, flag_code, pkey, z, fx, fy, rows, trig in cards:
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        cg = ImageDraw.Draw(card)
        cg.rounded_rectangle((0, 0, cw - 1, ch - 1), 12, fill=la.PAPER_DARK + (255,), outline=(208, 196, 174, 255), width=2)
        cx = cw // 2
        circ = v3.circle_photo(pkey, 142, z + 0.03 * u, fx, fy, border_col=(182, 168, 140))
        card.paste(circ, (cx - 71, 20), circ)
        la.txt(cg, cx, 176, name, 29, la.RED, True, "ma")

        flag = v6.load_flag(flag_code, h=22)
        fnt = la.font(17, False)
        tw = cg.textbbox((0, 0), origin, font=fnt)[2]
        sx = cx - (flag.width + 10 + tw) // 2
        card.paste(flag, (sx, 214), flag)
        la.txt(cg, sx + flag.width + 10, 225, origin, 17, la.INK_MUTED, False, "lm")

        for j, (k, v) in enumerate(rows):
            yy = 270 + j * 48
            la.txt(cg, 28, yy, k, 18, la.INK_MUTED, False)
            la.txt(cg, 114, yy - 2, v, 21, la.INK, True)

        canvas = v7.paste_macos_subpixel(canvas, card, x, 180, (t_rel - trig) / 0.42)
    return canvas


# ---------------------------------------------------------------------------
# img2: 00:24 detail — Silverwork: crisp speech-timed whole-callout reveal (NO sliding lines!)
# ---------------------------------------------------------------------------
def card_detail_v8(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("EGYPT    /    VALLEY OF THE KINGS", "Silverwork")
    la.vessel(im, 901, 401, 1.09 + 0.04 * u, 1.0)
    la.txt(g, 74, 666, "Interpretive drawing   /   H. Carter, vol. III, plate LXXIII A", 19, la.INK, False)

    # Exact WAV cues: "band of flowers and olive leaves" (~1.9s), "At the top, the silver curves out into a little crown" (~5.2s)
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 1.8, 0.22), lambda dg: v6.static_leader(dg, 74, 413, "Floral band", 774, size=32, color=la.RED))
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 5.2, 0.22), lambda dg: v6.static_leader(dg, 74, 220, "Crown", 855, size=32, color=la.RED))
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img3: 01:48 lc_uluburun_depth — crisp CSS-style show/hide reveal on spoken cue (7.5s)
# ---------------------------------------------------------------------------
def card_uluburun_depth_v8(t_rel: float) -> np.ndarray:
    im, g = la.base("TÜRKIYE   /   ULUBURUN EXCAVATION (1984–1994)", "A wreck on a steep seabed")
    x0, y0, x1, y1 = 150, 185, 1190, 600
    g.rectangle((x0, y0, x1, y1), fill=(208, 228, 229))
    for step in range(1, 4):
        yy = y0 + step * ((y1 - y0) // 4)
        g.rectangle((x0, yy, x1, y1), fill=(208 - step * 11, 228 - step * 10, 229 - step * 8))

    slope = [
        (x0, y0 + 25), (x0 + 130, y0 + 48), (x0 + 270, y0 + 120),
        (x0 + 460, y0 + 215), (x0 + 670, y0 + 288), (x0 + 880, y0 + 360),
        (x1, y1), (x0, y1),
    ]
    g.polygon(slope, fill=(214, 198, 162), outline=(162, 142, 106))

    for m, label in [(0, "0 m  (surface)"), (20, "20 m"), (44, "44 m"), (51, "51 m")]:
        yy = round(y0 + (m / 62.0) * (y1 - y0))
        g.line((x0 - 12, yy, x1, yy), fill=(138, 166, 168), width=1)
        la.txt(g, x0 - 20, yy, label, 18, la.INK_MUTED if m < 44 else la.RED, False, "rm")

    # Hull sits cleanly on the seabed from the start
    hull = [
        (x0 + 575, y0 + 266), (x0 + 660, y0 + 295), (x0 + 755, y0 + 325),
        (x0 + 772, y0 + 306), (x0 + 675, y0 + 272), (x0 + 595, y0 + 247),
    ]
    g.polygon(hull, fill=(116, 84, 54), outline=(76, 52, 32))
    for cx, cy in [(x0 + 635, y0 + 272), (x0 + 670, y0 + 284), (x0 + 708, y0 + 296)]:
        g.ellipse((cx - 8, cy - 5, cx + 8, cy + 5), fill=la.GOLD, outline=la.PAPER, width=1)

    g.rectangle((x0, y0, x1, y1), outline=(170, 165, 148), width=2)
    la.txt(g, 74, 650, "Schematic depth profile off Uluburun near Kaş, southwestern Türkiye  /  INA excavation directed by Cemal Pulak", 18, la.INK_MUTED, False)

    # Crisp CSS show/hide reveal (0.22s whole callout appear) right when Onyx starts the 1984 / 44m excavation sentence (~7.4s)
    lx, ly = 890, y0 + 178
    tx, ty = x0 + 688, y0 + 282
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 7.3, 0.22), lambda dg: (
        la.txt(dg, lx, ly - 16, "Main artifact deposit", 25, la.RED, True, "lm"),
        la.txt(dg, lx, ly + 18, "44 to 51 meters deep", 20, la.INK, False, "lm"),
        la.txt(dg, lx, ly + 46, "11 excavation seasons", 18, la.INK_MUTED, False, "lm"),
        dg.line((lx - 18, ly, tx, ly), fill=la.GOLD, width=2),
        dg.line((tx, ly, tx, ty), fill=la.GOLD, width=2),
        dg.ellipse((tx - 5, ty - 5, tx + 5, ty + 5), fill=la.GOLD, outline=la.PAPER, width=2),
    ))
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img4: 00:42 map & 02:34 lc_map_revisit — Custom Pyramid/Tomb & Anchor/Shipwreck pins!
# ---------------------------------------------------------------------------
def mapshot_v8(t_rel: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 20.0, 42.0, 22.5, 41.5
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=5).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    m5.halo_txt(g, *P(26.2, 33.4), "MEDITERRANEAN  SEA", 18, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    m5.halo_txt(g, *P(27.5, 27.6), "E G Y P T", 18, (76, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(33.5, 39.1), "T Ü R K I Y E", 18, (76, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(31.2, 28.9), "Nile River", 14, (44, 96, 118), True, "rm")
    m5.halo_txt(g, *P(33.0, 37.3), "Taurus Mts.", 14, (86, 74, 58), True, "mm")

    im = paste_pin_icon(im, P(32.6, 25.74), "tomb", "Luxor", "", v7.crisp_alpha(t_rel, 0.2, 0.30), dx=28, dy=-26, accent=la.RED, size=46)
    im = paste_pin_icon(im, P(29.69, 36.13), "wreck", "Uluburun", "", v7.crisp_alpha(t_rel, 5.1, 0.30), dx=28, dy=-22, accent=(46, 104, 118), size=46)
    return la.wrap(im)


def map_revisit_v8(t_rel: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 20.0, 42.0, 22.5, 41.5
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=5).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    m5.halo_txt(g, *P(26.2, 33.4), "MEDITERRANEAN  SEA", 18, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    m5.halo_txt(g, *P(27.5, 27.6), "E G Y P T", 18, (76, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(33.5, 39.1), "T Ü R K I Y E", 18, (76, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(31.2, 28.9), "Nile River", 14, (44, 96, 118), True, "rm")
    m5.halo_txt(g, *P(33.0, 37.3), "Taurus Mts.", 14, (86, 74, 58), True, "mm")

    im = paste_pin_icon(im, P(32.6, 25.74), "tomb", "Luxor", "Silver vessel (Carter 469)", v7.crisp_alpha(t_rel, 0.4, 0.30), dx=28, dy=-32, accent=la.RED, size=48)
    im = paste_pin_icon(im, P(29.69, 36.13), "wreck", "Uluburun", "Preserved pomegranate seeds", v7.crisp_alpha(t_rel, 1.4, 0.30), dx=28, dy=-26, accent=(46, 104, 118), size=48)
    m5.draw_map_badge(ImageDraw.Draw(im), 42, 568, 598, 686, "EASTERN MEDITERRANEAN   /   c. 1300 BCE", "Two separate finds", "Sites shown for location only — no proven route between them")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img5: 03:00 v4_j_origin_map — Place icons + moving Early Bronze Age Pack Cart with Pomegranates!
# ---------------------------------------------------------------------------
def map_origin_v8(u: float, t_rel: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 22.0, 86.0, 14.0, 48.0
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=10).copy()
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    a_nat = la.ease(u * 2.6)
    if a_nat > 0.02:
        ov = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        poly = [
            P(43.5, 42.2), P(49.0, 41.0), P(55.0, 39.0), P(63.0, 37.5),
            P(71.0, 35.8), P(77.5, 32.0), P(75.0, 28.0), P(66.5, 26.5),
            P(57.5, 27.5), P(49.5, 30.2), P(45.5, 35.5), P(43.0, 39.5),
        ]
        od.polygon(poly, fill=(168, 42, 52, round(74 * a_nat)))
        ov = ov.filter(ImageFilter.GaussianBlur(14))
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

    g = ImageDraw.Draw(im)
    m5.halo_txt(g, *P(51.2, 42.5), "Caspian Sea", 14, (40, 92, 114), True, "lm", halo=(215, 232, 236))
    m5.halo_txt(g, *P(45.8, 42.2), "Caucasus Mts.", 14, (86, 72, 56), True, "rm")
    m5.halo_txt(g, *P(49.5, 32.0), "Zagros Mts.", 14, (86, 72, 56), True, "mm")
    m5.halo_txt(g, *P(78.5, 33.8), "Himalayas", 15, (86, 72, 56), True, "lm")
    m5.halo_txt(g, *P(46.2, 30.1), "Tigris & Euphrates", 13, (44, 96, 118), True, "ma")
    m5.halo_txt(g, *P(29.2, 24.4), "E G Y P T", 16, (76, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(55.5, 30.2), "I R A N", 16, (86, 48, 48), False, "mm", bold=True)
    m5.halo_txt(g, *P(77.5, 22.5), "I N D I A", 17, (62, 74, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(60.5, 36.8), "NATIVE WILD RANGE", 18, la.RED, False, "mm", bold=True)
    m5.halo_txt(g, *P(60.5, 34.4), "Iranian Plateau • Caucasus • N. India", 15, la.INK, False, "mm", bold=True)

    p_iran = P(53.0, 33.5)
    p_meso = P(44.4, 32.5)
    p_jericho = P(35.4, 31.9)
    p_egypt = P(31.5, 29.8)

    # Place-pin icons (pomegranate tree at native origin, ziggurats at Mesopotamia & Jericho, pyramid at Nile!)
    im = paste_pin_icon(im, P(60.5, 31.4), "tree", "", "", v7.crisp_alpha(t_rel, 0.8, 0.35), accent=la.RED, size=42)
    im = paste_pin_icon(im, p_meso, "city", "Mesopotamia", "", v7.crisp_alpha(t_rel, 6.2, 0.30), dx=0, dy=-76, anchor="ma", accent=la.GOLD, size=42)
    im = paste_pin_icon(im, p_jericho, "city", "Jericho", "Early Bronze Age", v7.crisp_alpha(t_rel, 9.8, 0.30), dx=-24, dy=-68, anchor="ra", accent=la.RED, size=44)
    im = paste_pin_icon(im, p_egypt, "tomb", "Nile Valley", "New Kingdom Egypt", v7.crisp_alpha(t_rel, 12.6, 0.30), dx=-26, dy=4, anchor="ra", accent=la.GOLD, size=42)
    m5.draw_map_badge(ImageDraw.Draw(im), 42, 568, 608, 686, "ORIGINS   /   c. 3000 BCE", "Native home & early spread", "Natural Earth 1:50m physical terrain, rivers & modern borders")

    # Single continuous smooth spline with Bronze Age wooden pack-cart carrying pomegranates gliding westward (flip=True -> faces left!)
    curve = v6._catmull_spline([p_iran, p_meso, p_jericho, p_egypt], 28)
    prog = la.ease((t_rel - 4.2) / 11.2)
    return draw_route_and_transport(la.wrap(im), curve, prog, "cart", color=la.GOLD, width=4, flip=True, badge_size=56)


# ---------------------------------------------------------------------------
# img6: 03:36 v4_j_med_map — Place icons + moving Phoenician Square-Sail Galley with Pomegranate!
# ---------------------------------------------------------------------------
def map_mediterranean_v8(u: float, t_rel: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = -12.0, 39.0, 26.0, 47.0
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=10).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    m5.halo_txt(g, *P(17.5, 34.4), "MEDITERRANEAN  SEA", 17, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    m5.halo_txt(g, *P(-4.0, 40.8), "S P A I N", 15, (74, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(1.5, 33.4), "Atlas Mts.", 14, (86, 72, 56), True, "mm")
    m5.halo_txt(g, *P(10.0, 46.0), "Alps", 14, (86, 72, 56), True, "mm")
    m5.halo_txt(g, *P(32.0, 39.4), "T Ü R K I Y E", 15, (74, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(29.0, 28.5), "E G Y P T", 15, (74, 68, 56), False, "mm", bold=True)

    p_levant = P(35.5, 33.8)
    p_greece = P(23.7, 37.9)
    p_carthage = P(10.3, 36.85)
    p_rome = P(12.5, 41.9)
    p_elche = P(-0.7, 38.27)

    # Place-pin icons
    im = paste_pin_icon(im, p_levant, "port", "Levant", "Phoenician ports", v7.crisp_alpha(t_rel, 0.4, 0.30), dx=-18, dy=14, anchor="ra", accent=la.GOLD, size=42)
    im = paste_pin_icon(im, p_greece, "classical", "Greece", "", v7.crisp_alpha(t_rel, 2.8, 0.30), dx=24, dy=-40, anchor="la", accent=la.GOLD, size=42)
    im = paste_pin_icon(im, p_carthage, "port", "Carthage", "malum punicum", v7.crisp_alpha(t_rel, 6.2, 0.30), dx=-26, dy=6, anchor="ra", accent=la.RED, size=44)
    im = paste_pin_icon(im, p_rome, "classical", "Rome", "", v7.crisp_alpha(t_rel, 8.2, 0.30), dx=26, dy=-32, anchor="la", accent=la.GOLD, size=42)
    im = paste_pin_icon(im, p_elche, "orchard", "Elche & Granada", "Al-Andalus orchards", v7.crisp_alpha(t_rel, 10.6, 0.30), dx=-26, dy=-54, anchor="ra", accent=la.RED, size=44)
    m5.draw_map_badge(ImageDraw.Draw(im), 42, 568, 614, 686, "MEDITERRANEAN   /   ANTIQUITY TO AL-ANDALUS", "Westward by sea and canal", "Natural Earth 1:50m physical terrain, rivers & borders")

    canvas = la.wrap(im)
    # Secondary gold arcs (Levant->Greece, Carthage->Rome) + primary crimson Phoenician ship sailing Levant -> Carthage -> Spain!
    canvas = draw_route_and_transport(canvas, sample_bezier(p_levant, p_greece, -26), la.ease((t_rel - 1.2) / 3.4), "galley", color=la.GOLD, width=3, flip=True, badge_size=46)
    canvas = draw_route_and_transport(canvas, sample_bezier(p_carthage, p_rome, -16), la.ease((t_rel - 6.8) / 3.0), "galley", color=la.GOLD, width=3, flip=False, badge_size=46)
    main_sea = v6._catmull_spline([p_levant, P(22.0, 33.8), p_carthage, p_elche], 28)
    canvas = draw_route_and_transport(canvas, main_sea, la.ease((t_rel - 1.8) / 11.2), "galley", color=la.RED, width=4, flip=True, badge_size=58)
    return canvas


# ---------------------------------------------------------------------------
# Bonus consistency: 04:25 v4_j_silk_map — Place icons + moving Silk Road Bactrian Camel with Pomegranate!
# ---------------------------------------------------------------------------
def map_silk_road_v8(u: float, t_rel: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 40.0, 122.0, 18.0, 50.0
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=15).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    m5.halo_txt(g, *P(80.5, 25.0), "I N D I A", 17, (62, 74, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(105.0, 26.8), "C H I N A", 17, (62, 74, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(84.0, 30.8), "Himalayas & Tibetan Plateau", 14, (86, 72, 56), True, "mm")
    m5.halo_txt(g, *P(83.0, 38.4), "Taklamakan", 13, (108, 86, 58), True, "mm")
    m5.halo_txt(g, *P(82.5, 44.2), "Tian Shan Mts.", 13, (86, 72, 56), True, "lm")
    m5.halo_txt(g, *P(51.5, 42.0), "Caspian", 13, (40, 92, 114), True, "mm", halo=(215, 232, 236))

    p_parthia = P(54.0, 35.5)
    p_fergana = P(71.0, 40.5)
    p_tarim = P(86.0, 41.0)
    p_changan = P(108.9, 34.3)

    im = paste_pin_icon(im, p_parthia, "tree", "Parthia (Iran)", "Native region", v7.crisp_alpha(t_rel, 0.4, 0.30), dx=-26, dy=0, anchor="ra", accent=la.GOLD, size=44)
    im = paste_pin_icon(im, p_fergana, "oasis", "Oasis routes", "Central Asia", v7.crisp_alpha(t_rel, 3.8, 0.30), dx=0, dy=-94, anchor="ma", accent=la.GOLD, size=44)
    im = paste_pin_icon(im, p_changan, "pagoda", "Chang’an (Xi’an)", "Han China • c. 2nd c. BCE", v7.crisp_alpha(t_rel, 9.2, 0.30), dx=-26, dy=6, anchor="ra", accent=la.RED, size=46)
    if v7.crisp_alpha(t_rel, 11.2, 0.30) > 0.3:
        m5.halo_txt(ImageDraw.Draw(im), p_changan[0] - 26, p_changan[1] + 56, "Early name: anshiliu (from Parthia)", 15, la.INK, False, "ra", bold=True)
    m5.draw_map_badge(ImageDraw.Draw(im), 42, 568, 616, 686, "EASTWARD SPREAD   /   c. 2nd CENTURY BCE", "Across Central Asia to Han China", "Natural Earth 1:50m physical terrain, rivers & borders")

    curve = v6._catmull_spline([p_parthia, p_fergana, p_tarim, p_changan], 28)
    return draw_route_and_transport(la.wrap(im), curve, la.ease((t_rel - 1.2) / 11.0), "camel", color=la.RED, width=4, flip=False, badge_size=58)


# ---------------------------------------------------------------------------
# img7: 04:42 v4_j_atlantic_map — Place icons + Spanish Galleon (Atlantic) & Wagon (Mexico->California)!
# ---------------------------------------------------------------------------
def map_atlantic_v8(u: float, t_rel: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = -128.0, 12.0, 8.0, 52.0
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=15).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    m5.halo_txt(g, *P(-44.0, 32.5), "ATLANTIC  OCEAN", 18, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    m5.halo_txt(g, *P(-98.0, 41.2), "UNITED  STATES", 16, (66, 72, 58), False, "mm", bold=True)
    m5.halo_txt(g, *P(-109.0, 43.8), "Rocky Mts.", 14, (86, 72, 56), True, "mm")
    m5.halo_txt(g, *P(-90.5, 34.5), "Mississippi", 13, (44, 96, 118), True, "lm")

    p_spain = P(-4.5, 37.5)
    p_mexico = P(-99.1, 19.4)
    p_calif = P(-120.5, 36.8)

    im = paste_pin_icon(im, p_spain, "port", "Spain", "Cuttings carried west", v7.crisp_alpha(t_rel, 0.4, 0.30), dx=-26, dy=-58, anchor="ra", accent=la.GOLD, size=44)
    im = paste_pin_icon(im, p_mexico, "mission", "Mexico", "1500s", v7.crisp_alpha(t_rel, 5.8, 0.30), dx=-28, dy=-52, anchor="ra", accent=la.RED, size=44)
    im = paste_pin_icon(im, p_calif, "orchard", "California", "Mission orchards, 1769", v7.crisp_alpha(t_rel, 9.6, 0.30), dx=26, dy=-62, anchor="la", accent=la.RED, size=46)
    m5.draw_map_badge(ImageDraw.Draw(im), 42, 568, 616, 686, "ACROSS THE ATLANTIC   /   1500s–1769", "From Spanish ships to California", "Natural Earth 1:50m physical terrain, rivers & borders")

    canvas = la.wrap(im)
    # Leg 1: 16th-century Spanish galleon sailing westward across the Atlantic (flip=True -> sails west!)
    canvas = draw_route_and_transport(canvas, sample_bezier(p_spain, p_mexico, 52), la.ease((t_rel - 1.4) / 5.4), "galleon", color=la.RED, width=4, flip=True, badge_size=58)
    # Leg 2: Overland mission wagon traveling north from Mexico -> California (1769)
    canvas = draw_route_and_transport(canvas, sample_bezier(p_mexico, p_calif, -28), la.ease((t_rel - 6.8) / 4.2), "wagon", color=la.RED, width=4, flip=True, badge_size=54)
    return canvas

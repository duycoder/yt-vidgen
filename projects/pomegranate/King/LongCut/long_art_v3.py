"""LongCut-v3 real-photography card upgrades.

Replaces every 2D cartoon/vector fruit, flower, seed, and kitchen illustration from LongCut
with real CC/PD Wikimedia Commons photographs while preserving exact layout, context,
typography, gold callout leaders, animations, and narration timing.
"""
from functools import lru_cache
import math
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import long_art as la

# Register the 6 new v3 photos into long_art's photo loader cleanly
V3_NEW_PHOTOS = {
    "male_flower",
    "vase_flower_pair",
    "two_tier_split",
    "aril_macro",
    "press_manual",
    "three_ruby",
}
la.NEW_PHOTOS.update(V3_NEW_PHOTOS)
la.ALL_PHOTO_KEYS.update(V3_NEW_PHOTOS)


def circle_photo(key: str, diameter: int, z: float, x: float, y: float, border_col=(205, 194, 170), border_w: int = 3) -> Image.Image:
    """Return an RGBA circular cropped real photograph with subtle clean border."""
    pic = la.crop_pil(key, diameter, diameter, z, x, y).convert("RGBA")
    mask = Image.new("L", (diameter, diameter), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((border_w, border_w, diameter - border_w - 1, diameter - border_w - 1), fill=255)
    out = Image.new("RGBA", (diameter, diameter), (0, 0, 0, 0))
    out.paste(pic, (0, 0), mask)
    od = ImageDraw.Draw(out)
    od.ellipse((border_w // 2, border_w // 2, diameter - border_w // 2 - 1, diameter - border_w // 2 - 1), outline=border_col, width=border_w)
    return out


def paste_circle(im: Image.Image, key: str, cx: int, cy: int, diameter: int, z: float, x: float, y: float, border_col=(205, 194, 170)):
    circ = circle_photo(key, diameter, z, x, y, border_col=border_col)
    im.paste(circ, (cx - diameter // 2, cy - diameter // 2), circ)


# ---------------------------------------------------------------------------
# 1. lc_flower_types (04:23 - 04:38) — Real bell-shaped male vs vase-shaped bisexual flowers
# ---------------------------------------------------------------------------
def card_flower_types_v3(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   FLOWER MORPHOLOGY", "Two flower types on one tree")
    g.line((640, 186, 640, 608), fill=(214, 204, 182), width=2)

    # Left: Real narrow bell-shaped male flower (Punica granatum 01.jpg)
    lx, ly, pw, ph = 248, 188, 356, 350
    p_male = la.crop_pil("male_flower", pw, ph, 1.38 + 0.04 * u, 0.48, 0.47)
    la.frame_photo(im, g, p_male, lx, ly)

    # Right: Real swollen vase-shaped bisexual flower (Punica granatum 004.JPG, left flower)
    rx, ry = 856, 188
    p_vase = la.crop_pil("vase_flower_pair", pw, ph, 1.72 + 0.04 * u, 0.34, 0.47)
    la.frame_photo(im, g, p_vase, rx, ry)

    # Left labels & horizontal gold leader pointing to narrow tapered base of male flower
    a1 = la.ease((u - 0.04) * 4.0)
    if a1 > 0.02:
        la.txt(g, lx + pw // 2, 558, "Bell-shaped  (male)", 27, la.INK, True, "ma")
        la.txt(g, lx + pw // 2, 594, "Sheds pollen, then drops off the tree", 19, la.INK_MUTED, False, "ma")
        la.h_leader(g, 70, 424, "Narrow base", lx + 165, a1, size=23, color=la.INK)
        la.h_leader(g, 70, 314, "Pollen anthers", lx + 178, la.ease((u - 0.18) * 4.0), size=22, color=la.INK_MUTED)

    # Right labels & horizontal gold leaders pointing to swollen urn ovary & flared sepals
    a2 = la.ease((u - 0.42) * 4.0)
    if a2 > 0.02:
        la.txt(g, rx + pw // 2, 558, "Vase-shaped  (bisexual)", 27, la.RED, True, "ma")
        la.txt(g, rx + pw // 2, 594, "Pollinated ovary swells into fruit", 19, la.INK_MUTED, False, "ma")
        la.h_leader(g, 666, 304, "Swollen ovary", rx + 175, a2, size=23, color=la.RED)
        la.h_leader(g, 666, 444, "Flared sepals", rx + 165, la.ease((u - 0.58) * 4.5), size=22, color=la.INK)

    la.txt(g, 74, 658, "Real Punica granatum blossoms  /  Photos: Σ64 (CC BY 3.0) & H. Zell (CC BY-SA 3.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 2. lc_calyx_track (05:18 - 05:32) — 4 real photos aligned under the persistent calyx guide
# ---------------------------------------------------------------------------
def card_calyx_track_v3(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   PERSISTENT CALYX", "One structure across the season")

    pw, ph = 258, 286
    py = 252
    xs = [72, 366, 660, 954]

    # 4 real photos cropped cleanly so their calyx/crown region sits cleanly near the top-center
    specs = [
        ("flower_buds", 1.55, 0.56, 0.47, "1. Closed bud", 0.00),
        ("flower", 1.38, 0.52, 0.48, "2. Open flower", 0.25),
        ("fruit_setting", 1.25, 0.50, 0.48, "3. Young fruit", 0.52),
        ("whole", 1.48, 0.70, 0.42, "4. Mature fruit", 0.76),
    ]

    # Animated horizontal gold guide bar across the top linking all 4 stages
    prog = la.ease(u * 1.15)
    gx0, gx1, gy = 72, 1212, 224
    la.txt(g, 74, 182, "Persistent calyx stays anchored at the apex", 23, la.RED, True)
    g.line((gx0, gy, round(gx0 + (gx1 - gx0) * prog), gy), fill=la.GOLD, width=2)

    for idx, (pkey, z, fx, fy, lbl, delay) in enumerate(specs):
        x = xs[idx]
        cx = x + pw // 2
        pic = la.crop_pil(pkey, pw, ph, z + 0.04 * u, fx, fy)
        la.frame_photo(im, g, pic, x, py)
        a = la.ease((u - delay) * 4.5)
        if a > 0.05:
            g.ellipse((cx - 5, gy - 5, cx + 5, gy + 5), fill=la.GOLD, outline=la.PAPER, width=2)
            g.line((cx, gy + 5, cx, py - 2), fill=la.GOLD, width=2)
            la.txt(g, cx, py + ph + 24, lbl, 24, la.RED if idx == 3 else la.INK, True, "ma")

    la.txt(g, 74, 652, "Different specimens illustrate the stages  /  Only pollinated bisexual flowers complete this transition", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 3. lc_chambers_diagram (06:13 - 06:27) — Real horizontal & vertical two-tier cross-sections
# ---------------------------------------------------------------------------
def card_chambers_diagram_v3(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   INTERNAL ARCHITECTURE", "Chambers and offset tiers")

    pw, ph = 356, 366
    py = 186
    # Left: Real studio horizontal cross-section (opened_chambers)
    lx = 248
    p_horiz = la.crop_pil("opened_chambers", pw, ph, 1.06 + 0.04 * u, 0.50, 0.50)
    la.frame_photo(im, g, p_horiz, lx, py)

    # Right: Real split fruit clearly showing upper & lower seed tiers separated by horizontal pale septum
    rx = 674
    p_vert = la.crop_pil("two_tier_split", pw, ph, 1.24 + 0.04 * u, 0.53, 0.48)
    la.frame_photo(im, g, p_vert, rx, py)

    la.txt(g, lx + pw // 2, 574, "Horizontal cross-section", 25, la.INK, True, "ma")
    la.txt(g, rx + pw // 2, 574, "Vertical split  (two offset tiers)", 25, la.INK, True, "ma")

    # Left horizontal gold leaders into opened_chambers (outer red rind + pale white inner septum)
    la.h_leader(g, 70, 266, "Leathery rind", lx + 96, la.ease((u - 0.08) * 4.5), size=22, color=la.INK)
    la.h_leader(g, 70, 412, "Septa (walls)", lx + 148, la.ease((u - 0.28) * 4.5), size=22, color=la.RED)

    # Right horizontal gold leaders pointing left into two_tier_split upper/lower tiers & horizontal wall
    la.h_leader(g, 1068, 294, "Upper tier", rx + 225, la.ease((u - 0.48) * 4.5), size=22, color=la.RED, anchor="lm")
    la.h_leader(g, 1068, 412, "Lower tier", rx + 215, la.ease((u - 0.66) * 4.5), size=22, color=la.INK, anchor="lm")

    la.txt(g, 74, 656, "Botanically a balausta  /  Photos: Ivar Leidus (CC BY-SA 4.0) & T137 (CC BY-SA 3.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 4 & 5. lc_sarcotesta & lc_inner_coat (06:41 - 07:10) — Real ultra-sharp translucent aril macro
# ---------------------------------------------------------------------------
def card_seed_anatomy_v3(mode: str, u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   SEED ANATOMY", "A closer look at one bead")

    # Circular-framed ultra-sharp macro centered tightly on the single hero translucent aril
    cx, cy, diam = 365, 392, 396
    z = (2.20 + 0.08 * u) if mode == "sarcotesta" else (2.30 + 0.08 * u)
    paste_circle(im, "aril_macro", cx, cy, diam, z, 0.37, 0.48, border_col=(182, 166, 138))

    if mode == "sarcotesta":
        la.h_leader(g, 636, 326, "Sarcotesta  (juicy outer coat)", 432, la.ease((u - 0.08) * 4.0), size=26, color=la.RED,
                    sub="Translucent outer seed coat filled with juice & pigments")
        la.h_leader(g, 636, 408, "Inner seed coat", 374, la.ease((u - 0.45) * 4.0), size=24, color=la.INK_MUTED)
        la.h_leader(g, 636, 474, "Seed interior", 342, la.ease((u - 0.65) * 4.0), size=24, color=la.INK_MUTED)
    else:
        la.h_leader(g, 636, 326, "Sarcotesta  (juicy outer coat)", 432, 1.0, size=24, color=la.INK_MUTED)
        la.h_leader(g, 636, 408, "Firm inner coat  (lignified)", 374, la.ease((u - 0.08) * 4.0), size=26, color=la.RED,
                    sub="Pale woody layer visible inside the translucent coat")
        la.h_leader(g, 636, 494, "Seed interior  (embryo)", 342, la.ease((u - 0.45) * 4.0), size=26, color=la.INK,
                    sub="Living core protected at the center")

    la.txt(g, 74, 656, "Real macro photograph of pomegranate beads (CC0)  /  Pale inner seed core visible beneath translucent sarcotesta", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 6. lc_seed_hardness (07:10 - 07:25) — Real cultivar aril photos + compact lignified-coat thickness scale
# ---------------------------------------------------------------------------
def card_seed_hardness_v3(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   CULTIVAR TRAITS", "Why seed crunch varies")
    g.line((640, 192, 640, 610), fill=(214, 204, 182), width=2)

    panels = [
        (345, "mollar_elche", 3.65, 0.37, 0.63, "Soft-seeded cultivar", "Thin inner lignified coat  •  easy to chew", 0.28, la.INK, 0.05),
        (935, "aril_macro", 1.25, 0.50, 0.50, "Hard-seeded cultivar", "Thicker woody inner coat  •  firmer crunch", 0.78, la.RED, 0.35),
    ]
    for cx, pkey, z, fx, fy, title, sub, fill_frac, col, delay in panels:
        a = la.ease((u - delay) * 2.5)
        if a <= 0.01:
            continue
        layer = im.copy()
        lg = ImageDraw.Draw(layer)
        paste_circle(layer, pkey, cx, 324, 250, z + 0.05 * u, fx, fy, border_col=(188, 174, 146))
        la.txt(lg, cx, 470, title, 28, col, True, "ma")
        la.txt(lg, cx, 506, sub, 19, la.INK_MUTED, False, "ma")
        bx0, bx1, by0, by1 = cx - 190, cx + 190, 550, 574
        la.txt(lg, bx0, 530, "Relative inner seed-coat thickness", 16, la.INK_MUTED, False)
        lg.rounded_rectangle((bx0, by0, bx1, by1), 6, fill=la.PAPER_DARK, outline=(202, 190, 168), width=2)
        fw = round((bx1 - bx0 - 4) * fill_frac * a)
        if fw > 4:
            lg.rounded_rectangle((bx0 + 2, by0 + 2, bx0 + 2 + fw, by1 - 2), 5, fill=la.GOLD if col == la.INK else la.RED)
        im = Image.blend(im, layer, a)
        g = ImageDraw.Draw(im)

    la.txt(g, 74, 658, "Seed hardness is a genetic cultivar trait, not a sign of ripeness  /  Photos: DOP Mollar de Elche & Pxhere", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 7. lc_cultivars_card (08:54 - 09:14) — 3 real fruit photos above cultivar spec columns
# ---------------------------------------------------------------------------
def card_cultivars_v3(u: float) -> np.ndarray:
    im, g = la.base("CULTIVARS   /   DOCUMENTED VARIETIES", "Three contrasting pomegranates")
    cards = [
        (72, "Wonderful", "California commercial benchmark", "whole", 1.52, 0.70, 0.45,
         [("Skin", "Deep crimson red"), ("Flavor", "Crisp, tart-sweet"), ("Seeds", "Firmer woody core")], 0.0),
        (464, "Mollar de Elche", "Traditional Spanish cultivar (DOP)", "mollar_elche", 1.55, 0.62, 0.66,
         [("Skin", "Pale cream to blush"), ("Flavor", "Very sweet, low acid"), ("Seeds", "Exceptionally soft")], 0.30),
        (856, "Parfianka", "Bred in Turkmenistan", "three_ruby", 1.55, 0.50, 0.34,
         [("Skin", "Bright ruby red"), ("Flavor", "Balanced sweet-tart"), ("Seeds", "Moderately soft")], 0.58),
    ]
    for x, name, origin, pkey, z, fx, fy, rows, delay in cards:
        a = la.ease((u - delay) * 2.5)
        if a <= 0.01:
            continue
        layer = im.copy()
        lg = ImageDraw.Draw(layer)
        cw = 352
        lg.rounded_rectangle((x, 180, x + cw, 616), 10, fill=la.PAPER_DARK, outline=(210, 198, 174), width=2)
        cx = x + cw // 2
        paste_circle(layer, pkey, cx, 268, 146, z + 0.04 * u, fx, fy, border_col=(182, 168, 140))

        la.txt(lg, cx, 356, name, 30, la.RED, True, "ma")
        la.txt(lg, cx, 394, origin, 17, la.INK_MUTED, False, "ma")
        lg.line((x + 26, 424, x + cw - 26, 424), fill=la.GOLD, width=2)
        for j, (k, v) in enumerate(rows):
            yy = 446 + j * 50
            la.txt(lg, x + 28, yy, k, 18, la.INK_MUTED, False)
            la.txt(lg, x + 114, yy - 2, v, 21, la.INK, True)
        im = Image.blend(im, layer, a)
        g = ImageDraw.Draw(im)

    la.txt(g, 74, 656, "Documented cultivar traits (UC Davis & Horticulturae)  /  Mollar de Elche DOP shown; Wonderful & Parfianka illustrated by ripe specimens", 17, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 8 & 9. lc_score_crown & lc_score_cuts (09:26 - 09:52) — Real top-down crown photo + animated gold score guides
# ---------------------------------------------------------------------------
def card_score_demo_v3(mode: str, u: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 1", "Follow the natural ridges" if mode == "crown" else "Shallow cuts along the walls")

    cx, cy, diam = 355, 395, 384
    R = diam // 2 - 12
    # Real top-down pomegranate crown photograph (Pomegranate_crown.jpg)
    paste_circle(im, "endfruit", cx, cy, diam, 1.32, 0.43, 0.50, border_col=(182, 166, 138))

    # Overlay crisp semi-transparent/clean gold guides aligned with the real 6-point star calyx!
    # The 6 star lobes on Pomegranate_crown.jpg sit at roughly -90°, -30°, 30°, 90°, 150°, 210°
    angles = [-math.pi / 2 + k * math.pi / 3 for k in range(6)]
    if mode == "crown":
        for k, ang in enumerate(angles):
            a = la.ease((u - 0.08 * k) * 3.8)
            if a > 0.05:
                rx = round(cx + R * math.cos(ang))
                ry = round(cy + R * math.sin(ang))
                ix = round(cx + 58 * math.cos(ang))
                iy = round(cy + 58 * math.sin(ang))
                g.line((ix, iy, round(ix + (rx - ix) * a), round(iy + (ry - iy) * a)), fill=(255, 240, 196), width=2)
                if a > 0.9:
                    g.ellipse((rx - 7, ry - 7, rx + 7, ry + 7), fill=la.GOLD, outline=la.PAPER, width=2)
    else:
        # 1. Animated dashed circle cut around the crown
        ring_a = la.ease(u * 2.5)
        n_segs = round(24 * ring_a)
        for s in range(0, n_segs, 2):
            a0 = -math.pi / 2 + (s / 24.0) * 2 * math.pi
            a1 = -math.pi / 2 + ((s + 1.2) / 24.0) * 2 * math.pi
            g.line((cx + 66 * math.cos(a0), cy + 66 * math.sin(a0), cx + 66 * math.cos(a1), cy + 66 * math.sin(a1)), fill=(255, 246, 212), width=4)
        # 2. Animated shallow cut lines radiating outward along the ridges
        cut_a = la.ease((u - 0.30) * 2.4)
        if cut_a > 0.02:
            for ang in angles:
                sx, sy = cx + 70 * math.cos(ang), cy + 70 * math.sin(ang)
                ex, ey = cx + R * math.cos(ang), cy + R * math.sin(ang)
                g.line((sx, sy, sx + (ex - sx) * cut_a, sy + (ey - sy) * cut_a), fill=(255, 246, 212), width=4)

    rx_col = 626
    if mode == "crown":
        la.txt(g, rx_col, 208, "Read the outer shape first", 32, la.RED, True)
        la.txt(g, rx_col, 260, "Subtle ridges along the skin sit", 24, la.INK, False)
        la.txt(g, rx_col, 294, "directly above the pale inner walls.", 24, la.INK, False)
        g.line((rx_col, 348, rx_col + 540, 348), fill=la.GOLD, width=2)
        la.txt(g, rx_col, 376, "Cutting between chambers keeps", 24, la.INK, False)
        la.txt(g, rx_col, 410, "the juicy seed coats intact.", 24, la.INK, False)
        # Horizontal leader cleanly pointing to the lower-right ridge dot at +30° (y = cy + R*0.5 = 485)
        dot_x = round(cx + R * math.cos(math.pi / 6))
        dot_y = round(cy + R * math.sin(math.pi / 6))
        la.h_leader(g, rx_col, dot_y, "Ridge aligns with membrane", dot_x, la.ease((u - 0.35) * 4.0), size=24, color=la.RED)
    else:
        la.txt(g, rx_col, 216, "1. Cut a shallow circle around the crown", 26, la.RED, True)
        la.txt(g, rx_col, 252, "Lift the cap off to reveal the pale white walls.", 21, la.INK_MUTED, False)
        g.line((rx_col, 304, rx_col + 550, 304), fill=(214, 204, 182), width=2)
        a2 = la.ease((u - 0.32) * 3.5)
        if a2 > 0.05:
            la.txt(g, rx_col, 334, "2. Score lightly down each ridge", 26, la.RED, True)
            la.txt(g, rx_col, 370, "Slice only through the leathery outer rind—", 21, la.INK, False)
            la.txt(g, rx_col, 400, "just deep enough to reach the white pith.", 21, la.INK, False)

        # Real photographic rind-edge macro inset (cropped from 'inside' showing red rind -> white pith -> ruby seeds!)
        g.rounded_rectangle((rx_col, 456, rx_col + 550, 574), 10, fill=la.PAPER_DARK, outline=(205, 194, 170), width=2)
        edge_crop = la.crop_pil("inside", 148, 94, 2.8, 0.27, 0.64)
        la.frame_photo(im, g, edge_crop, rx_col + 16, 468)
        la.txt(g, rx_col + 184, 484, "Stop at the pale pith layer", 23, la.INK, True)
        la.txt(g, rx_col + 184, 518, "Avoid slicing deep into the ruby beads", 18, la.INK_MUTED, False)

    la.txt(g, 74, 656, "Real pomegranate crown with scoring guides  /  Following natural chambers reduces juice spray", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 10. lc_pry_open (09:52 - 10:06) — Real pomegranate opened into flower-like wedges + outward arrows
# ---------------------------------------------------------------------------
def card_pry_open_v3(u: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 2", "Pry open along the walls")

    # Crisp real photograph centered tightly on the pomegranate pried open into flower-like wedges
    px, py, pw, ph = 74, 186, 560, 420
    pic = la.crop_pil("mollar_elche", pw, ph, 2.55 + 0.10 * u, 0.38, 0.67)
    la.frame_photo(im, g, pic, px, py)

    # Subtle animated outward gold prying arrows around the centered opened wedges
    shift = round(14 * la.ease(u * 1.4))
    cx, cy = px + pw // 2, py + ph // 2
    for ang in (-2.4, -0.65, 0.55, 2.35):
        x0 = round(cx + (110 + shift) * math.cos(ang))
        y0 = round(cy + (85 + shift) * math.sin(ang))
        x1 = round(cx + (152 + shift) * math.cos(ang))
        y1 = round(cy + (118 + shift) * math.sin(ang))
        g.line((x0, y0, x1, y1), fill=(255, 244, 206), width=3)
        g.ellipse((x1 - 5, y1 - 5, x1 + 5, y1 + 5), fill=la.GOLD, outline=la.PAPER, width=2)

    rx = 690
    la.txt(g, rx, 232, "Open like a flower", 34, la.RED, True)
    la.txt(g, rx, 290, "Press both thumbs into the open", 24, la.INK, False)
    la.txt(g, rx, 324, "center and pull the scored sections", 24, la.INK, False)
    la.txt(g, rx, 358, "gently outward.", 24, la.INK, False)
    g.line((rx, 416, rx + 500, 416), fill=la.GOLD, width=2)
    la.txt(g, rx, 446, "The fruit separates cleanly along", 24, la.INK, False)
    la.txt(g, rx, 480, "its papery membranes, keeping", 24, la.INK, False)
    la.txt(g, rx, 514, "the juice inside each bead.", 24, la.RED, True)

    la.txt(g, 74, 656, "Real opened fruit wedges  /  Method based on University of Illinois Extension kitchen guide", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 11. lc_water_demo (10:19 - 10:36) — Real photo aril & pith sprites sinking/floating in water bowl
# ---------------------------------------------------------------------------
@lru_cache(1)
def _aril_sprite() -> Image.Image:
    """Cut a real glossy ruby aril sprite from aril_macro with soft circular-oval alpha mask."""
    raw = la.crop_pil("aril_macro", 42, 36, 4.0, 0.43, 0.47).convert("RGBA")
    mask = Image.new("L", raw.size, 0)
    ImageDraw.Draw(mask).ellipse((2, 2, 39, 33), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGBA", raw.size, (0, 0, 0, 0))
    out.paste(raw, (0, 0), mask)
    return out


@lru_cache(1)
def _pith_sprite() -> Image.Image:
    """Cut a real pale cream-white spongy pith flake from the bright pith wall in half_cut."""
    raw = la.crop_pil("half_cut", 52, 30, 8.0, 0.14, 0.44).convert("RGBA")
    arr = np.array(raw, dtype=np.float32)
    # Keep natural organic pith texture while nudging cleanly into bright cream-white
    lum = 0.3 * arr[:, :, 0] + 0.59 * arr[:, :, 1] + 0.11 * arr[:, :, 2]
    arr[:, :, 0] = np.clip(lum * 0.35 + 178, 0, 255)
    arr[:, :, 1] = np.clip(lum * 0.35 + 172, 0, 255)
    arr[:, :, 2] = np.clip(lum * 0.30 + 148, 0, 255)
    raw = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    mask = Image.new("L", raw.size, 0)
    ImageDraw.Draw(mask).polygon([(3, 16), (14, 3), (38, 5), (49, 17), (33, 27), (12, 25)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.0))
    out = Image.new("RGBA", raw.size, (0, 0, 0, 0))
    out.paste(raw, (0, 0), mask)
    return out


def card_water_demo_v3(u: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 3", "Water separates the loose pieces")
    g.pieslice((249, -51, 1031, 592), 0, 180, fill="#c1dedc", outline="#578a89", width=4)
    g.line((249, 270, 1031, 270), fill="#598d91", width=2)

    aril_base = _aril_sprite()
    pith_base = _pith_sprite()

    # Sinking real photographic ruby aril sprites
    for j in range(18):
        x = 405 + (j * 89) % 456
        y = 295 + j % 3 * 50 + (266 - ((x - 640) / 25) ** 2 - j % 3 * 49 - j % 4 * 19) * la.ease(u * 1.65 - j * 0.018)
        sp = aril_base.rotate((j * 37) % 360, expand=True, resample=Image.Resampling.BICUBIC)
        im.paste(sp, (round(x - sp.width / 2), round(y - sp.height / 2)), sp)

    # Floating real photographic pale pith flakes
    for j in range(5):
        x = 425 + 89 * j
        y = 402 - 131 * la.ease(u * 1.8 - j * 0.1)
        sp = pith_base.rotate((j * 29 - 20) % 360, expand=True, resample=Image.Resampling.BICUBIC)
        im.paste(sp, (round(x - sp.width / 2), round(y - sp.height / 2)), sp)

    la.txt(g, 52, 210, "Pith floats", 28, la.INK, True)
    la.txt(g, 52, 246, "Traps tiny air pockets", 17, la.INK_MUTED, False)
    la.txt(g, 920, 520, "Seeds sink", 28, la.RED, True)
    la.txt(g, 920, 556, "Dense, juice-filled coats", 19, la.INK_MUTED, False)
    la.txt(g, 74, 656, "Skim floating pith from the surface, then drain the sunken seeds through a fine sieve", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 12. lc_press_gentle (10:49 - 11:05) — Real manual press photo vs bitter pale pith macro
# ---------------------------------------------------------------------------
def card_press_gentle_v3(u: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   PRESSING JUICE", "Gentle pressure avoids bitter tannins")
    g.line((640, 186, 640, 616), fill=(214, 204, 182), width=2)

    pw, ph = 520, 326
    py = 228

    # Left: Real manual Mediterranean pomegranate press (Antalya - Saftpresse.jpg)
    lx = 74
    la.txt(g, lx + pw // 2, 188, "Gentle press or fine sieve", 27, la.INK, True, "ma")
    p_press = la.crop_pil("press_manual", pw, ph, 1.38 + 0.05 * u, 0.56, 0.44)
    la.frame_photo(im, g, p_press, lx, py)
    la.txt(g, lx + pw // 2, 574, "Releases bright sweet-tart juice cleanly", 21, la.RED, True, "ma")
    la.txt(g, lx + pw // 2, 604, "Leaves woody seed cores & membranes intact", 18, la.INK_MUTED, False, "ma")

    # Right: Real close-up of pale white pith & membranes (half_cut) with smooth alpha fade-in
    rx = 686
    a2 = la.ease((u - 0.18) * 2.5)
    if a2 > 0.01:
        layer = im.copy()
        lg = ImageDraw.Draw(layer)
        la.txt(lg, rx + pw // 2, 188, "Avoid crushing white pith & cores", 27, la.INK_MUTED, True, "ma")
        p_pith = la.crop_pil("half_cut", pw, ph, 1.50 + 0.05 * u, 0.34, 0.38)
        la.frame_photo(layer, lg, p_pith, rx, py)
        la.txt(lg, rx + pw // 2, 574, "Pith & crushed cores release bitter tannins", 21, la.INK, True, "ma")
        la.txt(lg, rx + pw // 2, 604, "High-speed blenders turn juice harshly astringent", 18, la.INK_MUTED, False, "ma")
        im = Image.blend(im, layer, a2)
        g = ImageDraw.Draw(im)

    la.txt(g, 74, 658, "Source: UC Master Food Preserver Program  /  Photos: Wolfgang Sauber & Imaadwhd (CC BY-SA 3.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 13. lc_reduce_anim (11:18 - 11:34) — Hybrid: Real ruby juice -> falling 4:1 evaporation gauge -> Real glossy molasses
# ---------------------------------------------------------------------------
def card_reduce_anim_v3(u: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 4", "Slow reduction to pomegranate molasses")
    prog = la.ease(u)

    # Left framed real photo: fresh backlit ruby juice (4 cups)
    pw, ph = 330, 326
    py = 204
    p_start = la.crop_pil("juice_backlit", pw, ph, 1.08 + 0.04 * u, 0.50, 0.50)
    la.frame_photo(im, g, p_start, 72, py)
    la.txt(g, 72 + pw // 2, py + ph + 20, "Start: ~4 cups juice", 23, la.RED, True, "ma")
    la.txt(g, 72 + pw // 2, py + ph + 50, "Strained fresh ruby juice", 18, la.INK_MUTED, False, "ma")

    # Center: Clean falling liquid level evaporation gauge (4 cups -> ~1 cup)
    gx0, gx1 = 508, 772
    gy_top, gy_bot = 236, 496
    y_liq = round(260 + 178 * prog)
    g.rounded_rectangle((gx0 - 10, gy_top - 6, gx1 + 10, gy_bot + 16), 24, fill="#9e9991", outline="#7d7870", width=2)
    g.rectangle((gx0, gy_top, gx1, gy_bot), fill="#ebe5d6")
    liq_col = (round(186 - 92 * prog), round(30 - 12 * prog), round(52 - 18 * prog))
    g.rectangle((gx0, y_liq, gx1, gy_bot), fill=liq_col)
    g.line((gx0 + 10, y_liq + 5, gx1 - 10, y_liq + 5), fill=(round(224 - 72 * prog), round(84 - 38 * prog), round(92 - 38 * prog)), width=3)

    # Gentle rising vapor wisps
    for j in range(4):
        sx = gx0 + 34 + j * 62
        t = (u * 1.8 + j * 0.27) % 1.0
        col = tuple(int(a + (b - a) * t) for a, b in zip((138, 142, 134), la.PAPER))
        g.arc((sx + 10 * t, y_liq - 28 - 82 * t, sx + 38 + 10 * t, y_liq + 12 - 82 * t), 65, 188, fill=col, width=3)

    # Volume ticks cleanly beside gauge
    for lbl, yy, active in [("4 cups", 260, prog < 0.45), ("2 cups", 349, 0.35 <= prog <= 0.75), ("~1 cup", 438, prog > 0.65)]:
        g.line((gx0 - 22, yy, gx0 - 10, yy), fill=la.RED if active else la.GOLD, width=2)
        la.txt(g, gx0 - 28, yy, lbl, 18, la.RED if active else la.INK_MUTED, True, "rm")

    la.txt(g, (gx0 + gx1) // 2, py + ph + 20, "Gentle simmer", 23, la.INK, True, "ma")
    la.txt(g, (gx0 + gx1) // 2, py + ph + 50, "Water leaves as vapor", 18, la.INK_MUTED, False, "ma")

    # Right framed real photo: dark glossy pomegranate molasses on spoon
    rx = 878
    p_end = la.crop_pil("spoon", pw, ph, 1.18 + 0.04 * u, 0.54, 0.56)
    la.frame_photo(im, g, p_end, rx, py)
    la.txt(g, rx + pw // 2, py + ph + 20, "Finish: ~1 cup syrup", 23, la.RED, True, "ma")
    la.txt(g, rx + pw // 2, py + ph + 50, "Concentrated sugars & acid", 18, la.INK_MUTED, False, "ma")

    la.txt(g, 74, 652, "Typical ratio: roughly 4 cups fresh juice reduced gently to ~1 cup over 45–90 minutes (UC ANR)", 18, la.INK_MUTED, False)
    return la.wrap(im)

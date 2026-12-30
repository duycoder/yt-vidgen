"""LongCut-v7 visual & motion refinements:
1. Upgrades 00:42 opening map to rich Natural Earth II physical atlas (matching all other maps).
2. Upgrades 01:12 cargo card (removes sliding underlines; crisp speech-timed item reveals).
3. Fixes micro-shaking on macOS card animations via true floating-point sub-pixel cv2.warpAffine.
4. Speech-timed crisp whole-callout reveals (~0.25s fade of label + complete static line + dot
   together right when spoken — zero sliding/crawling lines!).
"""
import math
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import long_art as la
import long_art_v3 as v3
import long_art_v6 as v6
import long_maps_v5 as m5


def crisp_alpha(t_rel: float, trigger_s: float, fade_s: float = 0.28) -> float:
    """Crisp smooth opacity fade [0..1] starting at exact spoken time trigger_s."""
    v = max(0.0, min(1.0, (t_rel - trigger_s) / fade_s))
    return v * v * (3.0 - 2.0 * v)


def blend_callout(im: Image.Image, alpha: float, draw_fn):
    """Draw a complete callout (text + full static leader + dot) onto a layer and blend cleanly by alpha."""
    if alpha <= 0.01:
        return im
    if alpha >= 0.995:
        draw_fn(ImageDraw.Draw(im))
        return im
    layer = im.copy()
    draw_fn(ImageDraw.Draw(layer))
    return Image.blend(im, layer, alpha)


def paste_macos_subpixel(canvas_bgr: np.ndarray, card_rgba: Image.Image, x: int, y: int, prog: float):
    """True floating-point sub-pixel macOS card entrance via cv2.warpAffine (ZERO 1px shaking!)."""
    a = v6.ease_out_cubic(prog)
    if a <= 0.01:
        return canvas_bgr

    cw, ch = card_rgba.size
    pad = 26
    # Pre-compose card + soft ambient shadow onto a padded RGBA buffer once at exact native resolution
    buf = Image.new("RGBA", (cw + pad * 2, ch + pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(buf)
    sd.rounded_rectangle((pad, pad + 6, pad + cw, pad + ch + 6), 12, fill=(48, 44, 36, 48))
    buf = buf.filter(ImageFilter.GaussianBlur(9))
    buf.alpha_composite(card_rgba, (pad, pad))

    arr = np.asarray(buf, dtype=np.float32)  # RGBA
    bgr = arr[:, :, 2::-1]
    alp = (arr[:, :, 3:4] / 255.0) * a

    # Floating-point scale & vertical lift (zero integer rounding jitter!)
    if a >= 0.998:
        scale = 1.0
        lift = 0.0
    else:
        scale = 0.96 + 0.04 * a
        lift = 16.0 * (1.0 - a)

    cx = x + cw / 2.0
    cy = y + ch / 2.0
    # Map buffer center (pad + cw/2, pad + ch/2) -> (cx, cy + lift) at floating-point scale
    bx_c = pad + cw / 2.0
    by_c = pad + ch / 2.0
    tx = cx - bx_c * scale
    ty = (cy + lift) - by_c * scale
    M = np.float32([[scale, 0.0, tx], [0.0, scale, ty]])

    # Warp only into the full canvas using sub-pixel cubic interpolation
    wbgr = cv.warpAffine(bgr, M, (la.W, la.H), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_CONSTANT, borderValue=(0, 0, 0))
    walp = cv.warpAffine(alp, M, (la.W, la.H), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT, borderValue=0.0)
    if walp.ndim == 2:
        walp = walp[:, :, None]
    walp = np.clip(walp, 0.0, 1.0)

    out = canvas_bgr.astype(np.float32) * (1.0 - walp) + wbgr * walp
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# img1: 00:42 map — rich Natural Earth II physical atlas (matching all other maps!)
# ---------------------------------------------------------------------------
def mapshot_v7(u: float, t_rel: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 20.0, 42.0, 22.5, 41.5
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=5).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    m5.halo_txt(g, *P(26.2, 33.4), "MEDITERRANEAN  SEA", 18, (32, 82, 92), False, "mm", halo=(215, 232, 236), bold=True)
    m5.halo_txt(g, *P(27.5, 27.6), "E G Y P T", 18, (76, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(33.5, 39.1), "T Ü R K I Y E", 18, (76, 68, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(31.2, 28.9), "Nile River", 14, (44, 96, 118), True, "rm")
    m5.halo_txt(g, *P(33.0, 37.3), "Taurus Mts.", 14, (86, 74, 58), True, "mm")

    # Luxor appears immediately ("The vase comes from Egypt."); Uluburun on "coast of modern Turkey" (~5.0s)
    a_lux = crisp_alpha(t_rel, 0.2, 0.35)
    a_ulu = crisp_alpha(t_rel, 5.1, 0.35)
    m5.draw_pin(g, P(32.6, 25.74), "Luxor", "", a_lux, dx=18, dy=-14, col=la.RED)
    m5.draw_pin(g, P(29.69, 36.13), "Uluburun", "", a_ulu, dx=18, dy=8, col=la.RED)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img2: 01:12 cargo — NO sliding underlines! Clean speech-timed item reveals
# ---------------------------------------------------------------------------
def card_cargo_v7(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("ULUBURUN   /   PLANT REMAINS", "Food aboard the ship")
    la.frame_photo(im, g, la.crop_pil("macro", 600, 438, 1.0 + 0.12 * u, 0.52, 0.50), 596, 184)
    la.txt(g, 596, 642, "Modern pomegranate seeds", 21, la.INK_MUTED, False)

    # Exact spoken triggers inside cargo.wav ("Among the plant remains, archaeologists identified almonds [3.8s], figs [4.6s], and pieces of pomegranate, including the seeds [5.6s].")
    items = [
        ("Almonds", la.INK, 252, 3.3),
        ("Figs", la.INK, 344, 4.3),
        ("Pomegranate seeds", la.RED, 436, 5.2),
    ]
    for word, col, yy, trig in items:
        a = crisp_alpha(t_rel, trig, 0.26)
        im = blend_callout(im, a, lambda dg, w=word, c=col, y=yy: (
            dg.ellipse((80, y + 12, 92, y + 24), fill=c),
            la.txt(dg, 112, y, w, 34, c, True),
        ))
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img3: Sub-pixel shake-free macOS card scenes (lc_three_records, v4_j_etymology, lc_calyx_track, lc_cultivars_card)
# ---------------------------------------------------------------------------
def card_three_records_v7(t_rel: float) -> np.ndarray:
    im, g = la.base("ARCHAEOLOGY   /   EVIDENCE AND INTERPRETATION", "Three kinds of record")
    la.txt(g, 74, 656, "Each source answers a different question  /  Modern seeds pictured on right for reference", 18, la.INK_MUTED, False)
    canvas = la.wrap(im)
    # Timed to speech: "tomb catalogue" (~2.8s), "museum reconstruction" (~6.2s), "preserved seeds" (~10.0s)
    for idx, (x, trig) in enumerate([(72, 2.4), (464, 5.8), (856, 9.5)]):
        canvas = paste_macos_subpixel(canvas, v6._three_record_card(idx), x, 182, (t_rel - trig) / 0.45)
    return canvas


def card_etymology_v7(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("LANGUAGE   /   NAME AND HISTORY", "How the pomegranate got its name")
    v3.paste_circle(im, "opened_chambers", 318, 396, 376, 1.08 + 0.04 * u, 0.50, 0.50, border_col=(182, 166, 138))
    la.txt(g, 74, 656, "Botanical binomial formalized by Carl Linnaeus from classical Latin terms  /  Photo: Ivar Leidus (CC BY-SA 4.0)", 18, la.INK_MUTED, False)
    canvas = la.wrap(im)

    steps = [
        ("malum punicum", "Roman Latin:  “Punic (Carthaginian) apple”", "Named for the Phoenician & Carthaginian ports that traded it", 0.3),
        ("granatum", "Latin:  “many-seeded”", "Describing the hundreds of ruby seed beads packed inside", 2.0),
        ("Punica granatum", "Modern botanical name", "Echoed in English “pomegranate” and Spanish “granada”", 6.2),
    ]
    rx, cw, ch = 562, 644, 122
    for idx, (term, trans, detail, trig) in enumerate(steps):
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        cg = ImageDraw.Draw(card)
        cg.rounded_rectangle((0, 0, cw - 1, ch - 1), 12, fill=la.PAPER_DARK + (255,), outline=(208, 196, 174, 255), width=2)
        la.txt(cg, 26, 14, term, 31, la.RED if idx != 1 else la.INK, True)
        la.txt(cg, 26, 56, trans, 21, la.INK, False)
        la.txt(cg, 26, 86, detail, 17, la.INK_MUTED, False)
        canvas = paste_macos_subpixel(canvas, card, rx, 192 + idx * 142, (t_rel - trig) / 0.45)
    return canvas


def card_calyx_track_v7(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   PERSISTENT CALYX", "One structure across the season")
    la.txt(g, 74, 178, "The persistent calyx stays anchored at the apex through every stage", 22, la.RED, True)
    la.txt(g, 74, 652, "Different specimens illustrate the stages  /  Only pollinated bisexual flowers complete this transition", 18, la.INK_MUTED, False)
    canvas = la.wrap(im)

    pw, ph, py = 262, 342, 228
    xs = [72, 364, 656, 948]
    # Speech triggers: "tight bud" (~2.0s), "open flower" (~3.2s), "early fruit set" (~4.6s), "autumn harvest" (~6.2s)
    specs = [
        ("flower_buds", 1.55, 0.56, 0.47, "1. Closed bud", 1.4),
        ("flower", 1.38, 0.52, 0.48, "2. Open flower", 2.8),
        ("fruit_setting", 1.25, 0.50, 0.48, "3. Young fruit", 4.2),
        ("whole", 1.48, 0.70, 0.42, "4. Mature fruit", 5.8),
    ]
    for idx, (pkey, z, fx, fy, lbl, trig) in enumerate(specs):
        card = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        cg = ImageDraw.Draw(card)
        cg.rounded_rectangle((0, 0, pw - 1, ph - 1), 10, fill=la.PAPER_DARK + (255,), outline=(208, 196, 174, 255), width=2)
        pic = la.crop_pil(pkey, pw - 20, 272, z + 0.03 * u, fx, fy).convert("RGBA")
        card.paste(pic, (10, 10))
        la.txt(cg, pw // 2, 298, lbl, 23, la.RED if idx == 3 else la.INK, True, "ma")
        canvas = paste_macos_subpixel(canvas, card, xs[idx], py, (t_rel - trig) / 0.42)
    return canvas


def card_cultivars_v7(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("CULTIVARS   /   DOCUMENTED VARIETIES", "Three contrasting pomegranates")
    la.txt(g, 74, 656, "Documented cultivar traits (UC Davis & Horticulturae)  /  Flags indicate country of cultivar origin", 17, la.INK_MUTED, False)
    canvas = la.wrap(im)

    # Speech triggers: "California's Wonderful" (~4.2s), "Spain's Mollar de Elche" (~9.2s), "Parfianka, bred in Turkmenistan" (~13.2s)
    # Show Card 1 right away (or briskly on intro) so the screen never looks empty, then snap 2 & 3 on cue!
    cards = [
        (72, "Wonderful", "United States  •  California", "us", "whole", 1.52, 0.70, 0.45,
         [("Skin", "Deep crimson red"), ("Flavor", "Crisp, tart-sweet"), ("Seeds", "Firmer woody core")], 0.6),
        (464, "Mollar de Elche", "Spain  •  DOP Elche", "es", "mollar_elche", 1.55, 0.62, 0.66,
         [("Skin", "Pale cream to blush"), ("Flavor", "Very sweet, low acid"), ("Seeds", "Exceptionally soft")], 4.8),
        (856, "Parfianka", "Turkmenistan", "tm", "three_ruby", 1.55, 0.50, 0.34,
         [("Skin", "Bright ruby red"), ("Flavor", "Balanced sweet-tart"), ("Seeds", "Moderately soft")], 9.2),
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

        canvas = paste_macos_subpixel(canvas, card, x, 180, (t_rel - trig) / 0.42)
    return canvas


# ---------------------------------------------------------------------------
# img4: Speech-timed whole-callout reveals (ZERO sliding lines — complete callout fades in briskly on spoken cue!)
# ---------------------------------------------------------------------------
def card_calyx_parts_v7(t_rel: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   THE FLOWER", "Petals, sepals, and calyx")
    px, py = 496, 174
    la.frame_photo(im, g, la.crop_pil("flower", 716, 444, 1.32, 0.50, 0.49), px, py)
    la.txt(g, 74, 656, "Punica granatum  /  Photo: Steffen Bauer SaatPilot (CC BY 4.0)", 18, la.INK_MUTED, False)

    # Narration: "thin crinkled orange-red petals [2.6s] unfold from a thick, leathery red cup [4.8s] ending in five to eight pointed tips called sepals [7.4s]."
    im = blend_callout(im, crisp_alpha(t_rel, 2.2), lambda dg: v6.static_leader(dg, 74, 360, "Petals", px + 342, size=27, color=la.INK, sub="Thin crinkled tissue; drops later"))
    im = blend_callout(im, crisp_alpha(t_rel, 4.5), lambda dg: v6.static_leader(dg, 74, 282, "Calyx cup", px + 245, size=27, color=la.RED, sub="Thick, leathery outer tube"))
    im = blend_callout(im, crisp_alpha(t_rel, 7.2), lambda dg: v6.static_leader(dg, 74, 438, "Pointed sepals", px + 392, size=27, color=la.RED, sub="5 to 8 stiff tips form the crown"))
    return la.wrap(im)


def card_flower_types_v7(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   FLOWER MORPHOLOGY", "Two flower types on one tree")
    g.line((640, 186, 640, 608), fill=(214, 204, 182), width=2)

    lx, ly, pw, ph = 248, 188, 356, 350
    la.frame_photo(im, g, la.crop_pil("male_flower", pw, ph, 1.38 + 0.04 * u, 0.48, 0.47), lx, ly)
    rx, ry = 856, 188
    la.frame_photo(im, g, la.crop_pil("vase_flower_pair", pw, ph, 1.72 + 0.04 * u, 0.34, 0.47), rx, ry)
    la.txt(g, 74, 658, "Real Punica granatum blossoms  /  Photos: Σ64 (CC BY 3.0) & H. Zell (CC BY-SA 3.0)", 18, la.INK_MUTED, False)

    # Narration: "Narrow, bell-shaped male flowers [3.4s] shed pollen [5.2s]... Only fuller, vase-shaped bisexual flowers [8.5s] carry a swollen ovary [10.8s]"
    im = blend_callout(im, crisp_alpha(t_rel, 3.0), lambda dg: (
        la.txt(dg, lx + pw // 2, 558, "Bell-shaped  (male)", 27, la.INK, True, "ma"),
        la.txt(dg, lx + pw // 2, 594, "Sheds pollen, then drops off the tree", 19, la.INK_MUTED, False, "ma"),
        v6.static_leader(dg, 70, 424, "Narrow base", lx + 165, size=23, color=la.INK),
    ))
    im = blend_callout(im, crisp_alpha(t_rel, 5.0), lambda dg: v6.static_leader(dg, 70, 314, "Pollen anthers", lx + 178, size=22, color=la.INK_MUTED))

    im = blend_callout(im, crisp_alpha(t_rel, 8.2), lambda dg: (
        la.txt(dg, rx + pw // 2, 558, "Vase-shaped  (bisexual)", 27, la.RED, True, "ma"),
        la.txt(dg, rx + pw // 2, 594, "Pollinated ovary swells into fruit", 19, la.INK_MUTED, False, "ma"),
        v6.static_leader(dg, 666, 444, "Flared sepals", rx + 165, size=22, color=la.INK),
    ))
    im = blend_callout(im, crisp_alpha(t_rel, 10.4), lambda dg: v6.static_leader(dg, 666, 304, "Swollen ovary", rx + 175, size=23, color=la.RED))
    return la.wrap(im)


def card_chambers_diagram_v7(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   INTERNAL ARCHITECTURE", "Chambers and offset tiers")
    pw, ph, py, lx, rx = 356, 366, 186, 248, 674
    la.frame_photo(im, g, la.crop_pil("opened_chambers", pw, ph, 1.06 + 0.04 * u, 0.50, 0.50), lx, py)
    la.frame_photo(im, g, la.crop_pil("two_tier_split", pw, ph, 1.24 + 0.04 * u, 0.53, 0.48), rx, py)
    la.txt(g, lx + pw // 2, 574, "Horizontal cross-section", 25, la.INK, True, "ma")
    la.txt(g, rx + pw // 2, 574, "Vertical split  (two offset tiers)", 25, la.INK, True, "ma")
    la.txt(g, 74, 656, "Botanically a balausta  /  Photos: Ivar Leidus (CC BY-SA 4.0) & T137 (CC BY-SA 3.0)", 18, la.INK_MUTED, False)

    # Narration: "In cross-section... circle [1.5s]... stacked in two offset tiers, an upper row [6.8s] and a lower row [8.0s]"
    im = blend_callout(im, crisp_alpha(t_rel, 1.2), lambda dg: v6.static_leader(dg, 70, 266, "Leathery rind", lx + 96, size=22, color=la.INK))
    im = blend_callout(im, crisp_alpha(t_rel, 2.8), lambda dg: v6.static_leader(dg, 70, 412, "Septa (walls)", lx + 148, size=22, color=la.RED))
    im = blend_callout(im, crisp_alpha(t_rel, 6.5), lambda dg: v6.static_leader(dg, 1068, 294, "Upper tier", rx + 225, size=22, color=la.RED, anchor="lm"))
    im = blend_callout(im, crisp_alpha(t_rel, 7.8), lambda dg: v6.static_leader(dg, 1068, 412, "Lower tier", rx + 215, size=22, color=la.INK, anchor="lm"))
    return la.wrap(im)


def card_seed_anatomy_v7(mode: str, u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   SEED ANATOMY", "A closer look at one bead")
    cx, cy, diam = 365, 392, 396
    z = (2.20 + 0.08 * u) if mode == "sarcotesta" else (2.30 + 0.08 * u)
    v3.paste_circle(im, "aril_macro", cx, cy, diam, z, 0.37, 0.48, border_col=(182, 166, 138))
    la.txt(g, 74, 656, "Real macro photograph of pomegranate beads (CC0)  /  Pale inner seed core visible beneath translucent sarcotesta", 18, la.INK_MUTED, False)

    if mode == "sarcotesta":
        # Narration: "translucent red flesh is a sarcotesta [2.6s], formed from the outer layer of the seed coat itself [5.2s]"
        im = blend_callout(im, crisp_alpha(t_rel, 2.2), lambda dg: v6.static_leader(
            dg, 636, 326, "Sarcotesta  (juicy outer coat)", 432, size=26, color=la.RED,
            sub="Translucent outer seed coat filled with juice & pigments",
        ))
        im = blend_callout(im, crisp_alpha(t_rel, 5.4), lambda dg: v6.static_leader(dg, 636, 408, "Inner seed coat", 374, size=24, color=la.INK_MUTED))
        im = blend_callout(im, crisp_alpha(t_rel, 6.8), lambda dg: v6.static_leader(dg, 636, 474, "Seed interior", 342, size=24, color=la.INK_MUTED))
    else:
        # Continuity from sarcotesta; highlight firm inner coat on cue [1.8s], seed interior on "living embryo" [5.8s]
        v6.static_leader(ImageDraw.Draw(im), 636, 326, "Sarcotesta  (juicy outer coat)", 432, size=24, color=la.INK_MUTED)
        im = blend_callout(im, crisp_alpha(t_rel, 1.4), lambda dg: v6.static_leader(
            dg, 636, 408, "Firm inner coat  (lignified)", 374, size=26, color=la.RED,
            sub="Pale woody layer visible inside the translucent coat",
        ))
        im = blend_callout(im, crisp_alpha(t_rel, 5.4), lambda dg: v6.static_leader(
            dg, 636, 494, "Seed interior  (embryo)", 342, size=26, color=la.INK,
            sub="Living core protected at the center",
        ))
    return la.wrap(im)


def card_score_crown_v7(t_rel: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 1", "Follow the natural ridges")
    cx, cy, diam = 355, 395, 384
    R = diam // 2 - 12
    v3.paste_circle(im, "endfruit", cx, cy, diam, 1.32, 0.43, 0.50, border_col=(182, 166, 138))

    angles = [-math.pi / 2 + k * math.pi / 3 for k in range(6)]
    for ang in angles:
        rx = round(cx + R * math.cos(ang))
        ry = round(cy + R * math.sin(ang))
        ix = round(cx + 58 * math.cos(ang))
        iy = round(cy + 58 * math.sin(ang))
        g.line((ix, iy, rx, ry), fill=(255, 240, 196), width=2)
        g.ellipse((rx - 7, ry - 7, rx + 7, ry + 7), fill=la.GOLD, outline=la.PAPER, width=2)

    rx_col = 626
    la.txt(g, rx_col, 208, "Read the outer shape first", 32, la.RED, True)
    la.txt(g, rx_col, 260, "Subtle ridges along the skin sit", 24, la.INK, False)
    la.txt(g, rx_col, 294, "directly above the pale inner walls.", 24, la.INK, False)
    la.txt(g, rx_col, 362, "Cutting between chambers keeps", 24, la.INK, False)
    la.txt(g, rx_col, 396, "the juicy seed coats intact.", 24, la.INK, False)
    la.txt(g, 74, 656, "Real pomegranate crown with scoring guides  /  Following natural chambers reduces juice spray", 18, la.INK_MUTED, False)

    # Narration: "those ridges line up directly over the pale internal membranes [6.2s]"
    dot_x = round(cx + R * math.cos(math.pi / 6))
    dot_y = round(cy + R * math.sin(math.pi / 6))
    im = blend_callout(im, crisp_alpha(t_rel, 5.8), lambda dg: v6.static_leader(dg, rx_col, dot_y, "Ridge aligns with membrane", dot_x, size=24, color=la.RED))
    return la.wrap(im)

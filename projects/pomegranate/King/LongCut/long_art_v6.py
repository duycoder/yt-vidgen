"""LongCut-v6 visual & motion refinements addressing all 13 user review notes:
- Removes all distracting sliding/crawling leader lines on post-opening cards (static crisp leaders).
- Removes redundant divider lines (Carter dims, Three records top bars, Etymology long lines).
- Adds sleek macOS-style card entrance (soft shadow + gentle scale/lift + crisp fade) on card grids.
- Fixes Silk Road map mystery midpoint dot (single continuous spline, zero unlabeled dots).
- Fixes Atlantic map fact-check (removes premature Florida / 1896 not spoken during that map scene).
- Replaces blurry tree photo in v4_j_bridge_botany with tack-sharp 3216x2864 young_fruit photo.
- Speeds up Cultivar card entrance & adds crisp public-domain US, Spain, and Turkmenistan flags.
"""
from functools import lru_cache
import math
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import long_art as la
import long_art_v3 as v3
import long_maps_v5 as m5

FLAGS_DIR = la.LONG_DIR / "flags"


def ease_out_cubic(z: float) -> float:
    v = max(0.0, min(1.0, float(z)))
    return 1.0 - (1.0 - v) ** 3


def static_leader(g, x_label, y, label, x_target, size=24, color=la.RED, anchor="lm", sub=None):
    """Crisp static horizontal gold leader with dot endpoint (zero sliding/crawling)."""
    la.txt(g, x_label, y, label, size, color, True, anchor)
    bbox = g.textbbox((x_label, y), label, font=la.font(size, True), anchor=anchor)
    start = (bbox[2] + 18) if x_target >= x_label else (bbox[0] - 18)
    g.line((start, y, x_target, y), fill=la.GOLD, width=2)
    g.ellipse((x_target - 5, y - 5, x_target + 5, y + 5), fill=la.GOLD, outline=la.PAPER, width=2)
    if sub:
        la.txt(g, x_label, y + 25, sub, 17, la.INK_MUTED, False, anchor)


def paste_macos_card(canvas: Image.Image, card_img: Image.Image, x: int, y: int, prog: float):
    """macOS-style smooth spring-lift + gentle scale (0.94 -> 1.0) + soft drop shadow + opacity fade."""
    a = ease_out_cubic(prog)
    if a <= 0.01:
        return
    cw, ch = card_img.size
    scale = 0.94 + 0.06 * a
    nw, nh = max(2, round(cw * scale)), max(2, round(ch * scale))
    scaled = card_img.resize((nw, nh), Image.Resampling.LANCZOS).convert("RGBA")
    lift = round(18 * (1.0 - a))
    px = x + (cw - nw) // 2
    py = y + (ch - nh) // 2 + lift

    # Soft macOS-style ambient drop shadow behind the rounded card
    pad = 24
    sh = Image.new("RGBA", (nw + pad * 2, nh + pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((pad, pad + 6, pad + nw, pad + nh + 6), 12, fill=(48, 44, 36, round(46 * a)))
    sh = sh.filter(ImageFilter.GaussianBlur(10))

    # Apply overall fade alpha cleanly
    if a < 0.995:
        r, g_, b, al = scaled.split()
        al = al.point(lambda p: round(p * a))
        scaled = Image.merge("RGBA", (r, g_, b, al))

    base_rgba = canvas.convert("RGBA")
    base_rgba.alpha_composite(sh, (px - pad, py - pad))
    base_rgba.alpha_composite(scaled, (px, py))
    canvas.paste(base_rgba.convert("RGB"))


@lru_cache(4)
def load_flag(code: str, h: int = 24) -> Image.Image:
    im = Image.open(FLAGS_DIR / f"{code}.png").convert("RGBA")
    w = max(1, round(im.width * h / im.height))
    im = im.resize((w, h), Image.Resampling.LANCZOS)
    # Crisp subtle 1px border so white flag stripes read cleanly on warm ivory
    out = Image.new("RGBA", (w + 2, h + 2), (186, 176, 156, 255))
    out.paste(im, (1, 1))
    return out


# ---------------------------------------------------------------------------
# img1: lc_carter_dims — remove redundant gold divider line & static clean brackets
# ---------------------------------------------------------------------------
def card_carter_dims_v6(u: float) -> np.ndarray:
    im, g = la.base("EGYPT   /   CARTER OBJECT 469", "Scale and dimensions")
    cx, cy, s = 895, 402, 1.02
    la.vessel(im, cx, cy, s, 1.0)

    la.txt(g, 74, 214, "Tutankhamun’s tomb  /  Annexe", 27, la.INK, True)
    la.txt(g, 74, 254, "Catalogued in the 1927–28 season", 20, la.INK_MUTED, False)

    rows = [
        ("Maximum height", "13.4 cm  (5.3 in)"),
        ("Bowl diameter", "10.8 cm  (4.3 in)"),
        ("Neck diameter", "4.9 cm  (1.9 in)"),
    ]
    for idx, (k, val) in enumerate(rows):
        yy = 324 + idx * 82
        la.txt(g, 74, yy, k, 20, la.INK_MUTED, False)
        la.txt(g, 74, yy + 28, val, 30, la.RED if idx < 2 else la.INK, True)

    # Clean static architectural dimension brackets (no crawling lines)
    top_y = round(cy - 215 * s)
    bot_y = round(cy + 186 * s)
    left_x = round(cx - 160 * s)
    right_x = round(cx + 160 * s)

    bx = right_x + 42
    g.line((bx, bot_y, bx, top_y), fill=la.GOLD, width=2)
    g.line((bx - 8, bot_y, bx + 8, bot_y), fill=la.GOLD, width=2)
    g.line((bx - 8, top_y, bx + 8, top_y), fill=la.GOLD, width=2)
    la.txt(g, bx + 16, (top_y + bot_y) // 2, "13.4 cm", 24, la.RED, True, "lm")

    by = bot_y + 28
    g.line((left_x, by, right_x, by), fill=la.GOLD, width=2)
    g.line((left_x, by - 7, left_x, by + 7), fill=la.GOLD, width=2)
    g.line((right_x, by - 7, right_x, by + 7), fill=la.GOLD, width=2)
    la.txt(g, (left_x + right_x) // 2, by + 18, "10.8 cm", 22, la.INK, True, "ma")

    la.txt(g, 74, 666, "Dimensions: Griffith Institute, University of Oxford  /  Drawing after H. Carter, vol. III, plate LXXIII A", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img2: lc_uluburun_depth — clean static wreck callout (no sliding line effect)
# ---------------------------------------------------------------------------
def card_uluburun_depth_v6(u: float) -> np.ndarray:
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

    # Static clean hull + callout (no sliding line animation)
    hull = [
        (x0 + 575, y0 + 266), (x0 + 660, y0 + 295), (x0 + 755, y0 + 325),
        (x0 + 772, y0 + 306), (x0 + 675, y0 + 272), (x0 + 595, y0 + 247),
    ]
    g.polygon(hull, fill=(116, 84, 54), outline=(76, 52, 32))
    for cx, cy in [(x0 + 635, y0 + 272), (x0 + 670, y0 + 284), (x0 + 708, y0 + 296)]:
        g.ellipse((cx - 8, cy - 5, cx + 8, cy + 5), fill=la.GOLD, outline=la.PAPER, width=1)

    lx, ly = 890, y0 + 178
    tx, ty = x0 + 688, y0 + 282
    la.txt(g, lx, ly - 16, "Main artifact deposit", 25, la.RED, True, "lm")
    la.txt(g, lx, ly + 18, "44 to 51 meters deep", 20, la.INK, False, "lm")
    la.txt(g, lx, ly + 46, "11 excavation seasons", 18, la.INK_MUTED, False, "lm")
    g.line((lx - 18, ly, tx, ly), fill=la.GOLD, width=2)
    g.line((tx, ly, tx, ty), fill=la.GOLD, width=2)
    g.ellipse((tx - 5, ty - 5, tx + 5, ty + 5), fill=la.GOLD, outline=la.PAPER, width=2)

    g.rectangle((x0, y0, x1, y1), outline=(170, 165, 148), width=2)
    la.txt(g, 74, 650, "Schematic depth profile off Uluburun near Kaş, southwestern Türkiye  /  INA excavation directed by Cemal Pulak", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img3: lc_three_records — NO top sliding lines; sleek macOS-style spring-lift on each big card
# ---------------------------------------------------------------------------
@lru_cache(3)
def _three_record_card(idx: int) -> Image.Image:
    cw, ch = 352, 434
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cg = ImageDraw.Draw(card)
    cg.rounded_rectangle((0, 0, cw - 1, ch - 1), 12, fill=la.PAPER_DARK + (255,), outline=(206, 194, 170, 255), width=2)

    specs = [
        ("1. Tomb catalogue", "Carter 469  •  Egypt", "Records shape, dimensions,", "and chased silverwork.", "Does not record contents."),
        ("2. Reconstruction", "Bodrum Museum  •  Türkiye", "Models cargo layout and", "hull stowage from survey", "measurements."),
        ("3. Plant remains", "Uluburun seabed sediment", "Preserved seeds and rind", "prove real pomegranates", "were physically aboard."),
    ]
    title, loc, l1, l2, l3 = specs[idx]
    if idx == 0:
        sub = Image.new("RGB", (312, 176), la.PAPER)
        la.vessel(sub, 156, 94, 0.37, 1.0)
    elif idx == 1:
        sub = la.crop_pil("boat", 312, 176, 1.06, 0.48, 0.56)
    else:
        sub = la.crop_pil("macro", 312, 176, 1.15, 0.52, 0.50)

    cg.rectangle((18, 20, 333, 199), outline=(205, 194, 170, 255), width=2)
    card.paste(sub.convert("RGBA"), (20, 22))

    la.txt(cg, 22, 220, title, 26, la.RED if idx == 2 else la.INK, True)
    la.txt(cg, 22, 256, loc, 18, la.INK_MUTED, False)
    la.txt(cg, 22, 304, l1, 21, la.INK, False)
    la.txt(cg, 22, 334, l2, 21, la.INK, False)
    la.txt(cg, 22, 364, l3, 21, la.RED if idx == 2 else la.INK, False)
    return card


def card_three_records_v6(u: float) -> np.ndarray:
    im, g = la.base("ARCHAEOLOGY   /   EVIDENCE AND INTERPRETATION", "Three kinds of record")
    for idx, (x, delay) in enumerate([(72, 0.00), (464, 0.16), (856, 0.32)]):
        paste_macos_card(im, _three_record_card(idx), x, 182, (u - delay) * 4.2)
    g = ImageDraw.Draw(im)
    la.txt(g, 74, 656, "Each source answers a different question  /  Modern seeds pictured on right for reference", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img4: v4_j_etymology — clean, balanced, centered composition; NO long sliding lines or dead right gap
# ---------------------------------------------------------------------------
def card_etymology_v6(u: float) -> np.ndarray:
    im, g = la.base("LANGUAGE   /   NAME AND HISTORY", "How the pomegranate got its name")
    v3.paste_circle(im, "opened_chambers", 318, 396, 376, 1.08 + 0.04 * u, 0.50, 0.50, border_col=(182, 166, 138))

    steps = [
        ("malum punicum", "Roman Latin:  “Punic (Carthaginian) apple”", "Named for the Phoenician & Carthaginian ports that traded it", 0.00),
        ("granatum", "Latin:  “many-seeded”", "Describing the hundreds of ruby seed beads packed inside", 0.16),
        ("Punica granatum", "Modern botanical name", "Echoed in English “pomegranate” and Spanish “granada”", 0.32),
    ]
    rx = 562
    cw, ch = 644, 122
    for idx, (term, trans, detail, delay) in enumerate(steps):
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        cg = ImageDraw.Draw(card)
        cg.rounded_rectangle((0, 0, cw - 1, ch - 1), 12, fill=la.PAPER_DARK + (255,), outline=(208, 196, 174, 255), width=2)
        la.txt(cg, 26, 14, term, 31, la.RED if idx != 1 else la.INK, True)
        la.txt(cg, 26, 56, trans, 21, la.INK, False)
        la.txt(cg, 26, 86, detail, 17, la.INK_MUTED, False)
        paste_macos_card(im, card, rx, 192 + idx * 142, (u - delay) * 4.5)

    g = ImageDraw.Draw(im)
    la.txt(g, 74, 656, "Botanical binomial formalized by Carl Linnaeus from classical Latin terms  /  Photo: Ivar Leidus (CC BY-SA 4.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img5: v4_j_silk_map — single continuous smooth spline (NO mystery unlabeled dot in Taklamakan!)
# ---------------------------------------------------------------------------
def _draw_polyline_progress(g, pts, progress: float, color=la.RED, width: int = 4, show_tip: bool = True):
    if progress <= 0.01 or len(pts) < 2:
        return
    # Resample smoothly along dense segments
    seg_lens = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    tot = sum(seg_lens)
    target = tot * min(1.0, progress)
    out = [pts[0]]
    acc = 0.0
    for i, sl in enumerate(seg_lens):
        if acc + sl <= target:
            out.append(pts[i + 1])
            acc += sl
        else:
            frac = (target - acc) / max(sl, 1e-6)
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * frac
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * frac
            out.append((round(x), round(y)))
            break
    if len(out) >= 2:
        g.line(out, fill=la.PAPER, width=width + 3, joint="curve")
        g.line(out, fill=color, width=width, joint="curve")
    if show_tip and progress < 0.98:
        tip = out[-1]
        g.ellipse((tip[0] - 6, tip[1] - 6, tip[0] + 6, tip[1] + 6), fill=color, outline=la.PAPER, width=2)


def _catmull_spline(ctrl, samples_per_seg: int = 24):
    """Generate smooth curve passing cleanly through every control point."""
    pts = []
    n = len(ctrl)
    for i in range(n - 1):
        p0 = ctrl[max(0, i - 1)]
        p1 = ctrl[i]
        p2 = ctrl[i + 1]
        p3 = ctrl[min(n - 1, i + 2)]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            pts.append((round(x), round(y)))
    pts.append(ctrl[-1])
    return pts


def map_silk_road_v6(u: float) -> np.ndarray:
    lon0, lon1, lat0, lat1 = 40.0, 122.0, 18.0, 50.0
    im = m5.render_atlas_bg(lon0, lon1, lat0, lat1, grid_step=15).copy()
    g = ImageDraw.Draw(im)
    P = lambda lo, la_: m5._proj(lo, la_, lon0, lon1, lat0, lat1)

    m5.halo_txt(g, *P(80.5, 25.0), "I N D I A", 17, (62, 74, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(105.0, 26.8), "C H I N A", 17, (62, 74, 56), False, "mm", bold=True)
    m5.halo_txt(g, *P(84.0, 30.8), "Himalayas & Tibetan Plateau", 14, (86, 72, 56), True, "mm")
    m5.halo_txt(g, *P(83.0, 38.6), "Taklamakan", 13, (108, 86, 58), True, "mm")
    m5.halo_txt(g, *P(77.5, 43.2), "Tian Shan Mts.", 13, (86, 72, 56), True, "lm")
    m5.halo_txt(g, *P(51.5, 42.0), "Caspian", 13, (40, 92, 114), True, "mm", halo=(215, 232, 236))

    p_parthia = P(54.0, 35.5)
    p_fergana = P(71.0, 40.5)
    p_tarim = P(86.0, 41.0)
    p_changan = P(108.9, 34.3)

    # Single continuous smooth spline from Parthia -> Oasis routes -> Chang'an (NO unlabeled midpoint dot!)
    curve = _catmull_spline([p_parthia, p_fergana, p_tarim, p_changan], 28)
    _draw_polyline_progress(g, curve, la.ease((u - 0.04) * 1.45), color=la.RED, width=4, show_tip=True)

    m5.draw_pin(g, p_parthia, "Parthia (Iran)", "Native region", la.ease(u * 4.5), dx=-14, dy=14, anchor="ra", col=la.GOLD)
    m5.draw_pin(g, p_fergana, "Oasis routes", "Central Asia", la.ease((u - 0.28) * 4.5), dx=0, dy=-64, anchor="ma", col=la.GOLD)
    m5.draw_pin(g, p_changan, "Chang’an (Xi’an)", "Han China • c. 2nd c. BCE", la.ease((u - 0.62) * 4.5), dx=-18, dy=16, anchor="ra", col=la.RED)
    if la.ease((u - 0.72) * 4.5) > 0.3:
        m5.halo_txt(g, p_changan[0] - 18, p_changan[1] + 64, "Early name: anshiliu (from Parthia)", 15, la.INK, False, "ra", bold=True)

    m5.draw_map_badge(g, 42, 568, 616, 686, "EASTWARD SPREAD   /   c. 2nd CENTURY BCE", "Across Central Asia to Han China", "Natural Earth 1:50m physical terrain, rivers & borders")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img6: v4_j_atlantic_map — fact-checked to exact voiceover (Spain -> Mexico 1500s -> California 1769; NO Florida!)
# ---------------------------------------------------------------------------
def map_atlantic_v6(u: float) -> np.ndarray:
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

    # Exact voiceover match: Spain -> Mexico (1500s) -> California mission orchards (1769)
    m5.draw_curved_arc(g, p_spain, p_mexico, la.ease((u - 0.05) * 2.2), bend=52, color=la.RED, width=4)
    m5.draw_curved_arc(g, p_mexico, p_calif, la.ease((u - 0.48) * 2.6), bend=-28, color=la.RED, width=4)

    m5.draw_pin(g, p_spain, "Spain", "Cuttings carried west", la.ease(u * 4.5), dx=-16, dy=-44, anchor="ra", col=la.GOLD)
    m5.draw_pin(g, p_mexico, "Mexico", "1500s", la.ease((u - 0.36) * 4.5), dx=20, dy=-34, anchor="la", col=la.RED)
    m5.draw_pin(g, p_calif, "California", "Mission orchards, 1769", la.ease((u - 0.62) * 4.5), dx=16, dy=-46, anchor="la", col=la.RED)

    m5.draw_map_badge(g, 42, 568, 616, 686, "ACROSS THE ATLANTIC   /   1500s–1769", "From Spanish ships to California", "Natural Earth 1:50m physical terrain, rivers & borders")
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img8: lc_calyx_parts — static crisp leaders (NO sliding/crawling lines!)
# ---------------------------------------------------------------------------
def card_calyx_parts_v6(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   THE FLOWER", "Petals, sepals, and calyx")
    pic = la.crop_pil("flower", 716, 444, 1.32, 0.50, 0.49)
    px, py = 496, 174
    la.frame_photo(im, g, pic, px, py)

    static_leader(g, 74, 282, "Calyx cup", px + 245, size=27, color=la.RED, sub="Thick, leathery outer tube")
    static_leader(g, 74, 360, "Petals", px + 342, size=27, color=la.INK, sub="Thin crinkled tissue; drops later")
    static_leader(g, 74, 438, "Pointed sepals", px + 392, size=27, color=la.RED, sub="5 to 8 stiff tips form the crown")

    la.txt(g, 74, 656, "Punica granatum  /  Photo: Steffen Bauer SaatPilot (CC BY 4.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img9: lc_flower_types — static crisp leaders (NO sliding/crawling lines!)
# ---------------------------------------------------------------------------
def card_flower_types_v6(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   FLOWER MORPHOLOGY", "Two flower types on one tree")
    g.line((640, 186, 640, 608), fill=(214, 204, 182), width=2)

    lx, ly, pw, ph = 248, 188, 356, 350
    la.frame_photo(im, g, la.crop_pil("male_flower", pw, ph, 1.38 + 0.04 * u, 0.48, 0.47), lx, ly)

    rx, ry = 856, 188
    la.frame_photo(im, g, la.crop_pil("vase_flower_pair", pw, ph, 1.72 + 0.04 * u, 0.34, 0.47), rx, ry)

    la.txt(g, lx + pw // 2, 558, "Bell-shaped  (male)", 27, la.INK, True, "ma")
    la.txt(g, lx + pw // 2, 594, "Sheds pollen, then drops off the tree", 19, la.INK_MUTED, False, "ma")
    static_leader(g, 70, 314, "Pollen anthers", lx + 178, size=22, color=la.INK_MUTED)
    static_leader(g, 70, 424, "Narrow base", lx + 165, size=23, color=la.INK)

    la.txt(g, rx + pw // 2, 558, "Vase-shaped  (bisexual)", 27, la.RED, True, "ma")
    la.txt(g, rx + pw // 2, 594, "Pollinated ovary swells into fruit", 19, la.INK_MUTED, False, "ma")
    static_leader(g, 666, 304, "Swollen ovary", rx + 175, size=23, color=la.RED)
    static_leader(g, 666, 444, "Flared sepals", rx + 165, size=22, color=la.INK)

    la.txt(g, 74, 658, "Real Punica granatum blossoms  /  Photos: Σ64 (CC BY 3.0) & H. Zell (CC BY-SA 3.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img10: lc_calyx_track — NO sliding horizontal bar! Clean macOS-style 4-stage photo cards
# ---------------------------------------------------------------------------
def card_calyx_track_v6(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   PERSISTENT CALYX", "One structure across the season")
    la.txt(g, 74, 178, "The persistent calyx stays anchored at the apex through every stage", 22, la.RED, True)

    pw, ph = 262, 342
    py = 228
    xs = [72, 364, 656, 948]
    specs = [
        ("flower_buds", 1.55, 0.56, 0.47, "1. Closed bud", 0.00),
        ("flower", 1.38, 0.52, 0.48, "2. Open flower", 0.12),
        ("fruit_setting", 1.25, 0.50, 0.48, "3. Young fruit", 0.24),
        ("whole", 1.48, 0.70, 0.42, "4. Mature fruit", 0.36),
    ]
    for idx, (pkey, z, fx, fy, lbl, delay) in enumerate(specs):
        card = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        cg = ImageDraw.Draw(card)
        cg.rounded_rectangle((0, 0, pw - 1, ph - 1), 10, fill=la.PAPER_DARK + (255,), outline=(208, 196, 174, 255), width=2)
        pic = la.crop_pil(pkey, pw - 20, 272, z + 0.03 * u, fx, fy).convert("RGBA")
        card.paste(pic, (10, 10))
        la.txt(cg, pw // 2, 298, lbl, 23, la.RED if idx == 3 else la.INK, True, "ma")
        paste_macos_card(im, card, xs[idx], py, (u - delay) * 4.5)

    g = ImageDraw.Draw(im)
    la.txt(g, 74, 652, "Different specimens illustrate the stages  /  Only pollinated bisexual flowers complete this transition", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img11: lc_chambers_diagram — static crisp leaders (NO sliding/crawling lines!)
# ---------------------------------------------------------------------------
def card_chambers_diagram_v6(u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   INTERNAL ARCHITECTURE", "Chambers and offset tiers")
    pw, ph = 356, 366
    py = 186
    lx, rx = 248, 674
    la.frame_photo(im, g, la.crop_pil("opened_chambers", pw, ph, 1.06 + 0.04 * u, 0.50, 0.50), lx, py)
    la.frame_photo(im, g, la.crop_pil("two_tier_split", pw, ph, 1.24 + 0.04 * u, 0.53, 0.48), rx, py)

    la.txt(g, lx + pw // 2, 574, "Horizontal cross-section", 25, la.INK, True, "ma")
    la.txt(g, rx + pw // 2, 574, "Vertical split  (two offset tiers)", 25, la.INK, True, "ma")

    static_leader(g, 70, 266, "Leathery rind", lx + 96, size=22, color=la.INK)
    static_leader(g, 70, 412, "Septa (walls)", lx + 148, size=22, color=la.RED)
    static_leader(g, 1068, 294, "Upper tier", rx + 225, size=22, color=la.RED, anchor="lm")
    static_leader(g, 1068, 412, "Lower tier", rx + 215, size=22, color=la.INK, anchor="lm")

    la.txt(g, 74, 656, "Botanically a balausta  /  Photos: Ivar Leidus (CC BY-SA 4.0) & T137 (CC BY-SA 3.0)", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img12: lc_sarcotesta & lc_inner_coat — static crisp leaders (NO sliding/crawling lines!)
# ---------------------------------------------------------------------------
def card_seed_anatomy_v6(mode: str, u: float) -> np.ndarray:
    im, g = la.base("BOTANY   /   SEED ANATOMY", "A closer look at one bead")
    cx, cy, diam = 365, 392, 396
    z = (2.20 + 0.08 * u) if mode == "sarcotesta" else (2.30 + 0.08 * u)
    v3.paste_circle(im, "aril_macro", cx, cy, diam, z, 0.37, 0.48, border_col=(182, 166, 138))

    if mode == "sarcotesta":
        static_leader(g, 636, 326, "Sarcotesta  (juicy outer coat)", 432, size=26, color=la.RED,
                      sub="Translucent outer seed coat filled with juice & pigments")
        static_leader(g, 636, 408, "Inner seed coat", 374, size=24, color=la.INK_MUTED)
        static_leader(g, 636, 474, "Seed interior", 342, size=24, color=la.INK_MUTED)
    else:
        static_leader(g, 636, 326, "Sarcotesta  (juicy outer coat)", 432, size=24, color=la.INK_MUTED)
        static_leader(g, 636, 408, "Firm inner coat  (lignified)", 374, size=26, color=la.RED,
                      sub="Pale woody layer visible inside the translucent coat")
        static_leader(g, 636, 494, "Seed interior  (embryo)", 342, size=26, color=la.INK,
                      sub="Living core protected at the center")

    la.txt(g, 74, 656, "Real macro photograph of pomegranate beads (CC0)  /  Pale inner seed core visible beneath translucent sarcotesta", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# Proactive consistency: lc_score_crown — static leader (no crawling line!)
# ---------------------------------------------------------------------------
def card_score_crown_v6(u: float) -> np.ndarray:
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

    dot_x = round(cx + R * math.cos(math.pi / 6))
    dot_y = round(cy + R * math.sin(math.pi / 6))
    static_leader(g, rx_col, dot_y, "Ridge aligns with membrane", dot_x, size=24, color=la.RED)

    la.txt(g, 74, 656, "Real pomegranate crown with scoring guides  /  Following natural chambers reduces juice spray", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# img13: lc_cultivars_card — faster macOS-style spring-lift + crisp US, Spain, Turkmenistan flags!
# ---------------------------------------------------------------------------
def card_cultivars_v6(u: float) -> np.ndarray:
    im, g = la.base("CULTIVARS   /   DOCUMENTED VARIETIES", "Three contrasting pomegranates")
    cards = [
        (72, "Wonderful", "United States  •  California", "us", "whole", 1.52, 0.70, 0.45,
         [("Skin", "Deep crimson red"), ("Flavor", "Crisp, tart-sweet"), ("Seeds", "Firmer woody core")], 0.00),
        (464, "Mollar de Elche", "Spain  •  DOP Elche", "es", "mollar_elche", 1.55, 0.62, 0.66,
         [("Skin", "Pale cream to blush"), ("Flavor", "Very sweet, low acid"), ("Seeds", "Exceptionally soft")], 0.10),
        (856, "Parfianka", "Turkmenistan", "tm", "three_ruby", 1.55, 0.50, 0.34,
         [("Skin", "Bright ruby red"), ("Flavor", "Balanced sweet-tart"), ("Seeds", "Moderately soft")], 0.20),
    ]
    cw, ch = 352, 436
    for x, name, origin, flag_code, pkey, z, fx, fy, rows, delay in cards:
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        cg = ImageDraw.Draw(card)
        cg.rounded_rectangle((0, 0, cw - 1, ch - 1), 12, fill=la.PAPER_DARK + (255,), outline=(208, 196, 174, 255), width=2)

        cx = cw // 2
        circ = v3.circle_photo(pkey, 142, z + 0.03 * u, fx, fy, border_col=(182, 168, 140))
        card.paste(circ, (cx - 71, 20), circ)

        la.txt(cg, cx, 176, name, 29, la.RED, True, "ma")

        # Country flag + origin neatly centered side-by-side!
        flag = load_flag(flag_code, h=22)
        fnt = la.font(17, False)
        tw = cg.textbbox((0, 0), origin, font=fnt)[2]
        total_w = flag.width + 10 + tw
        sx = cx - total_w // 2
        card.paste(flag, (sx, 214), flag)
        la.txt(cg, sx + flag.width + 10, 225, origin, 17, la.INK_MUTED, False, "lm")

        for j, (k, v) in enumerate(rows):
            yy = 270 + j * 48
            la.txt(cg, 28, yy, k, 18, la.INK_MUTED, False)
            la.txt(cg, 114, yy - 2, v, 21, la.INK, True)

        # Snappy macOS-style spring-lift (completes quickly!)
        paste_macos_card(im, card, x, 180, (u - delay) * 6.0)

    g = ImageDraw.Draw(im)
    la.txt(g, 74, 656, "Documented cultivar traits (UC Davis & Horticulturae)  /  Flags indicate country of cultivar origin", 17, la.INK_MUTED, False)
    return la.wrap(im)

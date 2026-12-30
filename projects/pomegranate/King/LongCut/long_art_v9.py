"""LongCut-v9 (Director's Cut) visual refinements:
1. Minimalist museum-style Act Title Slates (Acts I, II, III) for calm 2.8s breathing beats —
   same warm paper/serif palette, tiny 4x-supersampled crowned pomegranate emblem, zero sliding lines.
2. Upgraded tactile kitchen cards:
   - lc_score_cuts: crisp speech-timed step-2 fade (no pop-in), clean layout without redundant divider bar.
   - lc_pry_open: cleaner editorial spacing without heavy divider bar, smooth outward visual cue.
   - lc_water_demo: smooth sub-pixel cv2.warpAffine sinking ruby arils & floating pith flakes,
     gentle animated water surface wave, subtle underwater light caustics, and tiny rising air bubbles!
   - lc_reduce_anim: subtle animated simmering bubbles inside the crimson-to-mahogany liquid column
     plus smooth translucent drifting vapor wisps.
"""
from functools import lru_cache
import math

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import long_art as la
import long_art_v3 as v3
import long_art_v7 as v7
import long_art_v8 as v8


# ---------------------------------------------------------------------------
# 1. Minimalist Museum Act Title Slates (calm 2.8s breathing beats)
# ---------------------------------------------------------------------------
@lru_cache(4)
def _act_emblem(size: int = 56) -> Image.Image:
    """4x-supersampled minimalist crimson crowned pomegranate emblem for act slates."""
    S = 4
    w = size * S
    im = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    v8._mini_pomegranate(d, w // 2, round(w * 0.57), round(w * 0.27), S)
    return im.resize((size, size), Image.Resampling.LANCZOS)


@lru_cache(8)
def _act_slate_static(kicker: str, title: str, subtitle: str) -> Image.Image:
    im = Image.new("RGB", (la.W, la.H), la.PAPER)
    # Subtle warm paper border frame (very understated, museum print feel)
    g = ImageDraw.Draw(im)
    g.rectangle((48, 42, la.W - 48, la.H - 42), outline=(222, 212, 192), width=1)

    emb = _act_emblem(54)
    rgba = im.convert("RGBA")
    rgba.alpha_composite(emb, (la.W // 2 - emb.width // 2, 210))
    im = rgba.convert("RGB")
    g = ImageDraw.Draw(im)

    la.txt(g, la.W // 2, 294, kicker, 20, la.RED, False, "ma")
    la.txt(g, la.W // 2, 344, title, 54, la.INK, True, "ma")
    la.txt(g, la.W // 2, 428, subtitle, 23, la.INK_MUTED, False, "ma")
    return im


def card_act_slate_v9(kicker: str, title: str, subtitle: str, t_rel: float, dur: float = 2.8) -> np.ndarray:
    """Render minimalist act slate with subtle warm breathing fade-in/out."""
    bg = Image.new("RGB", (la.W, la.H), la.PAPER)
    fg = _act_slate_static(kicker, title, subtitle)
    a_in = la.ease((t_rel - 0.15) / 0.55)
    a_out = la.ease((dur - t_rel - 0.15) / 0.55)
    alpha = min(a_in, a_out)
    out = Image.blend(bg, fg, alpha)
    return la.wrap(out)


# ---------------------------------------------------------------------------
# 2. Sub-pixel RGBA sprite helper (zero 1px integer jitter)
# ---------------------------------------------------------------------------
def _paste_rgba_subpixel(canvas_bgr: np.ndarray, sprite: Image.Image, cx: float, cy: float,
                         angle_deg: float = 0.0, alpha_scale: float = 1.0) -> np.ndarray:
    if alpha_scale <= 0.01:
        return canvas_bgr
    arr = np.asarray(sprite, dtype=np.float32)
    bgr = arr[:, :, 2::-1]
    alp = (arr[:, :, 3:4] / 255.0) * alpha_scale
    sw, sh = sprite.size
    M = cv.getRotationMatrix2D((sw / 2.0, sh / 2.0), angle_deg, 1.0)
    M[0, 2] += cx - sw / 2.0
    M[1, 2] += cy - sh / 2.0
    wbgr = cv.warpAffine(bgr, M, (la.W, la.H), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_CONSTANT, borderValue=(0, 0, 0))
    walp = cv.warpAffine(alp, M, (la.W, la.H), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT, borderValue=0.0)
    if walp.ndim == 2:
        walp = walp[:, :, None]
    return np.clip(canvas_bgr.astype(np.float32) * (1.0 - walp) + wbgr * walp, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# 3. lc_score_cuts_v9 — Crisp speech-timed reveals, clean layout (no divider bars)
# ---------------------------------------------------------------------------
def card_score_cuts_v9(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 1", "Shallow cuts along the walls")
    cx, cy, diam = 355, 395, 384
    R = diam // 2 - 12
    v3.paste_circle(im, "endfruit", cx, cy, diam, 1.32, 0.43, 0.50, border_col=(182, 166, 138))

    angles = [-math.pi / 2 + k * math.pi / 3 for k in range(6)]
    # 1. Animated dashed circle cut around the crown (during first sentence)
    ring_a = la.ease((t_rel - 0.6) / 2.8)
    n_segs = round(24 * ring_a)
    for s in range(0, n_segs, 2):
        a0 = -math.pi / 2 + (s / 24.0) * 2 * math.pi
        a1 = -math.pi / 2 + ((s + 1.2) / 24.0) * 2 * math.pi
        g.line((cx + 66 * math.cos(a0), cy + 66 * math.sin(a0), cx + 66 * math.cos(a1), cy + 66 * math.sin(a1)), fill=(255, 246, 212), width=4)

    # 2. Animated shallow cut lines radiating outward along ridges ("Then guide a small knife lightly down each outer ridge")
    cut_a = la.ease((t_rel - 4.4) / 3.2)
    if cut_a > 0.02:
        for ang in angles:
            sx, sy = cx + 70 * math.cos(ang), cy + 70 * math.sin(ang)
            ex, ey = cx + R * math.cos(ang), cy + R * math.sin(ang)
            g.line((sx, sy, sx + (ex - sx) * cut_a, sy + (ey - sy) * cut_a), fill=(255, 246, 212), width=4)

    rx_col = 626
    la.txt(g, rx_col, 216, "1. Cut a shallow circle around the crown", 26, la.RED, True)
    la.txt(g, rx_col, 252, "Lift the cap off to reveal the pale white walls.", 21, la.INK_MUTED, False)

    # Speech-timed crisp reveal for Step 2 (no sudden pop-in, no divider line)
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 4.2, 0.28), lambda dg: (
        la.txt(dg, rx_col, 326, "2. Score lightly down each ridge", 26, la.RED, True),
        la.txt(dg, rx_col, 362, "Slice only through the leathery outer rind—", 21, la.INK, False),
        la.txt(dg, rx_col, 392, "just deep enough to reach the white pith.", 21, la.INK, False),
    ))

    # Real photographic rind-edge macro inset (timed cleanly with "without slicing into the beads beneath")
    a_box = v7.crisp_alpha(t_rel, 7.6, 0.30)
    if a_box > 0.01:
        layer = im.copy()
        lg = ImageDraw.Draw(layer)
        lg.rounded_rectangle((rx_col, 456, rx_col + 550, 574), 10, fill=la.PAPER_DARK, outline=(205, 194, 170), width=2)
        edge_crop = la.crop_pil("inside", 148, 94, 2.8, 0.27, 0.64)
        la.frame_photo(layer, lg, edge_crop, rx_col + 16, 468)
        la.txt(lg, rx_col + 184, 484, "Stop at the pale pith layer", 23, la.INK, True)
        la.txt(lg, rx_col + 184, 518, "Avoid slicing deep into the ruby beads", 18, la.INK_MUTED, False)
        im = Image.blend(im, layer, a_box)

    la.txt(ImageDraw.Draw(im), 74, 656, "Real pomegranate crown with scoring guides  /  Following natural chambers reduces juice spray", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 4. lc_pry_open_v9 — Clean spacing (no divider bar) + smooth outward cue
# ---------------------------------------------------------------------------
def card_pry_open_v9(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 2", "Pry open along the walls")

    px, py, pw, ph = 74, 186, 560, 420
    pic = la.crop_pil("mollar_elche", pw, ph, 2.55 + 0.10 * u, 0.38, 0.67)
    la.frame_photo(im, g, pic, px, py)

    shift = 16.0 * la.ease(u * 1.4)
    cx, cy = px + pw // 2, py + ph // 2
    for ang in (-2.4, -0.65, 0.55, 2.35):
        x0 = cx + (108 + shift) * math.cos(ang)
        y0 = cy + (84 + shift) * math.sin(ang)
        x1 = cx + (150 + shift) * math.cos(ang)
        y1 = cy + (116 + shift) * math.sin(ang)
        g.line((x0, y0, x1, y1), fill=(255, 244, 206), width=3)
        g.ellipse((x1 - 5, y1 - 5, x1 + 5, y1 + 5), fill=la.GOLD, outline=la.PAPER, width=2)

    rx = 690
    la.txt(g, rx, 232, "Open like a flower", 34, la.RED, True)
    la.txt(g, rx, 290, "Press both thumbs into the open", 24, la.INK, False)
    la.txt(g, rx, 324, "center and pull the scored sections", 24, la.INK, False)
    la.txt(g, rx, 358, "gently outward.", 24, la.INK, False)

    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 3.6, 0.28), lambda dg: (
        la.txt(dg, rx, 434, "The fruit separates cleanly along", 24, la.INK, False),
        la.txt(dg, rx, 468, "its papery membranes, keeping", 24, la.INK, False),
        la.txt(dg, rx, 502, "the juice inside each bead.", 24, la.RED, True),
    ))

    la.txt(ImageDraw.Draw(im), 74, 656, "Real opened fruit wedges  /  Method based on University of Illinois Extension kitchen guide", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 5. lc_water_demo_v9 — Fluid animated water wave, rising air bubbles, sub-pixel arils & pith!
# ---------------------------------------------------------------------------
def card_water_demo_v9(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 3", "Water separates the loose pieces")

    # Glass bowl silhouette with subtle animated water meniscus ripple
    g.pieslice((249, -51, 1031, 592), 0, 180, fill="#c4e0de", outline="#578a89", width=4)

    # Gentle animated underwater refraction bands (very soft & calm)
    ov = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for k in range(3):
        yy = 315 + k * 72 + round(6 * math.sin(t_rel * 0.9 + k * 1.4))
        w_band = 300 - k * 56
        od.ellipse((640 - w_band, yy - 12, 640 + w_band, yy + 12), fill=(255, 255, 255, 34 - k * 8))
    # Subtle animated meniscus wave along y=270
    wave_pts = []
    for x in range(252, 1030, 12):
        wy = 270.0 + 3.2 * math.sin((x - 252) * 0.018 - t_rel * 2.1) + 1.4 * math.cos((x - 252) * 0.032 + t_rel * 1.3)
        wave_pts.append((x, wy))
    od.line(wave_pts, fill=(84, 140, 146, 220), width=3)

    # Tiny rising micro-bubbles lifting off the porous pith pieces
    for b in range(10):
        bt = (t_rel * 0.34 + b * 0.19) % 1.0
        bx = 415 + (b * 49) % 440 + 5.0 * math.sin(bt * 6.0 + b)
        by = 390 - bt * 118
        if by > 274:
            br = 2.2 + (b % 3) * 0.8
            alpha_b = round(140 * math.sin(bt * math.pi))
            od.ellipse((bx - br, by - br, bx + br, by + br), outline=(255, 255, 255, alpha_b), width=1)

    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

    # Speech-timed crisp text cues ("The pale spongy pith..." ~2.4s, "while the dense, juice-filled seeds sink..." ~7.2s)
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 2.2, 0.28), lambda dg: (
        la.txt(dg, 52, 210, "Pith floats", 28, la.INK, True),
        la.txt(dg, 52, 246, "Traps tiny air pockets", 17, la.INK_MUTED, False),
    ))
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 6.8, 0.28), lambda dg: (
        la.txt(dg, 920, 520, "Seeds sink", 28, la.RED, True),
        la.txt(dg, 920, 556, "Dense, juice-filled coats", 19, la.INK_MUTED, False),
    ))
    la.txt(ImageDraw.Draw(im), 74, 656, "Skim floating pith from the surface, then drain the sunken seeds through a fine sieve", 18, la.INK_MUTED, False)

    # Sub-pixel smooth floating-point sprite motion (zero integer jitter!)
    canvas = la.wrap(im)
    aril_base = v3._aril_sprite()
    pith_base = v3._pith_sprite()

    for j in range(18):
        p = la.ease(u * 1.65 - j * 0.018)
        x = 405.0 + (j * 89) % 456 + 4.0 * math.sin(p * 4.0 + j)
        y = 295.0 + (j % 3) * 50.0 + (266.0 - ((x - 640.0) / 25.0) ** 2 - (j % 3) * 49.0 - (j % 4) * 19.0) * p
        ang = (j * 37 + p * 22.0) % 360
        canvas = _paste_rgba_subpixel(canvas, aril_base, x, y, angle_deg=ang)

    for j in range(5):
        p = la.ease(u * 1.8 - j * 0.1)
        x = 425.0 + 89.0 * j + 3.0 * math.sin(t_rel * 1.4 + j)
        y = 402.0 - 131.0 * p + 2.2 * math.sin(t_rel * 2.1 + j) * p
        ang = (j * 29 - 20 + 6.0 * math.sin(t_rel * 1.2 + j))
        canvas = _paste_rgba_subpixel(canvas, pith_base, x, y, angle_deg=ang)

    return canvas


# ---------------------------------------------------------------------------
# 6. lc_reduce_anim_v9 — Gentle animated simmer bubbles & translucent drifting vapor
# ---------------------------------------------------------------------------
def card_reduce_anim_v9(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("KITCHEN   /   STEP 4", "Slow reduction to pomegranate molasses")
    prog = la.ease(u)

    pw, ph = 330, 326
    py = 204
    p_start = la.crop_pil("juice_backlit", pw, ph, 1.08 + 0.04 * u, 0.50, 0.50)
    la.frame_photo(im, g, p_start, 72, py)
    la.txt(g, 72 + pw // 2, py + ph + 20, "Start: ~4 cups juice", 23, la.RED, True, "ma")
    la.txt(g, 72 + pw // 2, py + ph + 50, "Strained fresh ruby juice", 18, la.INK_MUTED, False, "ma")

    gx0, gx1 = 508, 772
    gy_top, gy_bot = 236, 496
    y_liq = 260.0 + 178.0 * prog
    g.rounded_rectangle((gx0 - 10, gy_top - 6, gx1 + 10, gy_bot + 16), 24, fill="#9e9991", outline="#7d7870", width=2)
    g.rectangle((gx0, gy_top, gx1, gy_bot), fill="#ebe5d6")
    liq_col = (round(186 - 92 * prog), round(30 - 12 * prog), round(52 - 18 * prog))
    g.rectangle((gx0, round(y_liq), gx1, gy_bot), fill=liq_col)

    # Gentle animated simmer bubbles inside liquid + soft translucent drifting vapor wisps
    ov = Image.new("RGBA", (la.W, la.H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    # Soft surface meniscus highlight
    men_col = (round(230 - 70 * prog), round(92 - 38 * prog), round(102 - 38 * prog), 210)
    pts = [(x, y_liq + 2.0 * math.sin((x - gx0) * 0.05 + t_rel * 3.2)) for x in range(gx0 + 4, gx1 - 2, 8)]
    od.line(pts, fill=men_col, width=3)

    # Quiet simmer micro-bubbles rising slowly to the surface
    liq_h = max(18.0, gy_bot - y_liq)
    for b in range(12):
        bt = (t_rel * 0.55 + b * 0.13) % 1.0
        bx = gx0 + 22 + ((b * 43) % (gx1 - gx0 - 44)) + 3.0 * math.sin(bt * 6.0 + b)
        by = gy_bot - 6 - bt * (liq_h - 10)
        br = 2.0 + (b % 3) * 1.1 * (0.7 + 0.5 * bt)
        al = round(105 * math.sin(bt * math.pi))
        od.ellipse((bx - br, by - br, bx + br, by + br), fill=(255, 196, 192, al // 2), outline=(255, 224, 218, al), width=1)

    # Soft translucent steam wisps drifting smoothly upward
    for j in range(5):
        st = (t_rel * 0.28 + j * 0.21) % 1.0
        sx = gx0 + 34 + j * 50 + 10.0 * math.sin(st * 4.2 + j)
        sy = y_liq - 14 - st * 105
        al = round(92 * math.sin(st * math.pi))
        od.arc((sx - 12, sy - 20, sx + 18, sy + 20), 75, 200, fill=(145, 148, 140, al), width=3)

    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    g = ImageDraw.Draw(im)

    for lbl, yy, active in [("4 cups", 260, prog < 0.45), ("2 cups", 349, 0.35 <= prog <= 0.75), ("~1 cup", 438, prog > 0.65)]:
        g.line((gx0 - 22, yy, gx0 - 10, yy), fill=la.RED if active else la.GOLD, width=2)
        la.txt(g, gx0 - 28, yy, lbl, 18, la.RED if active else la.INK_MUTED, True, "rm")

    la.txt(g, (gx0 + gx1) // 2, py + ph + 20, "Gentle simmer", 23, la.INK, True, "ma")
    la.txt(g, (gx0 + gx1) // 2, py + ph + 50, "Water leaves as vapor", 18, la.INK_MUTED, False, "ma")

    rx = 878
    p_end = la.crop_pil("spoon", pw, ph, 1.18 + 0.04 * u, 0.54, 0.56)
    la.frame_photo(im, g, p_end, rx, py)
    la.txt(g, rx + pw // 2, py + ph + 20, "Finish: ~1 cup syrup", 23, la.RED, True, "ma")
    la.txt(g, rx + pw // 2, py + ph + 50, "Concentrated sugars & acid", 18, la.INK_MUTED, False, "ma")

    la.txt(g, 74, 652, "Typical ratio: roughly 4 cups fresh juice reduced gently to ~1 cup over 45–90 minutes (UC ANR)", 18, la.INK_MUTED, False)
    return la.wrap(im)

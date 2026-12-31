"""LongCut-v12 photorealistic hammered-silver reconstruction across ALL 7 vessel scenes:
1. vase              (00:40) — Object 469
2. detail            (00:49) — Silverwork (Floral band & Crown speech-timed callouts)
3. pair              (01:41) — Two kinds of evidence (silver vessel vs. modern seeds)
4. lc_carter_dims    (01:56) — Scale and dimensions (13.4 cm x 10.8 cm x 4.9 cm)
5. lc_three_records  (02:48) — Three kinds of record (macOS sub-pixel spring-lift cards)
6. lc_triptych       (12:48) — One outline across three stages (flower · fruit · silver rim)
7. return            (13:09) — A familiar outline (finale side-by-side)
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import long_art as la
import long_art_v6 as v6
import long_art_v7 as v7

VESSEL_PNG = Path(__file__).resolve().parent / "photos" / "silver_vessel_469_recon.png"


@lru_cache(1)
def vessel_rgba_master() -> Image.Image:
    """High-resolution 1000x1100 RGBA museum-lit hammered-silver reconstruction of Carter 469."""
    return Image.open(VESSEL_PNG).convert("RGBA")


def paste_vessel_v12(im: Image.Image, cx: float, cy: float, s: float, alpha: float = 1.0) -> Image.Image:
    """Composite photorealistic hammered-silver reconstruction cleanly with alpha onto RGB PIL image."""
    if alpha <= 0.01:
        return im
    w, h = max(2, round(400 * s)), max(2, round(440 * s))
    art = vessel_rgba_master().resize((w, h), Image.Resampling.LANCZOS)
    if alpha < 0.995:
        a = art.getchannel("A").point(lambda v: round(v * alpha))
        art = art.copy()
        art.putalpha(a)
    ox = round(cx - 200 * s)
    oy = round(cy - 229 * s)
    rgba = im.convert("RGBA")
    rgba.alpha_composite(art, (ox, oy))
    return rgba.convert("RGB")


# ---------------------------------------------------------------------------
# 1. vase (00:40) — Object 469
# ---------------------------------------------------------------------------
def card_vase_v12(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("EGYPT    /    VALLEY OF THE KINGS", "Object 469")
    la.txt(g, 74, 251, "Tutankhamun’s tomb", 36)
    la.txt(g, 74, 314, "Annexe   /   1927–28 season", 26, la.INK, False)
    la.txt(g, 74, 407, "Silver vase in the form", 34, la.RED)
    la.txt(g, 74, 454, "of a pomegranate", 34, la.RED)
    la.txt(g, 74, 666, "Interpretive reconstruction   /   after H. Carter, vol. III, plate LXXIII A", 19, la.INK, False)
    # Dissolve smoothly in, then stay 100% rock-still (same fixed scale s=1.11 as 'detail'!)
    im = paste_vessel_v12(im, 901, 412, 1.11, alpha=la.ease((t_rel - 0.10) / 0.85))
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 2. detail (00:49) — Silverwork (rock-still vessel locked to exact same position/scale as 'vase'!)
# ---------------------------------------------------------------------------
def card_detail_v12(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("EGYPT    /    VALLEY OF THE KINGS", "Silverwork")
    la.txt(g, 74, 666, "Interpretive reconstruction   /   after H. Carter, vol. III, plate LXXIII A", 19, la.INK, False)
    im = paste_vessel_v12(im, 901, 412, 1.11, alpha=1.0)

    # Exact WAV cues: "band of flowers and olive leaves" (~1.8s), "curves out into a little crown" (~5.2s)
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 1.8, 0.22), lambda dg: v6.static_leader(dg, 74, 414, "Floral band", 798, size=32, color=la.RED))
    im = v7.blend_callout(im, v7.crisp_alpha(t_rel, 5.2, 0.22), lambda dg: v6.static_leader(dg, 74, 224, "Crown", 846, size=32, color=la.RED))
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 3. pair (01:41) — Two kinds of evidence (rock-still silver vessel!)
# ---------------------------------------------------------------------------
def card_pair_v12(u: float) -> np.ndarray:
    im, g = la.base("EASTERN MEDITERRANEAN", "Two kinds of evidence")
    im = paste_vessel_v12(im, 349, 405, 1.04, alpha=1.0)
    im.paste(la.crop_pil("macro", 550, 413, 1.14 + 0.14 * u, 0.43, 0.5), (661, 188))
    g = ImageDraw.Draw(im)
    for n0, name in enumerate(["Silver vessel  /  Egypt", "Pomegranate seeds today"]):
        la.txt(g, 335 + n0 * 596, 634, name, 26, la.INK, True, "ma")
    la.txt(g, 74, 672, "Silver vessel: interpretive reconstruction after H. Carter, vol. III, plate LXXIII A", 17, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 4. lc_carter_dims (01:56) — Scale and dimensions (brackets aligned cleanly to vessel silhouette)
# ---------------------------------------------------------------------------
def card_carter_dims_v12(u: float) -> np.ndarray:
    im, g = la.base("EGYPT   /   CARTER OBJECT 469", "Scale and dimensions")
    cx, cy, s = 895, 414, 1.02
    im = paste_vessel_v12(im, cx, cy, s, alpha=1.0)
    g = ImageDraw.Draw(im)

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

    # Exact canonical bounds of silver_vessel_469_recon.png: top=-210.6*s, bot=+157.4*s, x=±145*s
    top_y = round(cy - 210.6 * s)
    bot_y = round(cy + 157.4 * s)
    left_x = round(cx - 145.0 * s)
    right_x = round(cx + 145.0 * s)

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

    la.txt(g, 74, 666, "Dimensions: Griffith Institute, University of Oxford  /  Reconstruction after H. Carter, vol. III, plate LXXIII A", 18, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 5. lc_three_records (02:48) — Three kinds of record (macOS sub-pixel spring-lift cards)
# ---------------------------------------------------------------------------
@lru_cache(3)
def _three_record_card_v12(idx: int) -> Image.Image:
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
        sub = paste_vessel_v12(sub, 156, 98, 0.39, alpha=1.0)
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


def card_three_records_v12(t_rel: float) -> np.ndarray:
    im, g = la.base("ARCHAEOLOGY   /   EVIDENCE AND INTERPRETATION", "Three kinds of record")
    la.txt(g, 74, 656, "Each source answers a different question  /  Modern seeds pictured on right for reference", 18, la.INK_MUTED, False)
    canvas = la.wrap(im)
    for idx, (x, trig) in enumerate([(72, 2.2), (464, 6.2), (856, 10.2)]):
        canvas = v7.paste_macos_subpixel(canvas, _three_record_card_v12(idx), x, 182, (t_rel - trig) / 0.42)
    return canvas


# ---------------------------------------------------------------------------
# 6. lc_triptych (12:48) — One outline across three stages (clean, no sliding bar!)
# ---------------------------------------------------------------------------
def card_triptych_v12(u: float, t_rel: float) -> np.ndarray:
    im, g = la.base("THE VISUAL THREAD   /   THREE THOUSAND YEARS", "One outline across three stages")
    pw, ph = 356, 360
    ys = 186
    xs = [72, 462, 852]

    p1 = la.crop_pil("flower", pw, ph, 1.38 + 0.05 * u, 0.54, 0.48)
    la.frame_photo(im, g, p1, xs[0], ys)

    p2 = la.crop_pil("endfruit", pw, ph, 1.18 + 0.05 * u, 0.43, 0.50)
    la.frame_photo(im, g, p2, xs[1], ys)

    p3 = Image.new("RGB", (pw, ph), la.PAPER)
    p3 = paste_vessel_v12(p3, pw // 2, ph // 2 + 22, 0.81, alpha=1.0)
    la.frame_photo(im, g, p3, xs[2], ys)

    labels = [
        ("The flower’s calyx", "Pointed sepals behind the petals", 4.4),
        ("The fresh crown", "Persistent calyx on ripe fruit", 7.6),
        ("The silver rim", "Carter 469, Tutankhamun’s tomb", 10.4),
    ]
    for idx, (title, sub, trig) in enumerate(labels):
        cx = xs[idx] + pw // 2
        im = v7.blend_callout(im, v7.crisp_alpha(t_rel, trig, 0.28), lambda dg, cx=cx, title=title, sub=sub, idx=idx: (
            la.txt(dg, cx, 566, title, 26, la.RED if idx == 2 else la.INK, True, "ma"),
            la.txt(dg, cx, 602, sub, 18, la.INK_MUTED, False, "ma"),
        ))

    la.txt(ImageDraw.Draw(im), 74, 654, "Visual comparison across botany and metalwork  /  Silver vase: interpretive reconstruction after H. Carter, vol. III, plate LXXIII A", 17, la.INK_MUTED, False)
    return la.wrap(im)


# ---------------------------------------------------------------------------
# 7. return (13:09) — A familiar outline (finale side-by-side)
# ---------------------------------------------------------------------------
def card_return_v12(u: float) -> np.ndarray:
    im, g = la.base("EGYPT    /    VALLEY OF THE KINGS", "A familiar outline")
    im = paste_vessel_v12(im, 360, 412, 1.07, alpha=1.0)
    art = la.crop_pil("whole", 561, 480, 1.44 + 0.03 * u, 0.698, 0.45)
    im.paste(art, (642, 145))
    g = ImageDraw.Draw(im)
    la.txt(g, 361, 634, "Silver vessel", 24, la.INK, True, "ma")
    la.txt(g, 917, 634, "Fresh pomegranate", 24, la.INK, True, "ma")
    la.txt(g, 74, 674, "Interpretive reconstruction   /   after H. Carter, vol. III, plate LXXIII A", 17, la.INK_MUTED, False)
    return la.wrap(im)

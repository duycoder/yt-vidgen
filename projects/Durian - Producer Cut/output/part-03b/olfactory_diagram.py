"""
olfactory_diagram.py - Bespoke 30fps editorial science graphics for Durian Part 3b
(Why Your Brain Flips), grounded in Paul Rozin (1982), "'Taste-smell confusions' and the
duality of the olfactory sense", Perception & Psychophysics 31(4):397-401 (PubMed 7110896).

Styled identically to Parts 4-7 (deep orchard slate #0F1817, drafting grid, #FFCC54 gold,
Georgia Bold & Arial Bold, all text safely above y=820).
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
BG_DEEP = (15, 24, 23)
BG_MID = (26, 40, 36)
GOLD = (255, 204, 84)
CORAL = (232, 128, 92)
CREAM = (252, 246, 232)
MUTED = (176, 188, 180)
GRID_LINE = (255, 248, 226, 15)


def _font(size: int, face: str = "georgiab"):
    p = Path(f"C:/Windows/Fonts/{face}.ttf")
    return ImageFont.truetype(str(p if p.exists() else Path("C:/Windows/Fonts/arial.ttf")), max(10, int(size)))


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _slate_canvas(seed: int = 382) -> Image.Image:
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    glow = np.exp(-(xx ** 2 * 0.65 + (yy + 0.05) ** 2 * 0.85))
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for c in range(3):
        v = BG_DEEP[c] + (BG_MID[c] - BG_DEEP[c]) * glow
        arr[:, :, c] = np.clip(v, 0, 255).astype(np.uint8)
    rng = np.random.default_rng(seed)
    grain = rng.integers(-3, 4, size=(H // 2, W // 2, 1), dtype=np.int16)
    grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
    arr = np.clip(arr.astype(np.int16) + grain, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB").convert("RGBA")

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x in range(80, W, 80):
        d.line([(x, 0), (x, H)], fill=GRID_LINE, width=1)
    for y in range(80, H, 80):
        d.line([(0, y), (W, y)], fill=GRID_LINE, width=1)
    img.alpha_composite(ov)
    return img


def _cubic_bezier(p0, p1, p2, p3, steps: int = 40) -> list[tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt**3)*p0[0] + 3*(mt**2)*t*p1[0] + 3*mt*(t**2)*p2[0] + (t**3)*p3[0]
        y = (mt**3)*p0[1] + 3*(mt**2)*t*p1[1] + 3*mt*(t**2)*p2[1] + (t**3)*p3[1]
        pts.append((x, y))
    return pts


def _draw_arrowhead(d: ImageDraw.ImageDraw, tip: tuple[float, float], prev: tuple[float, float],
                    size: float, color: tuple[int, int, int, int]):
    dx, dy = tip[0] - prev[0], tip[1] - prev[1]
    ang = math.atan2(dy, dx)
    p1 = (tip[0] - size * math.cos(ang - 0.45), tip[1] - size * math.sin(ang - 0.45))
    p2 = (tip[0] - size * math.cos(ang + 0.45), tip[1] - size * math.sin(ang + 0.45))
    d.polygon([tip, p1, p2], fill=color)


def _draw_head_profile(d: ImageDraw.ImageDraw, cx: float, cy: float, sc: float,
                       alpha: float, mode: str, prog: float, accent: tuple[int, int, int]):
    """
    Draws a clean editorial medical/Vox-style human side-profile (facing left) showing:
      - Clean head silhouette, nasal cavity, palate/mouth cavity, pharynx/throat, olfactory bulb
      - Animated pathway:
          'ortho': arrow enters from outside air LEFT -> straight through nostril -> olfactory bulb
          'retro': arrow rises from mouth/chewing -> back of throat -> curves up into olfactory bulb
          'both' : previews both gentle paths
    """
    a = int(235 * alpha)
    if a <= 4:
        return

    def P(ux: float, uy: float) -> tuple[float, float]:
        return (cx + ux * sc, cy + uy * sc)

    # Refined minimalist human head side-profile polygon (facing left)
    profile = [
        P(0.28, 0.92),   # back of neck
        P(0.38, 0.48),   # nape
        P(0.68, 0.25),   # lower occiput
        P(0.76, -0.18),  # back of cranium
        P(0.58, -0.68),  # crown back
        P(0.08, -0.88),  # top crown
        P(-0.36, -0.74), # forehead top
        P(-0.52, -0.34), # brow
        P(-0.48, -0.20), # nose bridge
        P(-0.74, 0.14),  # nose tip
        P(-0.56, 0.22),  # under nose / nostril
        P(-0.58, 0.34),  # upper lip
        P(-0.52, 0.42),  # mouth opening
        P(-0.57, 0.50),  # lower lip
        P(-0.52, 0.68),  # chin
        P(-0.28, 0.74),  # under jaw
        P(-0.14, 0.92),  # front neck
    ]
    d.polygon(profile, fill=(24, 38, 36, int(235 * alpha)), outline=(145, 162, 154, int(195 * alpha)))
    d.line(profile + [profile[0]], fill=(168, 184, 174, int(215 * alpha)), width=max(2, int(2.6 * sc / 150)))

    # Internal nasal chamber & oral/throat channel (subtle darker slate cavity)
    nasal = [
        P(-0.55, 0.18), P(-0.34, -0.02), P(-0.08, -0.14), P(0.14, -0.06),
        P(0.20, 0.18), P(0.16, 0.85), P(0.02, 0.85), P(0.04, 0.34),
        P(-0.48, 0.40), P(-0.44, 0.28), P(-0.04, 0.24), P(-0.08, 0.10),
        P(-0.38, 0.16),
    ]
    d.polygon(nasal, fill=(13, 21, 20, int(240 * alpha)), outline=(92, 112, 104, int(150 * alpha)))

    # Olfactory bulb node (top of nasal cavity)
    bx, by = P(-0.12, -0.18)
    br = 13 * (sc / 150)
    bulb_col = accent if prog > 0.65 else CREAM
    d.ellipse([bx - br * 1.9, by - br * 1.9, bx + br * 1.9, by + br * 1.9],
              fill=bulb_col + (int(62 * alpha * max(0.35, prog)),))
    d.ellipse([bx - br, by - br, bx + br, by + br],
              fill=bulb_col + (int(245 * alpha),), outline=(15, 24, 23, int(255 * alpha)), width=2)

    # Small label for olfactory bulb
    f_sm = _font(int(17 * sc / 150), "arialbd")
    d.text((bx + 20 * (sc / 150), by - 14 * (sc / 150)), "OLFACTORY BULB", font=f_sm,
           fill=CREAM + (int(205 * alpha),))

    # Draw animated pathway(s)
    if mode in ("ortho", "both"):
        pts = _cubic_bezier(P(-1.18, 0.22), P(-0.78, 0.20), P(-0.42, 0.04), P(-0.16, -0.13), steps=44)
        n_vis = max(2, int(len(pts) * _smoothstep(prog)))
        col = (CORAL if mode == "ortho" else MUTED) + (int(245 * alpha),)
        for i in range(n_vis - 1):
            # Subtle dashed/solid feel for outside air
            d.line([pts[i], pts[i + 1]], fill=col, width=max(3, int(5 * sc / 150)))
        if n_vis >= 3:
            _draw_arrowhead(d, pts[n_vis - 1], pts[n_vis - 3], 16 * (sc / 150), col)

    if mode in ("retro", "both"):
        pts = _cubic_bezier(P(-0.34, 0.36), P(0.14, 0.36), P(0.18, -0.02), P(-0.08, -0.14), steps=48)
        n_vis = max(2, int(len(pts) * _smoothstep(prog)))
        col = GOLD + (int(245 * alpha),)
        for i in range(n_vis - 1):
            d.line([pts[i], pts[i + 1]], fill=col, width=max(3, int(5.5 * sc / 150)))
        if n_vis >= 3:
            _draw_arrowhead(d, pts[n_vis - 1], pts[n_vis - 3], 16 * (sc / 150), col)
        # Warm golden custard dot inside mouth
        mx, my = P(-0.34, 0.36)
        mr = 12 * (sc / 150)
        d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=GOLD + (int(240 * alpha),))


class OlfactoryIntroScene:
    """
    Part 3b, Scene 1 (0.00 - 13.93s):
      0.30 - 4.36s: "So why do people still love eating something that smells like onions?" -> Central title question
      4.65 - 7.56s: "Part of the answer is how your nose actually works." -> Head profile draws in smoothly
      7.82 - 13.93s: "In 1982, psychologist Paul Rozin pointed out that humans smell in two directions."
                     -> Rozin (1982) attribution card + BOTH directional paths (Orthonasal & Retronasal) animate!
    """

    def __init__(self):
        self.bg = _slate_canvas(382)

    def render_frame(self, local_sec: float, dur: float) -> np.ndarray:
        img = self.bg.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Header smoothly lifts from center-upper to top-left header as diagram arrives at 4.5s
        a_head = _smoothstep((local_sec - 0.15) / 0.55)
        shift_u = _smoothstep((local_sec - 4.25) / 1.05)

        if a_head > 0.02:
            # Interpolate header from majestic centered intro (y=410) up to top-left editorial header (y=86)
            y_bar = int(380 * (1 - shift_u) + 72 * shift_u)
            x_left = int(320 * (1 - shift_u) + 116 * shift_u)
            d.rectangle((x_left, y_bar, x_left + 64, y_bar + 6), fill=GOLD + (int(245 * a_head),))
            d.text((x_left, y_bar + 18), "SENSORY SCIENCE  ·  THE OLFACTORY FLIP",
                   font=_font(22, "arialbd"), fill=GOLD + (int(235 * a_head),))
            f_sz = int(56 * (1 - shift_u) + 44 * shift_u)
            d.text((x_left, y_bar + 52), "Why Love a Fruit That Smells Like Onions?",
                   font=_font(f_sz, "georgiab"), fill=CREAM + (int(255 * a_head),))

        # Head profile + dual arrows appear cleanly from 4.65s onward
        a_prof = _smoothstep((local_sec - 4.65) / 0.65)
        if a_prof > 0.02:
            p_paths = _smoothstep((local_sec - 9.20) / 2.20)
            _draw_head_profile(d, cx=640, cy=525, sc=240, alpha=a_prof, mode="both", prog=p_paths, accent=GOLD)

        # Right-side Rozin 1982 citation & 2-direction summary card (7.80s onward, safely above y=820!)
        a_rozin = _smoothstep((local_sec - 7.80) / 0.55)
        if a_rozin > 0.02:
            px, py, pw, ph = 1040, 265, 760, 485
            d.rounded_rectangle([px, py, px + pw, py + ph], radius=14,
                                fill=(12, 20, 19, int(232 * a_rozin)),
                                outline=GOLD + (int(195 * a_rozin),), width=2)
            d.rectangle([px + 40, py + 34, px + 98, py + 40], fill=GOLD + (int(245 * a_rozin),))
            d.text((px + 40, py + 52), "PAUL ROZIN  ·  1982", font=_font(22, "arialbd"),
                   fill=GOLD + (int(240 * a_rozin),))
            d.text((px + 40, py + 88), "Two Directions of Smell", font=_font(38, "georgiab"),
                   fill=CREAM + (int(255 * a_rozin),))
            d.text((px + 40, py + 140), "Perception & Psychophysics · Duality of the Olfactory Sense",
                   font=_font(19, "arial"), fill=MUTED + (int(220 * a_rozin),))

            # Direction 1 & 2 sub-boxes (solid dark interior so zero alpha bleed)
            a_d1 = _smoothstep((local_sec - 9.80) / 0.50) * a_rozin
            a_d2 = _smoothstep((local_sec - 10.90) / 0.50) * a_rozin
            for idx, (al, col, tag, desc) in enumerate([
                (a_d1, CORAL, "01  ORTHONASAL  ·  OUTSIDE IN", "Sniffing air through the nostrils to scan the room"),
                (a_d2, GOLD,  "02  RETRONASAL  ·  MOUTH UP",   "Aromas rising from the back of the throat as you eat"),
            ]):
                if al <= 0.02:
                    continue
                ry = py + 196 + idx * 134
                d.rounded_rectangle([px + 36, ry, px + pw - 36, ry + 112], radius=10,
                                    fill=(20, 32, 30, int(235 * al)),
                                    outline=col + (int(215 * al),), width=2)
                d.rectangle([px + 36, ry + 16, px + 44, ry + 96], fill=col + (int(240 * al),))
                d.text((px + 64, ry + 20), tag, font=_font(23, "arialbd"), fill=col + (int(245 * al),))
                d.text((px + 64, ry + 58), desc, font=_font(21, "arial"), fill=CREAM + (int(235 * al),))

        img.alpha_composite(ov)
        return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)


class OlfactoryFlipScene:
    """
    Part 3b, Scene 3 (22.52 - 38.90s, dur=16.38s):
      0.34s (22.86s): "But put it in your mouth, and the exact same aroma rises from the back of your throat,
                       now blended with sweetness and rich cream." -> Right Retronasal panel animates bright gold!
      7.98s (30.50s): "Your brain flips the signal from stay back to deep, layered flavor."
                      -> Left panel dims softly, center flip badge & bottom synthesis banner bloom!
     12.49s (35.01s): "And once you get past your own nose, that flip can happen fast." -> Calm hold into Part 4!
    """

    def __init__(self):
        self.bg = _slate_canvas(389)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle((120, 62, 180, 68), fill=GOLD + (245,))
        d.text((120, 80), "SAME AROMA MOLECULES  ·  TWO DIFFERENT SIGNALS",
               font=_font(21, "arialbd"), fill=GOLD + (235,))
        d.text((120, 112), "How Your Brain Flips the Smell", font=_font(44, "georgiab"), fill=CREAM + (255,))
        self.bg.alpha_composite(ov)

    def render_frame(self, local_sec: float, dur: float) -> np.ndarray:
        img = self.bg.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        flip = _smoothstep((local_sec - 7.80) / 0.85)
        p_retro = _smoothstep((local_sec - 0.65) / 3.20)

        # Left card: ORTHONASAL (dims gently once the brain flips at 7.80s)
        lx, ly, cw, ch = 120, 198, 780, 520
        l_alpha = 1.0 - 0.38 * flip
        d.rounded_rectangle([lx, ly, lx + cw, ly + ch], radius=14,
                            fill=(12, 20, 19, int(232 * l_alpha)),
                            outline=CORAL + (int(215 * l_alpha),), width=2)
        d.text((lx + 36, ly + 26), "ORTHONASAL  ·  SNIFFING THE AIR", font=_font(21, "arialbd"),
               fill=CORAL + (int(240 * l_alpha),))
        _draw_head_profile(d, cx=lx + 425, cy=ly + 245, sc=165, alpha=l_alpha, mode="ortho", prog=1.0, accent=CORAL)
        d.rounded_rectangle([lx + 36, ly + 420, lx + cw - 36, ly + 488], radius=10,
                            fill=(24, 24, 22, int(235 * l_alpha)),
                            outline=CORAL + (int(195 * l_alpha),), width=2)
        d.text((lx + 60, ly + 438), "Brain reading:  \"Outside warning  —  stay back\"",
               font=_font(24, "georgiab"), fill=CREAM + (int(245 * l_alpha),))

        # Right card: RETRONASAL (blooms brightly as aroma rises from back of mouth + cream)
        rx, ry = 1020, 198
        r_hi = 0.72 + 0.28 * flip
        d.rounded_rectangle([rx, ry, rx + cw, ry + ch], radius=14,
                            fill=(12, 20, 19, 238),
                            outline=GOLD + (int(245 * r_hi),), width=3)
        d.text((rx + 36, ry + 26), "RETRONASAL  ·  BACK OF THE THROAT", font=_font(21, "arialbd"),
               fill=GOLD + (245,))
        _draw_head_profile(d, cx=rx + 425, cy=ry + 245, sc=165, alpha=1.0, mode="retro", prog=p_retro, accent=GOLD)

        # Cream + Sweetness badge fades in at ~4.8s ("now blended with sweetness and rich cream")
        a_cr = _smoothstep((local_sec - 4.40) / 0.55)
        if a_cr > 0.02:
            d.rounded_rectangle([rx + 40, ry + 340, rx + 360, ry + 382], radius=8,
                                fill=(34, 44, 30, int(235 * a_cr)),
                                outline=GOLD + (int(215 * a_cr),), width=2)
            d.text((rx + 56, ry + 349), "+ SWEETNESS & RICH CREAM", font=_font(18, "arialbd"),
                   fill=GOLD + (int(245 * a_cr),))

        d.rounded_rectangle([rx + 36, ry + 420, rx + cw - 36, ry + 488], radius=10,
                            fill=(26, 38, 32, 240),
                            outline=GOLD + (235,), width=2)
        r_msg = "Brain reading:  \"Deep, layered flavor\"" if flip > 0.35 else "Same aroma molecules rising while eating"
        d.text((rx + 60, ry + 438), r_msg, font=_font(24, "georgiab"), fill=CREAM + (255,))

        # Center clean gold arrow bridging Left -> Right as the flip happens
        if flip > 0.05:
            ax0, ax1, ay = 918, 1002, 458
            d.line([(ax0, ay), (ax1 - 12, ay)], fill=GOLD + (int(245 * flip),), width=5)
            _draw_arrowhead(d, (ax1, ay), (ax0, ay), 16, GOLD + (int(245 * flip),))

        # Bottom summary bar (safely above y=820!)
        a_bot = _smoothstep((local_sec - 8.20) / 0.60)
        if a_bot > 0.02:
            msg = "Once you get past your own nose, the same aroma becomes rich, layered flavor."
            f_m = _font(26, "georgiab")
            bb = d.textbbox((0, 0), msg, font=f_m)
            mw = bb[2] - bb[0]
            bx = (W - mw) // 2 - 36
            d.rounded_rectangle([bx, 754, bx + mw + 72, 812], radius=10,
                                fill=(12, 20, 19, int(232 * a_bot)),
                                outline=GOLD + (int(215 * a_bot),), width=2)
            d.text((bx + 36, 768), msg, font=f_m, fill=CREAM + (int(255 * a_bot),))

        img.alpha_composite(ov)
        return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)

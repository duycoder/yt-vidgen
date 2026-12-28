"""
sorting_diagrams.py - Bespoke 30fps calm editorial documentary graphics for
Durian - Producer Cut, Part 6 (Which One First?):
  1. InspectionDiagram (Scene 2: 12.49 - 27.65s, 15.16s):
     Botanical durian illustration animating spike spacing, stem sap, weight, physical shake,
     and circular padded-room cutaway as the creamy flesh pulls away from the husk walls.
  2. VarietyComparisonBoard (Scene 7: 58.68 - 70.20s, 11.52s):
     Clean side-by-side Penang Durian Guide comparison of D11 (Soft · Sticky · Sweet) vs.
     Musang King (Creamy · Sweet · Bitter Edge, featuring verified Wikimedia Musang King photo).
  3. draw_sound_smell_overlay (Scene 3: 27.65 - 38.35s, 10.70s):
     Subtle tap acoustic ripples + 3-step right-hand documentary card (Dull / Hollow / Aroma)
     composited cleanly onto the real whole-durian shell photograph.

Styled to match Parts 4, 5, and 7 (deep orchard slate #0F1817, drafting grid, #FFCC54 gold).
All labels kept safely above y=820 (YouTube caption-safe zone).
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
OCHRE = (232, 148, 86)
CREAM = (252, 246, 232)
MUTED = (182, 192, 184)
GRID_LINE = (255, 248, 226, 15)


def _font(size: int, face: str = "georgiab"):
    p = Path(f"C:/Windows/Fonts/{face}.ttf")
    return ImageFont.truetype(str(p if p.exists() else Path("C:/Windows/Fonts/arial.ttf")), max(10, int(size)))


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _slate_canvas(seed: int = 606) -> Image.Image:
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


def _render_durian_sprite(size: int = 720) -> Image.Image:
    """Pre-renders a rich botanical spiky durian with cut stem on a transparent square canvas."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = size // 2, int(size * 0.54)
    rx, ry = int(size * 0.28), int(size * 0.33)

    # Woody peduncle stem rising from top crown
    stem_pts = [
        (cx - 18, cy - ry + 12),
        (cx - 13, cy - ry - 92),
        (cx + 15, cy - ry - 92),
        (cx + 20, cy - ry + 12),
    ]
    d.polygon(stem_pts, fill=(108, 86, 54, 255), outline=(66, 52, 32, 255))
    # Freshly severed pale cut-stem cap
    d.ellipse([cx - 14, cy - ry - 99, cx + 16, cy - ry - 83],
              fill=(196, 174, 128, 255), outline=(92, 72, 42, 255), width=2)

    # Outer ring of pyramidal spikes
    n_sp = 34
    for i in range(n_sp):
        ang = 2 * math.pi * i / n_sp
        bx0 = cx + math.cos(ang - 0.10) * (rx * 0.90)
        by0 = cy + math.sin(ang - 0.10) * (ry * 0.90)
        bx1 = cx + math.cos(ang + 0.10) * (rx * 0.90)
        by1 = cy + math.sin(ang + 0.10) * (ry * 0.90)
        tx = cx + math.cos(ang) * (rx * 1.17)
        ty = cy + math.sin(ang) * (ry * 1.15)
        shade = int(14 * math.cos(ang + 0.8))
        col = (94 + shade, 112 + shade, 54 + shade // 2, 255)
        d.polygon([(bx0, by0), (tx, ty), (bx1, by1)], fill=col, outline=(48, 60, 30, 255))

    # Main olive-gold ellipsoid body
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
              fill=(104, 122, 58, 255), outline=(56, 68, 34, 255), width=4)
    # Subtle warm highlight ellipse on upper-left face
    d.ellipse([cx - int(rx * 0.72), cy - int(ry * 0.75), cx + int(rx * 0.35), cy + int(ry * 0.25)],
              fill=(124, 142, 68, 120))

    # Interior rows of faceted diamond spikes (gives tactile depth!)
    for row_frac in (-0.56, -0.28, 0.0, 0.28, 0.56):
        yy = cy + int(ry * row_frac)
        row_half_w = rx * math.sqrt(max(0.08, 1.0 - (row_frac * 1.05) ** 2))
        cols = max(3, int(round(row_half_w / 36)) * 2 + 1)
        for j in range(cols):
            u = -0.82 + 1.64 * (j / max(1, cols - 1))
            sx = cx + u * row_half_w
            sp_h = 26
            sp_w = 22
            # Left lit facet & right shaded facet (brightened slightly to pop off deep slate canvas)
            d.polygon([(sx, yy - sp_h), (sx - sp_w, yy + 10), (sx, yy + 16)],
                      fill=(154, 172, 86, 245), outline=(56, 68, 34, 220))
            d.polygon([(sx, yy - sp_h), (sx + sp_w, yy + 10), (sx, yy + 16)],
                      fill=(92, 110, 50, 245), outline=(48, 58, 28, 220))

    # Subtle vertical suture line
    d.line([(cx, cy - ry + 14), (cx, cy + ry - 14)], fill=(66, 78, 38, 130), width=3)
    return im


class InspectionDiagram:
    """Scene 2 (12.49 - 27.65s, 15.16s): Pre-opening inspection & padded-room shake cutaway."""

    def __init__(self):
        self.bg = _slate_canvas(606)
        self.durian = _render_durian_sprite(720)
        # Draw persistent title header onto bg copy
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle((108, 72, 168, 78), fill=GOLD + (245,))
        d.text((108, 90), "BEFORE OPENING THE SHELL", font=_font(22, "arialbd"), fill=GOLD + (235,))
        d.text((108, 122), "Reading a Durian by Hand", font=_font(46, "georgiab"), fill=CREAM + (255,))
        self.bg.alpha_composite(ov)

    def _draw_step_card(self, img: Image.Image, idx: int, x: int, y: int, title: str, sub: str,
                        alpha: float, active: float):
        if alpha <= 0.02:
            return
        bw, bh = 740, 122
        ov = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        border_col = GOLD if active > 0.35 else (170, 182, 174)
        fill_a = int((232 if active > 0.35 else 192) * alpha)
        d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], radius=12,
                            fill=(12, 20, 19, fill_a),
                            outline=border_col + (int((235 if active > 0.35 else 110) * alpha),),
                            width=2)
        # Number badge
        d.rounded_rectangle([24, 28, 92, 96], radius=10,
                            fill=(GOLD + (int(245 * alpha),)) if active > 0.35 else (44, 60, 56, int(230 * alpha)))
        num_col = (15, 24, 23, int(255 * alpha)) if active > 0.35 else CREAM + (int(220 * alpha),)
        d.text((40, 44), f"0{idx}", font=_font(30, "arialbd"), fill=num_col)

        t_col = CREAM + (int(255 * alpha),)
        s_col = (GOLD if active > 0.35 else MUTED) + (int(235 * alpha),)
        d.text((116, 26), title, font=_font(31, "georgiab"), fill=t_col)
        d.text((116, 70), sub, font=_font(22, "arial"), fill=s_col)
        img.alpha_composite(ov, (x - 4, y - 4))

    def render_frame(self, local_sec: float, dur: float) -> np.ndarray:
        """
        local_sec relative to 12.49s (dur = 15.16s):
          0.50s (12.99s): Step 1 - Spike spacing + caliper bracket
          2.50s (14.99s): Step 2 - Stem sap + glowing amber sap bead at peduncle tip
          4.55s (17.04s): Step 3 - Weight + heft cradle arc below shell
          7.35s (19.84s): Step 4 - The shake + physical horizontal/tilt shake oscillation
          9.30s (21.79s): Padded-room circular cutaway showing golden pod shifting away from white husk wall
        """
        img = self.bg.copy()

        # Durian base center on left half of frame
        cx, cy = 540, 525

        # Gentle physical shake motion during 7.40 - 9.20s ("Then he gives it a little shake.")
        shake_env = _smoothstep((local_sec - 7.35) / 0.25) * (1.0 - _smoothstep((local_sec - 8.95) / 0.45))
        shake_dx = int(round(18.0 * shake_env * math.sin((local_sec - 7.35) * 18.0)))
        shake_deg = 4.2 * shake_env * math.sin((local_sec - 7.35) * 18.0)

        # Soft warm-olive editorial halo + cast shadow behind durian so silhouette pops crisply
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for rr, al in ((310, 16), (250, 22), (190, 26)):
            sd.ellipse([cx - rr, cy - rr - 10, cx + rr, cy + rr - 10], fill=(132, 148, 86, al))
        sd.ellipse([cx - 190 + shake_dx // 2, cy + 255, cx + 190 + shake_dx // 2, cy + 295],
                   fill=(4, 8, 8, 130))
        img.alpha_composite(sh)

        # Composite rotated/shifted durian sprite
        spr = self.durian.rotate(shake_deg, resample=Image.BICUBIC, expand=False) if abs(shake_deg) > 0.05 else self.durian
        img.alpha_composite(spr, (cx - spr.width // 2 + shake_dx, cy - spr.height // 2 - 20))

        # Dynamic botanical annotations overlay
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # 1. Spike spacing caliper (0.50s -> fades down once cutaway opens)
        a_sp = _smoothstep((local_sec - 0.50) / 0.45) * (1.0 - 0.75 * _smoothstep((local_sec - 9.20) / 0.60))
        if a_sp > 0.02:
            c_g = GOLD + (int(240 * a_sp),)
            # Two adjacent upper-right spikes caliper bracket
            x1, y1 = cx + 178 + shake_dx, cy - 155
            x2, y2 = cx + 225 + shake_dx, cy - 82
            d.line([(x1, y1), (x1 + 36, y1 - 14)], fill=c_g, width=3)
            d.line([(x2, y2), (x2 + 36, y2 - 14)], fill=c_g, width=3)
            d.line([(x1 + 32, y1 - 12), (x2 + 32, y2 - 12)], fill=c_g, width=3)
            d.ellipse([x1 - 5, y1 - 5, x1 + 5, y1 + 5], fill=c_g)
            d.ellipse([x2 - 5, y2 - 5, x2 + 5, y2 + 5], fill=c_g)

        # 2. Stem sap indicator at top cut peduncle (2.50s -> fades down once cutaway opens)
        a_sap = _smoothstep((local_sec - 2.50) / 0.45) * (1.0 - 0.75 * _smoothstep((local_sec - 9.20) / 0.60))
        if a_sap > 0.02:
            sx, sy = cx + shake_dx, cy - 318
            d.ellipse([sx - 30, sy - 30, sx + 30, sy + 30], outline=GOLD + (int(220 * a_sap),), width=3)
            # Subtle warm amber sap bead right on cut tip
            d.ellipse([sx - 8, sy - 6, sx + 8, sy + 10], fill=(246, 184, 72, int(235 * a_sap)))
            d.line([(sx + 32, sy), (sx + 108, sy)], fill=GOLD + (int(200 * a_sap),), width=2)
            d.text((sx + 118, sy - 13), "STEM SAP", font=_font(20, "arialbd"), fill=GOLD + (int(235 * a_sap),))

        # 3. Weight cradle indicator below fruit (4.55s -> fades down once cutaway opens)
        a_wt = _smoothstep((local_sec - 4.55) / 0.45) * (1.0 - 0.75 * _smoothstep((local_sec - 9.20) / 0.60))
        if a_wt > 0.02:
            c_w = CREAM + (int(215 * a_wt),)
            d.arc([cx - 210 + shake_dx, cy + 160, cx + 210 + shake_dx, cy + 286],
                  start=22, end=158, fill=c_w, width=3)
            # Downward plumb tick showing heft
            d.line([(cx + shake_dx, cy + 288), (cx + shake_dx, cy + 320)], fill=GOLD + (int(235 * a_wt),), width=3)
            d.polygon([(cx - 8 + shake_dx, cy + 314), (cx + 8 + shake_dx, cy + 314), (cx + shake_dx, cy + 328)],
                      fill=GOLD + (int(235 * a_wt),))

        # 4. Shake motion arcs beside shell (7.35 - 9.40s)
        if shake_env > 0.03:
            c_sh = GOLD + (int(225 * shake_env),)
            for side in (-1, 1):
                ox = cx + side * 265 + shake_dx
                d.arc([ox - 26, cy - 80, ox + 26, cy + 80],
                      start=(135 if side < 0 else -45), end=(225 if side < 0 else 45),
                      fill=c_sh, width=4)
                ox2 = cx + side * 290 + shake_dx
                d.arc([ox2 - 24, cy - 60, ox2 + 24, cy + 60],
                      start=(140 if side < 0 else -40), end=(220 if side < 0 else 40),
                      fill=GOLD + (int(145 * shake_env),), width=3)

        # 5. Padded-room cutaway loupe (9.30s -> 15.16s: flesh pulling away from chamber walls!)
        a_cut = _smoothstep((local_sec - 9.25) / 0.65)
        if a_cut > 0.02:
            # Circular cutaway right in the center of the durian showing inner white chamber + detached golden pod
            lr = 166
            # Dark rim halo
            d.ellipse([cx - lr - 8, cy - lr - 8, cx + lr + 8, cy + lr + 8],
                      fill=(15, 24, 23, int(235 * a_cut)))
            # White fibrous padded-room husk interior
            d.ellipse([cx - lr, cy - lr, cx + lr, cy + lr],
                      fill=(234, 228, 208, int(252 * a_cut)),
                      outline=GOLD + (int(245 * a_cut),), width=6)
            # Inner concave chamber pocket shadow (creates clear dark air gap as flesh pulls away!)
            d.rounded_rectangle([cx - 118, cy - 92, cx + 118, cy + 92], radius=64,
                                fill=(192, 184, 158, int(245 * a_cut)),
                                outline=(156, 148, 122, int(220 * a_cut)), width=3)

            # Creamy golden pod gently pulling away & shifting slightly inside the chamber
            pull = _smoothstep((local_sec - 10.20) / 1.40)
            pod_shift = int(round(12.0 * pull * math.sin((local_sec - 10.20) * 3.4)))
            shrink = int(round(14 * pull))
            px0, py0 = cx - 102 + shrink + pod_shift, cy - 72 + shrink // 2
            px1, py1 = cx + 102 - shrink + pod_shift, cy + 72 - shrink // 2
            d.rounded_rectangle([px0, py0, px1, py1], radius=48,
                                fill=(236, 186, 58, int(255 * a_cut)),
                                outline=(176, 128, 34, int(240 * a_cut)), width=3)
            # Opaque buttery highlight on pod
            d.rounded_rectangle([px0 + 22, py0 + 16, px1 - 48, py0 + 58], radius=24,
                                fill=(252, 222, 122, int(255 * a_cut)))

            # Crisp gap indicator arrows between wall & pulled-away pod
            if pull > 0.15:
                ga = int(230 * pull * a_cut)
                d.line([(cx - 114, cy), (px0 - 5, cy)], fill=(196, 86, 48, ga), width=4)
                d.line([(px1 + 5, cy), (cx + 114, cy)], fill=(196, 86, 48, ga), width=4)

            # Label neatly beneath the loupe (safely above y=820)
            lbl = "PADDED ROOM  ·  FLESH PULLING FROM WALLS"
            f_lb = _font(21, "arialbd")
            bb = d.textbbox((0, 0), lbl, font=f_lb)
            lw = bb[2] - bb[0]
            bx0 = cx - lw // 2 - 22
            d.rounded_rectangle([bx0, cy + lr + 24, bx0 + lw + 44, cy + lr + 68], radius=8,
                                fill=(12, 20, 19, int(230 * a_cut)),
                                outline=GOLD + (int(220 * a_cut),), width=2)
            d.text((bx0 + 22, cy + lr + 34), lbl, font=f_lb, fill=GOLD + (int(250 * a_cut),))

        img.alpha_composite(ov)

        # Right-side 4-step inspection stack (all cards sit cleanly between y=220 and y=785, well above y=820!)
        steps = [
            (1, 0.50, 2.50, "Spike Spacing", "Checks how wide the spikes sit apart"),
            (2, 2.50, 4.55, "Stem Sap",      "Inspects fresh sap at the cut stem"),
            (3, 4.55, 7.35, "Weight",        "Feels the heft of the whole fruit"),
            (4, 7.35, 20.0, "A Little Shake","Feels detached flesh move inside its pocket"),
        ]
        for idx, t_in, t_next, title, sub in steps:
            al = _smoothstep((local_sec - t_in) / 0.45)
            # Active highlight stays on current step (Step 4 stays highlighted through cutaway!)
            act = 1.0 if (local_sec >= t_in and local_sec < t_next) else 0.0
            self._draw_step_card(img, idx, 1050, 224 + (idx - 1) * 144, title, sub, al, act)

        return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def draw_sound_smell_overlay(frame: np.ndarray, local_sec: float, dur: float):
    """
    Scene 3 (27.65 - 38.35s, 10.70s): Draws subtle tap acoustic ripples over the left foreground
    spiky durian and a sleek right-side 3-row sound & aroma panel (all above y=820).
      0.50s (28.15s): "He taps the shell, too. If it sounds dull..." -> Dull tap + Row 1
      5.75s (33.40s): "He's listening for a hollow sound."           -> Gold resonant ring + Row 2
      8.35s (36.00s): "Then he brings his nose right up to the shell." -> Row 3 Aroma Check
    """
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Subtle animated acoustic tap ripples centered on foreground durian (left-center ~580, 560)
    tx, ty = 585, 555
    a_tap = _smoothstep((local_sec - 0.45) / 0.40) * (1.0 - _smoothstep((local_sec - 8.10) / 0.50))
    is_hollow = _smoothstep((local_sec - 5.65) / 0.40)
    if a_tap > 0.02:
        # Three staggered expanding rings; faster/crisper & golden when "hollow"
        period = 1.35 if is_hollow < 0.5 else 1.15
        for k in range(3):
            ph = ((local_sec + k * (period / 3.0)) % period) / period
            rad = int(34 + ph * (165 if is_hollow < 0.5 else 245))
            ring_a = int(210 * (1.0 - ph) ** 1.2 * a_tap)
            r_col = (
                int(228 * (1 - is_hollow) + GOLD[0] * is_hollow),
                int(232 * (1 - is_hollow) + GOLD[1] * is_hollow),
                int(222 * (1 - is_hollow) + GOLD[2] * is_hollow),
                min(255, int(ring_a * 1.15)),
            )
            d.ellipse([tx - rad, ty - rad, tx + rad, ty + rad], outline=r_col, width=5 if is_hollow > 0.5 else 4)
        # Small center tap node
        c_dot = GOLD if is_hollow > 0.5 else CREAM
        d.ellipse([tx - 11, ty - 11, tx + 11, ty + 11], fill=c_dot + (int(245 * a_tap),))

    # Right-side sleek dark-glass documentary readout panel (x=1190..1810, y=230..750 -> safely above y=820)
    panel_a = _smoothstep((local_sec - 0.35) / 0.45) * (1.0 - _smoothstep((local_sec - (dur - 0.55)) / 0.45))
    if panel_a > 0.02:
        px, py, pw, ph = 1190, 230, 620, 520
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=14,
                            fill=(11, 18, 19, int(226 * panel_a)),
                            outline=(255, 248, 226, int(75 * panel_a)), width=2)
        d.rectangle([px + 38, py + 32, px + 96, py + 38], fill=GOLD + (int(240 * panel_a),))
        d.text((px + 38, py + 48), "SORTING BY SOUND & SMELL", font=_font(20, "arialbd"),
               fill=GOLD + (int(235 * panel_a),))

        rows = [
            (0.50, 5.65, "TAP  ·  DULL SOUND",    "Put aside for later",      MUTED),
            (5.65, 8.35, "TAP  ·  HOLLOW SOUND",  "Ready for the next check", GOLD),
            (8.35, 15.0, "NOSE AT THE SHELL",     "Final aroma check",        CREAM),
        ]
        for i, (t0, t1, head, body, col) in enumerate(rows):
            # Keep solid panel opacity (never punch holes in the dark glass box via low fill alpha!);
            # dim upcoming rows purely via darker box fill + muted text/border color.
            revealed = _smoothstep((local_sec - t0) / 0.40)
            ra = (0.34 + 0.66 * revealed) * panel_a
            is_cur = (local_sec >= t0 and local_sec < t1)
            ry = py + 106 + i * 130
            box_rgb = (24, 38, 35) if is_cur else (15, 24, 23)
            d.rounded_rectangle([px + 32, ry, px + pw - 32, ry + 110], radius=10,
                                fill=box_rgb + (int(235 * panel_a),),
                                outline=col + (int((235 if is_cur else 95) * ra),), width=2)
            d.rectangle([px + 32, ry + 16, px + 40, ry + 94], fill=col + (int((245 if is_cur else 115) * ra),))
            # Composite dimmed text cleanly on solid dark box
            t_mix = 0.42 + 0.58 * revealed
            h_col = tuple(int(box_rgb[c] * (1 - t_mix) + CREAM[c] * t_mix) for c in range(3)) + (int(255 * panel_a),)
            b_col = tuple(int(box_rgb[c] * (1 - t_mix) + col[c] * t_mix) for c in range(3)) + (int(245 * panel_a),)
            d.text((px + 60, ry + 20), head, font=_font(26, "georgiab"), fill=h_col)
            d.text((px + 60, ry + 62), body, font=_font(21, "arial"), fill=b_col)

    arr = np.asarray(ov)
    m = arr[:, :, 3:4].astype(np.float32) / 255.0
    frame[:, :, :] = np.clip(frame * (1.0 - m) + arr[:, :, 2::-1] * m, 0, 255).astype(np.uint8)


class VarietyComparisonBoard:
    """
    Scene 7 (58.68 - 70.20s, 11.52s): Bespoke Penang Durian Guide 2-column tasting board:
      - Left: D11 (Soft · Sticky · Sweet) — clean botanical creamy-pod graphic (zero mislabeled photo!)
      - Right: Musang King (Creamy · Sweet · Bitter Edge) — real verified Musang King Wikimedia photo
      - Bottom: "Choosing a variety means choosing the experience you want." (above y=820)
    """

    def __init__(self, mk_photo_path: Path):
        self.bg = _slate_canvas(611)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle((120, 66, 180, 72), fill=GOLD + (245,))
        d.text((120, 84), "PENANG DURIAN GUIDE  ·  FRUIT STAND VARIETIES",
               font=_font(22, "arialbd"), fill=GOLD + (235,))
        d.text((120, 116), "Choosing the Experience You Want", font=_font(46, "georgiab"), fill=CREAM + (255,))
        self.bg.alpha_composite(ov)

        # Prepare verified Musang King inset photo (716 x 310)
        mk = cv2.imread(str(mk_photo_path))
        assert mk is not None, f"Missing {mk_photo_path}"
        mk_rgb = cv2.cvtColor(mk, cv2.COLOR_BGR2RGB)
        # Center-crop nicely onto the glowing yellow Musang King pods
        ih, iw = mk_rgb.shape[:2]
        tw, th = 716, 300
        scale = max(tw / iw, th / ih) * 1.06
        M = np.float32([[scale, 0, tw / 2 - iw * 0.49 * scale], [0, scale, th / 2 - ih * 0.56 * scale]])
        mk_crop = cv2.warpAffine(mk_rgb, M, (tw, th), flags=cv2.INTER_AREA)
        self.mk_pil = Image.fromarray(mk_crop, mode="RGB").convert("RGBA")

        # Pre-render a serene botanical D11 tasting card visual (716 x 300) matching deep editorial palette
        self.d11_pil = self._build_d11_art(tw, th)

    def _build_d11_art(self, tw: int, th: int) -> Image.Image:
        im = Image.new("RGBA", (tw, th), (20, 32, 30, 255))
        d = ImageDraw.Draw(im)
        # Soft drafting crosshairs
        for x in range(60, tw, 60):
            d.line([(x, 0), (x, th)], fill=(255, 248, 226, 14), width=1)
        for y in range(60, th, 60):
            d.line([(0, y), (tw, y)], fill=(255, 248, 226, 14), width=1)
        cx, cy = tw // 2, th // 2
        # Soft cream-white open durian husk cradle
        d.ellipse([cx - 230, cy - 112, cx + 230, cy + 112],
                  fill=(226, 220, 198, 255), outline=(108, 120, 62, 255), width=7)
        d.ellipse([cx - 200, cy - 92, cx + 200, cy + 92],
                  fill=(242, 238, 222, 255))
        # Pale butter-cream soft sweet durian pods (characteristic light yellow D11 profile)
        d.rounded_rectangle([cx - 170, cy - 64, cx - 10, cy + 64], radius=50,
                            fill=(244, 220, 128, 255), outline=(196, 168, 86, 235), width=3)
        d.rounded_rectangle([cx - 146, cy - 46, cx - 52, cy + 6], radius=24, fill=(254, 240, 178, 255))
        d.rounded_rectangle([cx + 10, cy - 64, cx + 170, cy + 64], radius=50,
                            fill=(246, 224, 136, 255), outline=(196, 168, 86, 235), width=3)
        d.rounded_rectangle([cx + 34, cy - 46, cx + 128, cy + 6], radius=24, fill=(255, 244, 188, 255))
        # Subtle label tag inside top-right corner of botanical panel
        d.rounded_rectangle([tw - 208, 14, tw - 14, 46], radius=6, fill=(12, 20, 19, 210))
        d.text((tw - 194, 21), "CULTIVAR PROFILE", font=_font(16, "arialbd"), fill=MUTED + (235,))
        return im

    def _draw_cultivar_card(self, img: Image.Image, x: int, y: int, art: Image.Image,
                            name: str, tags: list[str], desc: str, accent: tuple[int, int, int],
                            alpha: float, highlight: float):
        if alpha <= 0.02:
            return
        bw, bh = 780, 515
        ov = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        b_col = accent if highlight > 0.4 else (165, 175, 168)
        d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], radius=14,
                            fill=(12, 20, 19, int(234 * alpha)),
                            outline=b_col + (int((240 if highlight > 0.4 else 115) * alpha),),
                            width=3 if highlight > 0.4 else 2)

        # Inset visual
        art_cp = art.copy()
        if alpha < 0.99:
            a_ch = art_cp.getchannel("A").point(lambda p: int(p * alpha))
            art_cp.putalpha(a_ch)
        ov.alpha_composite(art_cp, (36, 32))
        d.rectangle([36, 32, 36 + art.width, 32 + art.height],
                    outline=b_col + (int(150 * alpha),), width=2)

        # Cultivar title
        d.text((38, 352), name, font=_font(44, "georgiab"), fill=CREAM + (int(255 * alpha),))

        # Descriptor pills (grounded strictly in Penang Durian Guide)
        px = 38
        f_tag = _font(20, "arialbd")
        for tag in tags:
            bb = d.textbbox((0, 0), tag, font=f_tag)
            pw = (bb[2] - bb[0]) + 32
            d.rounded_rectangle([px, 412, px + pw, 448], radius=8,
                                fill=accent + (int((48 if highlight > 0.4 else 28) * alpha),),
                                outline=accent + (int(220 * alpha),), width=2)
            d.text((px + 16, 419), tag, font=f_tag, fill=accent + (int(250 * alpha),))
            px += pw + 14

        d.text((38, 466), desc, font=_font(21, "arial"), fill=MUTED + (int(240 * alpha),))
        img.alpha_composite(ov, (x - 4, y - 4))

    def render_frame(self, local_sec: float, dur: float) -> np.ndarray:
        """
        local_sec relative to 58.68s (dur = 11.52s):
          0.25s (58.93s): "There's a variety called D eleven."              -> D11 card blooms & highlights
          2.80s (61.48s): "Prefer something creamy, with a little bitterness?" -> Musang King card enters
          5.35s (64.03s): "You might like Musang King."                     -> Musang King card highlights gold
          7.65s (66.33s): "Choosing a variety means choosing the kind of experience you want." -> Both equal + bottom banner
        """
        img = self.bg.copy()

        a_d11 = _smoothstep((local_sec - 0.15) / 0.50)
        a_mk = _smoothstep((local_sec - 2.95) / 0.60)
        a_both = _smoothstep((local_sec - 7.55) / 0.55)

        hi_d11 = 1.0 if (local_sec < 5.30 or local_sec >= 7.55) else 0.35
        hi_mk = 1.0 if local_sec >= 5.30 else 0.35

        self._draw_cultivar_card(
            img, 120, 206, self.d11_pil,
            "D11", ["SOFT", "STICKY", "SWEET"],
            "Soft, sticky texture and sweet flavor (Penang Durian Guide).",
            (242, 224, 152), a_d11, hi_d11,
        )
        self._draw_cultivar_card(
            img, 1020, 206, self.mk_pil,
            "Musang King", ["CREAMY", "SWEET", "BITTER EDGE"],
            "Creamy and sweet with a touch of bitterness (Penang Durian Guide).",
            GOLD, a_mk, hi_mk,
        )

        # Clean summary footer line (y=758..814, strictly above YouTube y=820 caption zone!)
        if a_both > 0.02:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            msg = "Choosing a variety means choosing the kind of experience you want."
            f_m = _font(27, "georgiab")
            bb = d.textbbox((0, 0), msg, font=f_m)
            mw = bb[2] - bb[0]
            bx = (W - mw) // 2 - 36
            d.rounded_rectangle([bx, 756, bx + mw + 72, 814], radius=10,
                                fill=(12, 20, 19, int(226 * a_both)),
                                outline=GOLD + (int(200 * a_both),), width=2)
            d.text((bx + 36, 770), msg, font=f_m, fill=CREAM + (int(255 * a_both),))
            img.alpha_composite(ov)

        return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)

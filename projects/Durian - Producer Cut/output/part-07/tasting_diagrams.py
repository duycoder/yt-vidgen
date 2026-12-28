"""
tasting_diagrams.py - Bespoke 30fps calm editorial documentary graphic for
Durian - Producer Cut, Part 7 (The Second Bite), Scene 3 (23.96 - 34.18s, 10.22s):

  "By then, the experience might feel different.
   Maybe you notice the sweetness more.
   Maybe the bitter edge stands out.
   Or maybe you simply prefer that first taste."

Strictly faithful to documentary/review.json (presents changing flavor perceptions purely as
subjective possibilities mentioned by the narrator, without inventing chemical claims).
Styled to match Parts 4-5 (deep orchard slate, drafting grid, botanical linework, #FFCC54 gold).
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
BG_DEEP = (15, 24, 23)
BG_MID = (26, 40, 36)
GOLD = (255, 204, 84)
OCHRE = (232, 144, 84)
CREAM = (252, 246, 232)
GRID_LINE = (255, 248, 226, 15)


def _font(size: int, face: str = "georgiab"):
    p = Path(f"C:/Windows/Fonts/{face}.ttf")
    return ImageFont.truetype(str(p if p.exists() else Path("C:/Windows/Fonts/arial.ttf")), max(10, int(size)))


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


class TastingShiftDiagram:
    """Renders 1920x1080 BGR frames of the calm First-Taste -> Later-Taste subjective shift visual."""

    def __init__(self):
        self.bg = self._build_bg()

    def _build_bg(self) -> Image.Image:
        yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
        glow = np.exp(-(xx ** 2 * 0.65 + (yy + 0.05) ** 2 * 0.85))
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            v = BG_DEEP[c] + (BG_MID[c] - BG_DEEP[c]) * glow
            arr[:, :, c] = np.clip(v, 0, 255).astype(np.uint8)
        rng = np.random.default_rng(707)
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

        # Refined botanical durian open-shell illustration centered at (960, 470)
        cx, cy = 960, 475
        rx, ry = 235, 145
        # Outer spiky shell silhouette
        for i in range(34):
            ang = 2 * math.pi * i / 34
            bx0 = cx + math.cos(ang - 0.08) * (rx * 0.94)
            by0 = cy + math.sin(ang - 0.08) * (ry * 0.94)
            bx1 = cx + math.cos(ang + 0.08) * (rx * 0.94)
            by1 = cy + math.sin(ang + 0.08) * (ry * 0.94)
            tx = cx + math.cos(ang) * (rx * 1.13)
            ty = cy + math.sin(ang) * (ry * 1.16)
            d.polygon([(bx0, by0), (tx, ty), (bx1, by1)], fill=(92, 104, 52, 235), outline=(52, 62, 34, 230))
        # Cream-white inner husk ("padded rooms")
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(228, 222, 200, 248), outline=(104, 114, 58, 255), width=8)
        # Central fibrous septum dividing left & right pockets
        d.line([(cx, cy - ry + 14), (cx, cy + ry - 14)], fill=(192, 182, 152, 240), width=8)
        # Left golden custard pod ("first taste") with opaque creamy butter highlight
        d.rounded_rectangle([cx - 196, cy - 86, cx - 26, cy + 84], radius=58,
                            fill=(230, 180, 56, 255), outline=(176, 128, 36, 235), width=3)
        d.rounded_rectangle([cx - 172, cy - 66, cx - 64, cy + 6], radius=32, fill=(248, 214, 110, 255))
        # Right golden custard pod ("returning later") with opaque creamy butter highlight
        d.rounded_rectangle([cx + 26, cy - 86, cx + 196, cy + 84], radius=58,
                            fill=(236, 188, 62, 255), outline=(176, 128, 36, 235), width=3)
        d.rounded_rectangle([cx + 50, cy - 66, cx + 158, cy + 6], radius=32, fill=(252, 220, 120, 255))

        img.alpha_composite(ov)
        return img

    def _draw_card(self, img: Image.Image, cx: int, cy: int, title: str, sub: str,
                   alpha: float, accent: tuple[int, int, int], bw: int = 440, bh: int = 136):
        if alpha <= 0.02:
            return
        ov = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], radius=12,
                            fill=(12, 19, 18, int(226 * alpha)),
                            outline=accent + (int(215 * alpha),), width=2)
        # Small top accent bar
        d.rectangle([4 + 28, 4 + 22, 4 + 78, 4 + 27], fill=accent + (int(245 * alpha),))
        f1 = _font(32, "georgiab")
        f2 = _font(21, "arial")
        d.text((4 + 28, 4 + 38), title, font=f1, fill=CREAM + (int(255 * alpha),))
        d.text((4 + 28, 4 + 86), sub, font=f2, fill=accent + (int(235 * alpha),))
        img.alpha_composite(ov, (cx - bw // 2 - 4, cy - bh // 2 - 4))

    def render_frame(self, local_sec: float, dur: float) -> np.ndarray:
        """
        local_sec relative to 23.96s (dur = 10.22s):
          0.00 - 2.60s: "By then, the experience might feel different." -> Timeline sweeps FIRST TASTE -> LATER
          2.60 - 4.75s: "Maybe you notice the sweetness more."         -> Card 1 SWEETNESS blooms warm gold
          4.75 - 7.20s: "Maybe the bitter edge stands out."            -> Card 2 BITTER EDGE blooms warm ochre
          7.20 - 10.2s: "Or maybe you simply prefer that first taste." -> Card 3 FIRST TASTE blooms cream + left pod glows
        """
        img = self.bg.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Top timeline bar: FIRST TASTE  --------->  RETURNING LATER
        y_bar = 185
        x_l, x_r = 560, 1360
        prog = _smoothstep((local_sec - 0.35) / 2.2)
        d.line([(x_l, y_bar), (x_r, y_bar)], fill=(255, 248, 226, 48), width=4)
        xe = x_l + (x_r - x_l) * prog
        if prog > 0.01:
            d.line([(x_l, y_bar), (xe, y_bar)], fill=GOLD + (225,), width=4)

        # Left node (FIRST TASTE) and right node (LATER)
        prefer_first = _smoothstep((local_sec - 7.15) / 0.55)
        # Pulse left node softly when Puck says "Or maybe you simply prefer that first taste."
        for x_pt, col, active in ((x_l, CREAM if prefer_first > 0.2 else GOLD, 1.0), (x_r, GOLD, prog)):
            if active > 0.05:
                rr = 18 + (10 * prefer_first if x_pt == x_l else 0)
                d.ellipse([x_pt - rr, y_bar - rr, x_pt + rr, y_bar + rr], fill=col + (int(70 * active),))
                d.ellipse([x_pt - 9, y_bar - 9, x_pt + 9, y_bar + 9], fill=col + (int(255 * active),),
                          outline=(15, 24, 23, 255), width=2)

        f_tl = _font(22, "arialbd")
        for lbl, xp, al in (("FIRST TASTE", x_l, 1.0), ("COMING BACK LATER", x_r, max(0.35, prog))):
            b = d.textbbox((0, 0), lbl, font=f_tl)
            d.text((xp - (b[2] - b[0]) // 2, y_bar - 44), lbl, font=f_tl, fill=CREAM + (int(235 * al),))

        # Subtle warm halo over left or right pod inside the open shell
        a_sweet = _smoothstep((local_sec - 2.55) / 0.55)
        a_bitter = _smoothstep((local_sec - 4.75) / 0.55)
        a_first = _smoothstep((local_sec - 7.15) / 0.55)

        if a_sweet > 0.02 and a_first < 0.85:
            ha = int(55 * a_sweet * (1.0 - 0.5 * a_first))
            d.ellipse([960 + 10, 475 - 102, 960 + 212, 475 + 100], outline=GOLD + (ha * 3,), width=4)
        if a_first > 0.02:
            d.ellipse([960 - 212, 475 - 102, 960 - 10, 475 + 100], outline=CREAM + (int(215 * a_first),), width=4)

        img.alpha_composite(ov)

        # Three clean subjective perception cards arranged neatly across y=760 (above bottom 20% safe area!)
        self._draw_card(img, 455, 765, "Sweetness", "May feel more prominent", a_sweet, GOLD)
        self._draw_card(img, 960, 765, "Bitter Edge", "May stand out more clearly", a_bitter, OCHRE)
        self._draw_card(img, 1465, 765, "First Taste", "Or you may prefer bite one", a_first, CREAM)

        rgb = np.asarray(img.convert("RGB"))
        return rgb[:, :, ::-1].copy()


if __name__ == "__main__":
    import cv2
    td = TastingShiftDiagram()
    imgs = [cv2.resize(td.render_frame(t, 10.22), (960, 540)) for t in (1.5, 3.6, 6.0, 8.8)]
    grid = np.vstack([np.hstack(imgs[:2]), np.hstack(imgs[2:])])
    out = Path(__file__).resolve().parent / "tasting_preview.jpg"
    cv2.imwrite(str(out), grid)
    print("Saved", out)

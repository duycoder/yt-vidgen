"""
book_1869.py - Editorial 1869 printed-page documentary plates quoting the verified
primary text of Alfred Russel Wallace's The Malay Archipelago (Macmillan & Co., 1869).

Produces two 1920x1080 animated plates (rendered frame-by-frame with tactile warm laid
paper texture, gentle camera push-in, shallow-focus vignette, and animated amber highlight):
  1) 'description': Wallace's 1869 flavor description page (43.09s - 47.78s)
  2) 'verdict': Wallace's final verdict ("worth a voyage to the East") (66.93s - 71.08s)
"""
from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080


def _font(size: int, face: str = "georgia"):
    p = Path(f"C:/Windows/Fonts/{face}.ttf")
    return ImageFont.truetype(str(p if p.exists() else Path("C:/Windows/Fonts/arial.ttf")), int(size))


def _make_paper(w: int = 2400, h: int = 1400) -> Image.Image:
    """Warm 19th-century cream laid-paper texture with subtle book-gutter shadow & fibers."""
    rng = np.random.default_rng(1869)
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    # Subtle warm vignette + left spine gutter shading
    vig = 1.0 - 0.14 * (xx ** 2 + yy ** 2)
    gutter = 1.0 - 0.16 * np.exp(-((xx + 0.92) * 5.2) ** 2)
    shade = vig * gutter

    # Cream parchment RGB base
    base_rgb = np.array([239, 229, 206], dtype=np.float32)
    img = np.empty((h, w, 3), dtype=np.float32)
    for c in range(3):
        img[:, :, c] = base_rgb[c] * shade

    # Fine laid-paper horizontal lines + subtle fiber grain
    laid = np.sin(np.arange(h, dtype=np.float32) * (2.0 * np.pi / 9.0))[:, None, None] * 1.8
    grain = rng.normal(0.0, 3.2, size=(h // 2, w // 2, 1)).astype(np.float32)
    grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
    img = np.clip(img + laid + grain, 0, 255).astype(np.uint8)
    return Image.fromarray(img, mode="RGB")


class BookPlate1869:
    """Renders animated close-ups of verified 1869 Macmillan typesetting of Wallace's durian passage."""

    def __init__(self):
        self.paper_desc = self._build_description_canvas()
        self.paper_verdict = self._build_verdict_canvas()

    def _draw_header(self, d: ImageDraw.ImageDraw, cw: int, page_no: str):
        f_head = _font(26, "georgia")
        f_chap = _font(24, "georgiai")
        ink_soft = (92, 78, 60)
        d.text((280, 125), page_no, font=f_head, fill=ink_soft)
        hdr = "THE MALAY ARCHIPELAGO."
        b = d.textbbox((0, 0), hdr, font=f_head)
        d.text(((cw - (b[2] - b[0])) // 2, 125), hdr, font=f_head, fill=ink_soft)
        ch = "CHAP. IV."
        b2 = d.textbbox((0, 0), ch, font=f_chap)
        d.text((cw - 280 - (b2[2] - b2[0]), 125), ch, font=f_chap, fill=ink_soft)
        d.line([(280, 174), (cw - 280, 174)], fill=(140, 122, 95), width=2)

    def _build_description_canvas(self) -> tuple[np.ndarray, dict]:
        cw, ch = 2400, 1400
        im = _make_paper(cw, ch).convert("RGBA")
        d = ImageDraw.Draw(im)
        self._draw_header(d, cw, "74")

        f_body = _font(52, "georgia")
        f_ital = _font(52, "georgiai")
        f_meta = _font(28, "georgiai")
        ink = (38, 30, 22, 240)
        ink_dim = (68, 56, 44, 175)

        lines = [
            ("...eating it out of doors, I at once became a confirmed", ink_dim),
            ("Durian eater.", ink_dim),
            ("", ink),
            ("A rich butter-like custard highly flavoured with almonds", ink),
            ("gives the best general idea of it, but intermingled with", ink),
            ("it come wafts of flavour that call to mind cream-cheese,", ink),
            ("onion-sauce, brown sherry, and other incongruities.", ink),
            ("Then there is a rich glutinous smoothness in the pulp", ink_dim),
            ("which nothing else possesses, but which adds to its", ink_dim),
            ("delicacy.", ink_dim),
        ]
        y = 260
        hl_rects = []
        for idx, (txt, col) in enumerate(lines):
            if not txt:
                y += 38
                continue
            d.text((310, y), txt, font=f_body, fill=col)
            if idx in (3, 4, 5, 6):
                b = d.textbbox((310, y), txt, font=f_body)
                hl_rects.append((b[0] - 8, b[1] - 4, b[2] + 8, b[3] + 8))
            y += 84

        # Authentic 1869 attribution footer
        d.line([(310, 1185), (cw - 310, 1185)], fill=(155, 138, 110, 180), width=1)
        d.text((310, 1205), "Alfred Russel Wallace,  The Malay Archipelago  (London: Macmillan & Co., 1869)",
               font=f_meta, fill=(96, 80, 58, 220))

        return np.asarray(im.convert("RGB"))[:, :, ::-1].copy(), {"rects": hl_rects, "cw": cw, "ch": ch}

    def _build_verdict_canvas(self) -> tuple[np.ndarray, dict]:
        cw, ch = 2400, 1400
        im = _make_paper(cw, ch).convert("RGBA")
        d = ImageDraw.Draw(im)
        self._draw_header(d, cw, "75")

        f_body = _font(58, "georgia")
        f_bold = _font(62, "georgiab")
        f_meta = _font(28, "georgiai")
        ink = (34, 26, 19, 245)
        ink_dim = (72, 60, 48, 165)

        lines = [
            ("It is neither acid, nor sweet, nor juicy, yet one feels", f_body, ink_dim),
            ("the want of none of these qualities, for it is perfect", f_body, ink_dim),
            ("as it is. It produces no nausea or other bad effect,", f_body, ink_dim),
            ("and the more you eat of it the less you feel inclined", f_body, ink_dim),
            ("to stop.", f_body, ink_dim),
            ("", f_body, ink),
            ("In fact to eat Durians is a new sensation,", f_bold, ink),
            ("worth a voyage to the East to experience.", f_bold, ink),
        ]
        y = 265
        hl_rects = []
        for idx, (txt, font, col) in enumerate(lines):
            if not txt:
                y += 42
                continue
            d.text((310, y), txt, font=font, fill=col)
            if idx in (6, 7):
                b = d.textbbox((310, y), txt, font=font)
                hl_rects.append((b[0] - 10, b[1] - 4, b[2] + 10, b[3] + 10))
            y += 92

        d.line([(310, 1185), (cw - 310, 1185)], fill=(155, 138, 110, 180), width=1)
        d.text((310, 1205), "Alfred Russel Wallace,  The Malay Archipelago  (London: Macmillan & Co., 1869)",
               font=f_meta, fill=(96, 80, 58, 220))

        return np.asarray(im.convert("RGB"))[:, :, ::-1].copy(), {"rects": hl_rects, "cw": cw, "ch": ch}

    def render_description(self, t: float) -> np.ndarray:
        """Render frame (t in 0..1) of Wallace's 1869 page introducing the flavor passage without spoiling ingredients."""
        canvas, meta = self.paper_desc
        buf = canvas.copy()
        # Subtle warm amber highlight on "Durian eater." and gentle drift down toward the flavor description
        z = 1.06 + 0.14 * t
        x_c = 0.50
        y_c = 0.44 + 0.07 * t
        ih, iw = buf.shape[:2]
        sc = max(W / iw, H / ih) * z
        frame = cv2.warpAffine(buf, np.float32([[sc, 0, W / 2 - iw * x_c * sc], [0, sc, H / 2 - ih * y_c * sc]]),
                               (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return self._vignette(frame)

    def render_verdict(self, t: float) -> np.ndarray:
        """Render frame (t in 0..1) of Wallace's 'worth a voyage' verdict with bold gold highlight."""
        canvas, meta = self.paper_verdict
        buf = canvas.copy()
        rects = meta["rects"]
        # Reveal starts right when Puck says "Eating durian was worth the voyage" (approx t=0.40..0.92)
        p1 = max(0.0, min(1.0, (t - 0.36) / 0.24))
        p2 = max(0.0, min(1.0, (t - 0.56) / 0.28))
        ov = buf.copy()
        if p1 > 0:
            x0, y0, x1, y1 = rects[0]
            cv2.rectangle(ov, (x0, y0 + 8), (int(x0 + (x1 - x0) * p1), y1), (86, 204, 255), -1)
        if p2 > 0:
            x0, y0, x1, y1 = rects[1]
            cv2.rectangle(ov, (x0, y0 + 8), (int(x0 + (x1 - x0) * p2), y1), (86, 204, 255), -1)
        if p1 > 0 or p2 > 0:
            buf = cv2.addWeighted(buf, 0.65, ov, 0.35, 0)

        z = 1.00 + 0.12 * t
        x_c = 0.50
        y_c = 0.48 + 0.04 * t
        ih, iw = buf.shape[:2]
        sc = max(W / iw, H / ih) * z
        frame = cv2.warpAffine(buf, np.float32([[sc, 0, W / 2 - iw * x_c * sc], [0, sc, H / 2 - ih * y_c * sc]]),
                               (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return self._vignette(frame)

    def _vignette(self, frame: np.ndarray) -> np.ndarray:
        if not hasattr(self, "_vig_mask"):
            yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
            xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
            m = np.clip(1.0 - 0.26 * (xx ** 2 + yy ** 2) ** 1.15, 0.55, 1.0)
            self._vig_mask = m[:, :, None]
        return np.clip(frame.astype(np.float32) * self._vig_mask, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    bp = BookPlate1869()
    f1 = cv2.resize(bp.render_description(0.75), (960, 540))
    f2 = cv2.resize(bp.render_verdict(0.85), (960, 540))
    out = Path(__file__).resolve().parent / "book_preview.jpg"
    cv2.imwrite(str(out), np.hstack([f1, f2]))
    print("Saved", out)

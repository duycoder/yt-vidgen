"""
overlays.py - Documentary-grade RGBA overlay cards, sequential pop-in labels,
animated checklists (with crisp vector checkmarks), and positional grid pins.

Rendered via Pillow into tightly cropped RGBA PNGs and composited in FFmpeg
with smooth alpha fade + subtle slide-up entrance. Zero drawtext glyph issues.

Backwards-compatible with simple callouts:
  {"text": "SOLUBLE TANNINS", "sub": "= a chalky, bone-dry mouthfeel"}

Extended callout schemas (stored in prompts.json["callouts"][shot_id]):
  1) label (default):
     {"kind": "label", "text": "...", "sub": "...", "pos": "bottom|top|tl|tr|bl|br|center", "at": 0.4, "dur": null}
  2) cards (sequential pop-in cards):
     {"kind": "cards", "pos": "top|bottom|center", "layout": "row|pop|stack", "keep": true,
      "items": [{"text": "New York", "sub": "", "at": 2.4}, ...]}
  3) checklist (comparison / feature panel with vector checkmarks):
     {"kind": "checklist", "title": "TOMMY ATKINS", "sub": "...", "pos": "right|left",
      "items": [{"text": "Tough skin", "icon": "check|cross|dot", "at": 2.1}, ...]}
  4) pins (positional labels for variety grids / diagrams):
     {"kind": "pins", "items": [{"text": "Irwin", "sub": "Floral", "x": 0.5, "y": 0.88, "at": 1.0}, ...]}
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Documentary palette (matches persimmon editorial cards & vidgen studio)
BG_DARK = (18, 16, 14, 218)
BG_PANEL = (18, 16, 14, 224)
BORDER_GOLD = (224, 168, 90, 155)
ACCENT_GOLD = (232, 178, 92, 255)
TEXT_MAIN = (252, 249, 242, 255)
TEXT_SUB = (224, 214, 195, 245)
CHECK_BG = (34, 88, 54, 245)
CHECK_FG = (126, 228, 154, 255)
CROSS_BG = (104, 38, 36, 245)
CROSS_FG = (244, 134, 128, 255)
DOT_BG = (96, 72, 32, 245)
SHADOW_COLOR = (0, 0, 0, 140)


def _font_path(font: str, variant: str = "regular") -> str:
    """Resolve regular / bold / italic font variants from a base font path (e.g. georgia.ttf)."""
    p = Path(font)
    suffix_map = {"bold": "b", "italic": "i", "bold_italic": "z", "regular": ""}
    tag = suffix_map.get(variant, "")
    if tag:
        cand = p.with_name(p.stem + tag + p.suffix)
        if cand.exists():
            return str(cand)
        if variant == "bold":
            cand2 = p.with_name(p.stem + "bd" + p.suffix)
            if cand2.exists():
                return str(cand2)
    return str(p)


def _load_font(font: str, size: int, variant: str = "regular"):
    size = max(10, int(round(size)))
    for candidate in (_font_path(font, variant), font, "C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/arial.ttf"):
        try:
            if candidate and Path(candidate).exists():
                return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _text_metrics(draw: ImageDraw.ImageDraw, text: str, fnt) -> tuple[int, int, int, int]:
    """Return (width, height, x_offset, y_offset) for exact ink-centered drawing."""
    if not text:
        return 0, 0, 0, 0
    x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=fnt)
    return x1 - x0, y1 - y0, x0, y0


def _text_size(draw: ImageDraw.ImageDraw, text: str, fnt) -> tuple[int, int]:
    w, h, _, _ = _text_metrics(draw, text, fnt)
    return w, h


def _line_height(fnt) -> int:
    try:
        asc, desc = fnt.getmetrics()
        return asc + desc
    except Exception:
        return 32


def _draw_centered_text(draw: ImageDraw.ImageDraw, x: int, y_top: int, box_h: int, text: str, fnt, fill):
    """Draw text vertically centered inside [y_top, y_top + box_h] using ink bbox (no baseline drift)."""
    if not text:
        return
    _, h, x0, y0 = _text_metrics(draw, text, fnt)
    draw.text((x - x0, y_top + (box_h - h) // 2 - y0), text, font=fnt, fill=fill)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    words = (text or "").split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        test = f"{cur} {w}"
        if _text_size(draw, test, fnt)[0] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _card_canvas(w: int, h: int, pad_shadow: int, radius: int, bg=BG_DARK, border=BORDER_GOLD,
                 accent_left: int = 0) -> tuple[Image.Image, ImageDraw.ImageDraw, int, int]:
    """Create a tightly cropped RGBA canvas with soft drop shadow and rounded card box."""
    cw, ch = w + pad_shadow * 2, h + pad_shadow * 2
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    # Soft drop shadow
    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    x0, y0 = pad_shadow, pad_shadow
    sd.rounded_rectangle([x0, y0 + max(3, pad_shadow // 4), x0 + w, y0 + h + max(3, pad_shadow // 4)],
                         radius=radius, fill=SHADOW_COLOR)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=max(4, pad_shadow // 2)))
    img.alpha_composite(sh)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=radius, fill=bg, outline=border, width=max(1, radius // 8))
    if accent_left > 0:
        # Crisp warm-gold vertical accent bar inset inside the left edge
        inset = max(6, radius // 2)
        d.rounded_rectangle([x0 + inset, y0 + inset, x0 + inset + accent_left, y0 + h - inset],
                            radius=max(2, accent_left // 2), fill=ACCENT_GOLD)
    return img, d, x0, y0


def _draw_icon(img: Image.Image, cx: int, cy: int, size: int, icon: str):
    """Supersampled anti-aliased vector badge (check, cross, dot, star) — never relies on font glyphs."""
    ss = 4
    s = max(16, int(size))
    buf = Image.new("RGBA", (s * ss, s * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(buf)
    pad = 2 * ss
    box = [pad, pad, s * ss - pad, s * ss - pad]
    if icon == "cross":
        d.ellipse(box, fill=CROSS_BG, outline=CROSS_FG, width=max(2, int(ss * 1.4)))
        m = int(s * ss * 0.32)
        lw = max(3, int(s * ss * 0.11))
        d.line([(m, m), (s * ss - m, s * ss - m)], fill=CROSS_FG, width=lw)
        d.line([(s * ss - m, m), (m, s * ss - m)], fill=CROSS_FG, width=lw)
    elif icon == "dot":
        d.ellipse(box, fill=DOT_BG, outline=ACCENT_GOLD, width=max(2, int(ss * 1.4)))
        r = int(s * ss * 0.18)
        mid = s * ss // 2
        d.ellipse([mid - r, mid - r, mid + r, mid + r], fill=ACCENT_GOLD)
    else:  # "check" (default)
        d.ellipse(box, fill=CHECK_BG, outline=CHECK_FG, width=max(2, int(ss * 1.4)))
        lw = max(3, int(s * ss * 0.11))
        p1 = (int(s * ss * 0.27), int(s * ss * 0.52))
        p2 = (int(s * ss * 0.44), int(s * ss * 0.69))
        p3 = (int(s * ss * 0.74), int(s * ss * 0.34))
        d.line([p1, p2, p3], fill=CHECK_FG, width=lw, joint="curve")
    small = buf.resize((s, s), Image.LANCZOS)
    img.alpha_composite(small, (cx - s // 2, cy - s // 2))


def _render_label_card(text: str, sub: str, W: int, H: int, font: str,
                       max_w_frac: float = 0.76, compact: bool = False,
                       accent: bool = True) -> Image.Image:
    """Render one documentary label card as a tightly cropped RGBA image."""
    sc = H / 1080.0
    f_main = _load_font(font, round((46 if compact else 58) * sc), "bold")
    f_sub = _load_font(font, round((28 if compact else 34) * sc), "italic")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    max_text_w = int(W * max_w_frac)
    lines = _wrap_text(probe, text, f_main, max_text_w)
    sub_lines = _wrap_text(probe, sub, f_sub, max_text_w) if sub else []

    line_gap = round(10 * sc)
    sub_gap = round(12 * sc) if (lines and sub_lines) else 0
    m_lh = _line_height(f_main)
    s_lh = _line_height(f_sub)
    m_sizes = [_text_metrics(probe, ln, f_main) for ln in lines]
    s_sizes = [_text_metrics(probe, ln, f_sub) for ln in sub_lines]
    tw = max([m[0] for m in m_sizes + s_sizes] or [round(120 * sc)])
    mh = len(lines) * m_lh + max(0, len(lines) - 1) * line_gap
    sh = len(sub_lines) * s_lh + max(0, len(sub_lines) - 1) * round(6 * sc)

    pad_x = round((28 if compact else 38) * sc)
    pad_y = round((18 if compact else 24) * sc)
    accent_w = round((6 if compact else 8) * sc) if accent else 0
    accent_pad = (accent_w + round(20 * sc)) if accent else 0
    box_w = tw + pad_x * 2 + accent_pad
    box_h = mh + sh + sub_gap + pad_y * 2
    pad_shadow = round(18 * sc)
    radius = round((12 if compact else 14) * sc)

    img, d, x0, y0 = _card_canvas(box_w, box_h, pad_shadow, radius, accent_left=accent_w)
    tx = x0 + pad_x + accent_pad
    ty = y0 + pad_y
    for ln in lines:
        _draw_centered_text(d, tx, ty, m_lh, ln, f_main, TEXT_MAIN)
        ty += m_lh + line_gap
    if sub_lines:
        ty += sub_gap - line_gap
        for ln in sub_lines:
            _draw_centered_text(d, tx, ty, s_lh, ln, f_sub, TEXT_SUB)
            ty += s_lh + round(6 * sc)
    return img


def _render_city_pill(text: str, sub: str, W: int, H: int, font: str) -> Image.Image:
    """Clean editorial location / item card for sequential pop-ins (uniform height across items)."""
    sc = H / 1080.0
    f_main = _load_font(font, round(44 * sc), "bold")
    f_sub = _load_font(font, round(24 * sc), "italic")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    mw, _ = _text_size(probe, text, f_main)
    sw, _ = _text_size(probe, sub, f_sub) if sub else (0, 0)
    m_lh = _line_height(f_main)
    s_lh = _line_height(f_sub) if sub else 0
    dot_r = round(7 * sc)
    dot_space = dot_r * 2 + round(16 * sc)
    pad_x = round(30 * sc)
    pad_y = round(16 * sc)
    gap = round(4 * sc) if sub else 0
    box_w = max(mw + dot_space, sw + dot_space) + pad_x * 2
    box_h = m_lh + s_lh + gap + pad_y * 2
    pad_shadow = round(16 * sc)
    radius = round(14 * sc)
    img, d, x0, y0 = _card_canvas(box_w, box_h, pad_shadow, radius, bg=BG_PANEL, border=BORDER_GOLD, accent_left=0)

    cx = x0 + pad_x + dot_r
    cy = y0 + pad_y + m_lh // 2
    d.ellipse([cx - dot_r - 3, cy - dot_r - 3, cx + dot_r + 3, cy + dot_r + 3], fill=(232, 178, 92, 65))
    d.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=ACCENT_GOLD)
    tx = x0 + pad_x + dot_space
    _draw_centered_text(d, tx, y0 + pad_y, m_lh, text, f_main, TEXT_MAIN)
    if sub:
        _draw_centered_text(d, tx, y0 + pad_y + m_lh + gap, s_lh, sub, f_sub, TEXT_SUB)
    return img


def _render_checklist_header(title: str, sub: str, panel_w: int, H: int, font: str) -> Image.Image:
    sc = H / 1080.0
    f_title = _load_font(font, round(40 * sc), "bold")
    f_sub = _load_font(font, round(25 * sc), "italic")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw, _ = _text_size(probe, title, f_title)
    sw, _ = _text_size(probe, sub, f_sub) if sub else (0, 0)
    t_lh = _line_height(f_title)
    s_lh = _line_height(f_sub) if sub else 0
    pad_x = round(28 * sc)
    pad_top = round(18 * sc)
    pad_bot = round(22 * sc)
    gap = round(4 * sc) if sub else 0
    box_w = max(panel_w, max(tw, sw) + pad_x * 2)
    box_h = t_lh + s_lh + gap + pad_top + pad_bot
    pad_shadow = round(16 * sc)
    img, d, x0, y0 = _card_canvas(box_w, box_h, pad_shadow, round(14 * sc), bg=BG_PANEL, border=BORDER_GOLD)
    _draw_centered_text(d, x0 + pad_x, y0 + pad_top, t_lh, title, f_title, ACCENT_GOLD)
    if sub:
        _draw_centered_text(d, x0 + pad_x, y0 + pad_top + t_lh + gap, s_lh, sub, f_sub, TEXT_SUB)
    ly = y0 + box_h - round(10 * sc)
    d.rectangle([x0 + pad_x, ly, x0 + box_w - pad_x, ly + max(2, round(3 * sc))], fill=ACCENT_GOLD)
    return img


def _render_checklist_row(text: str, sub: str, icon: str, panel_w: int, H: int, font: str) -> Image.Image:
    sc = H / 1080.0
    f_main = _load_font(font, round(36 * sc), "bold")
    f_sub = _load_font(font, round(22 * sc), "regular")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    icon_sz = round(42 * sc)
    pad_x = round(24 * sc)
    pad_y = round(15 * sc)
    text_x_off = pad_x + icon_sz + round(18 * sc)
    max_tw = max(round(200 * sc), panel_w - text_x_off - pad_x)
    lines = _wrap_text(probe, text, f_main, max_tw)
    sub_lines = _wrap_text(probe, sub, f_sub, max_tw) if sub else []
    m_lh = _line_height(f_main)
    s_lh = _line_height(f_sub)
    mh = len(lines) * m_lh + max(0, len(lines) - 1) * round(4 * sc)
    sh = len(sub_lines) * s_lh + max(0, len(sub_lines) - 1) * round(4 * sc)
    gap = round(4 * sc) if sub_lines else 0
    box_h = max(icon_sz + pad_y * 2, mh + sh + gap + pad_y * 2)
    pad_shadow = round(14 * sc)
    border = CHECK_FG[:3] + (120,) if icon == "check" else (CROSS_FG[:3] + (120,) if icon == "cross" else BORDER_GOLD)
    img, d, x0, y0 = _card_canvas(panel_w, box_h, pad_shadow, round(12 * sc), bg=BG_DARK, border=border)
    _draw_icon(img, x0 + pad_x + icon_sz // 2, y0 + box_h // 2, icon_sz, icon)
    ty = y0 + (box_h - (mh + sh + gap)) // 2
    for ln in lines:
        _draw_centered_text(d, x0 + text_x_off, ty, m_lh, ln, f_main, TEXT_MAIN)
        ty += m_lh + round(4 * sc)
    if sub_lines:
        ty += gap - round(4 * sc)
        for ln in sub_lines:
            _draw_centered_text(d, x0 + text_x_off, ty, s_lh, ln, f_sub, TEXT_SUB)
            ty += s_lh + round(4 * sc)
    return img


def _render_pin_pill(text: str, sub: str, W: int, H: int, font: str) -> Image.Image:
    """Compact high-contrast pill for variety grids / diagrams (covers foreign captions cleanly)."""
    sc = H / 1080.0
    f_main = _load_font(font, round(30 * sc), "bold")
    f_sub = _load_font(font, round(21 * sc), "italic")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    mw, _ = _text_size(probe, text, f_main)
    sw, _ = _text_size(probe, sub, f_sub) if sub else (0, 0)
    m_lh = _line_height(f_main)
    s_lh = _line_height(f_sub) if sub else 0
    pad_x = round(22 * sc)
    pad_y = round(11 * sc)
    gap = round(3 * sc) if sub else 0
    box_w = max(mw, sw) + pad_x * 2
    box_h = m_lh + s_lh + gap + pad_y * 2
    pad_shadow = round(12 * sc)
    img, d, x0, y0 = _card_canvas(box_w, box_h, pad_shadow, round(12 * sc),
                                  bg=(16, 14, 12, 238), border=BORDER_GOLD)
    _draw_centered_text(d, x0 + (box_w - mw) // 2, y0 + pad_y, m_lh, text, f_main, TEXT_MAIN)
    if sub:
        _draw_centered_text(d, x0 + (box_w - sw) // 2, y0 + pad_y + m_lh + gap, s_lh, sub, f_sub, ACCENT_GOLD)
    return img


def _anchor_xy(pos: str, iw: int, ih: int, W: int, H: int) -> tuple[int, int]:
    mx, my = int(W * 0.045), int(H * 0.065)
    pos = (pos or "bottom").lower()
    if pos == "top":
        return (W - iw) // 2, my
    if pos == "center":
        return (W - iw) // 2, (H - ih) // 2
    if pos == "tl":
        return mx, my
    if pos == "tr":
        return W - iw - mx, my
    if pos == "bl":
        return mx, H - ih - int(H * 0.09)
    if pos == "br":
        return W - iw - mx, H - ih - int(H * 0.09)
    if pos == "left":
        return mx, (H - ih) // 2
    if pos == "right":
        return W - iw - mx, (H - ih) // 2
    # default: editorial lower third
    return (W - iw) // 2, int(H * 0.72) - ih // 2


def _save_png(img: Image.Image, tmp: Path, key_data) -> Path:
    h = hashlib.sha1(json.dumps(key_data, sort_keys=True, default=str).encode()).hexdigest()[:12]
    p = tmp / f"_ov_{h}.png"
    img.save(p, "PNG")
    return p


def build_overlays(callouts, tmp: Path, tag: str, W: int, H: int, font: str) -> list[dict]:
    """Convert [(shot_start, shot_end, callout_dict)] -> list of compositing specs:
       {path: Path, x: int, y: int, start: float, end: float, fade_in: float, fade_out: float, slide: int}
    """
    specs: list[dict] = []
    sc = H / 1080.0
    slide_px = round(18 * sc)

    for k, (sa, sb, co) in enumerate(callouts):
        if not isinstance(co, dict):
            continue
        shot_dur = sb - sa
        if shot_dur < 0.8:
            continue
        kind = (co.get("kind") or "label").lower()
        def_end = sb - 0.20

        if kind == "label":
            txt = (co.get("text") or "").strip()
            sub = (co.get("sub") or "").strip()
            if not txt and not sub:
                continue
            a = sa + float(co.get("at") if co.get("at") is not None else min(0.40, shot_dur * 0.15))
            b = (a + float(co["dur"])) if co.get("dur") else def_end
            b = min(b, sb - 0.10)
            if b - a < 0.6:
                continue
            img = _render_label_card(txt, sub, W, H, font, compact=bool(co.get("compact")))
            x, y = _anchor_xy(co.get("pos", "bottom"), img.width, img.height, W, H)
            p = _save_png(img, tmp, [tag, k, "label", W, H, font, co])
            specs.append(dict(path=p, x=x, y=y, start=a, end=b, fade_in=0.32, fade_out=0.30, slide=slide_px))

        elif kind == "cards":
            items = [it for it in (co.get("items") or []) if isinstance(it, dict) and (it.get("text") or "").strip()]
            if not items:
                continue
            keep = co.get("keep", True)
            layout = (co.get("layout") or "row").lower()
            pos = (co.get("pos") or "top").lower()
            imgs = [_render_city_pill(it["text"].strip(), (it.get("sub") or "").strip(), W, H, font) for it in items]
            n = len(items)
            # Compute default staggered timings if `at` not supplied
            usable = max(0.8, shot_dur - 0.7)
            starts = []
            for j, it in enumerate(items):
                if it.get("at") is not None:
                    t = sa + float(it["at"])
                else:
                    t = sa + 0.40 + usable * j / n
                starts.append(t)

            # Compute layout positions
            gap_x = round(22 * sc)
            gap_y = round(14 * sc)
            coords = []
            if layout == "row":
                total_w = sum(im.width for im in imgs) + gap_x * (n - 1)
                start_x = max(round(20 * sc), (W - total_w) // 2)
                base_y = int(H * (0.075 if pos == "top" else 0.74 if pos == "bottom" else 0.44))
                cx = start_x
                for im in imgs:
                    coords.append((cx, base_y))
                    cx += im.width + gap_x
            elif layout == "stack":
                base_y = int(H * (0.10 if pos in ("top", "tl", "tr") else 0.28))
                for j, im in enumerate(imgs):
                    x, _ = _anchor_xy(pos, im.width, im.height, W, H)
                    coords.append((x, base_y + j * (im.height + gap_y)))
            else:  # "pop" (same position, one replaces another)
                for im in imgs:
                    coords.append(_anchor_xy(pos, im.width, im.height, W, H))

            for j, (it, im, (x, y)) in enumerate(zip(items, imgs, coords)):
                a = starts[j]
                if it.get("dur"):
                    b = a + float(it["dur"])
                elif keep and layout != "pop":
                    b = def_end
                else:
                    b = (starts[j + 1] - 0.08) if j + 1 < n else def_end
                b = min(b, sb - 0.10)
                if b - a < 0.45:
                    continue
                if it.get("x") is not None and it.get("y") is not None:
                    x = max(0, min(W - im.width, int(float(it["x"]) * W) - im.width // 2))
                    y = max(0, min(H - im.height, int(float(it["y"]) * H) - im.height // 2))
                p = _save_png(im, tmp, [tag, k, "card", j, W, H, font, it])
                specs.append(dict(path=p, x=x, y=y, start=a, end=b, fade_in=0.25, fade_out=0.25, slide=slide_px))

        elif kind == "checklist":
            items = [it for it in (co.get("items") or []) if isinstance(it, dict) and (it.get("text") or "").strip()]
            title = (co.get("title") or "").strip()
            sub = (co.get("sub") or "").strip()
            if not items and not title:
                continue
            pos = (co.get("pos") or "right").lower()
            panel_w = int(W * float(co.get("width", 0.34)))
            mx = int(W * 0.045)
            row_imgs = [_render_checklist_row(it["text"].strip(), (it.get("sub") or "").strip(),
                                              (it.get("icon") or "check").lower(), panel_w, H, font)
                        for it in items]
            hdr_img = _render_checklist_header(title, sub, panel_w, H, font) if title else None

            gap_y = round(10 * sc)
            all_h = (hdr_img.height + gap_y if hdr_img else 0) + sum(im.height for im in row_imgs) + max(0, len(row_imgs) - 1) * gap_y
            # Center vertically with slight upper bias
            top_y = max(int(H * 0.08), (H - all_h) // 2)
            # X alignment
            ref_w = hdr_img.width if hdr_img else (row_imgs[0].width if row_imgs else panel_w)
            if pos == "left":
                px = mx
            elif pos == "center":
                px = (W - ref_w) // 2
            else:
                px = W - ref_w - mx

            cy = top_y
            if hdr_img:
                ha = sa + float(co.get("at") if co.get("at") is not None else 0.35)
                if def_end - ha >= 0.5:
                    hp = _save_png(hdr_img, tmp, [tag, k, "chk_hdr", W, H, font, title, sub, panel_w])
                    specs.append(dict(path=hp, x=px, y=cy, start=ha, end=def_end,
                                      fade_in=0.30, fade_out=0.28, slide=slide_px))
                cy += hdr_img.height + gap_y

            usable = max(0.8, shot_dur - 1.2)
            n = len(items)
            for j, (it, im) in enumerate(zip(items, row_imgs)):
                a = sa + float(it["at"]) if it.get("at") is not None else sa + 0.7 + usable * j / max(1, n)
                b = min(a + float(it["dur"]), sb - 0.10) if it.get("dur") else def_end
                if b - a >= 0.45:
                    rp = _save_png(im, tmp, [tag, k, "chk_row", j, W, H, font, it, panel_w])
                    specs.append(dict(path=rp, x=px, y=cy, start=a, end=b,
                                      fade_in=0.25, fade_out=0.28, slide=slide_px))
                cy += im.height + gap_y

        elif kind == "pins":
            items = [it for it in (co.get("items") or []) if isinstance(it, dict) and (it.get("text") or "").strip()]
            if not items:
                continue
            n = len(items)
            usable = max(0.6, shot_dur - 1.0)
            for j, it in enumerate(items):
                im = _render_pin_pill(it["text"].strip(), (it.get("sub") or "").strip(), W, H, font)
                nx = float(it.get("x", (j + 0.5) / n))
                ny = float(it.get("y", 0.86))
                x = max(4, min(W - im.width - 4, int(nx * W) - im.width // 2))
                y = max(4, min(H - im.height - 4, int(ny * H) - im.height // 2))
                a = sa + float(it["at"]) if it.get("at") is not None else sa + 0.35 + usable * j / max(1, n) * 0.55
                b = min(a + float(it["dur"]), sb - 0.10) if it.get("dur") else def_end
                if b - a < 0.45:
                    continue
                pp = _save_png(im, tmp, [tag, k, "pin", j, W, H, font, it])
                specs.append(dict(path=pp, x=x, y=y, start=a, end=b, fade_in=0.25, fade_out=0.25, slide=round(10 * sc)))

    return specs


def overlay_ffmpeg_parts(specs: list[dict], base_label: str, first_input_idx: int, FPS: int) -> tuple[list[str], list[str], str]:
    """Return (extra_inputs, filter_chains, final_video_label) to composite overlay specs onto base_label."""
    extra_inputs: list[str] = []
    chains: list[str] = []
    cur = base_label
    for k, sp in enumerate(specs):
        idx = first_input_idx + k
        d = max(0.3, sp["end"] - sp["start"])
        fi = min(sp["fade_in"], d * 0.4)
        fo = min(sp["fade_out"], d * 0.4)
        st_out = max(0.0, d - fo)
        extra_inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", str(sp["path"])]
        ov_lbl = f"ov{k}"
        out_lbl = f"oc{k}"
        chains.append(
            f"[{idx}:v]format=rgba,"
            f"fade=t=in:st=0:d={fi:.3f}:alpha=1,"
            f"fade=t=out:st={st_out:.3f}:d={fo:.3f}:alpha=1,"
            f"setpts=PTS+{sp['start']:.3f}/TB[{ov_lbl}]"
        )
        # Subtle ease-out slide-up on entrance
        sl = int(sp.get("slide", 0))
        if sl > 0 and fi > 0.05:
            y_expr = f"{sp['y']}+{sl}*pow(max(0\\,1-(t-{sp['start']:.3f})/{fi:.3f})\\,2)"
        else:
            y_expr = str(sp["y"])
        chains.append(
            f"[{cur}][{ov_lbl}]overlay=x={sp['x']}:y='{y_expr}':"
            f"eof_action=pass:shortest=0:enable='between(t,{sp['start']:.3f},{sp['end']:.3f})'[{out_lbl}]"
        )
        cur = out_lbl
    return extra_inputs, chains, cur

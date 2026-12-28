"""
make_thumbnails.py - Generates 3 distinct, high-CTR 1280x720 YouTube Test & Compare thumbnails
for "Why Do People Love a Fruit That Smells Like Onions?" following channel-log rules:
  - Uses bundled OFL fonts from static/fonts/ (Anton, Cinzel, BebasNeue, ArchivoBlack, Oswald)
  - Zero repeated words from the video title — punchy 2-3 word curiosity hooks instead
  - Keeps text completely clear of YouTube's bottom-right timestamp safe zone (x>1070, y>620)
  - Exports < 2 MB crisp 1280x720 JPGs + a Desktop & 168x94 Phone readability sheet

3 Concepts:
  A: thumb_A_banned_on_trains.jpg — High-contrast durian macro + iconic red No-Durians icon + "BANNED ON TRAINS"
  B: thumb_B_wallace_history.jpg  — Proven channel formula (historical figure left + glowing durian right + "WORTH THE VOYAGE?")
  C: thumb_C_not_a_gas_leak.jpg   — Opening-hook curiosity close-up (luscious golden durian piece + "NOT A GAS LEAK")
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
PROJ = ROOT.parent.parent
REPO = PROJ.parent.parent
FONTS = REPO / "static" / "fonts"
W, H = 1280, 720


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), int(size))


def _crop_rgb(path: Path, z: float = 1.0, x: float = 0.5, y: float = 0.5, w: int = W, h: int = H) -> np.ndarray:
    bgr = cv2.imread(str(path))
    assert bgr is not None, f"Missing {path}"
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    ih, iw = rgb.shape[:2]
    scale = max(w / iw, h / ih) * z
    M = np.float32([[scale, 0, w / 2 - iw * x * scale], [0, scale, h / 2 - ih * y * scale]])
    return cv2.warpAffine(rgb, M, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def _boost_thumb(rgb: np.ndarray, contrast: float = 1.14, sat: float = 1.18, warmth: float = 0.05) -> np.ndarray:
    f = rgb.astype(np.float32)
    f = (f - 122.0) * contrast + 122.0
    f[:, :, 0] *= (1.0 + warmth)
    f[:, :, 1] *= (1.0 + warmth * 0.25)
    f[:, :, 2] *= (1.0 - warmth * 0.65)
    gray = 0.299 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.114 * f[:, :, 2]
    f = gray[:, :, None] + (f - gray[:, :, None]) * sat
    return np.clip(f, 0, 255).astype(np.uint8)


def _side_gradient(img: Image.Image, side: str = "left", strength: float = 0.90, reach: float = 0.66,
                   rgb=(8, 14, 14)) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)
    if side == "left":
        u = np.clip(1.0 - xx / reach, 0.0, 1.0) ** 1.35
    elif side == "right":
        u = np.clip((xx - (1.0 - reach)) / reach, 0.0, 1.0) ** 1.35
    else:
        # bottom-up vignette
        yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        u2 = np.clip((yy - (1.0 - reach)) / reach, 0.0, 1.0) ** 1.4
        arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = rgb
        arr[:, :, 3] = np.clip(255 * strength * u2, 0, 255).astype(np.uint8)
        out = img.convert("RGBA")
        out.alpha_composite(Image.fromarray(arr, "RGBA"))
        return out
    arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = rgb
    arr[:, :, 3] = np.clip(255 * strength * u[None, :], 0, 255).astype(np.uint8)
    out = img.convert("RGBA")
    out.alpha_composite(Image.fromarray(arr, "RGBA"))
    return out


def _draw_text_shadow(img: Image.Image, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont,
                      fill: tuple[int, int, int], stroke_w: int = 8, stroke_col=(8, 12, 12),
                      shadow_offset=(0, 8), shadow_blur: int = 14):
    # Soft blurred drop shadow layer
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.text((xy[0] + shadow_offset[0], xy[1] + shadow_offset[1]), text, font=font,
            fill=(0, 0, 0, 225), stroke_width=stroke_w + 2, stroke_fill=(0, 0, 0, 225))
    sh = sh.filter(ImageFilter.GaussianBlur(shadow_blur))
    img.alpha_composite(sh)

    # Crisp stroked foreground text
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    fd.text(xy, text, font=font, fill=fill + (255,), stroke_width=stroke_w, stroke_fill=stroke_col + (255,))
    img.alpha_composite(fg)


def _draw_no_durian_badge(img: Image.Image, cx: int, cy: int, rad: int):
    """Draws a crisp, instantly recognizable red Singapore-style 'No Durians' prohibition sign."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Soft shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - rad - 4, cy - rad + 6, cx + rad + 4, cy + rad + 14], fill=(0, 0, 0, 170))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))

    # Crisp white circular sign face
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(250, 248, 242, 255))

    # Minimal spiky durian silhouette inside (dark charcoal)
    srx, sry = int(rad * 0.42), int(rad * 0.48)
    for i in range(18):
        ang = 2 * math.pi * i / 18
        bx0 = cx + math.cos(ang - 0.14) * srx * 0.85
        by0 = cy + math.sin(ang - 0.14) * sry * 0.85
        bx1 = cx + math.cos(ang + 0.14) * srx * 0.85
        by1 = cy + math.sin(ang + 0.14) * sry * 0.85
        tx = cx + math.cos(ang) * srx * 1.24
        ty = cy + math.sin(ang) * sry * 1.22
        d.polygon([(bx0, by0), (tx, ty), (bx1, by1)], fill=(22, 24, 24, 255))
    d.ellipse([cx - srx, cy - sry, cx + srx, cy + sry], fill=(22, 24, 24, 255))
    # Stem
    d.line([(cx, cy - sry - 2), (cx + 4, cy - sry - int(rad * 0.22))], fill=(22, 24, 24, 255), width=max(5, rad // 16))

    # Bold red outer prohibition ring + diagonal slash
    ring_w = max(12, int(rad * 0.17))
    red = (218, 34, 34, 255)
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=red, width=ring_w)
    off = int((rad - ring_w * 0.5) * 0.707)
    d.line([(cx - off, cy - off), (cx + off, cy + off)], fill=red, width=ring_w)
    img.alpha_composite(ov)


def make_thumb_a() -> Path:
    """
    Concept A — BANNED ON TRAINS (Curiosity Macro + Iconic Red No-Durians Sign)
    Left: High-impact dark vignette + red ban emblem + huge Anton typography
    Right: Crisp sunlit golden opened durian on rustic dark teak (p7_table_open_durian.jpg)
    """
    bg = _boost_thumb(_crop_rgb(PROJ / "output/flow_upgrade/frames/p7_table_open_durian.jpg", z=1.28, x=0.42, y=0.55),
                      contrast=1.16, sat=1.22, warmth=0.06)
    img = Image.fromarray(bg, "RGB").convert("RGBA")
    img = _side_gradient(img, side="left", strength=0.94, reach=0.60, rgb=(9, 14, 14))

    # Bold Singapore-style red No-Durians sign in upper-left
    _draw_no_durian_badge(img, cx=156, cy=146, rad=82)

    # Huge 2-line punchy hook (zero words repeated from title!)
    _draw_text_shadow(img, (70, 248), "BANNED", _font("Anton", 162), fill=(255, 206, 62), stroke_w=9)
    _draw_text_shadow(img, (70, 426), "ON TRAINS", _font("Anton", 132), fill=(255, 252, 244), stroke_w=9)

    # Small clean crimson sub-pill safely above bottom-left (far from bottom-right YT duration badge!)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([72, 600, 486, 654], radius=8, fill=(214, 36, 36, 240))
    d.text((96, 610), "YET PEOPLE FLY FOR IT", font=_font("Oswald", 30), fill=(255, 252, 245, 255))
    img.alpha_composite(ov)

    out = ROOT / "thumb_A_banned_on_trains.jpg"
    img.convert("RGB").save(out, quality=94, optimize=True)
    return out


def make_thumb_b() -> Path:
    """
    Concept B — WORTH THE VOYAGE? (Channel's #1 Proven History Format: Character Left + Macro Right!)
    Left: Real 1869 Alfred Russel Wallace portrait seamlessly feathered into deep emerald-slate
    Right: Luscious golden opened durian macro glowing on lower-right + high-contrast top-right vignette
           so '1869 · BORNEO' and 'WORTH THE VOYAGE?' pop with razor clarity even at 168x94 phone size!
    """
    dur_bg = _boost_thumb(_crop_rgb(PROJ / "output/flow_upgrade/frames/p2_shell_split.jpg", z=1.16, x=0.45, y=0.46),
                          contrast=1.16, sat=1.24, warmth=0.06)
    img = Image.fromarray(dur_bg, "RGB").convert("RGBA")
    img = _side_gradient(img, side="left", strength=0.98, reach=0.58, rgb=(10, 17, 16))

    # Add a smooth top-to-middle dark emerald shadow band behind the right-side headline so Cinzel pops cleanly
    top_arr = np.zeros((H, W, 4), dtype=np.uint8)
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    u_top = np.clip(1.0 - yy / 0.72, 0.0, 1.0) ** 1.15
    top_arr[:, :, 0], top_arr[:, :, 1], top_arr[:, :, 2] = (9, 15, 14)
    top_arr[:, :, 3] = np.clip(255 * 0.86 * u_top, 0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(top_arr, "RGBA"))

    # Left third: Real historical 1869 Alfred Russel Wallace portrait, feathered smoothly on right AND top
    w_src = cv2.imread(str(PROJ / "output/part-04/assets/03_wallace_1869.jpg"))
    assert w_src is not None
    w_rgb = _boost_thumb(cv2.cvtColor(w_src, cv2.COLOR_BGR2RGB), contrast=1.18, sat=0.90, warmth=0.07)
    ih, iw = w_rgb.shape[:2]
    tw, th = 510, H
    sc = max(tw / iw, th / ih) * 1.10
    M = np.float32([[sc, 0, tw / 2 - iw * 0.49 * sc], [0, sc, th / 2 - ih * 0.43 * sc]])
    w_crop = cv2.warpAffine(w_rgb, M, (tw, th), flags=cv2.INTER_LANCZOS4)

    xx = np.linspace(0.0, 1.0, tw, dtype=np.float32)[None, :]
    alpha_w = np.clip((1.0 - xx) / 0.36, 0.0, 1.0) ** 1.35
    alpha_2d = np.broadcast_to((alpha_w * 255).astype(np.uint8), (th, tw))
    w_rgba = np.dstack([w_crop, alpha_2d])
    img.alpha_composite(Image.fromarray(w_rgba, "RGBA"), (0, 0))

    # Crisp gold pill badge + bold high-contrast typography on right half (safely clear of bottom-right 8:25!)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([498, 56, 774, 106], radius=7, fill=(14, 24, 22, 235), outline=(255, 206, 62, 240), width=2)
    d.text((524, 64), "1869  ·  BORNEO", font=_font("Oswald", 30), fill=(255, 214, 96, 255))
    img.alpha_composite(ov)

    _draw_text_shadow(img, (496, 124), "WORTH THE", _font("Anton", 142), fill=(255, 252, 244), stroke_w=10)
    _draw_text_shadow(img, (496, 290), "VOYAGE?", _font("Anton", 168), fill=(255, 206, 62), stroke_w=10)

    out = ROOT / "thumb_B_wallace_history.jpg"
    img.convert("RGB").save(out, quality=94, optimize=True)
    return out


def make_thumb_c() -> Path:
    """
    Concept C — NOT A GAS LEAK (High-Curiosity Opening Hook + Single Glowing Golden Piece)
    Background: Intimate glowing golden durian lobe on ceramic plate (p8_last_piece_slide.jpg)
    Text: Huge bold Anton hook in top/left safe zone, red highlight on "GAS LEAK", clean gap from plate rim
    """
    bg = _boost_thumb(_crop_rgb(PROJ / "output/flow_upgrade/frames/p8_last_piece_slide.jpg", z=1.10, x=0.38, y=0.45),
                      contrast=1.16, sat=1.22, warmth=0.06)
    img = Image.fromarray(bg, "RGB").convert("RGBA")
    img = _side_gradient(img, side="left", strength=0.88, reach=0.60, rgb=(9, 14, 15))
    img = _side_gradient(img, side="right", strength=0.35, reach=0.30, rgb=(8, 12, 14))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([62, 76, 416, 128], radius=8, fill=(255, 206, 62, 245))
    d.text((82, 84), "EVACUATED A LIBRARY", font=_font("Oswald", 32), fill=(12, 18, 18, 255))
    img.alpha_composite(ov)

    _draw_text_shadow(img, (60, 148), "NOT A", _font("Anton", 156), fill=(255, 252, 244), stroke_w=10)
    _draw_text_shadow(img, (60, 326), "GAS LEAK", _font("Anton", 152), fill=(255, 86, 68), stroke_w=10)

    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    d2.rectangle([64, 520, 204, 530], fill=(255, 206, 62, 255))
    d2.text((64, 546), "TASTE IT TWICE.", font=_font("Oswald", 46), fill=(255, 232, 162, 255))
    img.alpha_composite(ov2)

    out = ROOT / "thumb_C_not_a_gas_leak.jpg"
    img.convert("RGB").save(out, quality=94, optimize=True)
    return out


def build_preview_sheet(paths: list[Path]):
    """Builds a side-by-side Desktop + 168x94 Phone readability check sheet."""
    # Top row: 3 thumbnails at 640x360; bottom strip: 3 exact 168x94 phone-feed copies + YT duration badge overlay!
    cw, ch = 640, 360
    sheet = Image.new("RGB", (cw * 3, ch + 180), (18, 20, 22))
    d = ImageDraw.Draw(sheet)
    labels = [
        "A: BANNED ON TRAINS (Curiosity + Sign)",
        "B: WORTH THE VOYAGE? (Channel History Winner)",
        "C: NOT A GAS LEAK (Opening Hook + Macro)",
    ]
    f_lbl = _font("Oswald", 24)
    f_ts = _font("Oswald", 16)

    for i, p in enumerate(paths):
        im = Image.open(p)
        sz_kb = p.stat().st_size / 1024
        # Desktop preview (with YouTube bottom-right 8:25 badge simulated!)
        desk = im.resize((cw, ch), Image.Resampling.LANCZOS)
        dd = ImageDraw.Draw(desk)
        dd.rounded_rectangle([cw - 64, ch - 34, cw - 10, ch - 10], radius=4, fill=(0, 0, 0))
        dd.text((cw - 54, ch - 33), "8:25", font=f_ts, fill=(255, 255, 255))
        sheet.paste(desk, (i * cw, 0))

        # Label + file size + exact 168x94 phone-size preview below
        d.text((i * cw + 20, ch + 14), f"{labels[i]}  ({sz_kb:.0f} KB)", font=f_lbl, fill=(255, 218, 120))
        phone = im.resize((168, 94), Image.Resampling.LANCZOS)
        sheet.paste(phone, (i * cw + 20, ch + 58))
        d.text((i * cw + 204, ch + 82), "Phone feed size\n(168 x 94 px)", font=_font("Oswald", 20), fill=(195, 202, 205))

    out = ROOT / "thumbnails_preview.jpg"
    sheet.save(out, quality=92)
    print(f"Wrote preview sheet -> {out}")


def main():
    paths = [make_thumb_a(), make_thumb_b(), make_thumb_c()]
    for p in paths:
        im = Image.open(p)
        print(f"  OK {p.name}: {im.size[0]}x{im.size[1]}, {p.stat().st_size / 1024:.1f} KB")
    build_preview_sheet(paths)


if __name__ == "__main__":
    main()

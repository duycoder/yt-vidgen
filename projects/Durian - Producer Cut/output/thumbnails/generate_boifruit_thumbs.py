"""
generate_boifruit_thumbs.py - Generates 3 authentic @TheBoiFruit-brand 16:9 YouTube thumbnails
matching the exact channel formula from thumb_templates.json & https://www.youtube.com/@TheBoiFruit:
  1. thumb_boifruit_1_wallace.jpg     — Classic History sticker cut-out (1869 Victorian naturalist Wallace) + durian macro
  2. thumb_boifruit_2_firefighter.jpg — Surprise Character sticker cut-out (Melbourne firefighter holding durian, Sea Buckthorn style!)
  3. thumb_boifruit_3_integrated.jpg  — Integrated photorealistic style (traditional Malaysian orchard figure beside durians, Jackfruit/Yuzu style!)

Uses Google Flow (Nano Banana 3) for text-free 16:9 backgrounds, then renders the exact
@TheBoiFruit 3-line typography (Cinzel + Playfair Display Italic "of" + Cinzel "DURIAN")
using static/fonts/ with crisp black strokes, drop shadows, and gold *highlight* words.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
PROJ = ROOT.parent.parent
REPO = PROJ.parent.parent
FONTS = REPO / "static" / "fonts"
BG_DIR = ROOT / "boifruit_bg"
BG_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO))
import flow_images as fi  # noqa: E402

W, H = 1280, 720
NO_TEXT = "Absolutely no writing, no text, no titles, no labels, no letters, no numbers, no watermark anywhere in the image."

BG_PROMPTS = [
    (
        "bg_wallace_sticker",
        "YouTube documentary thumbnail background, 16:9 full bleed. The full background is a vivid, richly lit photorealistic macro photograph of fresh ripe Malaysian durians on a warm rustic wooden table with lush green tropical leaves: several whole spiky green-gold durians and one large ripe durian cracked open in the foreground showing glossy creamy golden-yellow pods inside white chambers, rich natural saturated colours, soft warm daylight, shallow depth of field, with open space across the right-middle area. Overlaid cleanly on the LEFT THIRD (waist up, facing slightly right) is a vintage 19th-century hand-painted botanical/book-illustration style portrait of a bearded 1860s Victorian British naturalist explorer wearing a dark field waistcoat and linen expedition jacket holding a golden durian pod in wonder, framed as a crisp vintage illustration cut-out with a clean thin 4px pure white sticker border and soft drop shadow separating him from the photographic durian background (exact style of vintage illustrated character sticker over real food photography). " + NO_TEXT,
    ),
    (
        "bg_firefighter_sticker",
        "YouTube documentary thumbnail background, 16:9 full bleed. The full background is a bright, richly lit photorealistic macro photograph of fresh ripe spiky green-gold durians with lush tropical green leaves: whole spiked durians and one freshly split durian showing lush creamy golden-yellow flesh in crisp foreground detail, vivid natural colours, soft daylight, shallow depth of field, with clear space across the right-middle area. Overlaid cleanly on the LEFT THIRD (waist up, facing slightly right) is a classic vintage retro-painted editorial illustration of an Australian firefighter wearing a protective fire helmet and dark turnout coat with yellow reflective stripes holding a bright spiky durian carefully in both hands with an amazed curious expression, styled as a crisp 2D vintage painted character cut-out with a clean thin 4px pure white sticker outline and subtle drop shadow popping over the photorealistic durian macro background. " + NO_TEXT,
    ),
    (
        "bg_integrated_malay",
        "YouTube documentary thumbnail background, 16:9 full bleed, photorealistic cinematic natural lighting. On the LEFT THIRD (waist up, facing slightly right), a dignified traditional Southeast Asian / Malay nobleman in rich ornate traditional gold-and-emerald brocade attire standing in a sunlit tropical Malaysian durian orchard, resting one hand proudly beside a giant fresh spiky green-gold durian. Filling the bottom-center and RIGHT HALF are photorealistic whole spiky durians, one large freshly opened durian revealing glossy bright golden-yellow custard pods, and sunlit fresh green durian leaves with soft dark-green tropical orchard bokeh behind the upper-right half so the upper-right area has clean rich contrast. No white outline, seamless photorealistic lighting throughout. " + NO_TEXT,
    ),
]


def _font(family: str, size: int, italic: bool = False) -> ImageFont.FreeTypeFont:
    fn = f"{family.replace(' ', '')}-Italic.ttf" if italic and (FONTS / f"{family.replace(' ', '')}-Italic.ttf").exists() else f"{family.replace(' ', '')}.ttf"
    return ImageFont.truetype(str(FONTS / fn), int(size))


def _apply_fx(img: Image.Image, darken: str = "right", strength: float = 0.45, vignette: float = 0.22) -> Image.Image:
    out = img.convert("RGBA")
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]

    if darken == "right":
        # Soft dark editorial veil over the right text area (matches thumbs.py classic-history darken="right", 0.45)
        u = np.clip((xx - 0.32) / 0.68, 0.0, 1.0) ** 1.2
        arr[:, :, 3] = np.clip(255 * strength * u[None, :], 0, 255).astype(np.uint8)
        out.alpha_composite(Image.fromarray(arr, "RGBA"))

    if vignette > 0:
        vx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
        vy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
        va = np.clip((vx**2 + vy**2 - 0.45) * vignette, 0.0, 0.7)
        v_arr = np.zeros((H, W, 4), dtype=np.uint8)
        v_arr[:, :, 3] = (va * 255).astype(np.uint8)
        out.alpha_composite(Image.fromarray(v_arr, "RGBA"))
    return out


def _draw_styled_line(img: Image.Image, text: str, font_name: str, size: int, cx_frac: float, cy_frac: float,
                      color=(255, 255, 255), hi=(255, 212, 0), sw: int = 6, italic: bool = False,
                      upper: bool = True, maxw_frac: float = 0.58):
    """Exact @TheBoiFruit typography renderer: supports *highlighted* gold spans, auto-fit maxw, stroke & soft drop shadow."""
    raw = text.upper() if upper else text
    tokens = []
    for part in re.split(r"(\*[^*]+\*)", raw):
        if not part:
            continue
        if part.startswith("*") and part.endswith("*"):
            tokens.append((part[1:-1], hi))
        else:
            tokens.append((part, color))

    # Auto-fit font size within maxw_frac * W
    sz = size
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    plain = "".join(t for t, _ in tokens)
    while sz > 20:
        f = _font(font_name, sz, italic=italic)
        bb = probe.textbbox((0, 0), plain, font=f)
        if (bb[2] - bb[0]) <= int(W * maxw_frac):
            break
        sz -= 2

    f = _font(font_name, sz, italic=italic)
    # Measure exact token widths and total width
    widths = [probe.textlength(t, font=f) for t, _ in tokens]
    total_w = sum(widths)
    bb_all = probe.textbbox((0, 0), plain, font=f)
    line_h = bb_all[3] - bb_all[1]
    x0 = int(round(W * cx_frac - total_w / 2.0))
    y0 = int(round(H * cy_frac - line_h / 2.0 - bb_all[1]))

    # Soft blurred dark drop shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    cur_x = float(x0)
    for (tok, _), tw in zip(tokens, widths):
        sd.text((cur_x, y0 + 6), tok, font=f, fill=(0, 0, 0, 215), stroke_width=sw + 2, stroke_fill=(0, 0, 0, 215))
        cur_x += tw
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))

    # Crisp stroked text
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    cur_x = float(x0)
    for (tok, col), tw in zip(tokens, widths):
        fd.text((cur_x, y0), tok, font=f, fill=col + (255,), stroke_width=sw, stroke_fill=(0, 0, 0, 255))
        cur_x += tw
    img.alpha_composite(fg)


def compose_classic_thumb(bg_path: Path, out_path: Path, line1: str, line2: str = "of",
                          line3: str = "DURIAN", cx: float = 0.69, subtitle: str = "", darken_strength: float = 0.42):
    im = Image.open(bg_path).convert("RGB")
    iw, ih = im.size
    sc = max(W / iw, H / ih)
    nw, nh = int(round(iw * sc)), int(round(ih * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    im = im.crop(((nw - W) // 2, (nh - H) // 2, (nw - W) // 2 + W, (nh - H) // 2 + H))
    canvas = _apply_fx(im, darken="right", strength=darken_strength, vignette=0.22)

    # Exact @TheBoiFruit Cinzel + Playfair Display Italic + Cinzel DURIAN hierarchy, aligned to the episode title
    _draw_styled_line(canvas, line1, "Cinzel", 74, cx, 0.27, sw=7, upper=True, maxw_frac=0.53)
    _draw_styled_line(canvas, line2, "Playfair Display", 52, cx, 0.42, sw=5, italic=True, upper=False, maxw_frac=0.45)
    _draw_styled_line(canvas, line3, "Cinzel", 150, cx, 0.60, sw=8, upper=True, maxw_frac=0.53)
    if subtitle:
        _draw_styled_line(canvas, subtitle, "Cinzel", 34, cx, 0.76, color=(255, 232, 160), sw=5, upper=True, maxw_frac=0.52)

    canvas.convert("RGB").save(out_path, quality=94, optimize=True)
    print(f"  Composed -> {out_path.name} ({out_path.stat().st_size / 1024:.1f} KB)", flush=True)


def build_preview(paths: list[Path]):
    cw, ch = 640, 360
    sheet = Image.new("RGB", (cw * 3, ch + 185), (18, 20, 22))
    d = ImageDraw.Draw(sheet)
    labels = [
        "1: Wallace — BANNED ON TRAINS / the paradox of / DURIAN",
        "2: Firefighter — NOT A GAS LEAK / it's / DURIAN",
        "3: Orchard — TASTE IT TWICE / the secret of / DURIAN",
    ]
    f_lbl = _font("Oswald", 22)
    f_ts = _font("Oswald", 16)
    for i, p in enumerate(paths):
        im = Image.open(p)
        desk = im.resize((cw, ch), Image.Resampling.LANCZOS)
        dd = ImageDraw.Draw(desk)
        dd.rounded_rectangle([cw - 64, ch - 34, cw - 10, ch - 10], radius=4, fill=(0, 0, 0))
        dd.text((cw - 54, ch - 33), "8:25", font=f_ts, fill=(255, 255, 255))
        sheet.paste(desk, (i * cw, 0))
        d.text((i * cw + 18, ch + 14), f"{labels[i]}  ({p.stat().st_size/1024:.0f} KB)", font=f_lbl, fill=(255, 218, 120))
        sheet.paste(im.resize((168, 94), Image.Resampling.LANCZOS), (i * cw + 18, ch + 58))
        d.text((i * cw + 204, ch + 82), "Phone feed\n(168 x 94 px)", font=_font("Oswald", 20), fill=(195, 202, 205))
    out = ROOT / "boifruit_thumbs_preview.jpg"
    sheet.save(out, quality=92)
    print(f"Wrote preview -> {out}", flush=True)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch-only", action="store_true")
    ap.add_argument("--compose-only", action="store_true")
    args = ap.parse_args()

    bg_paths = {name: BG_DIR / f"{name}.jpg" for name, _ in BG_PROMPTS}

    if not args.compose_only:
        settings = json.loads((REPO / "settings.json").read_text(encoding="utf-8"))
        keys = {k: v for k, v in settings.items() if "FLOW" in k.upper()}
        keys["FLOW_GAP"] = "25-35"
        for name, prompt in BG_PROMPTS:
            dst = bg_paths[name]
            if dst.exists() and dst.stat().st_size > 30_000:
                print(f"[SKIP BG] {dst.name} already exists", flush=True)
                continue
            print(f"\n=== FLOW NANO BANANA 3 BG: {name} ===", flush=True)
            f = fi.run_flow(PROJ, prompt, [], keys, log=print, ratio="16:9")
            shutil.copy2(f, dst)
            fi._cleanup(f.parent)
            print(f"  Saved BG -> {dst.name} ({dst.stat().st_size / 1024:.1f} KB)", flush=True)

    if not args.fetch_only:
        print("\n=== COMPOSING @TheBoiFruit SIGNATURE THUMBNAILS ===", flush=True)
        outs = [
            ROOT / "thumb_boifruit_1_wallace.jpg",
            ROOT / "thumb_boifruit_2_firefighter.jpg",
            ROOT / "thumb_boifruit_3_integrated.jpg",
        ]
        compose_classic_thumb(bg_paths["bg_wallace_sticker"], outs[0], "*BANNED* ON TRAINS", "the paradox of", "DURIAN", cx=0.705, darken_strength=0.40)
        compose_classic_thumb(bg_paths["bg_firefighter_sticker"], outs[1], "NOT A *GAS LEAK*", "it's", "DURIAN", cx=0.695, darken_strength=0.40)
        compose_classic_thumb(bg_paths["bg_integrated_malay"], outs[2], "*TASTE* IT TWICE", "the secret of", "DURIAN", cx=0.685, darken_strength=0.38)
        build_preview(outs)


if __name__ == "__main__":
    main()

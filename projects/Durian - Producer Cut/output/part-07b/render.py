"""
render.py - Durian - Producer Cut, Part 07b: The Real Reason (13.00s @ 1920x1080, 30fps)

Single calm editorial synthesis board bridging Part 7 (The Second Bite) into Part 8 (The Last Piece),
explicitly tying the entire documentary back to the title claim ("Why Do People Love a Fruit That
Smells Like Onions?"):
  0.30 -  4.22s: "That's the real reason people fall for a fruit that smells like onions."
  4.74 -  6.62s: "Not in spite of the clash, because of it."
  7.27 - 12.41s: "Rich cream, savory depth, orchard craft, and a flavor that keeps shifting from bite to bite."
"""
from __future__ import annotations

import json
import os
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 13.00
BG_DEEP = (15, 24, 23)
BG_MID = (26, 40, 36)
GOLD = (255, 204, 84)
CREAM = (252, 246, 232)
MUTED = (178, 190, 182)


def _font(size: int, face: str = "georgiab"):
    p = Path(f"C:/Windows/Fonts/{face}.ttf")
    return ImageFont.truetype(str(p if p.exists() else Path("C:/Windows/Fonts/arial.ttf")), max(10, int(size)))


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _slate_canvas(seed: int = 788) -> Image.Image:
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    glow = np.exp(-(xx ** 2 * 0.60 + (yy + 0.05) ** 2 * 0.80))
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
        d.line([(x, 0), (x, H)], fill=(255, 248, 226, 15), width=1)
    for y in range(80, H, 80):
        d.line([(0, y), (W, y)], fill=(255, 248, 226, 15), width=1)
    img.alpha_composite(ov)
    return img


class SynthesisBoard:
    def __init__(self):
        self.bg = _slate_canvas(788)

    def render_frame(self, sec: float) -> np.ndarray:
        img = self.bg.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Header blooms cleanly right at 0.25s
        a_h = _smoothstep((sec - 0.15) / 0.50)
        if a_h > 0.02:
            d.rectangle((120, 128, 184, 134), fill=GOLD + (int(245 * a_h),))
            d.text((120, 148), "THE PARADOX  ·  WHY PEOPLE FALL FOR DURIAN",
                   font=_font(22, "arialbd"), fill=GOLD + (int(235 * a_h),))
            d.text((120, 184), "Why People Love a Fruit That Smells Like Onions",
                   font=_font(50, "georgiab"), fill=CREAM + (int(255 * a_h),))

        # Core thesis callout blooms at 4.65s ("Not in spite of the clash, because of it.")
        a_th = _smoothstep((sec - 4.60) / 0.50)
        if a_th > 0.02:
            th_txt = "Not in spite of the clash  —  because of it."
            f_th = _font(31, "georgiab")
            bb = d.textbbox((0, 0), th_txt, font=f_th)
            th_w = bb[2] - bb[0]
            d.rounded_rectangle([120, 274, 120 + th_w + 68, 344], radius=10,
                                fill=(22, 35, 32, int(238 * a_th)),
                                outline=GOLD + (int(225 * a_th),), width=2)
            d.text((154, 293), th_txt, font=f_th, fill=GOLD + (int(255 * a_th),))

        # 4 sequential pillar cards (y=404..784 -> strictly above y=820!)
        pillars = [
            (1, 7.20, "Rich Cream",    "Custard-like sweetness & velvety flesh"),
            (2, 8.20, "Savory Depth",  "Retronasal flip turns sharp aroma rich"),
            (3, 9.30, "Orchard Craft", "Naturally fallen fruit, sorted by hand"),
            (4, 10.35,"Shifting Bite", "Same shell tastes new on the second bite"),
        ]
        card_w = 398
        gap = 29
        x0 = 120
        y0, card_h = 410, 360

        for idx, t_in, title, sub in pillars:
            al = _smoothstep((sec - t_in) / 0.45)
            # Subtle dim preview once thesis arrives so layout feels balanced, then bright gold bloom on cue!
            base_vis = 0.25 * a_th
            vis = max(base_vis, al)
            if vis <= 0.02:
                continue
            cx = x0 + (idx - 1) * (card_w + gap)
            is_lit = al > 0.25
            box_rgb = (20, 32, 30) if is_lit else (14, 23, 22)
            d.rounded_rectangle([cx, y0, cx + card_w, y0 + card_h], radius=14,
                                fill=box_rgb + (int(238 * min(1.0, vis * 2.5)),),
                                outline=(GOLD if is_lit else MUTED) + (int((235 if is_lit else 70) * vis),),
                                width=2)
            # Number badge
            num_bg = GOLD + (int(245 * al),) if is_lit else (36, 52, 48, int(190 * vis))
            num_fg = (15, 24, 23, int(255 * al)) if is_lit else MUTED + (int(150 * vis),)
            d.rounded_rectangle([cx + 32, y0 + 36, cx + 100, y0 + 98], radius=10, fill=num_bg)
            d.text((cx + 48, y0 + 50), f"0{idx}", font=_font(28, "arialbd"), fill=num_fg)

            # Title + wrapped 2-line description
            t_col = CREAM + (int(255 * vis),)
            s_col = (GOLD if is_lit else MUTED) + (int(230 * vis),)
            d.text((cx + 32, y0 + 132), title, font=_font(33, "georgiab"), fill=t_col)

            # Clean word wrap inside card width
            f_sub = _font(22, "arial")
            words = sub.split()
            lines_w, cur = [], ""
            for w in words:
                cand = (cur + " " + w).strip()
                bb = d.textbbox((0, 0), cand, font=f_sub)
                if bb[2] - bb[0] > card_w - 64 and cur:
                    lines_w.append(cur)
                    cur = w
                else:
                    cur = cand
            if cur:
                lines_w.append(cur)
            for li, ln in enumerate(lines_w):
                d.text((cx + 32, y0 + 194 + li * 34), ln, font=f_sub, fill=s_col)

            # Subtle bottom gold accent rule inside lit card
            if is_lit:
                d.rectangle([cx + 32, y0 + card_h - 36, cx + 108, y0 + card_h - 31],
                            fill=GOLD + (int(235 * al),))

        img.alpha_composite(ov)
        return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def build():
    board = SynthesisBoard()
    total_frames = round(TOTAL_SEC * FPS)

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "../../voices/part 7b.m4a",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        "work.mp4",
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    assert proc.stdin is not None
    print(f"Part 7b Synthesis Board [0.00 - {TOTAL_SEC:.2f}s | {total_frames} frames]", flush=True)
    for k in range(total_frames):
        frame = board.render_frame(k / FPS)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg failed"

    out_name = "Durian-Part-07b-The-Real-Reason.mp4"
    os.replace("work.mp4", out_name)

    credits = [{
        "asset": "render.py",
        "role": "Editorial 4-Pillar Synthesis Board connecting Parts 2-7 directly to the episode title",
        "source": "original",
        "title": "Why People Love Durian — 4-Pillar Synthesis Board",
        "author": "Project Original Graphic",
        "license": "Original work",
        "page": "",
    }]
    Path("credits.json").write_text(json.dumps(credits, indent=2), encoding="utf-8")
    Path("credits.txt").write_text("# Part 07b: The Real Reason\n- render.py | Original editorial synthesis board | Project Original Graphic | Original work\n", encoding="utf-8")
    Path("fact_list.md").write_text("# Part 07b: The Real Reason\nSynthesizes the four established themes from Parts 2–7 (creamy texture, retronasal savory aroma flip, Penang orchard craft, and the evolving second bite) directly answering the title claim before Part 8.\n", encoding="utf-8")
    print(f"SUCCESS -> {Path(out_name).resolve()}", flush=True)


if __name__ == "__main__":
    build()

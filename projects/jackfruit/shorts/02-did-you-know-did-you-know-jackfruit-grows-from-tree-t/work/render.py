from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
PHOTOS = WORK / "photos"
W, H, FPS = 1080, 1920, 30
FRAMES = 1728
INK = (13, 26, 19)
CREAM = (255, 252, 231)
LIME = (240, 248, 106)
WHITE = (255, 255, 255)
FONTS = Path(r"C:\Windows\Fonts")
C = Image.Resampling

SCENES = (
    ("FRUIT GROWING", "FROM A TREE", "TRUNK?!"),
    ("MEET THE GIANT", "JACKFRUIT"),
    ("NOT JUST THE", "BRANCHES..."),
    ("EVEN NEAR", "THE GROUND!"),
    ("IT HAS A NAME:", "CAULIFLORY"),
    ("CACAO DOES", "THIS TOO!"),
    ("THE GIANT HAS", "MORE SECRETS!"),
)
QUESTION = ("HAVE YOU SEEN", "ONE GROWING?")
TIMINGS = json.loads((ROOT / "timings.json").read_text(encoding="utf-8-sig"))
STARTS = [0] + [scene["start"] for scene in TIMINGS[1:]]


@dataclass(frozen=True)
class Shot:
    start: float
    photo: str
    x: float = 0.50
    y: float = 0.50
    zoom: float = 1.0
    move: float = 0.10
    mode: str = "full"


SHOTS = (
    Shot(0, "kerala", .54, .52, 1.07, .12),
    Shot(2.34, "cluster", .53, .51, 1.03, .11),
    Shot(4.53, "kerala", .55, .64, 1.35, -.14),
    Shot(6.74, "kerala-fruit", .54, .47, 1.05, -.05),
    Shot(9.43, "tamil", .48, .54, 1.05, .11),
    Shot(12.39, "kerala", .52, .48, 1.01, .10),
    Shot(15.38, "small", .50, .57, 1.06, .10),
    Shot(17.92, "west", .53, .49, 1.33, .13),
    Shot(20.42, "kerala", .56, .49, 1.16, .12, "trunk"),
    Shot(23.32, "ground", .49, .59, 1.00, .08),
    Shot(26.00, "fruit-bark", .53, .65, 1.21, -.20),
    Shot(28.65, "ground", .52, .67, 1.19, -.15),
    Shot(31.24, "young", .51, .59, 1.00, .10),
    Shot(33.76, "flower", .56, .59, 1.10, .11, "flower"),
    Shot(36.32, "young", .51, .65, 1.14, -.13, "bark"),
    Shot(39.16, "kerala", .54, .53, 1.1, .10, "split"),
    Shot(41.96, "cacao-pods", .51, .47, 1.08, .12),
    Shot(44.66, "tamil", .48, .53, 1.15, -.12, "split"),
    Shot(47.61, "tamil", .49, .52, 1.13, -.12),
    Shot(50.01, "kerala-fruit", .53, .49, 1.12, .11),
    Shot(52.51, "shiroli", .43, .50, 1.17, -.17),
    Shot(54.95, "kerala", .54, .52, 1.19, -.12),
)


def frame_at(t):
    return math.ceil(t * FPS - 1e-7)


SHOT_FRAMES = [frame_at(shot.start) for shot in SHOTS] + [FRAMES]
SCENE_FRAMES = [frame_at(t) for t in STARTS]


@lru_cache(maxsize=32)
def photo(name):
    with Image.open(PHOTOS / f"{name}.jpg") as source:
        im = ImageOps.exif_transpose(source).convert("RGB")
    im.thumbnail((2600, 2600), C.LANCZOS)
    return ImageEnhance.Color(im).enhance(1.08)


def view(name, size, x, y, zoom):
    original = photo(name)
    pw, ph = size
    aspect = pw / ph
    sw, sh = original.size
    width = min(sw, sh * aspect) / zoom
    height = width / aspect
    left = max(0, min(sw - width, sw * x - width / 2))
    top = max(0, min(sh - height, sh * y - height / 2))
    box = left, top, left + width, top + height
    return original.resize(size, C.BILINEAR, box=box)


def shade():
    stops = [(0, 127), (290, 124), (470, 88), (630, 28), (780, 0),
             (1100, 0), (1250, 25), (1430, 123), (1560, 130), (1920, 37)]
    im = Image.new("RGBA", (1, H))
    d = ImageDraw.Draw(im)
    for (a, lo), (b, hi) in zip(stops, stops[1:]):
        for y in range(a, b):
            alpha = round(lo + (hi - lo) * (y - a) / (b - a))
            d.point((0, y), fill=(*INK, alpha))
    return im.resize((W, H))


SHADE = shade()


@lru_cache(maxsize=80)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def type_row(text, name, size, fill, outline, max_width, shadow):
    f = font(name, size)
    while f.getlength(text) > max_width:
        size -= 2
        f = font(name, size)
    l, t, r, b = f.getbbox(text)
    pad = 20
    im = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad + shadow))
    d = ImageDraw.Draw(im)
    pos = pad - l, pad - t
    if shadow:
        d.text((pos[0], pos[1] + shadow), text, font=f, fill=(12, 27, 18, 255),
               stroke_width=outline + 1, stroke_fill=(12, 27, 18, 255))
    d.text(pos, text, font=f, fill=fill, stroke_width=outline, stroke_fill=INK)
    return im


@lru_cache(maxsize=30)
def title_art(lines):
    if len(lines) == 3:
        sizes = (92, 88, 147)
        ys = (305, 403, 486)
    else:
        sizes = (100, 137)
        ys = (319, 420)
    return [(type_row(line, "impact.ttf", size, LIME if i == len(lines) - 1 else CREAM, 9,
                      875, 8), ys[i]) for i, (line, size) in enumerate(zip(lines, sizes))]


def eased(value):
    return 1 - (1 - max(0, min(1, value))) ** 3


def paste_center(im, tile, x, y):
    im.alpha_composite(tile, (round(x - tile.width / 2), round(y)))


def title(im, scene, t):
    question = t >= 53.2
    lines = QUESTION if question else SCENES[scene]
    local = t - (53.2 if question else STARTS[scene])
    for i, (tile, y) in enumerate(title_art(lines)):
        slide = 0 if scene == 0 else (1 - eased((local - i * .033) / .22)) * (84 if i % 2 else -84)
        if scene == 4 and i == 1:
            bump = 1 + .105 * math.exp(-((t - 33.42) / .19) ** 2)
            tile = tile.resize((round(tile.width * bump), round(tile.height * bump)), C.BICUBIC)
        paste_center(im, tile, 525 + slide, y)


def mascot_art():
    im = Image.new("RGBA", (268, 314))
    d = ImageDraw.Draw(im)
    dark = (26, 45, 23)
    d.line([(127, 63), (158, 26), (181, 20)], fill=dark, width=21, joint="curve")
    d.line([(127, 63), (158, 26), (181, 20)], fill=(164, 137, 56), width=9, joint="curve")
    d.polygon([(158, 37), (182, 12), (224, 6), (206, 38), (173, 54)], fill=dark)
    d.polygon([(169, 35), (185, 20), (210, 14), (198, 33), (174, 45)], fill=(118, 171, 64))
    d.line([(166, 43), (202, 20)], fill=(194, 219, 105), width=3)
    d.ellipse((41, 56, 237, 296), fill=(9, 22, 15, 126))
    d.ellipse((34, 46, 222, 283), fill=(225, 243, 147), outline=dark, width=5)
    d.ellipse((44, 54, 213, 276), fill=(177, 209, 74), outline=dark, width=8)
    d.arc((52, 65, 206, 265), 90, 256, (216, 238, 124), width=9)
    for iy, yy in enumerate(range(78, 258, 17)):
        for xx in range(64 + (iy % 2) * 9, 206, 18):
            if ((xx - 129) / 72) ** 2 + ((yy - 165) / 94) ** 2 > 1:
                continue
            if 98 < yy < 209 and 64 < xx < 194:
                continue
            d.polygon([(xx, yy - 3), (xx + 5, yy), (xx + 2, yy + 5), (xx - 4, yy + 3)],
                      fill=(126, 165, 54))
    for xx, yy in [(78, 117), (141, 109)]:
        d.arc((xx - 3, yy - 18, xx + 43, yy + 10), 207, 319, dark, width=7)
        d.ellipse((xx, yy, xx + 38, yy + 59), fill=CREAM, outline=dark, width=5)
        d.ellipse((xx + 14, yy + 14, xx + 33, yy + 49), fill=dark)
        d.ellipse((xx + 19, yy + 17, xx + 25, yy + 26), fill=WHITE)
    d.ellipse((61, 178, 87, 191), fill=(236, 166, 91))
    d.ellipse((176, 168, 201, 182), fill=(236, 166, 91))
    d.ellipse((109, 175, 151, 227), fill=dark)
    d.ellipse((119, 206, 142, 224), fill=(245, 149, 98))
    for x, y, s in [(42, 44, 13), (228, 70, 12), (36, 90, 8)]:
        d.polygon([(x, y-s), (x+4, y-3), (x+s, y), (x+4, y+3),
                   (x, y+s), (x-4, y+3), (x-s, y), (x-4, y-3)], fill=LIME)
    return im


MASCOT = mascot_art()


def pill(draw, x, y, label, color=LIME):
    f = font("arialbd.ttf", 38)
    length = f.getlength(label)
    draw.rounded_rectangle((x, y, x + length + 42, y + 65), radius=20, fill=INK,
                           outline=color, width=3)
    draw.text((x + 21, y + 32), label, font=f, anchor="lm", fill=color)


def callout(draw, points, label, origin, color=LIME):
    draw.line(points, fill=INK, width=15, joint="curve")
    draw.line(points, fill=color, width=6, joint="curve")
    x, y = points[-1]
    draw.ellipse((x-11, y-11, x+11, y+11), fill=INK, outline=color, width=5)
    pill(draw, *origin, label, color)


def background(shot, progress):
    z = shot.zoom + shot.move * progress
    x = shot.x + .013 * progress
    y = shot.y - .015 * progress
    if shot.mode == "split":
        left = view(shot.photo, (537, H), x, y, z)
        right = view("cacao-pods", (537, H), .49 - .018 * progress, .49, 1.04 + .13 * progress)
        plate = Image.new("RGBA", (W, H), INK)
        plate.paste(left, (0, 0))
        plate.paste(right, (543, 0))
    else:
        plate = view(shot.photo, (W, H), x, y, z).convert("RGBA")
    plate.alpha_composite(SHADE)
    return plate


def markers(im, shot, t):
    d = ImageDraw.Draw(im)
    if shot.mode == "split":
        d.line([(540, 642), (540, 1280)], fill=LIME, width=6)
        pill(d, 171, 1190, "JACKFRUIT")
        pill(d, 704, 1190, "CACAO", (255, 207, 152))
    elif shot.mode == "trunk":
        callout(d, [(254, 1054), (319, 1054), (436, 786)], "TRUNK", (86, 1019))
    elif shot.mode == "bark":
        callout(d, [(742, 803), (702, 803), (630, 912)], "OLDER BARK", (727, 770))
    elif shot.mode == "flower":
        callout(d, [(252, 1163), (285, 1163), (285, 1012)], "FLOWERS", (74, 1128))
        callout(d, [(820, 1163), (783, 1163), (749, 1006)], "FRUIT", (819, 1128))
    elif shot.photo == "cacao-pods" and 41.96 <= t < 44.66:
        pill(d, 97, 1184, "CACAO PODS", (255, 207, 152))


def reviewed_captions():
    aligned = json.loads((WORK / "words.json").read_text(encoding="utf-8"))
    definitions = (WORK / "caption_groups.txt").read_text(encoding="utf-8-sig").splitlines()
    groups = [line.split(" | ") for line in definitions if line and not line.startswith("#")]
    assert len(groups) == len(TIMINGS) == len(aligned)
    overrides = {0: {0: .25, 12: 3.60, 16: 4.51},
                 2: {12: 20.42}, 3: {8: 26.49, 10: 27.76, 19: 30.52},
                 4: {0: 31.24, 6: 34.19}, 5: {0: 39.16, 9: 43.18, 19: 46.78},
                 6: {0: 47.61, 9: 51.64, 17: 54.57}}
    track = []
    for scene, (timing, groups_at_scene, rows) in enumerate(zip(TIMINGS, groups, aligned)):
        script_words = timing["voice"].split()
        grouped_words = " ".join(groups_at_scene).split()
        assert grouped_words == script_words, (scene + 1, grouped_words, script_words)
        assert len(rows) == len(script_words), (scene + 1, len(rows), len(script_words))
        starts = [max(timing["start"], r["start"]) for r in rows]
        for index, corrected in overrides.get(scene, {}).items():
            if index >= len(starts):
                raise ValueError(f"Bad alignment override for scene {scene + 1}")
            starts[index] = corrected
        offset = 0
        for group in groups_at_scene:
            words = group.split()
            end_index = offset + len(words)
            end = starts[end_index] if end_index < len(starts) else timing["end"]
            assert starts[offset] < end, (scene, group, starts[offset], end)
            track.append((starts[offset], end, words, starts[offset:end_index]))
            offset = end_index
    return track


CAPTIONS = reviewed_captions()


@lru_cache(maxsize=350)
def caption_art(words, active):
    size = 79
    f = font("arialbd.ttf", size)
    full = " ".join(words)
    while f.getlength(full) > 850:
        size -= 2
        f = font("arialbd.ttf", size)
    width = math.ceil(f.getlength(full))
    im = Image.new("RGBA", (width + 46, 130))
    d = ImageDraw.Draw(im)
    for i, word in enumerate(words):
        x = 23 + (f.getlength(" ".join(words[:i]) + " ") if i else 0)
        d.text((x, 75), word, font=f, anchor="ls", fill=INK, stroke_width=11, stroke_fill=INK)
        d.text((x, 68), word, font=f, anchor="ls", fill=LIME if i == active else WHITE,
               stroke_width=8, stroke_fill=INK)
    return im


def render_frame(frame, captions=True):
    t = frame / FPS
    i = max(i for i, first in enumerate(SHOT_FRAMES[:-1]) if first <= frame)
    scene = max(i for i, first in enumerate(SCENE_FRAMES) if first <= frame)
    shot = SHOTS[i]
    progress = (frame - SHOT_FRAMES[i]) / (SHOT_FRAMES[i+1] - SHOT_FRAMES[i] - 1)
    im = background(shot, progress)
    markers(im, shot, t)
    if scene == 0 and t < 4.53:
        scale = .83 + .17 * eased(max(t - .25, 0) / .24)
        angle = -7 + 4 * math.sin(t * 6)
        pop = MASCOT.resize((round(MASCOT.width*scale), round(MASCOT.height*scale)), C.LANCZOS)
        pop = pop.rotate(angle, C.BICUBIC, expand=True)
        im.alpha_composite(pop, (63, round(981 - abs(math.sin(t*4))*16)))
    title(im, scene, t)
    if captions:
        for a, b, words, starts in CAPTIONS:
            if a <= t < b:
                current = max(i for i, start in enumerate(starts) if start <= t)
                cap = caption_art(tuple(words), current)
                pop = .965 + .035 * eased((t-a)/.10)
                if pop < .999:
                    cap = cap.resize((round(cap.width*pop), round(cap.height*pop)), C.BICUBIC)
                paste_center(im, cap, 520, 1348 + (130-cap.height)/2)
                break
    return im.convert("RGB")


def render():
    output = WORK / "short-render.mp4"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
           "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{W}x{H}",
           "-framerate", str(FPS), "-i", "-", "-i", str(ROOT / "voice.m4a"),
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-crf", "20",
           "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy",
           "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        try:
            for frame in range(FRAMES):
                encoder.stdin.write(render_frame(frame).tobytes())
                if frame % 180 == 0:
                    print(f"Rendered {frame / FPS:.0f} / {FRAMES / FPS:.1f} seconds", flush=True)
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg export failed")
    render_frame(60, captions=False).save(ROOT / "cover.png", optimize=True)
    output.replace(ROOT / "short.mp4")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if args.preview:
        times = [0, 2, 4, 7.8, 11.3, 18.3, 21.9, 24.4, 27.6, 29.75, 34.7, 37.3, 42.3, 45.4, 52.8, 57.55]
        sheet = Image.new("RGB", (270*4, 480*4), INK)
        for i, t in enumerate(times):
            frame = render_frame(frame_at(t), captions=t != 2)
            frame.thumbnail((270, 480), C.LANCZOS)
            sheet.paste(frame, (i % 4 * 270, i // 4 * 480))
        sheet.save(WORK / "edit-preview.jpg", quality=93)
    else:
        render()



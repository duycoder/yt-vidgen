"""Render the Short from the original AAC, shot artwork and local speech alignment."""
import argparse
import json
import math
import os
import re
import subprocess
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
MEDIA = WORK / "media"
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
WIDTH, HEIGHT, FPS, FRAMES = 1080, 1920, 30, 1093
WHITE, GOLD, INK = "#fffdf3", "#ffd94a", "#12241b"
REVEAL_AT, QUESTION_AT = 17.275, 33.04

SCENES = json.loads((ROOT / "timings.json").read_text(encoding="utf-8-sig"))
HEADLINES = [
    ("JACKFRUIT HAS", "A SECRET!"),
    ("EVERYONE WANTS THE", "GOLDEN FLESH"),
    ("BUT WHAT ABOUT", "THE SEEDS?"),
    ("THE SEEDS", "ARE EDIBLE!"),
    ("BOIL THEM. ROAST THEM.", "EAT THEM."),
    ("NOTHING GOES", "TO WASTE!"),
    ("THE FULL STORY IS", "ON THE CHANNEL"),
    ("WOULD YOU", "TRY THEM?"),
]

# An absent start means the shot starts at its supplied scene boundary.
# Framing is (horizontal anchor, vertical anchor, opening zoom, final zoom).
SHOT_PLAN = [
    (1, None, "slice.png",      (.49, .51, 1.01, 1.10)),
    (1, 2.20, "split.jpg",      (.48, .52, 1.02, 1.12)),
    (2, None, "pods.png",       (.52, .42, 1.01, 1.10)),
    (2, 7.00, "flesh.jpg",      (.57, .45, 1.10, 1.19)),
    (3, None, "separate.png",   (.48, .43, 1.01, 1.09)),
    (3, 11.73,"seed-in-pod.jpg",(.39, .49, 1.09, 1.18)),
    (4, None, "macro.png",      (.46, .50, 1.02, 1.09)),
    (4, 16.17,"macro.png",      (.51, .62, 1.21, 1.34)),
    (5, None, "boil.png",       (.50, .47, 1.00, 1.08)),
    (5, 20.58,"roast.png",      (.50, .49, 1.02, 1.12)),
    (5, 22.60,"plate.png",      (.80, .57, 1.47, 1.52)),
    (6, None, "plate.png",      (.50, .47, 1.00, 1.06)),
    (6, 27.30,"plate.png",      (.68, .56, 1.22, 1.31)),
    (7, None, "outro.png",      (.51, .48, 1.00, 1.10)),
    (7, QUESTION_AT, "outro.png",(.46, .56, 1.15, 1.29)),
    (7, 36.02,"slice.png",      (.49, .51, 1.03, 1.01)),
]

CAPTION_GROUPS = [
    "Did you know|the giant jackfruit|hides another|edible surprise|inside?",
    "Most people|go straight for|its sweet,|golden flesh.|But they're|missing something.",
    "Hidden inside|those pods|are seeds|that many people|simply throw away.",
    "Here's the|surprising part.|Those seeds|aren't waste.|They're edible|food!",
    "Boil or roast|them properly,|and you can|enjoy them too.|That's another food|hiding inside|one fruit.",
    "So jackfruit|gives you|more than|sweet tropical flesh.|Even its seeds|have a place|in the kitchen!",
    "Want to discover|more secrets|of this|giant fruit?|The full story|is on|the channel.",
]


def frame_at(seconds):
    return math.ceil(seconds * FPS - 1e-8)


SHOT_FRAMES = [
    frame_at(SCENES[scene - 1]["start"] if start is None else start)
    if i else 0
    for i, (scene, start, _, _) in enumerate(SHOT_PLAN)
]
cv2.setNumThreads(3)


def normalized(word):
    return re.sub(r"[^a-z]", "", word.lower())


def aligned_captions():
    groups = []
    for scene, phrases in zip(SCENES, CAPTION_GROUPS):
        scene_id = scene["scene"]
        offset = max(0, scene["start"] - .13)
        observations = [
            json.loads(line)
            for line in (WORK / f"whisper-{scene_id}.jsonl").read_text(
                encoding="utf-8-sig"
            ).splitlines()
        ]
        phrases = [phrase.split() for phrase in phrases.split("|")]
        assert " ".join(word for phrase in phrases for word in phrase) == scene["voice"]
        words = []
        index = 0
        for phrase in phrases:
            for word in phrase:
                heard = normalized(observations[index]["text"])
                expected = normalized(word)
                start = max(scene["start"], offset + observations[index]["start"] / 1000)
                if index == 0:
                    start = scene["start"]
                # Whisper sometimes expands the supplied contraction into two tokens.
                if expected == "theyre" and heard == "they":
                    index += 1
                    heard += normalized(observations[index]["text"])
                    expected = "theyare"
                if heard != expected:
                    raise ValueError(f"Scene {scene_id}: expected {word!r}, heard {heard!r}")
                end = min(scene["end"], offset + observations[index]["end"] / 1000)
                words.append((word, start, end))
                index += 1
            groups.append((scene_id, words))
            words = []
        assert index == len(observations)
    return groups


CAPTIONS = aligned_captions()
GROUP_STARTS = [words[0][1] for _, words in CAPTIONS]


@lru_cache(maxsize=None)
def font(family, size):
    return ImageFont.truetype(str(FONT_DIR / family), size)


@lru_cache(maxsize=None)
def text_sprite(value, family, size, color, stroke):
    face = font(family, size)
    left, top, right, bottom = face.getbbox(value, stroke_width=stroke)
    sprite = Image.new("RGBA", (right - left + 4, bottom - top + 4))
    ImageDraw.Draw(sprite).text(
        (2 - left, 2 - top), value, font=face, fill=color,
        stroke_width=stroke, stroke_fill=INK,
    )
    return sprite


@lru_cache(maxsize=None)
def headline_sprite(index, line):
    value = HEADLINES[index][line]
    size = (112, 150)[line]
    stroke = (9, 11)[line]
    if index == 3 and line:
        size = 164
    while font("DejaVuSansCondensed-Bold.ttf", size).getlength(value) > 900:
        size -= 2
    return text_sprite(value, "DejaVuSansCondensed-Bold.ttf", size, WHITE if line == 0 else GOLD, stroke)


def headline(frame, index, t, started):
    xcenter = 519
    for line in (0, 1):
        sprite = headline_sprite(index, line)
        y = (387, 537)[line]
        intro = 1 if index == 0 else max(0, min(1, (t - started) / .20))
        dx = (1 - intro) ** 3 * 100 * (1 if line else -1)
        if index == 3 and line:
            if t < REVEAL_AT:
                continue
            pulse = min(1.0, (t - REVEAL_AT) / .33)
            scale = .79 + .21 * pulse + .21 * math.sin(math.pi * pulse)
            sprite = sprite.resize(
                (round(sprite.width * scale), round(sprite.height * scale)),
                Image.Resampling.LANCZOS,
            )
        position = (round(xcenter + dx - sprite.width / 2), y - sprite.height // 2)
        frame.paste(sprite, position, sprite)


@lru_cache(maxsize=96)
def caption_sprite(index, active):
    _, words = CAPTIONS[index]
    parts = [word for word, _, _ in words]
    size, stroke = 76, 9
    face = font("DejaVuSansCondensed-Bold.ttf", size)
    while face.getlength(" ".join(parts)) > 886:
        size -= 2
        face = font("DejaVuSansCondensed-Bold.ttf", size)
    w = math.ceil(face.getlength(" ".join(parts))) + 2 * stroke + 8
    sprite = Image.new("RGBA", (w, 125))
    draw = ImageDraw.Draw(sprite)
    x = stroke + 3
    for i, word in enumerate(parts):
        draw.text((round(x), 85), word, font=face, anchor="ls",
                  fill=GOLD if i == active else WHITE,
                  stroke_width=stroke, stroke_fill=INK)
        x += face.getlength(word + " ")
    return sprite


def caption(frame, t, scene_id):
    index = bisect_right(GROUP_STARTS, t) - 1
    if index < 0:
        return
    group_scene, words = CAPTIONS[index]
    if group_scene != scene_id or t > min(SCENES[scene_id - 1]["end"], words[-1][2] + .25):
        return
    active = next((i for i, (_, start, end) in enumerate(words) if start <= t < end), -1)
    sprite = caption_sprite(index, active)
    time_in = t - words[0][1]
    rise = round(13 * max(0, 1 - time_in / .11) ** 2)
    frame.paste(sprite, (519 - sprite.width // 2, 1342 + rise), sprite)


@lru_cache(maxsize=1)
def mascot():
    """A hand-drawn, surprised green jackfruit sticker."""
    sprite = Image.new("RGBA", (600, 620))
    draw = ImageDraw.Draw(sprite)
    center = (300, 333)
    edge = []
    for i in range(121):
        a = i * math.tau / 120
        bump = (0, .022, .038, .021)[i % 4]
        edge.append((round(center[0] + 220 * (1 + bump) * math.cos(a)),
                     round(center[1] + 240 * (1 + bump) * math.sin(a))))
    draw.line([(308, 130), (332, 58), (368, 45)], fill="#fff4cc", width=49, joint="curve")
    draw.line([(308, 130), (332, 58), (368, 45)], fill="#402c22", width=27, joint="curve")
    draw.polygon(edge, fill="#7f9e42")
    draw.line(edge, fill="#fff4cc", width=42, joint="curve")
    draw.line(edge, fill=INK, width=17, joint="curve")
    draw.ellipse((123, 136, 447, 508), fill="#91ad4e")
    for y in range(143, 546, 44):
        for x in range(122 + 23 * (y // 44 % 2), 490, 48):
            distance = ((x - 300) / 208) ** 2 + ((y - 333) / 222) ** 2
            if distance > .87 or (151 < x < 445 and 239 < y < 466):
                continue
            draw.rounded_rectangle((x - 10, y - 8, x + 10, y + 7), 6, fill="#567131")
            draw.line((x - 6, y - 7, x + 4, y - 7), fill="#c4d676", width=4)
    draw.arc((165, 197, 251, 255), 204, 331, fill=INK, width=11)
    draw.arc((342, 185, 427, 249), 207, 330, fill=INK, width=11)
    for x, y in ((210, 285), (385, 275)):
        draw.ellipse((x-49, y-47, x+49, y+47), fill="#fff8e2", outline=INK, width=10)
        draw.ellipse((x-22, y-29, x+27, y+29), fill=INK)
        draw.ellipse((x-10, y-18, x+7, y-2), fill=WHITE)
    draw.ellipse((261, 338, 337, 443), fill="#242119", outline=INK, width=9)
    draw.ellipse((275, 405, 323, 434), fill="#ed9575")
    draw.ellipse((143, 342, 198, 368), fill="#e5996c")
    draw.ellipse((410, 337, 465, 363), fill="#e5996c")
    return sprite


def reaction(frame, t, x, y, size, phase=0):
    bounce = math.sin(7.7 * (t + phase))
    source = mascot().resize((size, size), Image.Resampling.LANCZOS)
    sticker = source.rotate(-10 + 6 * bounce, Image.Resampling.BICUBIC, expand=True)
    frame.paste(sticker, (round(x - sticker.width / 2),
                          round(y - sticker.height / 2 - max(0, bounce) * 15)), sticker)


def star(draw, x, y, radius, color):
    points = [(x, y-radius), (x+radius*.25, y-radius*.24), (x+radius, y),
              (x+radius*.25, y+radius*.24), (x, y+radius),
              (x-radius*.25, y+radius*.24), (x-radius, y), (x-radius*.25, y-radius*.24)]
    draw.polygon(points, fill=color)


def reveal_sparks(frame, t):
    elapsed = t - REVEAL_AT
    if not 0 <= elapsed < .65:
        return
    progress = elapsed / .65
    overlay = Image.new("RGBA", (WIDTH, 800))
    draw = ImageDraw.Draw(overlay)
    for x, y, dx, dy, radius in [
        (152, 545, -82, 95, 28), (879, 565, 90, 63, 26),
        (202, 631, -63, 70, 14), (835, 643, 75, 83, 14),
    ]:
        star(draw, x + dx * progress, y + dy * progress, radius * (1 - progress),
             (255, 218, 71, round(242 * (1 - progress))))
    frame.paste(overlay, (0, 0), overlay)


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


Y = np.arange(HEIGHT, dtype=np.float32)
SCRIM = 0.61 * (1 - smoothstep((Y - 480) / 305))
SCRIM += .60 * smoothstep((Y - 1030) / 890)
SCRIM += .19 * np.exp(-((Y - 550) / 165) ** 2)
SCRIM = Image.fromarray(np.broadcast_to((SCRIM * 255).clip(0, 255).astype(np.uint8)[:, None],
                                        (HEIGHT, WIDTH)).copy())


@lru_cache(maxsize=None)
def photograph(name):
    photo = ImageOps.exif_transpose(Image.open(MEDIA / name)).convert("RGB")
    photo.thumbnail((3500, 3000), Image.Resampling.LANCZOS)
    return np.asarray(photo)


def photo_frame(index, number):
    _, _, name, (ax, ay, z0, z1) = SHOT_PLAN[index]
    photo = photograph(name)
    ph, pw = photo.shape[:2]
    start = SHOT_FRAMES[index]
    end = SHOT_FRAMES[index + 1] if index + 1 < len(SHOT_FRAMES) else FRAMES
    p = (number - start) / (end - start)
    scale = max(WIDTH / pw, HEIGHT / ph) * (z0 + p * (z1 - z0))
    shift_x = (pw * scale - WIDTH) * (ax + (p - .5) * .025)
    shift_y = (ph * scale - HEIGHT) * (ay + (.5 - p) * .033)
    transform = np.float32(((scale, 0, -shift_x), (0, scale, -shift_y)))
    rgb = cv2.warpAffine(photo, transform, (WIDTH, HEIGHT),
                         flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return Image.fromarray(rgb)


def draw_frame(number, subtitles=True):
    t = number / FPS
    shot = bisect_right(SHOT_FRAMES, number) - 1
    scene_id = SHOT_PLAN[shot][0]
    frame = photo_frame(shot, number)
    frame.paste((8, 22, 16), (0, 0, WIDTH, HEIGHT), SCRIM)
    title_index = scene_id - 1
    started = SCENES[title_index]["start"]
    if t >= QUESTION_AT:
        title_index, started = 7, QUESTION_AT
    headline(frame, title_index, t, started)
    if scene_id == 1:
        reaction(frame, t, 827, 1139, 243)
    if scene_id == 4:
        reveal_sparks(frame, t)
    if t >= 36.02:
        reaction(frame, t, 827, 1139, 243)
    if subtitles:
        caption(frame, t, scene_id)
    return frame


def export():
    draw_frame(2 * FPS, subtitles=False).save(ROOT / "cover.png")
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS), "-i", "-", "-i", str(ROOT / "voice.m4a"),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "fast",
        "-crf", "19", "-pix_fmt", "yuv420p",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-color_range", "tv", "-c:a", "copy", "-movflags", "+faststart",
        str(WORK / "encoded.mp4"),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for number in range(FRAMES):
            encoder.stdin.write(draw_frame(number).tobytes())
            if number % 180 == 0:
                print(f"Frame {number}/{FRAMES}", flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg failed to render the Short")
    (WORK / "encoded.mp4").replace(ROOT / "short.mp4")


def previews():
    times = (0, 2, 3.6, 5.3, 7.9, 10.8, 12.5, 15.8, 17.42,
             19.65, 20.9, 23.3, 24.85, 28.9, 31.7, 34.6, 36.4)
    sheet = Image.new("RGB", (6 * 184, 3 * 343), "#15271d")
    draw = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        frame = draw_frame(round(t * FPS), subtitles=(t != 2))
        frame.thumbnail((176, 313), Image.Resampling.LANCZOS)
        x, y = i % 6 * 184 + 4, i // 6 * 343 + 4
        sheet.paste(frame, (x, y))
        draw.text((x, y + 317), f"{t:.2f} s", fill=WHITE)
    sheet.save(WORK / "edit-preview.jpg", quality=92)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if args.preview:
        previews()
    else:
        export()

import argparse
import bisect
import functools
import json
import math
import os
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


WORK = Path(__file__).resolve().parent
SHORT = WORK.parent
PROJECT = SHORT.parents[1]
PHOTOS = PROJECT / "edit_codex" / "assets"
GEN = WORK / "assets"
FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
W, H, FPS = 1080, 1920, 30
CREAM, GOLD, INK = "#fff9e8", "#ffdc47", "#131b13"
GROUPS = [
    "What if|picking a lemon|could actually|feel like|fighting a cactus?",
    "Meet yuzu.|This little|Japanese citrus|is famous|for its incredible|fragrance|and prized by|chefs around|the world.",
    "But there's|something hiding|between those|beautiful leaves.|Look closer.|Those branches|aren't exactly friendly.",
    "Yuzu trees|have serious thorns.|And that turns|harvesting these|prized fruits|into a|surprisingly difficult job.",
    "Here's the twist.|These difficult trees|produce something|chefs absolutely love:|a peel packed|with complex,|floral citrus aromas.",
    "So the fruit|that's hardest|to pick|is prized for|something you|don't even need|to squeeze.|Sometimes,|nature makes|the best flavours|difficult to reach.",
    "Want the full|journey of this|extraordinary citrus?|The full story|is on|the channel.",
]
TITLES = [
    (("THIS CITRUS", "FIGHTS BACK!"), (150, 165)),
    (("MEET THE", "FAMOUS YUZU"), (136, 141)),
    (("LOOK", "CLOSER..."), (154, 173)),
    (("SERIOUS THORNS.", "DIFFICULT HARVEST."), (125, 96)),
    (("THE TREASURE", "IS IN THE PEEL"), (130, 133)),
    (("HARD TO PICK.", "IMPOSSIBLE", "TO FORGET."), (106, 124, 124)),
    (("THE FULL STORY IS", "ON THE CHANNEL"), (108, 112)),
]
TIMINGS = json.loads((SHORT / "timings.json").read_text(encoding="utf-8-sig"))
ASR = json.loads((WORK / "asr.json").read_text(encoding="utf-8"))

# Each internal cut has its own centre of interest and camera move.
# None marks a cut taken directly from the supplied scene timing.
SHOTS = [
    (0, None, PHOTOS / "rind.jpg", (.69, .56), 1.00, 1.14),
    (0, 2.35, PHOTOS / "whole.jpg", (.52, .54), 1.06, 1.19),
    (1, None, PHOTOS / "basket.jpeg", (.48, .49), 1.02, 1.12),
    (1, 7.18, PHOTOS / "branch2.jpg", (.67, .55), 1.04, 1.15),
    (1, 9.93, PHOTOS / "basket.jpeg", (.38, .65), 1.39, 1.54),
    (2, None, PHOTOS / "green.jpg", (.61, .55), 1.04, 1.13),
    (2, 15.47, GEN / "thorns.png", (.49, .54), 1.00, 1.10),
    (2, 17.62, GEN / "thorns.png", (.53, .48), 1.25, 1.37),
    (3, None, GEN / "harvest.png", (.52, .52), 1.01, 1.12),
    (3, 21.47, GEN / "thorns.png", (.48, .52), 1.08, 1.17),
    (3, 23.72, GEN / "harvest.png", (.45, .54), 1.28, 1.40),
    (3, 25.57, GEN / "harvest.png", (.54, .54), 1.12, 1.01),
    (4, None, GEN / "chef.png", (.52, .53), 1.00, 1.13),
    (4, 30.15, GEN / "chef.png", (.58, .65), 1.20, 1.35),
    (4, 32.57, GEN / "peel.png", (.53, .53), 1.04, 1.13),
    (4, 34.51, GEN / "chef.png", (.50, .66), 1.13, 1.04),
    (5, None, GEN / "peel.png", (.54, .48), 1.00, 1.11),
    (5, 38.78, GEN / "peel.png", (.50, .64), 1.25, 1.42),
    (5, 41.37, GEN / "chef.png", (.54, .64), 1.36, 1.20),
    (5, 43.53, PHOTOS / "rind.jpg", (.67, .53), 1.20, 1.34),
    (6, None, GEN / "orchard.png", (.52, .55), 1.12, 1.01),
    (6, 48.44, PROJECT / "pics" / "p06_s01_2.jpg", (.63, .58), 1.12, 1.01),
    (6, 50.63, PHOTOS / "rind.jpg", (.69, .56), 1.10, 1.00),
]

def frame_at(seconds):
    return math.ceil(seconds * FPS - 1e-7)


def shot_start(shot):
    scene, cut, *_ = shot
    return frame_at(cut if cut is not None else (TIMINGS[scene]["start"] if scene else 0))


STARTS = [shot_start(shot) for shot in SHOTS]


def clamp(value, low=0, high=1):
    return max(low, min(high, value))


def ease(value):
    return 1 - (1 - clamp(value)) ** 3


def canonical(word):
    return re.sub("[^a-z']", "", word.lower())


def caption_cues():
    cues = []
    for scene, chunks, recognized in zip(TIMINGS, GROUPS, ASR, strict=True):
        words = [word for chunk in chunks.split("|") for word in chunk.split()]
        assert words == scene["voice"].split()
        if scene["scene"] == 5:
            # The English model heard the homophone "appeal".
            i = next(i for i, word in enumerate(recognized) if word[0] == "Appeal")
            _, start, end = recognized[i]
            recognized = recognized[:i] + [["a", start, 32.63], ["peel", 32.63, end]] + recognized[i+1:]
        assert [canonical(word) for word in words] == [canonical(word[0]) for word in recognized]
        starts = [max(scene["start"], start) for _, start, _ in recognized]
        for i in range(len(starts) - 1):
            if starts[i] == starts[i + 1] and i:
                starts[i] -= .13
        for word, value in {"Sometimes,": 41.82, "floral": 34.46, "citrus": 34.89}.items():
            if word in words and scene["scene"] in (5, 6):
                starts[words.index(word)] = value
        assert starts == sorted(starts)
        cursor = 0
        for chunk in chunks.split("|"):
            items = chunk.split()
            stop = cursor + len(items)
            next_start = starts[stop] if stop < len(words) else scene["end"] + .16
            # Hold through quiet gaps briefly, then let the picture breathe.
            ending = min(next_start, recognized[stop - 1][2] + .39, scene["end"] + .16)
            cues.append((starts[cursor], ending, items, starts[cursor:stop]))
            cursor = stop
    return cues


CUES = caption_cues()
CUE_STARTS = [cue[0] for cue in CUES]


@functools.lru_cache(maxsize=None)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


@functools.lru_cache(maxsize=None)
def photo(path):
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def image_crop(path, focus, zoom, progress):
    im = photo(path)
    aspect = W / H
    width = min(im.width, im.height * aspect) / zoom
    height = width / aspect
    x = clamp(im.width * (focus[0] + .017 * (progress - .5)) - width / 2, 0, im.width - width)
    y = clamp(im.height * focus[1] - height * .54, 0, im.height - height)
    return im.resize((W, H), Image.Resampling.BICUBIC, (x, y, x + width, y + height))


def shade():
    strip = Image.new("L", (1, H))
    values = []
    for y in range(H):
        top = .70 * clamp((815 - y) / 635) ** .85
        bottom = .62 * clamp((y - 1160) / 610) ** .82
        values.append(round(255 * max(top, bottom)))
    strip.putdata(values)
    return strip.resize((W, H))


SHADE = shade()
SHADOW = Image.new("RGB", (W, H), "#0a140d")


def outlined(draw, point, string, face, fill=CREAM, stroke=0, anchor="lt"):
    draw.text(point, string, font=face, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=INK)


def title_overlay(image, scene, t):
    draw = ImageDraw.Draw(image)
    start = TIMINGS[scene]["start"]
    x = 74
    lines, sizes = TITLES[scene]
    if scene == 0:
        draw.rounded_rectangle((78, 291, 324, 343), 25, fill=INK, outline=GOLD, width=2)
        label = font("arialbd.ttf", 27)
        outlined(draw, (201, 317), "DID YOU KNOW?", label, GOLD, anchor="mm")
    else:
        draw.rounded_rectangle((78, 300, 154, 309), 4, fill=GOLD)
    top = 369 if scene == 0 else 329
    for i, (line, size) in enumerate(zip(lines, sizes, strict=True)):
        face = font("impact.ttf", size)
        while face.getlength(line) > 842:
            size -= 1
            face = font("impact.ttf", size)
        offset = 0 if scene == 0 else (1 - ease((t - start - i * .025) / .19)) * (-31 if i % 2 else 29)
        active = i == len(lines) - 1
        if scene == 3:
            active = i == 0 and t >= 21.43
            if active:
                bump = math.sin(math.pi * clamp((t - 21.43) / .28))
                face = font("impact.ttf", size + round(7 * bump))
        outlined(draw, (x + offset + 2, top + 7), line, face, INK, stroke=5)
        outlined(draw, (x + offset, top), line, face, GOLD if active else CREAM, stroke=5)
        bbox = draw.textbbox((0, 0), line, font=face, anchor="lt")
        top += bbox[3] + 12


def mascot():
    # Original squashed, knobbly yuzu sticker, drawn at double size.
    im = Image.new("RGBA", (228, 222))
    draw = ImageDraw.Draw(im)
    outline = (36, 40, 23)
    rim = (255, 251, 229)
    draw.polygon([(127, 58), (129, 27), (151, 9), (184, 11), (177, 37), (154, 55)],
                 fill=rim)
    draw.polygon([(132, 57), (139, 26), (156, 17), (174, 18), (169, 33), (151, 49)],
                 fill="#6b9f38", outline=outline, width=5)
    draw.line([(137, 47), (157, 28), (168, 23)], fill=outline, width=3)
    fruit = [(107, 51), (128, 45), (149, 51), (168, 56), (183, 69), (197, 86),
             (201, 107), (203, 127), (193, 153), (178, 172), (159, 184),
             (137, 192), (111, 193), (89, 190), (70, 181), (53, 167),
             (40, 147), (33, 124), (38, 100), (45, 82), (61, 68), (80, 58)]
    draw.polygon(fruit, fill="#ffca31")
    draw.line(fruit + fruit[:1], fill=rim, width=20, joint="curve")
    draw.line(fruit + fruit[:1], fill=outline, width=7, joint="curve")
    for x, y, r in [(66, 85, 3), (79, 75, 3), (176, 91, 3), (158, 67, 3), (59, 147, 3),
                    (74, 166, 3), (178, 157, 3), (165, 174, 3), (89, 177, 2), (185, 129, 2)]:
        draw.ellipse((x-r, y-r, x+r, y+r), fill="#da9e24")
    for x in (89, 145):
        draw.ellipse((x-15, 98, x+13, 133), fill=rim, outline=outline, width=4)
        draw.ellipse((x-1, 106, x+11, 129), fill=outline)
    draw.arc((71, 84, 96, 96), 180, 345, fill=outline, width=5)
    draw.arc((135, 80, 161, 95), 192, 360, fill=outline, width=5)
    draw.ellipse((106, 128, 132, 161), fill=outline)
    draw.ellipse((112, 149, 126, 156), fill="#e88557")
    for x in (70, 162):
        draw.ellipse((x-11, 136, x+11, 146), fill="#ec904d")
    return im


MASCOT = mascot()


def draw_mascot(im, t):
    bounce = abs(math.sin(t * 3.5))
    pose = MASCOT.rotate(-8 + 6 * math.sin(t * 3.3), Image.Resampling.BICUBIC)
    pose = pose.resize((210, 204), Image.Resampling.LANCZOS)
    im.paste(pose, (78, round(1028 - 24 * bounce)), pose)
    draw = ImageDraw.Draw(im)
    x, y = 278, 1034
    for angle in (-.65, -.14, .34):
        tip = (x + math.cos(angle)*54, y + math.sin(angle)*54)
        base = (x + math.cos(angle)*31, y + math.sin(angle)*31)
        draw.line((base, tip), fill=INK, width=11)
        draw.line((base, tip), fill=GOLD, width=5)


@functools.lru_cache(maxsize=None)
def caption_style(items):
    size = 67
    string = " ".join(items)
    face = font("arialbd.ttf", size)
    while face.getlength(string) > 824:
        size -= 1
        face = font("arialbd.ttf", size)
    width = face.getlength(string)
    return face, width


def draw_caption(im, t):
    index = bisect.bisect_right(CUE_STARTS, t) - 1
    if index < 0:
        return
    start, end, words, starts = CUES[index]
    if t >= end:
        return
    current = bisect.bisect_right(starts, t) - 1
    face, width = caption_style(tuple(words))
    x = 500 - width / 2
    baseline = 1430 + 7 * (1 - ease((t - start) / .12))
    draw = ImageDraw.Draw(im)
    for i, word in enumerate(words):
        outlined(draw, (x, baseline), word, face, GOLD if i == current else CREAM, stroke=7, anchor="ls")
        x += face.getlength(word + " ")


def overlay_art(im, scene, path, t):
    if scene == 0:
        draw_mascot(im, t)
    draw = ImageDraw.Draw(im)
    if path.parent == GEN:
        face = font("arialbd.ttf", 25)
        draw.rounded_rectangle((76, 1237, 276, 1280), 13, fill="#172119")
        outlined(draw, (176, 1258), "ILLUSTRATION", face, CREAM, anchor="mm")
    if scene == 6 and t >= 48.44:
        y = 1160 + int(16 * (1 - ease((t-48.44)/.22)))
        face = font("arialbd.ttf", 47)
        draw.rounded_rectangle((75, y, 636, y + 82), 27, fill=GOLD)
        outlined(draw, (355, y + 40), "Would you pick yuzu?", face, INK, anchor="mm")


def render_frame(number, total, captions=True):
    t = number / FPS
    index = bisect.bisect_right(STARTS, number) - 1
    scene, _, path, focus, first_zoom, last_zoom = SHOTS[index]
    end = STARTS[index + 1] if index + 1 < len(STARTS) else total
    progress = (number - STARTS[index]) / max(1, end - STARTS[index] - 1)
    zoom = first_zoom + (last_zoom - first_zoom) * (progress * (2 - progress))
    frame = image_crop(path, focus, zoom, progress)
    frame.paste(SHADOW, mask=SHADE)
    title_overlay(frame, scene, t)
    overlay_art(frame, scene, path, t)
    if captions:
        draw_caption(frame, t)
    return frame


def audio_duration():
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(SHORT / "voice.m4a"),
    ], text=True)
    return float(result)


def export(total):
    silent = WORK / "picture.mp4"
    with subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
        "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-vf", "scale=out_color_matrix=bt709", str(silent),
    ], stdin=subprocess.PIPE) as encoder:
        try:
            for n in range(total):
                encoder.stdin.write(render_frame(n, total).tobytes())
                if n % 300 == 0:
                    print(f"{n}/{total} frames", flush=True)
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Picture encoding failed")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(silent),
        "-i", str(SHORT / "voice.m4a"), "-map", "0:v:0", "-map", "1:a:0",
        "-c", "copy", "-movflags", "+faststart", str(SHORT / "short.mp4"),
    ], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", nargs="+", type=float)
    args = parser.parse_args()
    total = round((audio_duration() + .50) * FPS)
    if args.preview:
        for t in args.preview:
            n = min(total - 1, frame_at(t))
            render_frame(n, total).save(WORK / f"preview-{t:.2f}.jpg", quality=90)
    else:
        render_frame(frame_at(2), total, captions=False).save(SHORT / "cover.png")
        export(total)

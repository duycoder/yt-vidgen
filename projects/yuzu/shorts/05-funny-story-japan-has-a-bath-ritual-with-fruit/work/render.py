import argparse
import bisect
import functools
import json
import math
import os
import random
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


WORK = Path(__file__).resolve().parent
SHORT = WORK.parent
PROJECT = SHORT.parents[1]
PHOTOS = PROJECT / "edit_codex" / "assets"
ART = next((PROJECT / "shorts").glob("01-did-you-know-*")) / "work" / "imgs"
FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
W, H, FPS = 1080, 1920, 30
INK, WHITE, GOLD, MINT = "#1a2225", "#fff9e9", "#ffdc5d", "#bcebe4"
TIMING = json.loads((SHORT / "timings.json").read_text(encoding="utf-8-sig"))
GROUPS = [
    "Wait...|why is there|a fruit swimming|in someone's bathtub?!",
    "Meet Yuzu!|I'm a little|Japanese citrus fruit.|Usually, people|squeeze me|or grate|my skin.|Pretty normal, right?",
    "But every winter,|something VERY|strange happens.|People pick up|whole fruits|like me...|and throw us|straight into|hot bathwater!",
    "It's called yuzu-yu!|A Japanese|winter solstice tradition|where whole|yuzu fruits|float in|hot baths.",
    "And here's|the clever part.|My peel contains|aromatic oils.|The warmth helps|release my beautiful|citrus fragrance|into the air!",
    "So while|other fruits|are busy|becoming juice,|I'm getting|a luxury|spa treatment!",
    "Honestly,|I came here|to smell good,|not get a|job as a|bath bomb!|Want to know|how I conquered|Japanese kitchens|and fine dining?|The full story|is on|the channel!",
]
TITLES = [
    (("FRUIT IN THE", 113), ("BATHTUB?!", 158)),
    (("Meet", 113), ("Yuzu!", 157)),
    (("Wait...", 98), ("I'M THE", 122), ("BATH BOMB?!", 124)),
    (("It's Called", 97), ("YUZU-YU!", 150)),
    (("MY SKIN IS", 121), ("THE SECRET!", 121)),
    (("FRUIT SPA:", 121), ("FIVE STARS!", 124)),
    (("THE FULL STORY IS", 94), ("ON THE CHANNEL!", 94)),
]
HOOK = ART / "s01a_bathtub_hook.jpg"
WIDE = ART / "s01b_bathtub_wide.jpg"
HOUSE = ART / "s03a_winter_home.jpg"
FLOAT = ART / "s04a_floating_whole.jpg"

# In-scene cuts are expressed in seconds. Scene openings come from timings.json.
# Focus, start scale and end scale define the camera move for each shot.
SHOTS = [
    (0, None, HOOK, (.48, .55), 1.00, 1.08, "shock"),
    (0, 2.13, WIDE, (.48, .55), 1.04, 1.16, "shock"),
    (1, None, HOUSE, (.48, .54), 1.01, 1.08, "happy"),
    (1, 6.49, PROJECT / "pics" / "p06_s01_2.jpg", (.63, .58), 1.02, 1.13, ""),
    (1, 8.12, PHOTOS / "basket.jpeg", (.49, .53), 1.02, 1.13, ""),
    (1, 9.43, ART / "s06b_grating_zest.jpg", (.52, .58), 1.02, 1.13, ""),
    (2, None, ART / "s03b_placing_yuzu.jpg", (.52, .54), 1.01, 1.11, ""),
    (2, 15.18, ART / "s03b_placing_yuzu.jpg", (.65, .62), 1.25, 1.38, ""),
    (2, 18.03, ART / "s04b_drop_splash.jpg", (.50, .54), 1.10, 1.02, "splash"),
    (3, None, PHOTOS / "bath2.jpg", (.59, .56), 1.07, 1.17, ""),
    (3, 23.26, ART / "s05b_peaceful_onsen.jpg", (.51, .52), 1.02, 1.12, "snow"),
    (3, 25.66, FLOAT, (.51, .56), 1.01, 1.12, ""),
    (4, None, ART / "s05a_steam_aroma.jpg", (.54, .59), 1.01, 1.12, "proud"),
    (4, 30.03, ART / "s05a_steam_aroma.jpg", (.50, .62), 1.19, 1.29, "oils"),
    (4, 32.26, FLOAT, (.55, .57), 1.18, 1.28, "aroma"),
    (4, 34.44, ART / "s05a_steam_aroma.jpg", (.52, .53), 1.03, 1.16, "aroma"),
    (5, None, WIDE, (.50, .55), 1.01, 1.10, "spa"),
    (5, 39.40, HOOK, (.49, .56), 1.07, 1.18, "spa"),
    (6, None, HOUSE, (.49, .56), 1.08, 1.00, "happy"),
    (6, 44.37, WIDE, (.51, .54), 1.08, 1.18, "shock"),
    (6, 46.80, ART / "s07b_chef_seafood.jpg", (.48, .54), 1.02, 1.12, ""),
    (6, 49.15, ART / "s07b_chef_seafood.jpg", (.53, .66), 1.30, 1.40, ""),
    (6, 51.56, HOOK, (.48, .55), 1.09, 1.00, "spa"),
]


def clamp(value, low=0., high=1.):
    return max(low, min(high, value))


def ease(value):
    return 1 - (1 - clamp(value)) ** 3


def frame_at(time):
    return math.ceil(time * FPS - 1e-7)


STARTS = [frame_at(cut if cut is not None else (TIMING[s]["start"] if s else 0))
          for s, cut, *_ in SHOTS]


def normalize(word):
    return re.sub("[^a-z']", "", word.lower())


def make_cues():
    alignment = json.loads((WORK / "alignment.json").read_text(encoding="utf-8"))
    alignment[1][0][0], alignment[1][1][0] = "Meet", "Yuzu"
    # Restore single script words that the speech recognizer split in two.
    scene_three = alignment[2]
    scene_three[-2:] = [["bathwater", scene_three[-2][1], scene_three[-1][2]]]
    scene_four = alignment[3]
    scene_four[2:4] = [["yuzu-yu", scene_four[2][1], scene_four[3][2]]]
    cue_list = []
    for scene, groups, aligned in zip(TIMING, GROUPS, alignment, strict=True):
        words = [word for group in groups.split("|") for word in group.split()]
        assert words == scene["voice"].split(), scene["scene"]
        assert [normalize(word) for word in words] == [normalize(item[0]) for item in aligned], aligned
        starts = [max(scene["start"], item[1]) for item in aligned]
        adjusted = {2: {"Usually,": 7.87}, 4: {"A": 22.40}, 5: {"My": 29.82}, 7: {"not": 44.39}}
        for word, start in adjusted.get(scene["scene"], {}).items():
            starts[words.index(word)] = start
        assert starts == sorted(starts)
        first = 0
        for group in groups.split("|"):
            items = group.split()
            stop = first + len(items)
            next_start = starts[stop] if stop < len(starts) else scene["end"] + .19
            end = min(next_start, aligned[stop - 1][2] + .42)
            cue_list.append((starts[first], end, tuple(items), starts[first:stop]))
            first = stop
    return cue_list


CUES = make_cues()
CUE_STARTS = [cue[0] for cue in CUES]


@functools.lru_cache(maxsize=None)
def face(size):
    return ImageFont.truetype(str(FONTS / "Rubik-Bold.ttf"), size)


def fit(text, size, width):
    while face(size).getlength(text) > width:
        size -= 1
    return face(size)


@functools.lru_cache(maxsize=None)
def photo(path):
    with Image.open(path) as original:
        return ImageOps.exif_transpose(original).convert("RGB")


def matte():
    strip = Image.new("L", (1, H))
    strip.putdata([int(255 * max(.66 * clamp((840 - y) / 645),
                                .60 * clamp((y - 1130) / 650))) for y in range(H)])
    return strip.resize((W, H))


MATTE = matte()
FILL = Image.new("RGB", (W, H), "#111c26")


def crop(path, focus, scale, progress):
    im = photo(path)
    width = min(im.width, im.height * W / H) / scale
    height = width * H / W
    x = clamp(im.width * (focus[0] + .025 * (progress-.5)) - width / 2, 0, im.width-width)
    y = clamp(im.height * focus[1] - height * .54, 0, im.height-height)
    return im.resize((W, H), Image.Resampling.BILINEAR, (x, y, x+width, y+height))


def outlined(draw, pos, text, font, colour, stroke=6, anchor="lt"):
    draw.text(pos, text, font=font, fill=colour, stroke_fill=INK, stroke_width=stroke, anchor=anchor)


def star(draw, x, y, r, colour):
    points = []
    for n in range(10):
        theta = n * math.pi / 5 - math.pi / 2
        radius = r if n % 2 == 0 else r * .43
        points.append((x+math.cos(theta)*radius, y+math.sin(theta)*radius))
    draw.polygon(points, fill=colour)


def starburst(draw, x, y, r, colour):
    draw.polygon([(x, y-r), (x+r*.22, y-r*.23), (x+r, y), (x+r*.22, y+r*.23),
                  (x, y+r), (x-r*.22, y+r*.23), (x-r, y), (x-r*.22, y-r*.23)], fill=colour)


def yuzu_emblem(draw, x, y):
    draw.ellipse((x-45, y-39, x+43, y+38), fill=GOLD, outline=INK, width=7)
    draw.polygon([(x, y-27), (x+21, y-56), (x+53, y-55), (x+39, y-32)],
                 fill="#78a247", outline=INK, width=4)
    for dx, dy in [(19, 14), (25, 4), (8, 21)]:
        draw.ellipse((x+dx-3,y+dy-3,x+dx+3,y+dy+3), fill="#c98c29")


def headlines(im, scene, t):
    draw = ImageDraw.Draw(im)
    entering = ease((t - TIMING[scene]["start"]) / .21)
    y = 329
    draw.rounded_rectangle((85, 295, 192, 307), 6, fill=MINT)
    for i, (text, size) in enumerate(TITLES[scene]):
        last = i == len(TITLES[scene])-1
        font = fit(text, size, 826)
        offset = 0 if scene == 0 else (1-entering)*(31 if i % 2 else -25)
        x = 83 + offset
        outlined(draw, (x+3, y+9), text, font, INK, 7)
        outlined(draw, (x, y), text, font, GOLD if last else WHITE, 6)
        if scene == 1 and last:
            yuzu_emblem(draw, x+font.getlength(text)+67, y+72)
        y += draw.textbbox((0, 0), text, font=font, anchor="lt")[3] + 11


def mascot(mood):
    """Build a reusable 2× original sprite with textured rind and expressive poses."""
    im = Image.new("RGBA", (662, 610))
    d = ImageDraw.Draw(im)
    border = "#372722"
    skin, tip = "#ffc847", "#ffe787"
    if mood == "shock":
        arms = [[(143,317),(100,305),(77,234)],[(528,304),(568,289),(583,217)]]
    elif mood == "spa":
        arms = [[(170,384),(102,402),(70,386)],[(500,384),(575,407),(611,389)]]
    else:
        arms = [[(156,357),(103,374),(81,339)],[(515,338),(569,319),(584,259)]]
    for points in arms:
        d.line(points, fill=border, width=34, joint="curve")
        d.line(points, fill=skin, width=21, joint="curve")
        x,y = points[-1]
        d.ellipse((x-22,y-33,x+21,y+15), fill=tip, outline=border, width=8)
    center_x, center_y = 331, 327
    body = []
    for i in range(160):
        a = i * math.tau / 160
        bump = 1 + .025*math.cos(9*a) + .012*math.sin(17*a)
        body.append((center_x+205*bump*math.cos(a), center_y+180*bump*math.sin(a)))
    d.polygon(body, fill=skin)
    ring = Image.new("L", im.size)
    ImageDraw.Draw(ring).polygon(body, fill=255)
    tone = Image.new("RGBA", im.size)
    shade = ImageDraw.Draw(tone)
    shade.ellipse((123,98,543,527), fill="#e99630")
    shade.ellipse((105,77,517,466), fill="#ffc445")
    shade.ellipse((137,133,397,308), fill="#ffd861")
    shade.ellipse((170,165,306,220), fill="#ffe78b")
    im.paste(tone.filter(ImageFilter.GaussianBlur(24)), mask=ring)
    d.line(body+body[:1], fill=border, width=11, joint="curve")
    rng = random.Random(54)
    for _ in range(113):
        x, y = rng.uniform(153,514), rng.uniform(165,490)
        if ring.getpixel((int(x), int(y))) and (y < 239 or y > 434 or x < 213 or x > 463):
            r = rng.uniform(2, 5)
            d.ellipse((x-r,y-r,x+r,y+r), fill="#dc9b37")
            d.arc((x-r,y-r-2,x+r,y+r-2), 180, 320, fill="#ffe380", width=2)
    d.line((334,161,353,108), fill=border, width=16)
    d.polygon([(348,142),(369,99),(427,78),(484,87),(458,125),(408,147)],
              fill="#84ad55", outline=border, width=8)
    d.line([(358,135),(409,111),(456,96)], fill="#47693a", width=5)
    for x in (246, 415):
        if mood == "spa":
            d.arc((x-34,286,x+34,334), 194, 347, fill=border, width=12)
        else:
            top = 253 if mood == "shock" else 273
            d.ellipse((x-31,top,x+31,343), fill=WHITE, outline=border, width=7)
            d.ellipse((x-5,top+20,x+26,337), fill=border)
            d.ellipse((x+1,top+23,x+13,top+37), fill=WHITE)
            d.arc((x-31,top-36,x+30,top-5), 195, 346, fill=border, width=8)
    for x in (210,455):
        d.ellipse((x-30,349,x+30,373), fill="#ec8353")
    if mood == "shock":
        d.ellipse((302,342,364,423), fill=border)
        d.ellipse((316,396,350,415), fill="#f48f78")
    else:
        d.pieslice((279,314,383,409), 0, 180, fill=border)
        d.ellipse((313,389,354,404), fill="#f48f78")
    if mood == "spa":
        d.rounded_rectangle((236,112,432,204), 24, fill="#e7f6ef", outline=border, width=9)
        d.rounded_rectangle((247,119,446,170), 18, fill="#fff8e9", outline=border, width=7)
        d.arc((261,134,430,194), 4, 167, fill="#b1c8c1", width=5)
    return im


SPRITES = {mood: mascot(mood) for mood in ("shock", "happy", "spa", "proud")}


def steam(draw, t, x, y, count=3, colour=WHITE):
    for i in range(count):
        life = (t * .55 + i / count) % 1
        px = x + i * 47 - 50
        py = y - life * 110
        curve = [(px + math.sin(j*.23+t*1.3+i)*15, py-j*4.0) for j in range(20)]
        draw.line(curve, fill=colour, width=max(2, round(7*math.sin(math.pi*life))))


def bubble(draw, x, y, label, fill=GOLD, size=38):
    font = face(size)
    width = font.getlength(label) + 64
    draw.rounded_rectangle((x, y, x+width, y+72), 31, fill=fill, outline=INK, width=5)
    outlined(draw, (x+width/2,y+35), label, font, INK, 0, "mm")


def sprite_on(im, mood, t, x, y, width):
    scale = 1 + .025*math.sin(t*3.4)
    width = int(width * scale)
    height = round(width * 610/662)
    sprite = SPRITES[mood].resize((width,height), Image.Resampling.LANCZOS)
    sprite = sprite.rotate(6*math.sin(t*3.2), Image.Resampling.BICUBIC)
    im.paste(sprite, (round(x-width/2), round(y-height/2+12*math.sin(t*4.1))), sprite)


def action(im, scene, effect, t, progress):
    draw = ImageDraw.Draw(im)
    if effect in ("shock", "spa"):
        x = 504
        y = 949 if scene != 6 else 926
        for i in range(2):
            width = 380 + 85*((t*.82+i*.53) % 1)
            draw.arc((x-width/2, y+98-i*11, x+width/2, y+178+i*4), 6, 173,
                     fill=MINT if i == 0 else WHITE, width=4)
        steam(draw, t, 755, 987, colour=MINT)
        sprite_on(im, effect, t, x, y, 581 if effect == "spa" else 620)
        if effect == "shock":
            for j in range(3):
                starburst(draw, 730+j*36, 775+j*57, 16+5*math.sin(t*5+j), GOLD)
        elif scene == 5:
            for j in range(5):
                star(draw, 370+j*64, 685+8*math.sin(t*6+j), 23, GOLD)
    elif effect == "happy":
        sprite_on(im, "happy", t, 383, 1023, 532)
        starburst(draw, 604, 898, 24+4*math.sin(t*4), GOLD)
    elif effect == "proud":
        sprite_on(im, "proud", t, 725, 1043, 325)
    elif effect == "snow":
        for i in range(24):
            x = 430 + (i*43)%291 + 4*math.sin(i+t)
            y = 790 + (i*67+t*(23+i%4*6))%218
            radius = 1+i%3
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=WHITE)
    elif effect in ("oils", "aroma"):
        sprite_on(im, "proud", t, 759, 1027, 284)
        if effect == "aroma":
            steam(draw, t, 458, 995, colour=GOLD)
        bubble(draw, 82, 1120, "PEEL OILS" if effect == "oils" else "CITRUS SCENT",
               MINT if effect == "oils" else GOLD, 34)
    elif effect == "splash" and progress < .65:
        blow = 1 + 2.6 * progress
        for side in (-1, 1):
            for i in range(6):
                x = 518 + side * (95+i*24)*blow
                y = 990 - (55+(i%4)*32)*blow
                if 50 < x < 1010:
                    starburst(draw, x, y, (8+i%3*3)*(1-progress), MINT)
    if scene == 6 and t >= 50.53:
        bubble(draw, 82, 1203, "Would you try a yuzu bath?", GOLD, 42)


@functools.lru_cache(maxsize=None)
def caption_font(items):
    return fit(" ".join(items), 72, 840)


def subtitles(im, t):
    i = bisect.bisect_right(CUE_STARTS, t)-1
    if i < 0:
        return
    start,end,words,word_starts = CUES[i]
    if t >= end:
        return
    active = bisect.bisect_right(word_starts, t)-1
    font = caption_font(words)
    x = 500-font.getlength(" ".join(words))/2
    y = 1432 + 8*(1-ease((t-start)/.12))
    d = ImageDraw.Draw(im)
    for n, word in enumerate(words):
        outlined(d, (x,y), word, font, GOLD if n == active else WHITE, 8, "ls")
        x += font.getlength(word+" ")


def render(n, total, with_subtitles=True):
    t = n/FPS
    shot = bisect.bisect_right(STARTS,n)-1
    scene, _, path, focus, a, b, effect = SHOTS[shot]
    end = STARTS[shot+1] if shot+1 < len(STARTS) else total
    progress = (n-STARTS[shot])/max(1,end-STARTS[shot]-1)
    im = crop(path, focus, a+(b-a)*ease(progress), progress)
    im.paste(FILL, mask=MATTE)
    action(im, scene, effect, t, progress)
    headlines(im, scene, t)
    if with_subtitles:
        subtitles(im,t)
    return im


def voice_duration():
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(SHORT/"voice.m4a"),
    ], text=True))


def encode(total):
    picture = WORK/"picture.mp4"
    with subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-vf", "scale=out_color_matrix=bt709",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        str(picture),
    ], stdin=subprocess.PIPE) as ffmpeg:
        try:
            for n in range(total):
                ffmpeg.stdin.write(render(n,total).tobytes())
                if n%300 == 0:
                    print(f"{n}/{total}", flush=True)
        finally:
            ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Could not encode picture stream")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(picture), "-i", str(SHORT/"voice.m4a"),
        "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart",
        str(SHORT/"short.mp4"),
    ], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", nargs="+", type=float)
    args = parser.parse_args()
    total = round((voice_duration()+.50)*FPS)
    if args.preview:
        for t in args.preview:
            render(min(total-1,frame_at(t)),total).save(WORK/f"preview-{t:05.2f}.jpg",quality=91)
    else:
        render(frame_at(2),total,with_subtitles=False).save(SHORT/"cover.png")
        encode(total)

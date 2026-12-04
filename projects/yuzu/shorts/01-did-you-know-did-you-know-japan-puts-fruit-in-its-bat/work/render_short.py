import json
import math
import os
import subprocess
import sys
import time
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
SHORT_DIR = r"D:\Vibes\MMO\YT\vidgen\projects\yuzu\shorts\01-did-you-know-did-you-know-japan-puts-fruit-in-its-bat"
WORK_DIR = os.path.join(SHORT_DIR, "work")
IMGS_DIR = os.path.join(WORK_DIR, "imgs")
PICS_DIR = r"D:\Vibes\MMO\YT\vidgen\projects\yuzu\pics"
VOICE_PATH = os.path.join(SHORT_DIR, "voice.m4a")
TIMINGS_PATH = os.path.join(SHORT_DIR, "timings.json")
MUSIC_PATH = r"D:\Vibes\MMO\YT\vidgen\music\Ambient\Heartwarming.mp3"

OUT_VIDEO = os.path.join(SHORT_DIR, "short.mp4")
OUT_COVER = os.path.join(SHORT_DIR, "cover.png")

W, H = 1080, 1920
FPS = 30
DURATION = 53.80  # ~0.55s after voice.m4a (53.255s), exact target 53.8s
TOTAL_FRAMES = int(round(DURATION * FPS))  # 1614 frames

FONT_HEAD = r"C:\Windows\Fonts\SourceSansPro-Black.ttf"
FONT_SUB = r"C:\Windows\Fonts\Rubik-Bold.ttf"
FONT_PILL = r"C:\Windows\Fonts\SourceSansPro-Bold.ttf"

YUZU_GOLD = (255, 216, 59, 255)       # #FFD83B
SUB_GOLD = (255, 224, 102, 255)       # #FFE066
WHITE = (255, 255, 255, 255)
DARK_STROKE = (14, 11, 8, 255)
SHADOW_COL = (0, 0, 0, 175)
PILL_BG = (20, 16, 12, 200)
PILL_RED = (226, 74, 62, 255)
PILL_GREEN = (255, 216, 59, 255)

# Safe zone bounds (15% top = 288, 20% bottom = 1536)
SAFE_TOP = 288
SAFE_BOTTOM = 1536

# ---------------------------------------------------------------------------
# Shot Timeline (16 fast cuts synced to timings.json & voice pauses)
# Each entry: (start, end, img_path, crop_mode, kb_params, trans_type, trans_dur)
# kb_params: (z0, z1, px0, py0, px1, py1)  -- px,py in [-1, 1] fraction of slack
# ---------------------------------------------------------------------------
def img_work(name):
    return os.path.join(IMGS_DIR, name)

SHOTS = [
    # Scene 1: 0.00 - 6.70s (voice 0.25-6.40)
    (0.00, 3.55, img_work("s01a_bathtub_hook.jpg"),  "center", (1.00, 1.13,  0.0,  0.15,  0.0, -0.10), "none", 0.00),
    (3.55, 6.70, img_work("s01b_bathtub_wide.jpg"),  "center", (1.14, 1.02, -0.15,  0.20,  0.10, -0.15), "fade", 0.14),

    # Scene 2: 6.70 - 15.00s (voice 6.70-14.70)
    (6.70, 9.95, img_work("s02a_market_basket.jpg"), "center", (1.00, 1.12, -0.10,  0.10,  0.15, -0.10), "fade", 0.22),
    (9.95, 12.45, os.path.join(PICS_DIR, "p06_s01_2.jpg"), "pagoda_yuzu", (1.00, 1.13, 0.0, 0.20, 0.0, -0.15), "fade", 0.14),
    (12.45, 15.00, img_work("s02c_scratch_peel.jpg"), "center", (1.02, 1.15,  0.0,  0.10,  0.0, -0.12), "fade", 0.12),

    # Scene 3: 15.00 - 21.62s (voice 15.00-21.32)
    (15.00, 18.45, img_work("s03a_winter_home.jpg"), "center", (1.00, 1.11,  0.0, -0.25,  0.0,  0.20), "fade", 0.26),
    (18.45, 21.62, img_work("s03b_placing_yuzu.jpg"), "center", (1.02, 1.13, -0.20,  0.0,  0.20,  0.10), "fade", 0.16),

    # Scene 4: 21.62 - 29.00s (voice 21.62-28.70)
    (21.62, 25.15, img_work("s04a_floating_whole.jpg"), "center", (1.00, 1.12, -0.20,  0.05,  0.20, -0.05), "fade", 0.22),
    (25.15, 29.00, img_work("s04b_drop_splash.jpg"),   "center", (1.16, 1.03,  0.0, -0.10,  0.0,  0.10), "fade", 0.10),

    # Scene 5: 29.00 - 36.94s (voice 29.00-36.64)
    (29.00, 33.45, img_work("s05a_steam_aroma.jpg"),   "center", (1.00, 1.12,  0.0,  0.35,  0.0,  0.15), "fade", 0.28),
    (33.45, 36.94, img_work("s05b_peaceful_onsen.jpg"), "center", (1.00, 1.11,  0.0,  0.25,  0.0, -0.15), "fade", 0.26),

    # Scene 6: 36.94 - 44.70s (voice 36.94-44.40)
    (36.94, 41.30, img_work("s06a_peel_macro.jpg"),    "center", (1.00, 1.14,  0.0,  0.12,  0.0, -0.12), "fade", 0.22),
    (41.30, 44.70, img_work("s06b_grating_zest.jpg"),  "center", (1.02, 1.14,  0.10, -0.10, -0.10,  0.15), "fade", 0.12),

    # Scene 7: 44.70 - 53.80s (voice 44.70-52.55)
    (44.70, 46.05, img_work("s01a_bathtub_hook.jpg"),  "center", (1.05, 1.15,  0.0,  0.0,  0.0,  0.0), "fade", 0.20),
    (46.05, 50.30, img_work("s07b_chef_seafood.jpg"),  "center", (1.00, 1.12,  0.0, -0.12,  0.0,  0.15), "wipe_left", 0.28),
    (50.30, 53.80, img_work("s07c_hero_finale.jpg"),   "center", (1.00, 1.09,  0.0,  0.12,  0.0, -0.08), "fade", 0.28),
]

# ---------------------------------------------------------------------------
# Scene Headlines (exact on-screen text from script.md, synced to timings.json)
# Each entry: (scene_id, start, end, eyebrow, lines_spec)
# lines_spec: list of (text, font_size, highlight_words_set)
# ---------------------------------------------------------------------------
SCENES_HEAD = [
    (1, 0.00,  6.70, "DID YOU KNOW?", [
        ("FRUIT...", 78, set()),
        ("IN YOUR BATHTUB?!", 80, {"BATHTUB?!"}),
    ]),
    (2, 6.70, 15.00, "JAPANESE CITRUS", [
        ("MEET THE FRUIT:", 68, set()),
        ("YUZU", 108, {"YUZU"}),
    ]),
    (3, 15.00, 21.62, "JAPAN • YUZU-YU", [
        ("A WINTER SOLSTICE", 74, {"WINTER", "SOLSTICE"}),
        ("TRADITION", 84, set()),
    ]),
    (4, 21.62, 29.00, "HOW IT WORKS", [
        ("WHOLE FRUITS.", 80, {"WHOLE", "FRUITS."}),
        ("HOT BATHWATER.", 78, set()),
    ]),
    (5, 29.00, 36.94, "AROMATIC STEAM", [
        ("YOUR BATH BECOMES", 72, set()),
        ("A CITRUS SPA", 86, {"CITRUS", "SPA"}),
    ]),
    (6, 36.94, 44.70, "THE TWIST", [
        ("THE SECRET IS", 74, set()),
        ("IN THE PEEL!", 88, {"PEEL!"}),
    ]),
    (7, 44.70, 53.80, "WATCH THE FULL VIDEO", [
        ("THE FULL STORY IS", 74, {"FULL", "STORY"}),
        ("ON THE CHANNEL", 76, set()),
    ]),
]

# Rhythmic beat callout pills inside Scene 4
BEAT_PILLS = [
    # (start, end, text, icon_type, accent_color)
    (25.15, 26.42, "NO SQUEEZING", "x", PILL_RED),
    (26.42, 27.38, "NO PEELING", "x", PILL_RED),
    (27.38, 28.95, "JUST DROP THEM IN!", "check", YUZU_GOLD),
]

# ---------------------------------------------------------------------------
# Subtitles (verbatim voice lines from timings.json, aligned to waveform pauses)
# Each entry: (scene_id, start, end, text, highlight_words)
# ---------------------------------------------------------------------------
SUBTITLES = [
    # Scene 1 (0.25-6.40)
    (1,  0.25,  2.18, "What if I told you that in Japan,", {"Japan,"}),
    (1,  2.18,  4.25, "people put fruit in their bathtubs?", {"fruit", "bathtubs?"}),
    (1,  4.25,  6.45, "And not just for decoration.", {"decoration."}),

    # Scene 2 (6.70-14.70)
    (2,  6.70,  7.95, "Meet yuzu.", {"yuzu."}),
    (2,  7.95, 10.15, "It's a small Japanese citrus fruit", {"Japanese", "citrus"}),
    (2, 10.15, 12.45, "with rough, bumpy yellow skin", {"rough,", "bumpy", "yellow"}),
    (2, 12.45, 14.75, "and an incredibly powerful fragrance.", {"powerful", "fragrance."}),

    # Scene 3 (15.00-21.32)
    (3, 15.00, 16.95, "But here's the surprising part.", {"surprising"}),
    (3, 16.95, 18.45, "Every winter solstice,", {"winter", "solstice,"}),
    (3, 18.45, 21.38, "there's a Japanese tradition called yuzu-yu.", {"yuzu-yu."}),

    # Scene 4 (21.62-28.70)
    (4, 21.62, 23.10, "People float whole yuzu fruits", {"whole", "yuzu"}),
    (4, 23.10, 25.10, "directly in hot bathwater.", {"hot", "bathwater."}),
    (4, 25.10, 26.42, "No squeezing.", {"No", "squeezing."}),
    (4, 26.42, 27.38, "No peeling.", {"No", "peeling."}),
    (4, 27.38, 28.75, "Just drop them in!", {"drop", "in!"}),

    # Scene 5 (29.00-36.64)
    (5, 29.00, 31.00, "As the fruit sits in the warm water,", {"warm", "water,"}),
    (5, 31.00, 33.48, "its citrus fragrance fills the air.", {"citrus", "fragrance"}),
    (5, 33.48, 35.10, "Imagine taking a bath", {"bath"}),
    (5, 35.10, 36.68, "surrounded by that smell.", {"smell."}),

    # Scene 6 (36.94-44.40)
    (6, 36.94, 38.22, "And here's the twist:", {"twist:"}),
    (6, 38.22, 41.30, "yuzu's most impressive feature isn't its juice.", {"isn't", "juice."}),
    (6, 41.30, 44.45, "It's the incredibly fragrant oils in its peel.", {"fragrant", "oils", "peel."}),

    # Scene 7 (44.70-52.55)
    (7, 44.70, 45.70, "From winter baths", {"winter", "baths"}),
    (7, 45.70, 47.80, "to world-famous restaurant kitchens,", {"restaurant", "kitchens,"}),
    (7, 47.80, 50.32, "this little citrus has quite a story.", {"story."}),
    (7, 50.32, 52.70, "The full story is on the channel.", {"full", "story", "channel."}),
]

# Verify 100% verbatim match against timings.json
with open(TIMINGS_PATH, "r", encoding="utf-8") as f:
    TIMINGS = json.load(f)
for sc in TIMINGS:
    sid = sc["scene"]
    joined = " ".join(txt for s, _, _, txt, _ in SUBTITLES if s == sid)
    assert joined == sc["voice"], f"Subtitle mismatch in scene {sid}:\n  GOT: {joined}\n  EXP: {sc['voice']}"
print("Verified: All 7 scene subtitles match timings.json 100% verbatim!")


# ---------------------------------------------------------------------------
# Easing Helpers
# ---------------------------------------------------------------------------
def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3

def ease_in_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 4*x*x*x if x < 0.5 else 1 - ((-2*x + 2) ** 3) / 2

def ease_out_back(x, s=1.55):
    x = max(0.0, min(1.0, x))
    return 1.0 + (s + 1.0) * ((x - 1.0) ** 3) + s * ((x - 1.0) ** 2)


# ---------------------------------------------------------------------------
# Image Preparation & Ken Burns Sampling
# ---------------------------------------------------------------------------
WORK_SCALE = 1.22
WORK_W = int(round(W * WORK_SCALE))  # 1318
WORK_H = int(round(H * WORK_SCALE))  # 2342

def load_prepared_image(path, crop_mode):
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    target_ar = W / H  # 0.5625

    if crop_mode == "pagoda_yuzu":
        # p06_s01_2.jpg is 1023x769; center-right x=335..768 captures pagoda + bright golden yuzu
        crop_h = ih
        crop_w = int(round(crop_h * target_ar))
        cx = int(round(iw * 0.545))
        x0 = max(0, min(iw - crop_w, cx - crop_w // 2))
        im = im.crop((x0, 0, x0 + crop_w, ih))
        # Subtle warm grade + contrast so real photo harmonizes smoothly with our golden palette
        im = ImageEnhance.Contrast(im).enhance(1.10)
        im = ImageEnhance.Color(im).enhance(1.12)
        arr = np.asarray(im, dtype=np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.05, 0, 255)
        arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.92, 0, 255)
        im = Image.fromarray(arr.astype(np.uint8), "RGB")
    else:
        cur_ar = iw / ih
        if cur_ar > target_ar:
            new_w = int(round(ih * target_ar))
            x0 = (iw - new_w) // 2
            im = im.crop((x0, 0, x0 + new_w, ih))
        else:
            new_h = int(round(iw / target_ar))
            y0 = (ih - new_h) // 2
            im = im.crop((0, y0, iw, y0 + new_h))

    im = im.resize((WORK_W, WORK_H), Image.Resampling.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=55, threshold=3))
    return im


def sample_ken_burns(base_im, progress, kb_params, shake_x=0.0, shake_y=0.0):
    z0, z1, px0, py0, px1, py1 = kb_params
    p = max(0.0, min(1.0, progress))
    # Gentle smooth motion curve (blend of linear + ease for constant cinematic drift)
    pe = 0.72 * p + 0.28 * ease_in_out_cubic(p)
    zoom = z0 + (z1 - z0) * pe
    px = px0 + (px1 - px0) * pe
    py = py0 + (py1 - py0) * pe

    # Source crop dimensions inside WORK_W x WORK_H
    crop_w = WORK_W / zoom
    crop_h = WORK_H / zoom
    slack_x = (WORK_W - crop_w) * 0.5
    slack_y = (WORK_H - crop_h) * 0.5

    x0 = slack_x + px * slack_x + shake_x
    y0 = slack_y + py * slack_y + shake_y
    x0 = max(0.0, min(WORK_W - crop_w, x0))
    y0 = max(0.0, min(WORK_H - crop_h, y0))

    sx = crop_w / W
    sy = crop_h / H
    return base_im.transform(
        (W, H),
        Image.Transform.AFFINE,
        (sx, 0.0, x0, 0.0, sy, y0),
        resample=Image.Resampling.BILINEAR,
    )


# ---------------------------------------------------------------------------
# Pre-baked Cinema Vignette & Ambient Golden Steam Motes
# ---------------------------------------------------------------------------
def build_vignette_rgba():
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    # Top smooth dark gradient (0..0.34 -> alpha 155..0)
    top = np.clip((0.34 - y) / 0.34, 0.0, 1.0) ** 1.55 * 165.0
    # Bottom smooth dark gradient (0.62..1.0 -> alpha 0..195)
    bot = np.clip((y - 0.62) / 0.38, 0.0, 1.0) ** 1.45 * 195.0
    alpha = np.clip(top + bot, 0.0, 215.0).astype(np.uint8)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, 0] = 10
    rgba[:, :, 1] = 8
    rgba[:, :, 2] = 6
    rgba[:, :, 3] = np.repeat(alpha, W, axis=1)
    return Image.fromarray(rgba, "RGBA")


def build_mote_sprite(radius, alpha_max):
    sz = radius * 4 + 2
    yy, xx = np.mgrid[-sz//2:sz//2, -sz//2:sz//2].astype(np.float32)
    r = np.sqrt(xx*xx + yy*yy) / (radius * 1.6)
    a = np.clip(1.0 - r*r, 0.0, 1.0) ** 2.2 * alpha_max
    rgba = np.zeros((sz, sz, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = 232
    rgba[:, :, 2] = 155
    rgba[:, :, 3] = a.astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


rng = np.random.default_rng(42)
MOTE_SPRITES = [build_mote_sprite(r, a) for r, a in [(10, 42), (16, 32), (24, 24)]]
MOTES = []
for i in range(18):
    MOTES.append({
        "x0": float(rng.uniform(70, W - 70)),
        "y0": float(rng.uniform(0, H)),
        "vy": float(rng.uniform(22, 52)),
        "amp": float(rng.uniform(14, 38)),
        "freq": float(rng.uniform(0.35, 0.85)),
        "phase": float(rng.uniform(0, math.tau)),
        "sprite": MOTE_SPRITES[i % len(MOTE_SPRITES)],
    })


# ---------------------------------------------------------------------------
# Typography Helpers (Centered Multi-Color Word Rendering with Stroke + Shadow)
# ---------------------------------------------------------------------------
def measure_word(draw, word, font):
    bbox = draw.textbbox((0, 0), word, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def draw_rich_line(layer_img, text, y_top, font, highlight_words, default_col, hi_col,
                   stroke_w=8, shadow_offset=(0, 6), max_center_x=W // 2):
    draw = ImageDraw.Draw(layer_img)
    words = text.split(" ")
    space_w = draw.textlength(" ", font=font)
    word_widths = [draw.textlength(w, font=font) for w in words]
    total_w = sum(word_widths) + space_w * max(0, len(words) - 1)
    x = max_center_x - total_w / 2.0

    # First pass: soft drop shadow on separate layer
    sh_layer = Image.new("RGBA", layer_img.size, (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    cx = x
    for w, ww in zip(words, word_widths):
        sh_draw.text(
            (cx + shadow_offset[0], y_top + shadow_offset[1]),
            w, font=font, fill=SHADOW_COL,
            stroke_width=stroke_w + 2, stroke_fill=SHADOW_COL,
        )
        cx += ww + space_w
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=6))
    layer_img.alpha_composite(sh_layer)

    # Second pass: crisp outlined text
    draw = ImageDraw.Draw(layer_img)
    cx = x
    for w, ww in zip(words, word_widths):
        clean_w = w.strip()
        col = hi_col if (clean_w in highlight_words or clean_w.upper() in highlight_words) else default_col
        draw.text(
            (cx, y_top),
            w, font=font, fill=col,
            stroke_width=stroke_w, stroke_fill=DARK_STROKE,
        )
        cx += ww + space_w

    bbox = draw.textbbox((x, y_top), text, font=font, stroke_width=stroke_w)
    return bbox


def build_headline_sprite(eyebrow, lines_spec):
    # Render onto full W x H transparent canvas, then keep tight bbox + anchor
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # 1. Sleek eyebrow pill starting safely below SAFE_TOP (288px)
    y_cur = 304
    pill_font = ImageFont.truetype(FONT_PILL, 30)
    ew = draw.textlength(eyebrow, font=pill_font)
    px_pad, py_pad = 26, 9
    pill_h = 44
    rx0 = int(W // 2 - ew / 2 - px_pad)
    rx1 = int(W // 2 + ew / 2 + px_pad)
    ry0 = y_cur
    ry1 = y_cur + pill_h

    # Subtle pill shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((rx0, ry0 + 4, rx1, ry1 + 4), radius=22, fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=5))
    canvas.alpha_composite(sh)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((rx0, ry0, rx1, ry1), radius=22, fill=(255, 216, 59, 240))
    tb = draw.textbbox((0, 0), eyebrow, font=pill_font)
    th = tb[3] - tb[1]
    draw.text((W // 2 - ew / 2, ry0 + (pill_h - th) / 2 - tb[1] - 1), eyebrow, font=pill_font, fill=(22, 16, 8, 255))

    y_cur = ry1 + 16
    min_x, max_x = rx0, rx1
    for line_text, fsize, hi_set in lines_spec:
        fnt = ImageFont.truetype(FONT_HEAD, fsize)
        # Ensure it fits within 860px max width
        while draw.textlength(line_text, font=fnt) > 860 and fsize > 48:
            fsize -= 4
            fnt = ImageFont.truetype(FONT_HEAD, fsize)
        bb = draw_rich_line(canvas, line_text, y_cur, fnt, hi_set, WHITE, YUZU_GOLD, stroke_w=8, shadow_offset=(0, 7))
        min_x = min(min_x, bb[0])
        max_x = max(max_x, bb[2])
        y_cur = bb[3] + 10

    bbox = canvas.getbbox()
    # Pad bbox slightly so blur isn't clipped
    pad = 8
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(W, bbox[2] + pad)
    y1 = min(H, bbox[3] + pad)
    sprite = canvas.crop((x0, y0, x1, y1))
    print(f"  Headline '{eyebrow}' bbox=({x0}, {y0}, {x1}, {y1}) [safe_top={SAFE_TOP}]")
    assert y0 >= SAFE_TOP - 6, f"Headline too high: y0={y0}"
    return sprite, (x0, y0)


def build_beat_pill_sprite(text, icon_type, accent_col, y_center=598):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    fnt = ImageFont.truetype(FONT_HEAD, 38)
    tw = draw.textlength(text, font=fnt)
    icon_d = 38
    gap = 16
    pad_x = 30
    pill_h = 68
    total_w = int(pad_x * 2 + icon_d + gap + tw)
    x0 = (W - total_w) // 2
    y0 = y_center - pill_h // 2
    x1 = x0 + total_w
    y1 = y0 + pill_h

    # Shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 6, x1, y1 + 6), radius=34, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=7))
    canvas.alpha_composite(sh)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=34, fill=(18, 14, 10, 220), outline=accent_col, width=4)

    # Drawn vector icon inside circle (no emoji/font-glyph issues!)
    icx = x0 + pad_x + icon_d // 2
    icy = y_center
    r = icon_d // 2
    draw.ellipse((icx - r, icy - r, icx + r, icy + r), fill=accent_col)
    if icon_type == "x":
        d = 9
        draw.line((icx - d, icy - d, icx + d, icy + d), fill=WHITE, width=5)
        draw.line((icx - d, icy + d, icx + d, icy - d), fill=WHITE, width=5)
    elif icon_type == "check":
        pts = [(icx - 10, icy + 1), (icx - 3, icy + 9), (icx + 11, icy - 8)]
        draw.line(pts, fill=(20, 14, 6, 255), width=5, joint="curve")
    elif icon_type == "play":
        pts = [(icx - 6, icy - 9), (icx - 6, icy + 9), (icx + 10, icy)]
        draw.polygon(pts, fill=(20, 14, 6, 255))

    tb = draw.textbbox((0, 0), text, font=fnt)
    th = tb[3] - tb[1]
    tx = x0 + pad_x + icon_d + gap
    ty = y_center - th / 2 - tb[1] - 1
    draw.text((tx, ty), text, font=fnt, fill=WHITE)

    bb = canvas.getbbox()
    pad = 6
    bx0, by0, bx1, by1 = max(0, bb[0]-pad), max(0, bb[1]-pad), min(W, bb[2]+pad), min(H, bb[3]+pad)
    return canvas.crop((bx0, by0, bx1, by1)), (bx0, by0)


def wrap_subtitle_lines(text, font, max_w=820):
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    words = text.split(" ")
    if tmp.textlength(text, font=font) <= max_w:
        return [text]
    # Balance into 2 clean lines of nearly equal width
    best_split = None
    best_diff = 1e9
    for i in range(1, len(words)):
        l1 = " ".join(words[:i])
        l2 = " ".join(words[i:])
        w1 = tmp.textlength(l1, font=font)
        w2 = tmp.textlength(l2, font=font)
        if w1 <= max_w and w2 <= max_w:
            diff = abs(w1 - w2)
            if diff < best_diff:
                best_diff = diff
                best_split = [l1, l2]
    if best_split:
        return best_split
    # Fallback greedy wrap
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if tmp.textlength(test, font=font) <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def build_subtitle_sprite(text, hi_words, y_center=1405):
    fnt = ImageFont.truetype(FONT_SUB, 54)
    lines = wrap_subtitle_lines(text, fnt, max_w=820)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tmp_draw = ImageDraw.Draw(canvas)

    line_h = 68
    total_text_h = len(lines) * line_h
    y_start = int(y_center - total_text_h / 2)

    # Measure max line width for sleek translucent pill backdrop
    max_lw = max(tmp_draw.textlength(l, font=fnt) for l in lines)
    bx0 = int(W // 2 - max_lw / 2 - 34)
    bx1 = int(W // 2 + max_lw / 2 + 34)
    by0 = y_start - 18
    by1 = y_start + total_text_h + 14

    # Draw soft translucent dark pill behind subtitles for 100% legibility on any frame
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(bg).rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(10, 8, 6, 148))
    canvas.alpha_composite(bg)

    y_cur = y_start
    for line in lines:
        draw_rich_line(canvas, line, y_cur, fnt, hi_words, WHITE, SUB_GOLD, stroke_w=7, shadow_offset=(0, 4))
        y_cur += line_h

    bb = canvas.getbbox()
    pad = 6
    x0, y0, x1, y1 = max(0, bb[0]-pad), max(0, bb[1]-pad), min(W, bb[2]+pad), min(H, bb[3]+pad)
    assert y1 <= SAFE_BOTTOM, f"Subtitle entered bottom 20% zone: y1={y1} > {SAFE_BOTTOM} for '{text}'"
    assert x0 >= 75 and x1 <= W - 75, f"Subtitle too wide: x0={x0}, x1={x1} for '{text}'"
    return canvas.crop((x0, y0, x1, y1)), (x0, y0)


def paste_scaled_sprite(frame_rgba, sprite, anchor_xy, scale=1.0, dy=0.0, alpha=1.0):
    if alpha <= 0.01:
        return
    sp = sprite
    ax, ay = anchor_xy
    sw, sh = sp.size
    cx = ax + sw / 2.0
    cy = ay + sh / 2.0 + dy

    if abs(scale - 1.0) > 0.002:
        nw = max(1, int(round(sw * scale)))
        nh = max(1, int(round(sh * scale)))
        sp = sp.resize((nw, nh), Image.Resampling.BILINEAR)
    else:
        nw, nh = sw, sh

    if alpha < 0.995:
        sp = sp.copy()
        a = sp.getchannel("A")
        a = a.point(lambda v: int(v * alpha))
        sp.putalpha(a)

    px = int(round(cx - nw / 2.0))
    py = int(round(cy - nh / 2.0))
    frame_rgba.alpha_composite(sp, (px, py))


# ---------------------------------------------------------------------------
# Cover Thumbnail Generator (1080x1920)
# ---------------------------------------------------------------------------
def build_cover_png(base_hook_im):
    print("Rendering cover.png ...")
    # Crop centered 1080x1920 slightly zoomed in on the floating golden yuzu
    bg = sample_ken_burns(base_hook_im, 0.35, (1.04, 1.04, 0.0, 0.12, 0.0, 0.12))
    bg = ImageEnhance.Contrast(bg).enhance(1.08)
    bg = ImageEnhance.Color(bg).enhance(1.12)
    frame = bg.convert("RGBA")

    # Strong moody top gradient so giant hook text pops off the screen
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    top = np.clip((0.46 - y) / 0.46, 0.0, 1.0) ** 1.45 * 205.0
    bot = np.clip((y - 0.72) / 0.28, 0.0, 1.0) ** 1.5 * 165.0
    alpha = np.clip(top + bot, 0.0, 220.0).astype(np.uint8)
    vig = np.zeros((H, W, 4), dtype=np.uint8)
    vig[:, :, 0:3] = [10, 8, 6]
    vig[:, :, 3] = np.repeat(alpha, W, axis=1)
    frame.alpha_composite(Image.fromarray(vig, "RGBA"))

    # Eyebrow badge inside safe zone (below 288px)
    draw = ImageDraw.Draw(frame)
    pill_font = ImageFont.truetype(FONT_HEAD, 38)
    eyebrow = "DID YOU KNOW?"
    ew = draw.textlength(eyebrow, font=pill_font)
    rx0, rx1 = int(W//2 - ew/2 - 34), int(W//2 + ew/2 + 34)
    ry0, ry1 = 310, 370
    draw.rounded_rectangle((rx0, ry0, rx1, ry1), radius=30, fill=YUZU_GOLD)
    tb = draw.textbbox((0, 0), eyebrow, font=pill_font)
    draw.text((W//2 - ew/2, ry0 + (60 - (tb[3]-tb[1]))/2 - tb[1] - 1), eyebrow, font=pill_font, fill=(22, 16, 8, 255))

    # Giant 3-line scroll-stopping hook text cleanly above the floating yuzu
    lines = [
        ("FRUIT...", 106, set(), 392),
        ("IN YOUR", 106, set(), 502),
        ("BATHTUB?!", 122, {"BATHTUB?!"}, 612),
    ]
    for txt, sz, hi, yt in lines:
        fnt = ImageFont.truetype(FONT_HEAD, sz)
        draw_rich_line(frame, txt, yt, fnt, hi, WHITE, YUZU_GOLD, stroke_w=11, shadow_offset=(0, 9))

    # Subtle bottom-safe fruit teaser pill above 1536px
    pill_sp, pill_pos = build_beat_pill_sprite("JAPAN'S WINTER CITRUS", "play", YUZU_GOLD, y_center=1445)
    frame.alpha_composite(pill_sp, pill_pos)

    frame.convert("RGB").save(OUT_COVER, "PNG", optimize=True)
    print(f"Saved {OUT_COVER} ({frame.size})")


# ---------------------------------------------------------------------------
# Main Render Pipeline (Pipes raw RGB24 frames directly into ffmpeg + mixes audio)
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("Loading & preparing visual assets...")
    img_cache = {}
    for _, _, path, cmode, _, _, _ in SHOTS:
        key = (path, cmode)
        if key not in img_cache:
            img_cache[key] = load_prepared_image(path, cmode)
            print(f"  Loaded {os.path.basename(path)} ({cmode})")

    # Build cover.png right away using Scene 1A hero hook
    build_cover_png(img_cache[(img_work("s01a_bathtub_hook.jpg"), "center")])

    print("Pre-rendering typography sprites...")
    vignette_rgba = build_vignette_rgba()
    head_sprites = {}
    for sid, s0, s1, eyebrow, lspec in SCENES_HEAD:
        head_sprites[sid] = build_headline_sprite(eyebrow, lspec)

    pill_sprites = []
    for s0, s1, txt, icon, col in BEAT_PILLS:
        sp, pos = build_beat_pill_sprite(txt, icon, col, y_center=624)
        pill_sprites.append((s0, s1, sp, pos))

    sub_sprites = []
    for sid, s0, s1, txt, hi in SUBTITLES:
        sp, pos = build_subtitle_sprite(txt, hi, y_center=1430)
        sub_sprites.append((s0, s1, sp, pos))
    print(f"Prepared {len(head_sprites)} headlines, {len(pill_sprites)} beat pills, {len(sub_sprites)} subtitle sprites.")

    # Audio filter graph:
    # - voice.m4a (mean -24.3 dB) untouched, padded with silence to 53.8s
    # - Heartwarming.mp3 (mean -19.9 dB) trimmed to 53.8s, attenuated by -24.4 dB -> -44.3 dB (-20 dB under voice)
    #   with gentle 0.8s fade-in and 2.0s fade-out ending at 53.8s
    # - mixed with normalize=0 so voice level is 100% preserved!
    audio_fc = (
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={DURATION:.3f}[v];"
        f"[2:a]atrim=0:{DURATION:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
        f"volume=-24.4dB,afade=t=in:st=0:d=0.8,afade=t=out:st={DURATION-2.0:.3f}:d=2.0[m];"
        f"[v][m]amix=inputs=2:duration=first:normalize=0,atrim=0:{DURATION:.3f}[aout]"
    )

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "warning",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-i", VOICE_PATH,
        "-i", MUSIC_PATH,
        "-filter_complex", audio_fc,
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-t", f"{DURATION:.3f}",
        OUT_VIDEO,
    ]

    print(f"Starting ffmpeg encode -> {OUT_VIDEO} ({TOTAL_FRAMES} frames @ {FPS}fps)...")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    try:
        for fidx in range(TOTAL_FRAMES):
            t = fidx / FPS

            # 1. Locate active shot (and previous shot if inside transition window)
            shot_idx = len(SHOTS) - 1
            for i, sh in enumerate(SHOTS):
                if sh[0] <= t < sh[1]:
                    shot_idx = i
                    break

            s0, s1, path, cmode, kb, ttype, tdur = SHOTS[shot_idx]
            dur = max(0.001, s1 - s0)
            prog = (t - s0) / dur

            # Subtle impact micro-bounce at 27.45s ("Just drop them in!" splash beat)
            shake_x = shake_y = 0.0
            if 27.38 <= t <= 27.72:
                dt = t - 27.38
                decay = math.exp(-dt * 11.0)
                shake_y = math.sin(dt * 45.0) * 14.0 * decay

            base_frame = sample_ken_burns(img_cache[(path, cmode)], prog, kb, shake_x, shake_y)

            # Transition from previous shot
            if shot_idx > 0 and tdur > 0.0 and (t - s0) < tdur:
                ps0, ps1, ppath, pcmode, pkb, _, _ = SHOTS[shot_idx - 1]
                pprog = min(1.0, (t - ps0) / max(0.001, ps1 - ps0))
                prev_frame = sample_ken_burns(img_cache[(ppath, pcmode)], pprog, pkb)
                u = (t - s0) / tdur
                if ttype == "fade":
                    alpha_t = ease_in_out_cubic(u)
                    base_frame = Image.blend(prev_frame, base_frame, alpha_t)
                elif ttype == "wipe_left":
                    # Sleek eased horizontal swipe from right to left (bath -> chef kitchen!)
                    ue = ease_in_out_cubic(u)
                    split_x = int(round(W * (1.0 - ue)))
                    comp = prev_frame.copy()
                    if split_x < W:
                        crop_new = base_frame.crop((split_x, 0, W, H))
                        comp.paste(crop_new, (split_x, 0))
                        # Soft golden glow seam line
                        seam = Image.new("RGBA", (18, H), (255, 224, 110, 120))
                        comp_rgba = comp.convert("RGBA")
                        comp_rgba.alpha_composite(seam, (max(0, split_x - 9), 0))
                        comp = comp_rgba.convert("RGB")
                    base_frame = comp

            frame_rgba = base_frame.convert("RGBA")

            # 2. Cinema vignette (top & bottom readability)
            frame_rgba.alpha_composite(vignette_rgba)

            # 3. Delicate drifting warm aroma/steam bokeh motes
            for m in MOTES:
                my = (m["y0"] - t * m["vy"]) % (H + 80) - 40
                mx = m["x0"] + math.sin(t * m["freq"] + m["phase"]) * m["amp"]
                sp = m["sprite"]
                ix = int(mx - sp.width / 2)
                iy = int(my - sp.height / 2)
                if -sp.width < ix < W and -sp.height < iy < H:
                    frame_rgba.alpha_composite(sp, (max(0, ix), max(0, iy)))

            # 4. Scene big bold headline with spring pop-in
            for sid, hs0, hs1, _, _ in SCENES_HEAD:
                if hs0 <= t < hs1:
                    sp, pos = head_sprites[sid]
                    dt = t - hs0
                    if dt < 0.34:
                        u = dt / 0.34
                        sc = 0.86 + 0.14 * ease_out_back(u, 1.35)
                        dy = 26.0 * (1.0 - ease_out_cubic(u))
                        al = min(1.0, dt / 0.16)
                    else:
                        sc, dy, al = 1.0, 0.0, 1.0
                    # Brief gentle fade-out in final 0.12s before next scene (not on last scene)
                    rem = hs1 - t
                    if sid < 7 and rem < 0.12:
                        al *= max(0.0, rem / 0.12)
                    paste_scaled_sprite(frame_rgba, sp, pos, scale=sc, dy=dy, alpha=al)
                    break

            # 5. Beat callout pills (Scene 4 rhythm & Scene 7 CTA)
            for ps0, ps1, sp, pos in pill_sprites:
                if ps0 <= t < ps1:
                    dt = t - ps0
                    if dt < 0.24:
                        u = dt / 0.24
                        sc = 0.78 + 0.22 * ease_out_back(u, 1.7)
                        dy = 16.0 * (1.0 - ease_out_cubic(u))
                        al = min(1.0, dt / 0.10)
                    else:
                        # Subtle pulse on Scene 7 CTA pill
                        if ps0 > 45:
                            sc = 1.0 + 0.025 * math.sin((dt - 0.24) * 4.5)
                        else:
                            sc = 1.0
                        dy, al = 0.0, 1.0
                    rem = ps1 - t
                    if ps1 < DURATION - 0.1 and rem < 0.10:
                        al *= max(0.0, rem / 0.10)
                    paste_scaled_sprite(frame_rgba, sp, pos, scale=sc, dy=dy, alpha=al)

            # 6. Burned-in subtitles synced to timings.json & speech pauses
            for ss0, ss1, sp, pos in sub_sprites:
                if ss0 <= t < ss1:
                    dt = t - ss0
                    if dt < 0.12:
                        u = dt / 0.12
                        sc = 0.91 + 0.09 * ease_out_back(u, 1.2)
                        al = min(1.0, dt / 0.07)
                    else:
                        sc, al = 1.0, 1.0
                    paste_scaled_sprite(frame_rgba, sp, pos, scale=sc, dy=0.0, alpha=al)
                    break

            proc.stdin.write(frame_rgba.convert("RGB").tobytes())

            if (fidx + 1) % 300 == 0 or fidx == TOTAL_FRAMES - 1:
                elapsed = time.time() - t0
                print(f"  Rendered {fidx+1}/{TOTAL_FRAMES} frames ({(fidx+1)/TOTAL_FRAMES*100:.0f}%) in {elapsed:.1f}s")
    finally:
        proc.stdin.close()
        ret = proc.wait()

    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"SUCCESS! Rendered {OUT_VIDEO} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

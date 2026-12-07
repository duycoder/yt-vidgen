import bisect
import functools
import json
import math
import os
import random
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

# Directories
SCRIPT_DIR = Path(__file__).resolve().parent
SHORT_DIR = Path(
    r"D:\MMO\social tools\yt-vidgen\projects\yuzu\shorts\03-did-you-know-did-you-know-japan-has-a-condiment-with-"
)
PROJECT_DIR = SHORT_DIR.parents[1]
ASSETS_DIR = PROJECT_DIR / "edit_codex" / "assets"
MUSIC_FILE = Path(r"D:\MMO\social tools\yt-vidgen\music\Ambient\Heartwarming.mp3")
ARTIFACT_DIR = Path(
    r"C:\Users\NguyenDuy\.gemini\antigravity\brain\8986c3e8-eadf-4131-917c-3c3890063211"
)
OUT_DIR = Path(os.environ.get("RENDER_OUT_DIR", str(SCRIPT_DIR)))
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONTS = Path(r"C:\Windows\Fonts")

W, H, FPS = 1080, 1920, 30
# voice.m4a duration = 58.823s; end ~0.48s after voice -> 59.30s = 1779 frames
FRAMES = 1779
DURATION = FRAMES / FPS

# Palette: Yuzu Green & Gold editorial dark palette
GOLD = "#ffd83b"
LIME = "#9ce655"
CORAL = "#ff5a45"
IVORY = "#fffaf0"
INK = "#111c14"
DARK_BG = "#0c140e"

# Locate images (prefer local work/imgs if copied there, fallback to artifact dir)
LOCAL_IMGS = SHORT_DIR / "work" / "imgs"


def find_gen(prefix: str, artifact_name: str) -> Path:
    p_local = LOCAL_IMGS / f"{prefix}.jpg"
    if p_local.exists():
        return p_local
    return ARTIFACT_DIR / artifact_name


PIC = {
    "s01a": find_gen("s01a_kosho_bowl", "s01a_kosho_bowl_1796391843408.jpg"),
    "s01b": find_gen("s01b_kosho_spoon", "s01b_kosho_spoon_1796391852994.jpg"),
    "s02a": find_gen("s02a_yuzu_and_jar", "s02a_yuzu_and_jar_1796391862629.jpg"),
    "green_real": ASSETS_DIR / "green.jpg",
    "s03a": find_gen("s03a_grating_peel", "s03a_grating_peel_1796391843460.jpg"),
    "s03b": find_gen("s03b_halved_green_yuzu", "s03b_halved_green_yuzu_1796391854194.jpg"),
    "s03c": find_gen("s03c_peel_aroma_mist", "s03c_peel_aroma_mist_1796391864385.jpg"),
    "s04a": find_gen("s04a_grated_zest", "s04a_grated_zest_1796391842242.jpg"),
    "s04b": find_gen("s04b_slicing_chillies", "s04b_slicing_chillies_1796391910937.jpg"),
    "s04c": find_gen("s04c_sprinkling_salt", "s04c_sprinkling_salt_1796391894078.jpg"),
    "s05a": find_gen("s05a_mortar_pestle", "s05a_mortar_pestle_1796391844861.jpg"),
    "kosho_real": ASSETS_DIR / "kosho.jpg",
    "s06a": find_gen("s06a_yakitori_kosho", "s06a_yakitori_kosho_1796391855706.jpg"),
    "s06b": find_gen("s06b_grilled_fish", "s06b_grilled_fish_1796391865284.jpg"),
    "noodles_real": ASSETS_DIR / "yuzu_dish.jpg",
    "s06d": find_gen("s06d_steaming_hotpot", "s06d_steaming_hotpot_1796391844664.jpg"),
    "s07a": find_gen("s07a_spoon_and_yuzu", "s07a_spoon_and_yuzu_1796391854985.jpg"),
    "s07b": find_gen("s07b_restaurant_dish", "s07b_restaurant_dish_1796391865725.jpg"),
}

TIMINGS = json.loads((SHORT_DIR / "timings.json").read_text(encoding="utf-8-sig"))


def frame_at(seconds: float) -> int:
    return math.ceil(seconds * FPS - 1e-7)


SCENES = [0] + [frame_at(scene["start"]) for scene in TIMINGS[1:]]

# Scene headlines (exact wording from script.md)
# (eyebrow, lines, base_font_size, accent_line_indices)
TITLES = [
    ("DID YOU KNOW?", ("JAPAN'S CONDIMENT", "WITH NO PEPPER?!"), 126, {1}),
    ("JAPANESE CONDIMENT", ("MEET", "YUZU KOSHO"), 148, {1}),
    ("INTENSE AROMA", ("THE SECRET IS", "IN THE PEEL"), 134, {1}),
    ("SIMPLE RECIPE", ("3 INGREDIENTS.", "ONE POWERFUL", "FLAVOUR."), 112, {0, 2}),
    ("THE TWIST", ("NO BLACK PEPPER.", "IT'S CHILLI!"), 126, {1}),
    ("HOW IT'S SERVED", ("CITRUS + SALT", "+ CHILLI HEAT"), 128, {1}),
    ("YUZU KOSHO", ("THE PEPPER WAS", "NEVER THERE!"), 130, {1}),
]

# Fast-cut visual timeline (22 cuts, every ~0.7–3.6s; scene cuts land exactly on timings.json)
# (start_s, asset_key, mode, focal_xy, z0, z1, effect)
SHOTS = [
    # Scene 1 (0.00 - 6.35)
    (0.00, "s01a", "full", (0.50, 0.56), 1.02, 1.18, "hook"),
    (3.45, "s01b", "full", (0.50, 0.54), 1.03, 1.15, "hook_b"),
    # Scene 2 (6.35 - 12.59)
    (6.35, "s02a", "full", (0.50, 0.58), 1.02, 1.13, ""),
    (9.65, "green_real", "card", (0.60, 0.55), 1.04, 1.16, "card_yuzu"),
    # Scene 3 (12.59 - 22.34)
    (12.59, "s03a", "full", (0.50, 0.56), 1.02, 1.13, "zest"),
    (15.80, "s03b", "full", (0.50, 0.54), 1.03, 1.15, ""),
    (18.80, "s03c", "full", (0.48, 0.52), 1.02, 1.15, "aroma"),
    # Scene 4 (22.34 - 30.32)
    (22.34, "s04a", "full", (0.52, 0.58), 1.02, 1.12, ""),
    (24.75, "s04a", "triptych", (0.50, 0.55), 1.02, 1.10, "triptych"),
    (27.75, "s04a", "full", (0.48, 0.62), 1.12, 1.24, "ing1"),
    (28.80, "s04b", "full", (0.52, 0.62), 1.05, 1.15, "ing2"),
    (29.40, "s04c", "full", (0.50, 0.58), 1.04, 1.14, "ing3"),
    # Scene 5 (30.32 - 39.07)
    (30.32, "s05a", "full", (0.52, 0.58), 1.02, 1.13, "no_pepper"),
    (34.00, "s04b", "full", (0.55, 0.65), 1.15, 1.27, "chilli_twist"),
    (36.95, "kosho_real", "card", (0.48, 0.57), 1.38, 1.50, "card_kosho"),
    # Scene 6 (39.07 - 48.16)
    (39.07, "s06a", "full", (0.50, 0.56), 1.02, 1.12, "flavour"),
    (41.65, "s01b", "full", (0.48, 0.52), 1.12, 1.24, "flavour"),
    (44.20, "s06a", "full", (0.52, 0.60), 1.12, 1.22, "dish_meat"),
    (45.75, "s06b", "full", (0.50, 0.58), 1.04, 1.14, "dish_fish"),
    (46.60, "noodles_real", "card", (0.50, 0.52), 1.06, 1.14, "dish_noodles"),
    (47.30, "s06d", "full", (0.50, 0.58), 1.04, 1.14, "dish_hotpot"),
    # Scene 7 (48.16 - 59.30)
    (48.16, "s07a", "full", (0.50, 0.58), 1.02, 1.11, ""),
    (50.25, "s07a", "full", (0.52, 0.60), 1.12, 1.24, ""),
    (52.35, "s07b", "full", (0.50, 0.56), 1.02, 1.14, "wipe_in"),
    (56.00, "s02a", "full", (0.50, 0.58), 1.08, 1.18, "finale"),
]

CUTS = [frame_at(s[0]) for s in SHOTS]
assert set(SCENES).issubset(set(CUTS)), f"Scene starts must be in CUTS: {SCENES} vs {CUTS}"


# Clause-anchored, syllable-weighted word subtitle alignment
# Each entry: (scene_idx, clause_start, clause_end, "chunk1|chunk2|...")
CLAUSE_TIMINGS = [
    # Scene 1: "Did you know Japan has a condiment called pepper salt... that doesn't actually contain black pepper?"
    (0, 0.28, 1.21, "Did you know|Japan"),
    (0, 1.54, 3.30, "has a condiment|called pepper salt..."),
    (0, 3.63, 4.57, "that doesn't actually"),
    (0, 4.74, 5.95, "contain black pepper?"),
    # Scene 2: "It's called yuzu kosho. And its secret ingredient starts with a strange little citrus fruit."
    (1, 6.41, 8.03, "It's called|yuzu kosho."),
    (1, 8.29, 9.49, "And its|secret ingredient"),
    (1, 9.85, 12.11, "starts with a|strange little|citrus fruit."),
    # Scene 3: "Yuzu is famous for its incredibly fragrant peel. Even though the fruit has relatively little juice, its skin delivers an intense citrus aroma."
    (2, 12.62, 15.49, "Yuzu is famous|for its incredibly|fragrant peel."),
    (2, 16.13, 18.58, "Even though|the fruit has|relatively little juice,"),
    (2, 18.97, 21.92, "its skin delivers|an intense|citrus aroma."),
    # Scene 4: "But here's where things get interesting. Yuzu kosho combines three simple ingredients: yuzu peel, chilli, and salt."
    (3, 22.36, 24.52, "But here's where|things get interesting."),
    (3, 24.79, 27.42, "Yuzu kosho combines|three simple|ingredients:"),
    (3, 27.91, 28.67, "yuzu peel,"),
    (3, 28.98, 29.82, "chilli, and salt."),
    # Scene 5: "And despite the name, there's no black pepper hiding inside. The word kosho can actually refer to chilli in this Japanese context."
    (4, 30.36, 31.27, "And despite the name,"),
    (4, 31.64, 33.65, "there's no black pepper|hiding inside."),
    (4, 34.34, 36.89, "The word kosho|can actually|refer to chilli"),
    (4, 37.09, 38.63, "in this|Japanese context."),
    # Scene 6: "The result? A punchy combination of citrus fragrance, salt, and chilli heat. It's served with grilled meat, fish, noodles, and hot pots."
    (5, 39.12, 39.79, "The result?"),
    (5, 40.04, 42.21, "A punchy combination|of citrus fragrance,"),
    (5, 42.51, 43.71, "salt, and chilli heat."),
    (5, 44.39, 45.73, "It's served with|grilled meat,"),
    (5, 46.10, 47.76, "fish, noodles,|and hot pots."),
    # Scene 7: "So next time you hear yuzu kosho, remember: it's not about pepper. It's about the incredible flavour of a tiny citrus fruit. The full story is on the channel."
    (6, 48.21, 50.00, "So next time|you hear|yuzu kosho,"),
    (6, 50.27, 50.73, "remember:"),
    (6, 51.14, 52.13, "it's not about pepper."),
    (6, 52.60, 55.67, "It's about the|incredible flavour|of a tiny|citrus fruit."),
    (6, 56.35, 58.02, "The full story|is on the channel."),
]


def word_weight(w: str) -> float:
    clean = re.sub(r"[^a-zA-Z]", "", w)
    vowels = len(re.findall(r"[aeiouyAEIOUY]+", clean))
    base = max(1, vowels) + 0.18 * len(clean)
    if w.endswith((",", ":", "...")):
        base += 0.35
    if w.endswith((".", "?", "!")):
        base += 0.45
    return base


def build_captions():
    # Verify verbatim match against timings.json
    per_scene = {i: [] for i in range(len(TIMINGS))}
    for s_idx, _, _, text in CLAUSE_TIMINGS:
        per_scene[s_idx].append(text.replace("|", " "))
    for i, item in enumerate(TIMINGS):
        reconstructed = " ".join(per_scene[i])
        assert reconstructed == item["voice"], (
            f"Scene {i+1} caption mismatch:\n  GOT: {reconstructed}\n  EXP: {item['voice']}"
        )

    cues = []
    for idx, (s_idx, c_start, c_end, grouped) in enumerate(CLAUSE_TIMINGS):
        chunks = [g.split() for g in grouped.split("|")]
        all_words = [w for ch in chunks for w in ch]
        weights = [word_weight(w) for w in all_words]
        total_w = sum(weights)
        dur = c_end - c_start

        # Special measured sub-pause adjustments for crisp accuracy
        word_starts = []
        acc = 0.0
        for w, wt in zip(all_words, weights):
            word_starts.append(c_start + dur * (acc / total_w))
            acc += wt

        # Assign to chunks
        pos = 0
        for ci, ch in enumerate(chunks):
            n_w = len(ch)
            starts = word_starts[pos : pos + n_w]
            if ci + 1 < len(chunks):
                ch_end = word_starts[pos + n_w]
            else:
                # Hold slightly after clause end without crossing next clause or scene
                next_t = DURATION
                if idx + 1 < len(CLAUSE_TIMINGS):
                    next_s_idx, next_c_start, _, _ = CLAUSE_TIMINGS[idx + 1]
                    if next_s_idx != s_idx:
                        next_t = min(next_c_start, SCENES[next_s_idx] / FPS)
                    else:
                        next_t = next_c_start
                ch_end = min(c_end + 0.38, next_t)
            cues.append((starts[0], ch_end, ch, starts))
            pos += n_w
    return cues


CAPTIONS = build_captions()
CAPTION_STARTS = [c[0] for c in CAPTIONS]


@functools.cache
def font(name: str, size: int):
    return ImageFont.truetype(str(FONTS / name), size)


def ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def ease_out_back(u: float) -> float:
    u = max(0.0, min(1.0, u))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)


def gradient(stops, width=W, height=H):
    line = Image.new("L", (1, height))
    for (s, a), (e, b) in zip(stops, stops[1:]):
        span = max(1, e - s)
        for y in range(s, e):
            line.putpixel((0, y), round(a + (b - a) * (y - s) / span))
    return line.resize((width, height))


SCRIM = gradient(
    [
        (0, 120),
        (270, 145),
        (360, 175),
        (650, 145),
        (800, 18),
        (1000, 0),
        (1200, 12),
        (1340, 115),
        (1520, 150),
        (1700, 155),
        (1920, 185),
    ]
)
CARD_SCRIM = gradient([(0, 85), (480, 115), (720, 75), (1120, 45), (1400, 135), (1920, 185)])
DARK = Image.new("RGB", (W, H), DARK_BG)


@functools.cache
def photo(name: str) -> Image.Image:
    src = ImageOps.exif_transpose(Image.open(PIC[name])).convert("RGB")
    if name == "kosho_real":
        # Warm up cool daylight tabletop photo so it blends with editorial scenes
        src = ImageEnhance.Color(src).enhance(1.18)
        src = ImageEnhance.Contrast(src).enhance(1.12)
        src = ImageEnhance.Brightness(src).enhance(0.92)
    elif name in {"green_real", "noodles_real"}:
        src = ImageEnhance.Color(src).enhance(1.10)
        src = ImageEnhance.Contrast(src).enhance(1.08)
    else:
        src = ImageEnhance.Color(src).enhance(1.06)
        src = ImageEnhance.Contrast(src).enhance(1.04)
    return src


def crop_cover(source: Image.Image, size, zoom: float, xy):
    w, h = size
    scale = max(w / source.width, h / source.height) * zoom
    cw, ch = w / scale, h / scale
    x = min(source.width - cw, max(0.0, source.width * xy[0] - cw / 2.0))
    y = min(source.height - ch, max(0.0, source.height * xy[1] - ch / 2.0))
    return source.transform(
        size, Image.Transform.EXTENT, (x, y, x + cw, y + ch), Image.Resampling.BICUBIC
    )


@functools.cache
def rounded_mask(size, radius: int):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    return mask


@functools.cache
def blurred_backdrop(name: str):
    base = crop_cover(photo(name), (216, 384), 1.10, (0.5, 0.5)).filter(ImageFilter.GaussianBlur(28))
    base = base.resize((W, H), Image.Resampling.BILINEAR)
    return Image.composite(DARK, Image.blend(base, DARK, 0.65), CARD_SCRIM)


def spark(draw: ImageDraw.ImageDraw, x: float, y: float, r: float, fill):
    draw.polygon(
        [
            (x, y - r),
            (x + r * 0.22, y - r * 0.20),
            (x + r, y),
            (x + r * 0.22, y + r * 0.20),
            (x, y + r),
            (x - r * 0.22, y + r * 0.20),
            (x - r, y),
            (x - r * 0.22, y - r * 0.20),
        ],
        fill=fill,
    )


@functools.cache
def yuzu_mascot(mood: str = "shocked") -> Image.Image:
    """Original green yuzu mascot drawn at 2x supersampling for crisp anti-aliasing."""
    S = 2
    img = Image.new("RGBA", (264 * S, 256 * S), (0, 0, 0, 0))
    pen = ImageDraw.Draw(img)

    # White die-cut sticker halo
    pen.ellipse((14 * S, 28 * S, 238 * S, 238 * S), fill="#fff9ea")

    # Organic bumpy green yuzu silhouette (squat citrus shape with rough skin)
    rng = random.Random(2026)
    cx, cy = 126 * S, 136 * S
    pts = []
    for i in range(120):
        rad = i * math.tau / 120
        bump = 1.0 + rng.uniform(-0.028, 0.028)
        pts.append((cx + 96 * S * math.cos(rad) * bump, cy + 86 * S * math.sin(rad) * bump))
    pen.polygon(pts, fill="#357a29", outline="#162916", width=5 * S)

    # Inner vibrant green gradient body
    pen.ellipse((34 * S, 56 * S, 214 * S, 202 * S), fill="#4e9e35")
    pen.ellipse((52 * S, 64 * S, 190 * S, 134 * S), fill="#74c246")

    # Bumpy citrus oil-gland dimples
    for _ in range(110):
        dx = rng.randrange(36 * S, 216 * S)
        dy = rng.randrange(60 * S, 216 * S)
        if ((dx - cx) / (84 * S)) ** 2 + ((dy - cy) / (74 * S)) ** 2 < 0.96:
            rr = rng.choice((1, 2, 2, 3)) * S
            pen.ellipse(
                (dx - rr, dy - rr, dx + rr, dy + rr),
                fill=rng.choice(("#2d6923", "#64b33e", "#90d959")),
            )

    # Fresh green yuzu leaf & short stem
    pen.line((124 * S, 56 * S, 127 * S, 36 * S), fill="#3d2b1b", width=5 * S)
    pen.polygon(
        [
            (124 * S, 54 * S),
            (142 * S, 32 * S),
            (172 * S, 26 * S),
            (188 * S, 38 * S),
            (168 * S, 56 * S),
            (144 * S, 59 * S),
        ],
        fill="#2f7d3a",
        outline="#142916",
        width=4 * S,
    )
    pen.line((132 * S, 51 * S, 174 * S, 37 * S), fill="#9ae065", width=2 * S)

    if mood == "shocked":
        # Big expressive eyes
        for lx, ty in ((76 * S, 108 * S), (150 * S, 108 * S)):
            pen.ellipse((lx, ty, lx + 22 * S, ty + 31 * S), fill="#1a1816")
            pen.ellipse((lx + 4 * S, ty + 4 * S, lx + 11 * S, ty + 13 * S), fill="#fffaf0")
            pen.ellipse((lx + 13 * S, ty + 20 * S, lx + 17 * S, ty + 25 * S), fill="#fffaf0")
        # Raised shocked eyebrows
        pen.line((70 * S, 96 * S, 86 * S, 87 * S, 100 * S, 92 * S), fill="#162414", width=4 * S)
        pen.line((146 * S, 92 * S, 160 * S, 87 * S, 176 * S, 96 * S), fill="#162414", width=4 * S)
        # Warm rosy blush
        pen.ellipse((58 * S, 142 * S, 88 * S, 155 * S), fill="#f28c5c")
        pen.ellipse((160 * S, 142 * S, 190 * S, 155 * S), fill="#f28c5c")
        # Surprised "O" mouth
        pen.ellipse((110 * S, 138 * S, 142 * S, 174 * S), fill="#2e1814", outline="#162414", width=3 * S)
        pen.ellipse((118 * S, 158 * S, 134 * S, 170 * S), fill="#f07e65")
        spark(pen, 224 * S, 50 * S, 18 * S, GOLD)
        spark(pen, 240 * S, 78 * S, 10 * S, IVORY)
    else:
        # Cheerful happy eyes
        for lx, ty in ((76 * S, 110 * S), (150 * S, 110 * S)):
            pen.ellipse((lx, ty, lx + 21 * S, ty + 27 * S), fill="#1a1816")
            pen.ellipse((lx + 4 * S, ty + 4 * S, lx + 11 * S, ty + 12 * S), fill="#fffaf0")
        # Blush
        pen.ellipse((58 * S, 140 * S, 88 * S, 153 * S), fill="#f28c5c")
        pen.ellipse((160 * S, 140 * S, 190 * S, 153 * S), fill="#f28c5c")
        # Happy smile
        pen.arc((102 * S, 132 * S, 150 * S, 168 * S), 15, 165, fill="#1a1816", width=5 * S)
        spark(pen, 224 * S, 50 * S, 18 * S, GOLD)
        spark(pen, 240 * S, 78 * S, 10 * S, LIME)

    return img.resize((264, 256), Image.Resampling.LANCZOS)


def put_card_photo(frame: Image.Image, source: Image.Image, box, zoom: float, xy, label: str = "", radius: int = 28):
    x, y, w, h = box
    pen = ImageDraw.Draw(frame)
    # Soft drop shadow behind card
    pen.rounded_rectangle((x + 6, y + 10, x + w + 6, y + h + 10), radius + 2, fill="#080d09")
    # Crisp gold-tinted ivory border
    pen.rounded_rectangle((x - 4, y - 4, x + w + 4, y + h + 4), radius + 4, fill="#d7dca8")
    frame.paste(crop_cover(source, (w, h), zoom, xy), (x, y), rounded_mask((w, h), radius))
    if label:
        bf = font("Rubik-Bold.ttf", 26)
        tw = round(bf.getlength(label))
        pw = tw + 44
        px = x + (w - pw) // 2
        py = y + h - 64
        pen.rounded_rectangle((px, py, px + pw, py + 48), 24, fill="#111d15", outline=GOLD, width=2)
        pen.text((px + pw // 2, py + 24), label, font=bf, anchor="mm", fill=IVORY)


def draw_triptych(frame: Image.Image, elapsed: float):
    """3-panel vertical editorial strip for Scene 4B: Yuzu Peel, Chilli, Salt."""
    panels = [
        ("s04a", "1 • PEEL", (0.50, 0.60)),
        ("s04b", "2 • CHILLI", (0.52, 0.64)),
        ("s04c", "3 • SALT", (0.50, 0.56)),
    ]
    pw, ph = 282, 530
    gap = 24
    start_x = (W - (3 * pw + 2 * gap)) // 2
    base_y = 778
    pen = ImageDraw.Draw(frame)
    for idx, (key, label, xy) in enumerate(panels):
        pop = ease_out_back((elapsed - idx * 0.14) / 0.34)
        offset_y = round((1.0 - pop) * 70)
        x = start_x + idx * (pw + gap)
        y = base_y + offset_y
        zoom = 1.05 + 0.08 * ease(elapsed / 3.0)
        pen.rounded_rectangle((x - 3, y - 3, x + pw + 3, y + ph + 3), 26, fill=GOLD if idx == 0 else "#d5ddb2")
        frame.paste(crop_cover(photo(key), (pw, ph), zoom, xy), (x, y), rounded_mask((pw, ph), 23))
        # Bottom label pill inside each panel
        bf = font("Rubik-Bold.ttf", 26)
        pen.rounded_rectangle((x + 18, y + ph - 66, x + pw - 18, y + ph - 16), 22, fill="#111c14", outline=GOLD, width=2)
        pen.text((x + pw // 2, y + ph - 41), label, font=bf, anchor="mm", fill=IVORY)


def draw_pill(frame: Image.Image, cx: int, cy: int, text: str, bg="#142218", border=GOLD, fg=IVORY, size=36, scale=1.0):
    if scale <= 0.05:
        return
    bf = font("Rubik-Bold.ttf", size)
    tw = round(bf.getlength(text))
    pw = tw + 60
    ph = round(size * 1.95)
    art = Image.new("RGBA", (pw + 12, ph + 12), (0, 0, 0, 0))
    pen = ImageDraw.Draw(art)
    pen.rounded_rectangle((6, 9, pw + 6, ph + 9), ph // 2, fill=(0, 0, 0, 140))
    pen.rounded_rectangle((4, 4, pw + 4, ph + 4), ph // 2, fill=bg, outline=border, width=4)
    pen.text((pw // 2 + 4, ph // 2 + 4), text, font=bf, anchor="mm", fill=fg)
    if abs(scale - 1.0) > 0.005:
        nw = max(1, round(art.width * scale))
        nh = max(1, round(art.height * scale))
        art = art.resize((nw, nh), Image.Resampling.BICUBIC)
    frame.paste(art, (cx - art.width // 2, cy - art.height // 2), art)


def draw_effects(frame: Image.Image, elapsed: float, t: float, effect: str):
    pen = ImageDraw.Draw(frame)

    if effect == "zest":
        # Subtle animated falling vibrant green zest flecks
        for i in range(14):
            f = (elapsed * 0.72 + i * 0.093) % 1.0
            x = 470 + math.cos(i * 1.9 + f * 3.2) * (35 + f * 120)
            y = 950 + f * 310
            r = 2.0 + (i % 3) * 0.7
            pen.line(
                (x - r, y - r, x + r, y + r * 1.6),
                fill=("#98e64c", "#c8f56c", "#6ec232")[i % 3],
                width=3,
            )

    elif effect == "aroma":
        # Rising backlit aromatic mist sparkles
        for i in range(16):
            f = (elapsed * 0.65 + i * 0.081) % 1.0
            x = 460 - f * 260 + math.sin(i * 2.1 + f * 4.0) * 32
            y = 1040 - f * 240 + (i % 5 - 2) * 38
            r = (3 + i % 4) * math.sin(math.pi * f)
            if r > 0.8:
                pen.ellipse((x - r, y - r, x + r, y + r), fill=("#ffe875", "#d9ff80", "#fff7c2")[i % 3])

    elif effect == "ing1":
        sc = ease_out_back(elapsed / 0.24)
        draw_pill(frame, 515, 818, "1  •  YUZU PEEL", bg="#172b19", border=LIME, fg=IVORY, size=40, scale=sc)

    elif effect == "ing2":
        sc = ease_out_back(elapsed / 0.22)
        draw_pill(frame, 515, 818, "2  •  CHILLI", bg="#2e1414", border=CORAL, fg=IVORY, size=40, scale=sc)

    elif effect == "ing3":
        sc = ease_out_back(elapsed / 0.22)
        draw_pill(frame, 515, 818, "3  •  COARSE SALT", bg="#1a2224", border=IVORY, fg=IVORY, size=40, scale=sc)

    elif effect == "no_pepper":
        if t >= 31.60:
            sc = ease_out_back((t - 31.60) / 0.26)
            draw_pill(frame, 515, 692, "X  NO BLACK PEPPER", bg="#2d1212", border=CORAL, fg="#ffd6d1", size=38, scale=sc)

    elif effect == "chilli_twist":
        if t >= 35.40:
            sc = ease_out_back((t - 35.40) / 0.26)
            draw_pill(frame, 515, 692, "KOSHO = CHILLI!", bg="#162917", border=GOLD, fg=GOLD, size=44, scale=sc)

    elif effect == "flavour":
        # Rhythmic flavour pills synced to "citrus fragrance, salt, and chilli heat"
        pills = [
            (40.90, 220, "CITRUS", "#172b19", LIME),
            (42.45, 495, "SALT", "#1b2426", IVORY),
            (43.05, 775, "CHILLI HEAT", "#2e1414", CORAL),
        ]
        for start_p, cx, txt, bg, bd in pills:
            if t >= start_p:
                sc = ease_out_back((t - start_p) / 0.22)
                draw_pill(frame, cx, 692, txt, bg=bg, border=bd, fg=IVORY, size=31, scale=sc)

    elif effect in {"dish_meat", "dish_fish", "dish_noodles", "dish_hotpot"}:
        labels = {
            "dish_meat": "GRILLED CHICKEN",
            "dish_fish": "GRILLED FISH",
            "dish_noodles": "NOODLES",
            "dish_hotpot": "HOT POTS",
        }
        sc = ease_out_back(elapsed / 0.20)
        draw_pill(frame, 515, 682, labels[effect], bg="#142218", border=GOLD, fg=GOLD, size=34, scale=sc)


def background(cut_idx: int, n: int) -> Image.Image:
    start_s, name, mode, (x, y), z0, z1, effect = SHOTS[cut_idx]
    last_f = CUTS[cut_idx + 1] if cut_idx + 1 < len(CUTS) else FRAMES
    elapsed = (n - CUTS[cut_idx]) / FPS
    p = (n - CUTS[cut_idx]) / max(1, last_f - CUTS[cut_idx])
    zoom = z0 + (z1 - z0) * ease(p)
    pan_x = x + (p - 0.5) * 0.028

    if mode == "full":
        frame = crop_cover(photo(name), (W, H), zoom, (pan_x, y))
        frame = Image.composite(DARK, frame, SCRIM)
    elif mode == "triptych":
        frame = blurred_backdrop(name).copy()
        draw_triptych(frame, elapsed)
    else:
        frame = blurred_backdrop(name).copy()
        labels = {
            "card_yuzu": "FRESH GREEN YUZU",
            "card_kosho": "REAL YUZU KOSHO",
            "dish_noodles": "",
        }
        card_box = (84, 748, 912, 570) if effect == "dish_noodles" else (84, 710, 912, 610)
        put_card_photo(
            frame,
            photo(name),
            card_box,
            zoom,
            (pan_x, y),
            label=labels.get(effect, ""),
        )

    # Golden-seam diagonal/horizontal wipe on 7B transition
    if effect == "wipe_in" and elapsed < 0.38:
        wp = ease(elapsed / 0.38)
        prev_frame = crop_cover(photo("s07a"), (W, H), 1.24, (0.53, 0.60))
        prev_frame = Image.composite(DARK, prev_frame, SCRIM)
        seam_x = round(W * wp)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rectangle((0, 0, seam_x, H), fill=255)
        frame = Image.composite(frame, prev_frame, mask)
        pen = ImageDraw.Draw(frame)
        pen.rectangle((seam_x - 4, 0, seam_x + 4, H), fill=GOLD)

    draw_effects(frame, elapsed, n / FPS, effect)
    return frame


@functools.cache
def title_plate(scene_idx: int, line_idx: int, accented: bool) -> Image.Image:
    _, lines, size, _ = TITLES[scene_idx]
    label = lines[line_idx]
    face = font("impact.ttf", size)
    while face.getlength(label) > 870:
        size -= 2
        face = font("impact.ttf", size)
    box = face.getbbox(label, stroke_width=10)
    out = Image.new("RGBA", (box[2] - box[0] + 18, box[3] - box[1] + 18), (0, 0, 0, 0))
    pen = ImageDraw.Draw(out)
    xy = (7 - box[0], 7 - box[1])
    pen.text((xy[0] + 4, xy[1] + 7), label, font=face, fill="#070e09", stroke_width=11, stroke_fill="#070e09")
    pen.text(xy, label, font=face, fill=GOLD if accented else IVORY, stroke_width=8, stroke_fill="#121e15")
    return out


def draw_title(frame: Image.Image, scene_idx: int, t: float):
    eyebrow, lines, size, accents = TITLES[scene_idx]
    age = t - SCENES[scene_idx] / FPS
    pen = ImageDraw.Draw(frame)

    # Eyebrow pill (safely below top 15% = 288px)
    ef = font("Rubik-Bold.ttf", 25)
    ew = round(ef.getlength(eyebrow)) + 48
    if scene_idx == 0:
        pen.rounded_rectangle((78, 304, 78 + ew, 356), 26, fill=GOLD)
        pen.text((78 + ew // 2, 330), eyebrow, font=ef, anchor="mm", fill=INK)
    else:
        pen.rounded_rectangle((78, 304, 78 + ew, 352), 24, fill="#16261b", outline=GOLD, width=2)
        pen.text((78 + ew // 2, 328), eyebrow, font=ef, anchor="mm", fill=GOLD)

    y = 374
    for j in range(len(lines)):
        is_accent = j in accents
        art = title_plate(scene_idx, j, is_accent)
        slide = 0.0 if scene_idx == 0 else ((-1 if j % 2 == 0 else 1) * 52 * (1.0 - ease((age - j * 0.055) / 0.22)))
        # Big pop pulse on Scene 5 twist ("IT'S CHILLI!")
        if scene_idx == 4 and j == 1 and 35.40 <= t < 35.80:
            bump = 1.0 + 0.07 * math.sin(math.pi * (t - 35.40) / 0.40)
            art = art.resize((round(art.width * bump), round(art.height * bump)), Image.Resampling.BICUBIC)
        frame.paste(art, (round(76 + slide), y), art)
        y += art.height - 6


@functools.cache
def caption_plate(words, active_idx: int) -> Image.Image:
    size = 66
    combined = " ".join(words)
    while font("Rubik-Bold.ttf", size).getlength(combined) > 815 and size > 42:
        size -= 1
    face = font("Rubik-Bold.ttf", size)
    tw = round(face.getlength(combined))
    pad_x, pad_y = 30, 18
    w = tw + pad_x * 2
    h = round(size * 1.45) + pad_y
    art = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pen = ImageDraw.Draw(art)
    # Soft translucent dark pill for razor readability over any culinary highlight
    pen.rounded_rectangle((0, 0, w - 1, h - 1), 24, fill=(11, 19, 14, 178))
    x = float(pad_x)
    cy = h // 2
    for i, word in enumerate(words):
        fill = GOLD if i == active_idx else "#ffffff"
        pen.text((x, cy), word, fill=fill, font=face, anchor="lm", stroke_width=7, stroke_fill="#0b130d")
        x += face.getlength(word + " ")
    return art


def draw_subtitles(frame: Image.Image, t: float):
    i = bisect.bisect_right(CAPTION_STARTS, t) - 1
    if i < 0 or t >= CAPTIONS[i][1]:
        return
    start, _, words, starts = CAPTIONS[i]
    active = max(0, bisect.bisect_right(starts, t) - 1)
    art = caption_plate(tuple(words), active)
    delta = t - start
    if delta < 0.11:
        zoom = 0.96 + 0.06 * math.sin(math.pi * delta / 0.11)
        art = art.resize((round(art.width * zoom), round(art.height * zoom)), Image.Resampling.BICUBIC)
    # Safely above YouTube's bottom 20% UI (1536px) and shifted slightly left of right icons
    frame.paste(art, (510 - art.width // 2, 1420 - art.height // 2), art)


def draw_end_question(frame: Image.Image, t: float):
    if t < 56.00:
        return
    u = ease((t - 56.00) / 0.28)
    offset = round((1.0 - u) * 26)
    y = 1190 + offset
    pen = ImageDraw.Draw(frame)
    pen.rounded_rectangle((84, y, 930, y + 96), 48, fill="#132217", outline=GOLD, width=4)
    spark(pen, 134, y + 48, 18, GOLD)
    spark(pen, 880, y + 48, 18, LIME)
    pen.text(
        (507, y + 48),
        "WOULD YOU TRY YUZU KOSHO?",
        font=font("Rubik-Bold.ttf", 40),
        anchor="mm",
        fill=IVORY,
    )


def render_frame(n: int, show_captions: bool = True) -> Image.Image:
    t = n / FPS
    cut_idx = bisect.bisect_right(CUTS, n) - 1
    scene_idx = bisect.bisect_right(SCENES, n) - 1
    frame = background(cut_idx, n)
    draw_title(frame, scene_idx, t)

    # Original green yuzu mascot in Scene 1 (from frame 0!) and Scene 7 finale
    if cut_idx == 0:
        # Already visible at frame 0 (~85% -> 100% brisk pop-in)
        pop = 0.86 + 0.14 * ease(t / 0.22)
        m = yuzu_mascot("shocked")
        if pop < 0.999:
            m = m.resize((round(m.width * pop), round(m.height * pop)), Image.Resampling.BICUBIC)
        m = m.rotate(6.0 + 4.5 * math.sin(t * 4.4), Image.Resampling.BICUBIC, expand=True)
        bounce = round(16 * abs(math.sin(t * 3.4)))
        frame.paste(m, (68, 1040 - bounce), m)
    elif cut_idx == len(SHOTS) - 1:
        m = yuzu_mascot("happy")
        m = m.resize((round(m.width * 0.85), round(m.height * 0.85)), Image.Resampling.BICUBIC)
        m = m.rotate(-5.0 + 4.0 * math.sin(t * 4.0), Image.Resampling.BICUBIC, expand=True)
        bounce = round(14 * abs(math.sin(t * 3.2)))
        frame.paste(m, (725, 705 - bounce), m)

    draw_end_question(frame, t)
    if show_captions:
        draw_subtitles(frame, t)
    return frame


def make_audio_mix() -> Path:
    """Mix untouched voice.m4a with quiet Heartwarming.mp3 at -20 dB below voice."""
    mixed = OUT_DIR / "audio_mix.m4a"
    # voice.m4a mean = -23.4 dB; Heartwarming.mp3 mean = -20.2 dB
    # Attenuate music by -23.2 dB -> -43.4 dB (exact -20.0 dB under voice)
    fc = (
        f"[0:a]apad=whole_dur={DURATION:.3f},atrim=0:{DURATION:.3f},aformat=sample_rates=48000,"
        f"pan=stereo|c0=c0|c1=c0[v];"
        f"[1:a]atrim=0:{DURATION:.3f},asetpts=PTS-STARTPTS,volume=-23.2dB,"
        f"afade=t=in:st=0:d=0.8,afade=t=out:st={DURATION-2.0:.3f}:d=2.0,"
        f"aformat=sample_rates=48000:channel_layouts=stereo[m];"
        f"[v][m]amix=inputs=2:duration=first:normalize=0[out]"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(SHORT_DIR / "voice.m4a"),
        "-stream_loop",
        "-1",
        "-i",
        str(MUSIC_FILE),
        "-filter_complex",
        fc,
        "-map",
        "[out]",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(mixed),
    ]
    subprocess.run(cmd, check=True)
    return mixed


def preview():
    samples = [
        0.00, 1.80, 4.20, 7.20, 10.60, 13.80,
        17.00, 20.20, 23.40, 26.20, 28.20, 29.05,
        29.65, 32.30, 36.10, 37.80, 40.50, 43.35,
        45.00, 46.20, 46.90, 47.65, 53.50, 58.20,
    ]
    cols, rows = 6, 4
    tw, th = 216, 384
    contact = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + 30) + 8), DARK_BG)
    pen = ImageDraw.Draw(contact)
    lf = font("arialbd.ttf", 18)
    for idx, ts in enumerate(samples):
        f = render_frame(min(FRAMES - 1, round(ts * FPS)), show_captions=True).resize(
            (tw, th), Image.Resampling.LANCZOS
        )
        c, r = idx % cols, idx // cols
        px, py = 8 + c * (tw + 8), 8 + r * (th + 30)
        contact.paste(f, (px, py))
        pen.text((px + 4, py + th + 4), f"{ts:.2f}s", font=lf, fill=IVORY)
    contact.save(OUT_DIR / "preview.jpg", quality=92)
    # Save cover from Scene 1 (1.80s) BEFORE captions are drawn
    render_frame(round(1.80 * FPS), show_captions=False).save(OUT_DIR / "cover.png", optimize=True)
    print(f"Saved preview.jpg and cover.png in {OUT_DIR}")


def render_video():
    audio_path = make_audio_mix()
    out_mp4 = OUT_DIR / "short.mp4"
    temp_mp4 = OUT_DIR / "short-temp.mp4"
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-nostdin",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-video_size",
        f"{W}x{H}",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(audio_path),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "19",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        "-shortest",
        str(temp_mp4),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for n in range(FRAMES):
                if n in CUTS or n == FRAMES - 1:
                    print(f"Frame {n}/{FRAMES} ({n / FPS:.2f}s)", flush=True)
                proc.stdin.write(render_frame(n, show_captions=True).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg encoding failed")
    if out_mp4.exists():
        out_mp4.unlink()
    temp_mp4.rename(out_mp4)
    render_frame(round(1.80 * FPS), show_captions=False).save(OUT_DIR / "cover.png", optimize=True)
    print(f"Rendered {out_mp4} ({DURATION:.2f}s, {FRAMES} frames)")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        preview()
    else:
        render_video()

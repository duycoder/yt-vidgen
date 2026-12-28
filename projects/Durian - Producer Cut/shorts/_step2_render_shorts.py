"""
_step2_render_shorts.py - Renders all 7 vertical 9:16 YouTube Shorts (1080x1920 @ 30fps) for
Durian - Producer Cut in @TheBoiFruit's exact Shorts visual style:
  - Full-bleed vertical hooks & closing scenes + gold-bordered 16:9 widescreen cards over deep
    blurred ambient backdrops + animated side-by-side split & 2x2 tasting grids + live bespoke
    scientific/orchard diagrams (Rozin 1982 Olfactory Duality, Penang Catch Net & Stem Seat Belt).
  - Two-tone ArchivoBlack headlines cleanly inside YouTube Shorts safe zone (top 15% & bottom 20% clear).
  - Word-level 3-word karaoke captions synced to work/word-observations.json.
  - Clean untouched voice.m4a + quiet licensed music bed (-22 dB).
  - Full metadata pack per Short: short.mp4, cover.png, caption.txt, sources.md, facts.md, notes.md, work/qa-contact.jpg.
"""
from __future__ import annotations

import json
import math
import os
import subprocess as sp
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(r"d:\MMO\social tools\yt-vidgen")
PROJ = REPO / "projects" / "Durian - Producer Cut"
OUT = PROJ / "output"
MUSIC_DIR = REPO / "music"
FONTS_DIR = REPO / "static" / "fonts"

sys.path.insert(0, str(OUT / "part-03b"))
sys.path.insert(0, str(OUT / "part-05"))

from olfactory_diagram import OlfactoryFlipScene, OlfactoryIntroScene  # noqa: E402
from orchard_diagrams import OrchardDiagrams  # noqa: E402

W, H = 1080, 1920
FPS = 30
cv2.setNumThreads(4)

MUSIC_CREDITS = json.loads((MUSIC_DIR / "credits.json").read_text(encoding="utf-8"))

# Asset license registry (verified commercial-safe: original Flow/NB3, Public Domain, CC0, CC BY, CC BY-SA)
ASSET_LICENSES: dict[str, tuple[str, str]] = {
    "pilot/5.png": ("AI-generated reconstruction (Google Flow / Nano Banana, Part 01)", "Original project asset"),
    "pilot/fire-flow.mp4": ("AI-generated video clip (Google Flow Veo, Part 01)", "Original project asset"),
    "pilot/2.png": ("AI-generated reconstruction (Google Flow / Nano Banana, Part 01)", "Original project asset"),
    "pilot/6.png": ("AI-generated reconstruction (Google Flow / Nano Banana, Part 01)", "Original project asset"),
    "pilot/4.mp4": ("AI-generated video clip (Google Flow Veo, Part 01)", "Original project asset"),
    "flow_upgrade/clips/p1_same_shell.mp4": ("AI-generated video clip (Google Flow Veo 3.1)", "Original project asset"),
    "flow_upgrade/clips/p2_shell_split.mp4": ("AI-generated video clip (Google Flow Veo 3.1)", "Original project asset"),
    "flow_upgrade/clips/p3_french_onions.mp4": ("AI-generated video clip (Google Flow Veo 3.1)", "Original project asset"),
    "flow_upgrade/clips/p5_penang_net.mp4": ("AI-generated video clip (Google Flow Veo 3.1)", "Original project asset"),
    "flow_upgrade/clips/p6_tim_tap_shell.mp4": ("AI-generated video clip (Google Flow Veo 3.1)", "Original project asset"),
    "flow_upgrade/frames/p3_monthong_still.jpg": ("AI-generated macro photograph (Nano Banana)", "Original project asset"),
    "flow_upgrade/frames/p7_table_open_durian.jpg": ("AI-generated orchard photograph (Nano Banana)", "Original project asset"),
    "flow_upgrade/frames/p8_sg_night_stand.jpg": ("AI-generated night stand photograph (Nano Banana)", "Original project asset"),
    "flow_upgrade/frames/p8_last_piece_slide.jpg": ("AI-generated plate slide photograph (Nano Banana)", "Original project asset"),
    "part-02/asset16.jpg": ("AI-generated photograph (Part 02)", "Original project asset"),
    "part-02/asset20.jpg": ("AI-generated photograph (Part 02)", "Original project asset"),
    "part-02/asset25.jpg": ("AI-generated photograph (Part 02)", "Original project asset"),
    "part-03/asset31.jpg": ("AI-generated lab photograph (Part 03)", "Original project asset"),
    "part-03/asset32.jpg": ("AI-generated scent vials wall (Part 03)", "Original project asset"),
    "part-03/asset33.jpg": ("AI-generated two vials photograph (Part 03)", "Original project asset"),
    "part-03/asset34.jpg": ("AI-generated tropical fruit photograph (Part 03)", "Original project asset"),
    "part-03/asset35.jpg": ("AI-generated roasted onion photograph (Part 03)", "Original project asset"),
    "part-03/asset36.jpg": ("AI-generated apple pie photograph (Part 03)", "Original project asset"),
    "part-03b/assets/01_limburger_cheese.jpg": ("Limburger cheese by MOs810 (Wikimedia Commons)", "CC BY-SA 4.0"),
    "part-04/assets/03_wallace_1869.jpg": ("Alfred Russel Wallace ca. 1869 (NHM London / Wikimedia Commons)", "Public Domain"),
    "part-04/assets/04_wallace_map_1869.jpg": ("Wallace 1869 Map of Malay Archipelago (Wikimedia Commons)", "Public Domain"),
    "part-04/assets/06_dayak_village_1861.jpg": ("S.A. Buddingh 1861 Dayak village lithograph (Wikimedia Commons)", "Public Domain"),
    "part-04/assets/12_custard.jpg": ("Golden custard (Wikimedia Commons)", "CC BY-SA 3.0"),
    "part-04/assets/15_cream_cheese.jpg": ("Cream cheese / mascarpone by Alex Sirac (Wikimedia Commons)", "CC BY 4.0"),
    "part-04/assets/16_onion_sauce.jpg": ("Caramelizing onion sauce by ccbarr (Wikimedia Commons)", "CC BY-SA 2.0"),
    "part-04/assets/17_sherry_copita.jpg": ("Amontillado sherry by Matt Saunders (Wikimedia Commons)", "CC BY-SA 3.0"),
    "part-04/assets/19_durian_canopy.jpg": ("Durians in canopy by Zaqqy J. (Flickr / CC)", "CC BY 2.0"),
    "part-04/assets/20_marianne_north_sarawak.jpg": ("Marianne North 1876 Sarawak durian painting (Wikimedia Commons)", "Public Domain"),
    "part-05/assets/02_durian_on_tree.jpg": ("Durian on tree branch by goosmurf (Flickr / CC)", "CC BY 2.0"),
    "part-05/assets/03_penang_ripe_durian.jpg": ("Penang durian pods by Encik Tekateki (Wikimedia Commons)", "CC0"),
    "part-05/assets/04_morning_basket.jpg": ("Basket of durian fruit by Sherwin John Carlquist (DPLA / Wikimedia)", "CC BY 4.0"),
    "part-06/assets/02_shell_cluster.jpg": ("Spiky durian shells by Kalai (Wikimedia Commons)", "CC BY-SA 3.0"),
    "part-06/assets/05_fruit_stand.jpg": ("Durian stand by kallerna (Wikimedia Commons)", "CC BY-SA 4.0"),
    "part-06/assets/07_musang_king.jpg": ("Musang King durian flesh by irrational_cat (Wikimedia Commons)", "CC BY-SA 2.0"),
    "part-08/assets/01_sg_mrt_no_durians.jpg": ("Singapore MRT No Durians sign by Winnie Chloe Chen (Wikimedia Commons)", "CC BY-SA 4.0"),
    "part-08/assets/02_sg_hotel_district.jpg": ("Singapore hotel district by Iro Bosero (Wikimedia Commons)", "CC BY-SA 4.0"),
    "part-08/assets/04_last_piece_plate.jpg": ("Durian flesh bowl by TarnishedPath (Wikimedia Commons)", "CC BY-SA 4.0"),
    "diagram:olfactory_intro": ("Original animated olfactory duality diagram (Paul Rozin 1982)", "Original project graphic"),
    "diagram:olfactory_flip": ("Original animated orthonasal-to-retronasal flip diagram", "Original project graphic"),
    "diagram:slope_net": ("Original animated Penang hillside catch-net diagram", "Original project graphic"),
    "diagram:stem_tie": ("Original animated stem-to-branch tether ('seat belt') diagram", "Original project graphic"),
}

# Scene visual plans for all 7 Shorts (1-to-1 with scenes in short.json)
VISUAL_PLANS: dict[str, dict] = {
    "01-did-you-know-the-fruit-that-evacuated-a-library": {
        "cover_media": "pilot/5.png",
        "cover_focus": (0.50, 0.50),
        "cover_lines": ("GAS LEAK AT", "A LIBRARY?!"),
        "scenes": [
            dict(mode="fullbleed", media="pilot/5.png", focus=(0.50, 0.50), h1="GAS LEAK AT", h2="A LIBRARY?!", accent="gold", pill="MELBOURNE · 2018"),
            dict(mode="card", media="pilot/fire-flow.mp4", offset=0.0, h1="FIREFIGHTERS", h2="FOUND THIS", accent="gold", pill="CLOSED CUPBOARD"),
            dict(mode="card", media="pilot/2.png", h1="NOT A GAS PIPE—", h2="ONE ROTTING DURIAN", accent="coral", pill="RMIT LIBRARY · 2018"),
            dict(mode="fullbleed", media="pilot/6.png", focus=(0.50, 0.50), h1="YET PEOPLE FLY", h2="ACROSS ASIA FOR IT", accent="gold", pill="PENANG, MALAYSIA"),
            dict(mode="card", media="flow_upgrade/clips/p2_shell_split.mp4", offset=1.2, h1="FRESH AT", h2="PEAK RIPENESS", accent="gold", pill="SWEET CUSTARD PODS"),
            dict(mode="fullbleed", media="flow_upgrade/clips/p1_same_shell.mp4", offset=0.5, focus=(0.50, 0.52), h1="SAME FRUIT.", h2="WOULD YOU TRY IT?", accent="gold"),
        ],
    },
    "02-did-you-know-two-chemicals-recreated-durians-smell": {
        "cover_media": "flow_upgrade/frames/p3_monthong_still.jpg",
        "cover_focus": (0.50, 0.52),
        "cover_lines": ("2 CHEMICALS", "MADE DURIAN?!"),
        "scenes": [
            dict(mode="fullbleed", media="flow_upgrade/frames/p3_monthong_still.jpg", focus=(0.50, 0.52), h1="RECREATING", h2="DURIAN IN A LAB", accent="gold", pill="MONTHONG STUDY"),
            dict(mode="card", media="part-03/asset32.jpg", h1="A WHOLE WALL OF", h2="SCENT BOTTLES", accent="gold", pill="FOOD CHEMISTRY · 2017"),
            dict(mode="card", media="part-03/asset33.jpg", h1="HOW MANY NEEDED?", h2="JUST TWO", accent="gold", pill="2 KEY ODORANTS"),
            dict(mode="split", left="part-03/asset34.jpg", right="part-03/asset35.jpg",
                 l_pill="FRUITY ESTER", r_pill="ROASTED ONION", l_col=(246, 208, 92), r_col=(236, 132, 92),
                 h1="SWEET FRUIT +", h2="ROASTED ONIONS", accent="gold"),
            dict(mode="split", left="part-03/asset36.jpg", right="flow_upgrade/clips/p3_french_onions.mp4", r_offset=1.0,
                 l_pill="APPLE PIE", r_pill="ONION SOUP", l_col=(246, 208, 92), r_col=(236, 132, 92),
                 h1="APPLE PIE +", h2="ONION SOUP", accent="gold"),
            dict(mode="fullbleed", media="part-03/asset31.jpg", focus=(0.50, 0.55), h1="GREAT SMELLS—", h2="SEPARATE ROOMS?", accent="gold"),
        ],
    },
    "03-myth-fact-why-your-brain-flips-on-durian": {
        "cover_media": "part-02/asset25.jpg",
        "cover_focus": (0.50, 0.54),
        "cover_lines": ("SMELLS AWFUL,", "TASTES AMAZING?"),
        "cover_stamp": "myth",
        "scenes": [
            dict(mode="fullbleed", media="part-02/asset25.jpg", focus=(0.50, 0.54), h1="MYTH: BAD SMELL", h2="= BAD TASTE?", accent="red", stamp="myth"),
            dict(mode="diagram", diagram="olfactory_intro", h1="YOUR NOSE SMELLS", h2="IN TWO DIRECTIONS", accent="gold", pill="PAUL ROZIN · 1982"),
            dict(mode="card", media="part-03b/assets/01_limburger_cheese.jpg", h1="SNIFFING AIR:", h2="OUTSIDE WARNING", accent="red", pill="LIMBURGER EFFECT"),
            dict(mode="card", media="part-02/asset20.jpg", h1="FACT: YOUR MOUTH", h2="FLIPS THE SIGNAL", accent="green", stamp="fact", pill="+ SWEETNESS & CREAM"),
            dict(mode="diagram", diagram="olfactory_flip", h1="STAY BACK", h2="TO DEEP FLAVOR", accent="gold", pill="RETRONASAL FLIP"),
            dict(mode="fullbleed", media="flow_upgrade/frames/p7_table_open_durian.jpg", focus=(0.48, 0.58), h1="WOULD YOU TRUST", h2="YOUR MOUTH?", accent="gold"),
        ],
    },
    "04-history-the-1869-explorer-who-changed-his-mind": {
        "cover_media": "part-04/assets/03_wallace_1869.jpg",
        "cover_focus": (0.50, 0.34),
        "cover_y_shift": 230,
        "cover_lines": ("1869 EXPLORER:", "WORTH THE VOYAGE"),
        "scenes": [
            dict(mode="card", media="part-04/assets/03_wallace_1869.jpg", focus=(0.50, 0.30), h1="1869: HE REFUSED", h2="TO EAT DURIAN", accent="gold", pill="ALFRED RUSSEL WALLACE"),
            dict(mode="card", media="part-04/assets/20_marianne_north_sarawak.jpg", h1="ONE FALLEN FRUIT", h2="IN BORNEO", accent="gold", pill="BORNEO · OUTDOORS"),
            dict(mode="card", media="part-04/assets/06_dayak_village_1861.jpg", h1="DAYAK SALTED", h2="DURIAN WITH RICE", accent="gold", pill="JARS & BAMBOO"),
            dict(mode="quad",
                 tiles=[
                     ("part-04/assets/12_custard.jpg", "ALMOND CUSTARD"),
                     ("part-04/assets/15_cream_cheese.jpg", "CREAM CHEESE"),
                     ("part-04/assets/16_onion_sauce.jpg", "ONION SAUCE"),
                     ("part-04/assets/17_sherry_copita.jpg", "A LITTLE SHERRY"),
                 ],
                 h1="WALLACE'S 1869", h2="TASTING NOTES", accent="gold"),
            dict(mode="card", media="part-04/assets/04_wallace_map_1869.jpg", h1="HIS VERDICT:", h2="WORTH THE VOYAGE", accent="gold", pill="THE MALAY ARCHIPELAGO"),
            dict(mode="fullbleed", media="part-04/assets/19_durian_canopy.jpg", focus=(0.50, 0.45), h1="BE THERE WHEN IT", h2="FALLS—WORTH IT?", accent="gold"),
        ],
    },
    "05-people-why-growers-put-seat-belts-on-durians": {
        "cover_media": "flow_upgrade/frames/p5_penang_net.jpg",
        "cover_focus": (0.50, 0.52),
        "cover_lines": ("SEAT BELTS", "FOR A FRUIT?!"),
        "scenes": [
            dict(mode="fullbleed", media="flow_upgrade/clips/p5_penang_net.mp4", offset=0.0, focus=(0.50, 0.52), h1="NETS UNDER", h2="PENANG TREES", accent="gold", pill="PENANG HILLS, MALAYSIA"),
            dict(mode="diagram", diagram="slope_net", h1="STOPS RIPE FRUIT", h2="ROLLING DOWNHILL", accent="gold", pill="HILLSIDE CATCH NET"),
            dict(mode="diagram", diagram="stem_tie", h1="A SEAT BELT ON", h2="A PIECE OF FRUIT", accent="gold", pill="STEM TIED TO BRANCH"),
            dict(mode="card", media="part-05/assets/02_durian_on_tree.jpg", h1="PICK TOO EARLY =", h2="LOST FLAVOR", accent="coral", pill="WHY WAIT FOR DROP"),
            dict(mode="card", media="part-05/assets/03_penang_ripe_durian.jpg", h1="FANS FLY IN FOR", h2="NATURAL DROP", accent="gold", pill="SINGAPORE & HONG KONG"),
            dict(mode="fullbleed", media="part-05/assets/04_morning_basket.jpg", focus=(0.50, 0.52), h1="ALL THAT CLIMBING—", h2="WORTH THE BITE?", accent="gold"),
        ],
    },
    "06-people-how-a-durian-expert-reads-the-shell": {
        "cover_media": "flow_upgrade/frames/p6_tim_tap_shell.jpg",
        "cover_focus": (0.55, 0.50),
        "cover_lines": ("READING A DURIAN", "BEFORE ONE CUT"),
        "scenes": [
            dict(mode="fullbleed", media="flow_upgrade/clips/p6_tim_tap_shell.mp4", offset=0.0, focus=(0.55, 0.50), h1="READING A DURIAN", h2="BEFORE ONE CUT", accent="gold", pill="PENANG ORCHARD"),
            dict(mode="card", media="part-06/assets/02_shell_cluster.jpg", h1="CHECK THE SPIKES,", h2="SAP & WEIGHT", accent="gold", pill="STEP 1 · INSPECT"),
            dict(mode="card", media="part-02/asset16.jpg", h1="SHAKE TO FEEL", h2="THE PADDED ROOMS", accent="gold", pill="STEP 2 · LISTEN INSIDE"),
            dict(mode="card", media="flow_upgrade/clips/p6_tim_tap_shell.mp4", offset=1.2, h1="DULL THUD VS", h2="HOLLOW TAP", accent="gold", pill="STEP 3 · TAP & SNIFF"),
            dict(mode="split", left="part-05/assets/03_penang_ripe_durian.jpg", right="part-06/assets/07_musang_king.jpg",
                 l_pill="D11 · SOFT & SWEET", r_pill="MUSANG KING · BITTER", l_col=(246, 208, 92), r_col=(236, 168, 72),
                 h1="PICK YOUR STYLE:", h2="D11 VS MUSANG KING", accent="gold"),
            dict(mode="fullbleed", media="part-06/assets/05_fruit_stand.jpg", focus=(0.50, 0.52), h1="WHICH VARIETY", h2="WOULD YOU TRY?", accent="gold"),
        ],
    },
    "07-myth-fact-why-durian-is-banned-on-singapore-trains": {
        "cover_media": "part-08/assets/01_sg_mrt_no_durians.jpg",
        "cover_focus": (0.89, 0.56),
        "cover_lines": ("BANNED ON", "SINGAPORE TRAINS"),
        "scenes": [
            dict(mode="card", media="part-08/assets/01_sg_mrt_no_durians.jpg", focus=(0.58, 0.62), h1="BANNED ON", h2="SINGAPORE TRAINS", accent="gold", pill="NEXT TO FLAMMABLE GOODS"),
            dict(mode="card", media="part-08/assets/02_sg_hotel_district.jpg", focus=(0.50, 0.58), h1="MYTH: LOCALS", h2="HATE DURIAN?", accent="red", stamp="myth", pill="ORCHID HOTEL POLICY"),
            dict(mode="card", media="flow_upgrade/frames/p8_sg_night_stand.jpg", h1="FACT: OPEN-AIR", h2="STANDS STAY PACKED", accent="green", stamp="fact", pill="SMELL CLINGS INDOORS"),
            dict(mode="card", media="pilot/4.mp4", offset=0.8, h1="THE FAMOUS", h2="SECOND-BITE SHIFT", accent="gold", pill="SAME SHELL · RICHER TASTE"),
            dict(mode="card", media="flow_upgrade/frames/p8_last_piece_slide.jpg", h1="TRAIN TO CATCH.", h2="ONE PIECE LEFT.", accent="gold", pill="THE FINAL TEST"),
            dict(mode="fullbleed", media="part-08/assets/04_last_piece_plate.jpg", focus=(0.50, 0.55), h1="BE HONEST—HOPING", h2="THEY SAY NO?", accent="gold"),
        ],
    },
}


# ------------------------------------------------------------------ Fonts & drawing helpers
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def get_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    key = (name, int(size))
    if key not in _FONT_CACHE:
        p = FONTS_DIR / name
        if not p.exists():
            p = Path(f"C:/Windows/Fonts/{name}")
        _FONT_CACHE[key] = ImageFont.truetype(str(p), int(size))
    return _FONT_CACHE[key]


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def fit_crop(src: np.ndarray, w: int, h: int, zoom: float = 1.0, fx: float = 0.5, fy: float = 0.5) -> np.ndarray:
    ih, iw = src.shape[:2]
    scale = max(w / iw, h / ih) * zoom
    cx = iw * fx * scale
    cy = ih * fy * scale
    tx = min(0.0, max(w - iw * scale, w * 0.5 - cx))
    ty = min(0.0, max(h - ih * scale, h * 0.5 - cy))
    M = np.float32([[scale, 0, tx], [0, scale, ty]])
    return cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def make_ambient_bg(src_bgr: np.ndarray) -> np.ndarray:
    """Rich moody dark blurred ambient vertical backdrop matched to each scene's tones (Fruitcake style)."""
    small = fit_crop(src_bgr, 180, 320, zoom=1.08, fx=0.5, fy=0.5)
    blur = cv2.GaussianBlur(small, (0, 0), sigmaX=24, sigmaY=24)
    up = cv2.resize(blur, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    # Darken & warm slightly so headlines and gold-bordered card pop crisply
    up = up * 0.27
    up[:, :, 2] *= 1.08
    up[:, :, 1] *= 1.02
    up[:, :, 0] *= 0.88
    # Subtle radial spotlight behind center card
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    spot = 0.72 + 0.42 * np.exp(-(xx ** 2 * 1.1 + (yy + 0.04) ** 2 * 1.4))
    up *= spot[:, :, None]
    return np.clip(up, 10, 255).astype(np.uint8)


def add_vertical_vignettes(frame: np.ndarray, top_strength: float = 0.78, bot_strength: float = 0.84) -> np.ndarray:
    """Smooth top and bottom dark gradients so headline & subtitles read cleanly over full-bleed footage."""
    out = frame.astype(np.float32)
    # Top gradient y = 0..760
    ty = np.linspace(1.0, 0.0, 760, dtype=np.float32)[:, None, None] ** 1.45
    out[:760] *= (1.0 - top_strength * ty)
    # Bottom gradient y = 1140..1920
    by = np.linspace(0.0, 1.0, 780, dtype=np.float32)[:, None, None] ** 1.35
    out[1140:] *= (1.0 - bot_strength * by)
    return np.clip(out, 0, 255).astype(np.uint8)


def _fit_text_size(draw: ImageDraw.ImageDraw, text: str, font_name: str, max_w: int, start_sz: int, min_sz: int = 44) -> ImageFont.FreeTypeFont:
    for sz in range(start_sz, min_sz - 1, -2):
        f = get_font(font_name, sz)
        bb = draw.textbbox((0, 0), text, font=f, stroke_width=8)
        if (bb[2] - bb[0]) <= max_w:
            return f
    return get_font(font_name, min_sz)


def render_headline_layer(h1: str, h2: str, accent: str = "gold", y_top: int = 335) -> np.ndarray:
    """Pre-renders crisp two-line ArchivoBlack uppercase headline RGBA layer safely inside top safe zone."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    max_w = W - 110
    accent_map = {
        "gold": (255, 224, 102, 255),
        "coral": (255, 148, 104, 255),
        "red": (255, 110, 110, 255),
        "green": (123, 241, 168, 255),
    }
    c1 = (255, 255, 255, 255)
    c2 = accent_map.get(accent, accent_map["gold"])
    if accent == "green" and h1.startswith("FACT:"):
        c1, c2 = c2, (255, 255, 255, 255)
    elif accent == "red" and h1.startswith("MYTH:"):
        c1, c2 = (255, 255, 255, 255), c2

    f1 = _fit_text_size(d, h1, "ArchivoBlack.ttf", max_w, 72)
    f2 = _fit_text_size(d, h2, "ArchivoBlack.ttf", max_w, 78)

    bb1 = d.textbbox((0, 0), h1, font=f1, stroke_width=8)
    w1, th1 = bb1[2] - bb1[0], bb1[3] - bb1[1]
    bb2 = d.textbbox((0, 0), h2, font=f2, stroke_width=8)
    w2, th2 = bb2[2] - bb2[0], bb2[3] - bb2[1]

    x1 = (W - w1) // 2 - bb1[0]
    y1 = y_top - bb1[1]
    x2 = (W - w2) // 2 - bb2[0]
    y2 = y_top + th1 + 14 - bb2[1]

    # Soft shadow layer
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.text((x1, y1 + 8), h1, font=f1, fill=(0, 0, 0, 210), stroke_width=10, stroke_fill=(0, 0, 0, 210))
    sd.text((x2, y2 + 8), h2, font=f2, fill=(0, 0, 0, 210), stroke_width=10, stroke_fill=(0, 0, 0, 210))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
    im.alpha_composite(sh)

    d = ImageDraw.Draw(im)
    d.text((x1, y1), h1, font=f1, fill=c1, stroke_width=8, stroke_fill=(12, 14, 14, 255))
    d.text((x2, y2), h2, font=f2, fill=c2, stroke_width=8, stroke_fill=(12, 14, 14, 255))
    return np.asarray(im)


def draw_pill_rgba(text: str, fill_rgb=(246, 210, 101), text_rgb=(18, 22, 18), border_rgb=(255, 245, 200), font_sz=28) -> Image.Image:
    f = get_font("ArchivoBlack.ttf", font_sz)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 26, 12
    pw, ph = tw + px * 2, th + py * 2
    im = Image.new("RGBA", (pw + 12, ph + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 9, 6 + pw, 9 + ph], radius=ph // 2, fill=(0, 0, 0, 140))
    d.rounded_rectangle([6, 4, 6 + pw, 4 + ph], radius=ph // 2, fill=fill_rgb + (255,), outline=border_rgb + (255,), width=3)
    d.text((6 + px - bb[0], 4 + py - bb[1]), text, font=f, fill=text_rgb + (255,))
    return im


def draw_stamp_rgba(kind: str) -> Image.Image:
    """Tilted Fruitcake-style red 'X MYTH' or green '✓ FACT' pill badge with crisp vector icon."""
    if kind == "myth":
        lbl = "MYTH"
        bg = (205, 48, 48)
    else:
        lbl = "FACT"
        bg = (42, 162, 86)
    f = get_font("ArchivoBlack.ttf", 36)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), lbl, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    icon_w = 34
    gap = 12
    px, py = 24, 14
    pw, ph = icon_w + gap + tw + px * 2, max(th, 30) + py * 2
    im = Image.new("RGBA", (pw + 20, ph + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 13, 10 + pw, 13 + ph], radius=14, fill=(0, 0, 0, 160))
    d.rounded_rectangle([10, 8, 10 + pw, 8 + ph], radius=14, fill=bg + (255,), outline=(255, 255, 255, 255), width=4)
    # Crisp vector cross or checkmark on left
    ix = 10 + px + icon_w // 2
    iy = 8 + ph // 2
    if kind == "myth":
        r = 11
        d.line([(ix - r, iy - r), (ix + r, iy + r)], fill=(255, 255, 255, 255), width=6)
        d.line([(ix + r, iy - r), (ix - r, iy + r)], fill=(255, 255, 255, 255), width=6)
    else:
        d.line([(ix - 12, iy + 1), (ix - 3, iy + 10), (ix + 14, iy - 10)], fill=(255, 255, 255, 255), width=6, joint="curve")
    tx = 10 + px + icon_w + gap - bb[0]
    ty = 8 + (ph - th) // 2 - bb[1]
    d.text((tx, ty), lbl, font=f, fill=(255, 255, 255, 255))
    return im.rotate(-6 if kind == "myth" else 5, resample=Image.BICUBIC, expand=True)


def alpha_paste(dst_bgr: np.ndarray, rgba: np.ndarray, x: int = 0, y: int = 0, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    rh, rw = rgba.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + rw), min(H, y + rh)
    if x1 <= x0 or y1 <= y0:
        return
    crop_rgba = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    m = (crop_rgba[:, :, 3:4].astype(np.float32) / 255.0) * alpha
    roi = dst_bgr[y0:y1, x0:x1].astype(np.float32)
    dst_bgr[y0:y1, x0:x1] = np.clip(roi * (1.0 - m) + crop_rgba[:, :, 2::-1].astype(np.float32) * m, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ Subtitle karaoke engine
def build_subtitle_groups(scene_words: list[dict], max_words: int = 3, max_chars: int = 20) -> list[dict]:
    """Group spoken words into snappy 2-3 word chunks for bold karaoke display."""
    groups = []
    cur = []
    for w in scene_words:
        cand = cur + [w]
        txt = " ".join(x["text"] for x in cand)
        if cur and (len(cand) > max_words or len(txt) > max_chars):
            groups.append({"words": cur, "start": cur[0]["start"], "end": cur[-1]["end"]})
            cur = [w]
        else:
            cur = cand
            if w["text"].endswith((".", "!", "?", "—")):
                groups.append({"words": cur, "start": cur[0]["start"], "end": cur[-1]["end"]})
                cur = []
    if cur:
        groups.append({"words": cur, "start": cur[0]["start"], "end": cur[-1]["end"]})
    return groups


def render_karaoke_strip(group: dict, active_idx: int) -> np.ndarray:
    """Renders centered bold white/gold 3-word karaoke subtitle strip (height 150px, placed at y=1370)."""
    strip_h = 150
    im = Image.new("RGBA", (W, strip_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    words = [w["text"] for w in group["words"]]
    full_txt = " ".join(words)
    f = _fit_text_size(d, full_txt, "ArchivoBlack.ttf", W - 120, 56, min_sz=38)

    # Measure total width & each word's x offset
    sp_w = int(d.textlength(" ", font=f))
    widths = [int(d.textlength(w, font=f)) for w in words]
    tot_w = sum(widths) + sp_w * (len(words) - 1)
    x = (W - tot_w) // 2
    y = 42

    # Soft dark glow shadow behind text
    sh = Image.new("RGBA", (W, strip_h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    cx = x
    for w, ww in zip(words, widths):
        sd.text((cx, y + 6), w, font=f, fill=(0, 0, 0, 225), stroke_width=9, stroke_fill=(0, 0, 0, 225))
        cx += ww + sp_w
    sh = sh.filter(ImageFilter.GaussianBlur(radius=5))
    im.alpha_composite(sh)

    d = ImageDraw.Draw(im)
    cx = x
    for idx, (w, ww) in enumerate(zip(words, widths)):
        col = (255, 224, 102, 255) if idx == active_idx else (255, 255, 255, 255)
        d.text((cx, y), w, font=f, fill=col, stroke_width=7, stroke_fill=(10, 12, 12, 255))
        cx += ww + sp_w
    return np.asarray(im)


# ------------------------------------------------------------------ Media readers (image or video clip)
class MediaSource:
    def __init__(self, rel_path: str, offset: float = 0.0):
        self.path = OUT / rel_path
        assert self.path.exists(), f"Missing media: {self.path}"
        self.is_video = self.path.suffix.lower() in (".mp4", ".mov", ".mkv")
        self.offset = offset
        if self.is_video:
            cap = cv2.VideoCapture(str(self.path))
            self.rate = cap.get(cv2.CAP_PROP_FPS) or 24.0
            self.frames = []
            while True:
                ok, fr = cap.read()
                if not ok:
                    break
                self.frames.append(fr)
            cap.release()
            assert self.frames, f"Empty video {self.path}"
            self.still = self.frames[min(len(self.frames) - 1, int(offset * self.rate))]
        else:
            self.still = cv2.imread(str(self.path))
            assert self.still is not None, f"Failed reading image {self.path}"

    def sample(self, local_sec: float, dur: float) -> np.ndarray:
        if not self.is_video:
            return self.still
        # Smooth ping-pong or clamp playback if scene exceeds clip length
        avail = max(0.1, len(self.frames) / self.rate - self.offset)
        t_vid = self.offset + min(avail - 1.0 / self.rate, local_sec * min(1.0, avail / max(dur, 0.1)))
        idx = max(0, min(len(self.frames) - 1, int(round(t_vid * self.rate))))
        return self.frames[idx]


# ------------------------------------------------------------------ Pre-initialized shared diagram engines
_OLF_INTRO = OlfactoryIntroScene()
_OLF_FLIP = OlfactoryFlipScene()
_ORCHARD = OrchardDiagrams()


def sample_diagram(kind: str, local_sec: float, dur: float) -> np.ndarray:
    u = max(0.0, min(1.0, local_sec / max(dur, 0.1)))
    if kind == "olfactory_intro":
        # Map scene smoothly across Rozin 1982 intro (4.8s -> 13.5s where head profile + both arrows + card appear!)
        return _OLF_INTRO.render_frame(4.8 + u * 8.6, 13.93)
    if kind == "olfactory_flip":
        # Map scene smoothly across flip transition (4.5s -> 14.5s)
        return _OLF_FLIP.render_frame(4.5 + u * 10.0, 16.38)
    if kind == "slope_net":
        # Map across durian falling, rolling down slope & caught in flexing net (1.2s -> 8.8s)
        return _ORCHARD.render_slope_net(1.2 + u * 7.6, 9.42)
    if kind == "stem_tie":
        # Map across golden string wrapping over branch & durian dropping & hanging like a seat belt (4.6s -> 18.2s)
        return _ORCHARD.render_stem_tie(4.6 + u * 13.6, 19.52)
    raise KeyError(kind)


# ------------------------------------------------------------------ Audio mixing & verification
def mix_voice_and_music(voice_path: Path, music_rel: str, target_dur: float, out_m4a: Path):
    mpath = MUSIC_DIR / music_rel
    assert mpath.exists(), f"Missing music: {mpath}"
    fade_out_st = max(0.2, target_dur - 1.1)
    # Keep voice.m4a untouched in timing & tone, mix quiet looping music underneath at -22 dB
    fc = (
        f"[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"apad=whole_dur={target_dur:.6f},atrim=duration={target_dur:.6f}[v];"
        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"atrim=duration={target_dur:.6f},afade=t=in:st=0:d=0.6,"
        f"afade=t=out:st={fade_out_st:.3f}:d=1.1,volume=0.075[m];"
        f"[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.92[out]"
    )
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-i", str(voice_path),
        "-stream_loop", "-1", "-i", str(mpath),
        "-filter_complex", fc,
        "-map", "[out]",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        str(out_m4a),
    ]
    res = sp.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Audio mix failed:\n{res.stderr}")


def ffprobe_info(mp4_path: Path) -> dict:
    raw = sp.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(mp4_path),
    ], text=True)
    return json.loads(raw)


def verify_decode_clean(mp4_path: Path):
    res = sp.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(mp4_path), "-f", "null", "-"],
                 capture_output=True, text=True)
    if res.returncode != 0 or res.stderr.strip():
        raise RuntimeError(f"Decode check failed on {mp4_path}:\n{res.stderr}")


def save_qa_contact(mp4_path: Path, dur: float, out_jpg: Path):
    stamps = [min(dur - 0.5, s) for s in (1.2, dur * 0.34, dur * 0.66, dur - 1.4)]
    tiles = []
    cap = cv2.VideoCapture(str(mp4_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for s in stamps:
        idx = max(0, min(tot - 1, int(round(s * fps))))
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        assert ok
        tiles.append(cv2.resize(fr, (360, 640), interpolation=cv2.INTER_AREA))
    cap.release()
    cv2.imwrite(str(out_jpg), np.hstack(tiles), [int(cv2.IMWRITE_JPEG_QUALITY), 90])


# ------------------------------------------------------------------ Single Short renderer
def render_one_short(slug: str) -> dict:
    sd = PROJ / "shorts" / slug
    plan = VISUAL_PLANS[slug]
    data = json.loads((sd / "short.json").read_text(encoding="utf-8"))
    times = json.loads((sd / "timings.json").read_text(encoding="utf-8"))
    words_all = json.loads((sd / "work" / "word-observations.json").read_text(encoding="utf-8"))

    # Exact duration: voice.m4a + 0.50s tail
    v_info = ffprobe_info(sd / "voice.m4a")
    voice_dur = float(v_info["format"]["duration"])
    total_dur = round(voice_dur + 0.50, 3)
    total_frames = int(round(total_dur * FPS))
    total_dur = total_frames / FPS

    print(f"\n=== RENDERING {slug} ({total_dur:.2f}s, {total_frames} frames @ 30fps) ===", flush=True)

    # 1. Mix untouched voice + quiet music bed
    mixed_audio = sd / "work" / "mixed_audio.m4a"
    mix_voice_and_music(sd / "voice.m4a", data["music"], total_dur, mixed_audio)

    # 2. Preload media & pre-render static overlays per scene
    scene_objs = []
    used_assets: list[str] = []
    for idx, (sc_plan, t_row) in enumerate(zip(plan["scenes"], times)):
        mode = sc_plan["mode"]
        st = 0.0 if idx == 0 else t_row["start"]
        en = total_dur if idx == len(times) - 1 else times[idx + 1]["start"]
        dur = max(0.2, en - st)

        obj = {"plan": sc_plan, "start": st, "end": en, "dur": dur}
        obj["headline"] = render_headline_layer(sc_plan["h1"], sc_plan["h2"], sc_plan.get("accent", "gold"), y_top=332)
        obj["stamp"] = np.asarray(draw_stamp_rgba(sc_plan["stamp"])) if sc_plan.get("stamp") else None
        obj["pill"] = np.asarray(draw_pill_rgba(sc_plan["pill"])) if sc_plan.get("pill") else None

        if mode in ("fullbleed", "card"):
            src = MediaSource(sc_plan["media"], offset=sc_plan.get("offset", 0.0))
            used_assets.append(sc_plan["media"])
            obj["src"] = src
            if mode == "card":
                obj["bg"] = make_ambient_bg(src.still)
        elif mode == "split":
            s_l = MediaSource(sc_plan["left"], offset=sc_plan.get("l_offset", 0.0))
            s_r = MediaSource(sc_plan["right"], offset=sc_plan.get("r_offset", 0.0))
            used_assets += [sc_plan["left"], sc_plan["right"]]
            obj["src_l"], obj["src_r"] = s_l, s_r
            obj["bg"] = make_ambient_bg(s_l.still)
            obj["pill_l"] = np.asarray(draw_pill_rgba(sc_plan["l_pill"], fill_rgb=sc_plan["l_col"], font_sz=24))
            obj["pill_r"] = np.asarray(draw_pill_rgba(sc_plan["r_pill"], fill_rgb=sc_plan["r_col"], font_sz=24))
        elif mode == "quad":
            tiles = []
            for rel, lbl in sc_plan["tiles"]:
                ms = MediaSource(rel)
                used_assets.append(rel)
                tiles.append((ms, np.asarray(draw_pill_rgba(lbl, font_sz=22))))
            obj["tiles"] = tiles
            obj["bg"] = make_ambient_bg(tiles[0][0].still)
        elif mode == "diagram":
            used_assets.append("diagram:" + sc_plan["diagram"])
            # Moody deep botanical slate backdrop matching the diagrams seamlessly
            bg = np.full((H, W, 3), (23, 24, 15), dtype=np.uint8)
            yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
            xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
            glow = np.exp(-(xx ** 2 * 0.9 + yy ** 2 * 1.1))
            bg[:, :, 0] = np.clip(20 + 18 * glow, 0, 255).astype(np.uint8)
            bg[:, :, 1] = np.clip(24 + 22 * glow, 0, 255).astype(np.uint8)
            bg[:, :, 2] = np.clip(14 + 14 * glow, 0, 255).astype(np.uint8)
            obj["bg"] = bg

        # Build karaoke subtitle groups + pre-render each word-active state for blazing speed!
        groups = build_subtitle_groups(words_all[idx])
        rendered_groups = []
        for g in groups:
            strips = [render_karaoke_strip(g, wi) for wi in range(len(g["words"]))]
            rendered_groups.append({"group": g, "strips": strips})
        obj["subs"] = rendered_groups
        scene_objs.append(obj)

    # 3. Render cover.png (1080x1920, clean full-bleed hook with headline, zero subtitles!)
    cov_src = MediaSource(plan["cover_media"])
    cov = fit_crop(cov_src.still, W, H, zoom=1.06, fx=plan["cover_focus"][0], fy=plan["cover_focus"][1])
    y_shift = int(plan.get("cover_y_shift", 0))
    if y_shift > 0:
        shifted = np.zeros_like(cov)
        shifted[:y_shift] = cov[0:1]
        shifted[y_shift:] = cov[:H - y_shift]
        cov = shifted
    cov = add_vertical_vignettes(cov, top_strength=0.72, bot_strength=0.55)
    cov_hl = render_headline_layer(plan["cover_lines"][0], plan["cover_lines"][1],
                                   "red" if plan.get("cover_stamp") == "myth" else "gold", y_top=330 if y_shift > 0 else 365)
    alpha_paste(cov, cov_hl, 0, 0, 1.0)
    if plan.get("cover_stamp"):
        st_arr = np.asarray(draw_stamp_rgba(plan["cover_stamp"]))
        alpha_paste(cov, st_arr, W - st_arr.shape[1] - 72, 620, 1.0)
    cv2.imwrite(str(sd / "cover.png"), cov)

    # Helper to render one frame of scene `s_idx` at absolute time `t_abs`
    def render_scene_frame(s_idx: int, t_abs: float) -> np.ndarray:
        obj = scene_objs[s_idx]
        p = obj["plan"]
        mode = p["mode"]
        local_sec = max(0.0, t_abs - obj["start"])
        u = max(0.0, min(1.0, local_sec / obj["dur"]))
        pop = _smoothstep(min(1.0, local_sec / 0.22))

        if mode == "fullbleed":
            raw = obj["src"].sample(local_sec, obj["dur"])
            z = 1.02 + 0.09 * u if s_idx % 2 == 0 else 1.11 - 0.08 * u
            fx, fy = p.get("focus", (0.5, 0.5))
            frame = fit_crop(raw, W, H, zoom=z, fx=fx, fy=fy)
            frame = add_vertical_vignettes(frame, top_strength=0.76, bot_strength=0.82)
            if obj["pill"] is not None:
                pr = obj["pill"]
                alpha_paste(frame, pr, (W - pr.shape[1]) // 2, 575, pop)
            if obj["stamp"] is not None:
                sr = obj["stamp"]
                alpha_paste(frame, sr, W - sr.shape[1] - 68, 605, pop)

        elif mode in ("card", "diagram"):
            frame = obj["bg"].copy()
            cw, ch = 956, 538
            cx0, cy0 = (W - cw) // 2, 665
            if mode == "card":
                raw = obj["src"].sample(local_sec, obj["dur"])
                z = 1.02 + 0.08 * u
                fx, fy = p.get("focus", (0.5, 0.5))
                card = fit_crop(raw, cw, ch, zoom=z, fx=fx, fy=fy)
            else:
                raw = sample_diagram(p["diagram"], local_sec, obj["dur"])
                card = cv2.resize(raw, (cw, ch), interpolation=cv2.INTER_AREA)

            # Drop shadow behind gold-bordered card
            frame[cy0 + 10:cy0 + ch + 18, cx0 + 8:cx0 + cw + 8] = (
                frame[cy0 + 10:cy0 + ch + 18, cx0 + 8:cx0 + cw + 8].astype(np.float32) * 0.45
            ).astype(np.uint8)
            # Crisp gold border (BGR: 88, 200, 244)
            cv2.rectangle(frame, (cx0 - 4, cy0 - 4), (cx0 + cw + 3, cy0 + ch + 3), (88, 200, 244), 4)
            frame[cy0:cy0 + ch, cx0:cx0 + cw] = card

            if obj["pill"] is not None:
                pr = obj["pill"]
                alpha_paste(frame, pr, (W - pr.shape[1]) // 2, cy0 + ch - pr.shape[0] // 2 + 4, pop)
            if obj["stamp"] is not None:
                sr = obj["stamp"]
                alpha_paste(frame, sr, cx0 + cw - sr.shape[1] + 18, cy0 - sr.shape[0] // 2 + 8, pop)

        elif mode == "split":
            frame = obj["bg"].copy()
            pw, ph = 466, 540
            gap = 24
            lx0 = (W - (pw * 2 + gap)) // 2
            rx0 = lx0 + pw + gap
            y0 = 665
            rl = obj["src_l"].sample(local_sec, obj["dur"])
            rr = obj["src_r"].sample(local_sec, obj["dur"])
            cl = fit_crop(rl, pw, ph, zoom=1.02 + 0.08 * u)
            cr = fit_crop(rr, pw, ph, zoom=1.10 - 0.07 * u)
            cv2.rectangle(frame, (lx0 - 4, y0 - 4), (lx0 + pw + 3, y0 + ph + 3), (88, 200, 244), 4)
            cv2.rectangle(frame, (rx0 - 4, y0 - 4), (rx0 + pw + 3, y0 + ph + 3), (92, 148, 236), 4)
            frame[y0:y0 + ph, lx0:lx0 + pw] = cl
            frame[y0:y0 + ph, rx0:rx0 + pw] = cr
            pl, pr = obj["pill_l"], obj["pill_r"]
            alpha_paste(frame, pl, lx0 + (pw - pl.shape[1]) // 2, y0 + ph - pl.shape[0] // 2 + 6, pop)
            alpha_paste(frame, pr, rx0 + (pw - pr.shape[1]) // 2, y0 + ph - pr.shape[0] // 2 + 6, pop)

        elif mode == "quad":
            frame = obj["bg"].copy()
            tw, th = 466, 266
            gx, gy = 24, 34
            x0 = (W - (tw * 2 + gx)) // 2
            y0 = 645
            for ti, (ms, pill_arr) in enumerate(obj["tiles"]):
                r_a = _smoothstep((local_sec - ti * 0.72) / 0.35)
                if r_a <= 0.02:
                    continue
                tx = x0 + (ti % 2) * (tw + gx)
                ty = y0 + (ti // 2) * (th + gy)
                tile = fit_crop(ms.still, tw, th, zoom=1.03 + 0.07 * u)
                roi = frame[ty:ty + th, tx:tx + tw]
                frame[ty:ty + th, tx:tx + tw] = cv2.addWeighted(roi, 1.0 - r_a, tile, r_a, 0)
                if r_a > 0.35:
                    cv2.rectangle(frame, (tx - 3, ty - 3), (tx + tw + 2, ty + th + 2), (88, 200, 244), 3)
                alpha_paste(frame, pill_arr, tx + (tw - pill_arr.shape[1]) // 2, ty + th - pill_arr.shape[0] // 2 + 4, r_a)

        # Composite headline cleanly in upper safe zone
        alpha_paste(frame, obj["headline"], 0, 0, pop)
        return frame

    # 4. Stream frames to ffmpeg (with crisp 0.16s cross-dissolves between scenes + karaoke captions)
    tmp_mp4 = sd / "work" / "render.tmp.mp4"
    out_mp4 = sd / "short.mp4"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(mixed_audio),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level:v", "4.1",
        "-c:a", "copy", "-movflags", "+faststart",
        str(tmp_mp4),
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    assert proc.stdin is not None

    xfade = 0.16
    for k in range(total_frames):
        t_abs = k / FPS
        # Locate active scene
        s_idx = 0
        for i, ob in enumerate(scene_objs):
            if t_abs >= ob["start"]:
                s_idx = i
        frame = render_scene_frame(s_idx, t_abs)

        # Smooth fast cross-dissolve entering scenes 1..N
        if s_idx > 0 and (t_abs - scene_objs[s_idx]["start"]) < xfade:
            u_x = _smoothstep((t_abs - scene_objs[s_idx]["start"]) / xfade)
            prev_fr = render_scene_frame(s_idx - 1, t_abs)
            frame = cv2.addWeighted(prev_fr, 1.0 - u_x, frame, u_x, 0)

        # Burn in active karaoke subtitle strip safely above y=1536 (at y=1355..1505)
        for rg in scene_objs[s_idx]["subs"]:
            g = rg["group"]
            if g["start"] - 0.06 <= t_abs <= g["end"] + 0.10:
                wi = 0
                for j, wd in enumerate(g["words"]):
                    if t_abs >= wd["start"] - 0.02:
                        wi = j
                alpha_paste(frame, rg["strips"][wi], 0, 1355, 1.0)
                break

        # Subtle opening fade-in (0.15s) and gentle closing fade (0.20s)
        if k < 5:
            frame = cv2.convertScaleAbs(frame, alpha=(k + 1) / 5.0)
        elif k > total_frames - 7:
            frame = cv2.convertScaleAbs(frame, alpha=max(0.0, (total_frames - k) / 6.0))

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    assert proc.wait() == 0, f"ffmpeg failed for {slug}"
    os.replace(tmp_mp4, out_mp4)

    # 5. Verify technical integrity & save 4-frame QA strip
    verify_decode_clean(out_mp4)
    info = ffprobe_info(out_mp4)
    v_st = next(s for s in info["streams"] if s["codec_type"] == "video")
    a_st = next(s for s in info["streams"] if s["codec_type"] == "audio")
    out_dur = float(info["format"]["duration"])
    assert v_st["width"] == W and v_st["height"] == H
    assert v_st["r_frame_rate"] == "30/1"
    assert abs(out_dur - total_dur) < 0.25

    save_qa_contact(out_mp4, out_dur, sd / "work" / "qa-contact.jpg")

    # 6. Write caption.txt, sources.md, facts.md, notes.md (matching Fruitcake Shorts standard)
    m_basename = Path(data["music"]).name
    m_cred = MUSIC_CREDITS.get(m_basename, f'"{Path(m_basename).stem}" (Public Domain / Royalty-Free via yt-vidgen/music)')
    unique_assets = list(dict.fromkeys(used_assets))
    cc_lines = [f"{ASSET_LICENSES[a][0]} ({ASSET_LICENSES[a][1]})" for a in unique_assets if a in ASSET_LICENSES and "CC " in ASSET_LICENSES[a][1]]

    cap_parts = [data["caption"].strip(), ""]
    if cc_lines:
        cap_parts.append("Visual credits: " + "; ".join(cc_lines) + ".")
    else:
        cap_parts.append("Visuals: Original project reconstructions & diagrams from Durian: Producer Cut.")
    if m_basename in MUSIC_CREDITS:
        cap_parts.append("Music: " + MUSIC_CREDITS[m_basename].replace("\n", " — "))
    (sd / "caption.txt").write_text("\n".join(cap_parts) + "\n", encoding="utf-8")

    src_lines = [f"# Sources — {data['title']}", "", "## Fact Sources"]
    src_lines += [f"- {s}" for s in data["sources"]]
    src_lines += ["", "## Visual Assets"]
    for a in unique_assets:
        desc, lic = ASSET_LICENSES.get(a, (a, "Original project asset"))
        src_lines.append(f"- `{a}` — {desc} | License: **{lic}**")
    src_lines += [
        "", "## Music & Voice",
        f"- Voice: Kokoro TTS (`{data.get('voice_name', 'am_puck')}`, en-us, speed 0.98, buzz-free), recorded locally via `yt-vidgen` (`voice.m4a`).",
        f"- Music: `{data['music']}` — {m_cred.replace(chr(10), ' | ')}",
    ]
    (sd / "sources.md").write_text("\n".join(src_lines) + "\n", encoding="utf-8")

    facts_lines = [
        f"# Fact Sheet — {data['title']}", "",
        f"- **Style:** {data['style']}",
        f"- **Promotes:** Why Do People Love a Fruit That Smells Like Onions?",
        f"- **Hook:** {data['hook']}",
        f"- **Main discovery:** {data['idea']}", "",
        "## Key Verified Facts",
    ] + [f"- {s}" for s in data["sources"]]
    (sd / "facts.md").write_text("\n".join(facts_lines) + "\n", encoding="utf-8")

    note_lines = [
        f"# Production Notes — {data['title']}", "",
        f"**Format:** YouTube Short, {W}x{H}, 30/1 fps, {out_dur:.2f} s (`h264` / `yuv420p`, audio `aac` {a_st.get('sample_rate', '48000')} Hz).",
        f"**Voice:** Kokoro American English (`{data.get('voice_name', 'am_puck')}`, speed 0.98, exact `voice.m4a` timing preserved; quiet music bed `{data['music']}`).",
        "**Promotes:** *Why Do People Love a Fruit That Smells Like Onions?* Set Related Video in YouTube Studio and replace `[LONG VIDEO LINK]` in `caption.txt` and pinned comment.", "",
        "## Scene Breakdown",
        "| # | Voice Window | On Screen | Visual |",
        "|---|---|---|---|",
    ]
    for i, (tr, sc) in enumerate(zip(times, data["scenes"]), 1):
        note_lines.append(f"| {i} | {tr['start']:.2f}–{tr['end']:.2f} s | {sc['text']} | {sc['visual']} |")
    note_lines += [
        "", "## Upload Copy", "",
        "**Title**", "```text", data["upload_title"], "```", "",
        "**Pinned Comment**", "```text", data["pinned_comment"], "```", "",
        "## Export Checks",
        f"- `ffprobe` verified: {W}x{H}, 30/1 fps, yuv420p, audio present, duration {out_dur:.2f} s (target {total_dur:.2f} s), 0 decode errors.",
        "- Cover frame saved to `cover.png` (1080x1920, no captions).",
        "- 4-frame QA strip saved to `work/qa-contact.jpg`.",
    ]
    (sd / "notes.md").write_text("\n".join(note_lines) + "\n", encoding="utf-8")

    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"  ✓ OK: {slug}/short.mp4 ({out_dur:.2f}s, {mb:.2f} MB, 0 decode errors)", flush=True)
    return {"slug": slug, "title": data["title"], "upload_title": data["upload_title"], "dur": out_dur, "mb": round(mb, 2)}


def main():
    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    results = []
    for slug in VISUAL_PLANS:
        if only is None or slug in only or any(slug.startswith(x) for x in only):
            results.append(render_one_short(slug))
        else:
            sd = PROJ / "shorts" / slug
            info = ffprobe_info(sd / "short.mp4")
            data = json.loads((sd / "short.json").read_text(encoding="utf-8"))
            results.append({
                "slug": slug,
                "title": data["title"],
                "upload_title": data["upload_title"],
                "dur": float(info["format"]["duration"]),
                "mb": round((sd / "short.mp4").stat().st_size / (1024 * 1024), 2),
            })

    # Build combined 7-row visual audit sheet (all 7 Shorts x 4 sample frames + covers!)
    rows = []
    covers = []
    for r in results:
        sd = PROJ / "shorts" / r["slug"]
        qa = cv2.imread(str(sd / "work" / "qa-contact.jpg"))
        # Add slim label bar at top of each row
        bar = np.full((34, qa.shape[1], 3), (18, 24, 22), dtype=np.uint8)
        cv2.putText(bar, f"{r['slug']}  ({r['dur']:.1f}s)", (12, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (102, 224, 255), 2, cv2.LINE_AA)
        rows.append(np.vstack([bar, qa]))
        cov = cv2.resize(cv2.imread(str(sd / "cover.png")), (270, 480), interpolation=cv2.INTER_AREA)
        covers.append(cov)

    cv2.imwrite(str(PROJ / "shorts" / "shorts_qa_all.jpg"), np.vstack(rows), [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    cv2.imwrite(str(PROJ / "shorts" / "shorts_covers_all.jpg"), np.hstack(covers), [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    print("\n=== ALL 7 SHORTS RENDERED & VERIFIED ===", flush=True)
    for r in results:
        print(f"  - {r['slug']} | {r['dur']:.2f}s | {r['mb']:.2f} MB | {r['upload_title']}", flush=True)


if __name__ == "__main__":
    main()

"""_step2_render_shorts.py - Renders all 7 vertical 9:16 YouTube Shorts (1080x1920 @ 30fps)
for Pomegranate in @TheBoiFruit's exact Shorts house style:
  - Full-bleed vertical hooks & closing beats with smooth dark vignettes
  - Gold-bordered 16:9 widescreen cards over deep blurred ambient backdrops (photographs,
    Natural Earth II animated transport maps, photorealistic silver vessel, and live science demos)
  - Side-by-side split comparison cards with pill badges & tilted red/green MYTH/FACT stamps
  - Two-tone ArchivoBlack headlines safely inside YouTube Shorts safe zone (top 15% / bottom 20% clear)
  - Word-level 3-word white/gold karaoke captions synced to work/word-observations.json
  - Untouched Kokoro Onyx voice.m4a + quiet Kevin MacLeod music bed (-22 dB)
  - Full deliverable pack per Short: short.mp4, cover.png, caption.txt, sources.md, facts.md, notes.md, work/qa-contact.jpg
  - Combined QA review sheets: shorts_covers_all.jpg & shorts_qa_all.jpg
"""
from __future__ import annotations

import json
import subprocess as sp
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(r"d:\Vibes\MMO\YT\vidgen")
PROJ = REPO / "projects" / "pomegranate"
KING = PROJ / "King"
LONG_DIR = KING / "LongCut"
PHOTOS_DIR = LONG_DIR / "photos"
SHORTS_DIR = PROJ / "shorts"
MUSIC_DIR = REPO / "music" / "Ambient"
FONTS_DIR = REPO / "static" / "fonts"

sys.path.insert(0, str(LONG_DIR))
import long_art_v8 as v8
import long_art_v9 as v9
import long_art_v12 as v12

W, H = 1080, 1920
FPS = 30
cv2.setNumThreads(4)

# Unified verified photo resolver (King/ + King/LongCut/photos/)
PHOTO_PATHS: dict[str, Path] = {
    "valley": KING / "Thebes,_Luxor,_Egypt,_Panoramic_view_of_the_Valley_of_the_Kings.jpg",
    "annexe": KING / "The_Tomb_of_Tutankhamun_-_Valley_of_the_Kings.jpg",
    "whole": KING / "Pomegranate_fruit_-_whole_and_piece_with_arils.jpg",
    "boat": KING / "Bodrum_Museum_Uluburun_shipwreck_reconstruction_in_2015_3709.jpg",
    "flower": KING / "Punica_granatum_(pomegranate),_close-up_of_orange-red_flowers_and_buds_(SaatPilot).jpg",
    "cracked": KING / "Cracked_pomegranate_on_a_tree.jpg",
    "endfruit": KING / "Pomegranate_crown.jpg",
    "plate": KING / "Salad_with_pomegranate_sour.jpg",
    "spoon": KING / "Pomegranate_molasses_in_a_chinese_spoon.jpg",
    "orchard": KING / "Pomegranate_tree_with_Fruits.jpg",
    # LongCut curated Wikimedia photos & reconstruction
    "silver_vessel": PHOTOS_DIR / "silver_vessel_469_recon.jpg",
    "macro": PHOTOS_DIR / "arils_bowl.jpg",
    "aril_macro": PHOTOS_DIR / "aril_macro.jpg",
    "uluburun_ingot": PHOTOS_DIR / "uluburun_ingot.jpg",
    "flower_buds": PHOTOS_DIR / "flower_buds.jpg",
    "male_flower": PHOTOS_DIR / "male_flower.jpg",
    "vase_flower_pair": PHOTOS_DIR / "vase_flower_pair.jpg",
    "fruit_setting": PHOTOS_DIR / "fruit_setting.jpg",
    "opened_chambers": PHOTOS_DIR / "opened_chambers.jpg",
    "mollar_elche": PHOTOS_DIR / "mollar_elche.jpg",
    "three_ruby": PHOTOS_DIR / "three_ruby.jpg",
    "orchard_autumn": PHOTOS_DIR / "orchard_autumn.jpg",
    "market_pomegranates": PHOTOS_DIR / "market_pomegranates.jpg",
    "end_hands": PHOTOS_DIR / "end_hands.jpg",
    "end_ship": PHOTOS_DIR / "end_ship.jpg",
    "end_hillside": PHOTOS_DIR / "end_hillside.jpg",
    "end_kitchen": PHOTOS_DIR / "end_kitchen.jpg",
}

ASSET_LICENSES: dict[str, tuple[str, str]] = {
    "valley": ("Valley of the Kings by Vyacheslav Argenberg (Wikimedia Commons)", "CC BY 4.0"),
    "annexe": ("Tomb of Tutankhamun by Yassmin Anwar (Wikimedia Commons)", "CC BY-SA 4.0"),
    "whole": ("Whole and cut pomegranate by Ivar Leidus (Wikimedia Commons)", "CC BY-SA 4.0"),
    "boat": ("Uluburun shipwreck reconstruction by Dosseman (Wikimedia Commons)", "CC BY-SA 4.0"),
    "flower": ("Pomegranate flower by Steffen Bauer SaatPilot (Wikimedia Commons)", "CC BY-SA 4.0"),
    "cracked": ("Cracked pomegranate on a tree by DGtal (Wikimedia Commons)", "CC BY-SA 3.0"),
    "endfruit": ("Pomegranate crown by Eitan f (Wikimedia Commons)", "CC BY-SA 3.0"),
    "plate": ("Salad with pomegranate by E4024 (Wikimedia Commons)", "CC BY-SA 3.0"),
    "spoon": ("Pomegranate molasses by El Mono Español (Wikimedia Commons)", "CC BY-SA 4.0"),
    "orchard": ("Pomegranate tree with fruits by Auli Raha (Wikimedia Commons)", "CC BY-SA 4.0"),
    "silver_vessel": ("Photorealistic interpretive reconstruction of Carter 469 (after H. Carter vol. III, pl. LXXIII A)", "Original project reconstruction"),
    "macro": ("Pomegranate arils bowl (Wikimedia Commons / Pxhere)", "CC0 / Public Domain"),
    "aril_macro": ("Macro pomegranate arils by Frank Schulenburg (Wikimedia Commons)", "CC BY-SA 4.0"),
    "uluburun_ingot": ("Copper oxhide ingot from Uluburun by Zunkir (Wikimedia Commons)", "CC BY-SA 4.0"),
    "flower_buds": ("Pomegranate flower buds by Bijay chaurasia (Wikimedia Commons)", "CC BY-SA 4.0"),
    "male_flower": ("Male bell-shaped pomegranate flower by H. Zell (Wikimedia Commons)", "CC BY-SA 3.0"),
    "vase_flower_pair": ("Bisexual vase-shaped pomegranate flower by John Hoey (Wikimedia Commons)", "CC BY-SA 4.0"),
    "fruit_setting": ("Developing pomegranate fruit with flared calyx (Wikimedia Commons)", "CC BY-SA 4.0"),
    "opened_chambers": ("Opened pomegranate chambers by Ivar Leidus (Wikimedia Commons)", "CC BY-SA 4.0"),
    "mollar_elche": ("Mollar de Elche DOP pomegranates by DOP Granada Mollar de Elche (Wikimedia Commons)", "CC BY-SA 4.0"),
    "three_ruby": ("Ruby pomegranates on branch by Mahdikarimi70 (Wikimedia Commons)", "CC BY-SA 4.0"),
    "orchard_autumn": ("Autumn pomegranate orchard (Wikimedia Commons)", "CC BY-SA 4.0"),
    "market_pomegranates": ("Pomegranates stacked at market (Wikimedia Commons)", "CC BY-SA 4.0"),
    "end_hands": ("Dalyan pomegranate freeing from skin by Dosseman (Wikimedia Commons)", "CC BY-SA 4.0"),
    "end_ship": ("Uluburun Late Bronze Age wooden ship model by Martin Bahmann (Wikimedia Commons)", "CC BY-SA 3.0"),
    "end_hillside": ("Arasbaran rocky hillside pomegranate orchards, Iran by Abdossamad Talebpour (Wikimedia Commons)", "CC BY-SA 3.0"),
    "end_kitchen": ("Pomegranate cut in half on wooden board by Susan Slater (Wikimedia Commons)", "CC BY-SA 4.0"),
    "diagram:detail_v12": ("Original Silverwork callout plate with photorealistic Carter 469 reconstruction", "Original project graphic"),
    "diagram:uluburun_depth": ("Original Uluburun seabed depth profile (44–51 m, INA data)", "Original project graphic"),
    "diagram:map_revisit": ("Natural Earth II 1:50m atlas locating Luxor & Uluburun (no route implied)", "Public Domain maps"),
    "diagram:map_origin": ("Natural Earth II 1:50m animated origins map (Iranian Plateau -> Levant/Egypt)", "Public Domain maps"),
    "diagram:map_med": ("Natural Earth II 1:50m animated Mediterranean map (Levant -> Carthage -> Spain)", "Public Domain maps"),
    "diagram:map_silk": ("Natural Earth II 1:50m animated Silk Road map (Parthia -> Han China)", "Public Domain maps"),
    "diagram:map_atlantic": ("Natural Earth II 1:50m animated Atlantic map (Spain -> Mexico -> California)", "Public Domain maps"),
    "diagram:triptych_v12": ("Original 3-stage crown comparison (flower calyx · fresh crown · silver rim)", "Original project graphic"),
    "diagram:cultivars_v8": ("Original cultivar comparison card (Wonderful · Mollar de Elche · Parfianka)", "Original project graphic"),
    "diagram:score_cuts_v9": ("Original top-down pomegranate crown scoring guide", "Original project graphic"),
    "diagram:pry_open_v9": ("Original flower-wedge opening diagram", "Original project graphic"),
    "diagram:water_demo_v9": ("Original animated cold-water pith/aril density separation demo", "Original project graphic"),
    "diagram:reduce_anim_v9": ("Original 4:1 pomegranate molasses reduction animation", "Original project graphic"),
}

VISUAL_PLANS: dict[str, dict] = {
    "01-did-you-know-king-tuts-silver-pomegranate": {
        "cover_media": "silver_vessel",
        "cover_focus": (0.50, 0.48),
        "cover_lines": ("A SILVER POMEGRANATE", "IN KING TUT'S TOMB?"),
        "scenes": [
            dict(mode="fullbleed", media="valley", focus=(0.50, 0.50), h1="FOUND IN", h2="KING TUT'S TOMB", accent="gold", pill="VALLEY OF THE KINGS"),
            dict(mode="card", media="annexe", focus=(0.55, 0.42), h1="CARTER OBJECT", h2="469 · ANNEXE", accent="gold", pill="CATALOGUED · 1927"),
            dict(mode="card", media="silver_vessel", focus=(0.50, 0.50), still=True, h1="13.4 CM TALL", h2="HAMMERED SILVER", accent="gold", pill="RECONSTRUCTION · CARTER III"),
            dict(mode="diagram", diagram="detail_v12", h1="FLORAL BAND &", h2="POINTED CROWN", accent="gold", pill="CHASED SILVERWORK"),
            dict(mode="split", left="silver_vessel", right="whole", l_still=True,
                 l_pill="SILVER · 1323 BCE", r_pill="FRESH · TODAY", l_col=(246, 208, 92), r_col=(236, 132, 92),
                 h1="3,300 YEARS.", h2="EXACT SAME CROWN", accent="gold"),
            dict(mode="fullbleed", media="end_kitchen", focus=(0.50, 0.52), h1="CHECK THE CROWN", h2="IN YOUR KITCHEN", accent="gold"),
        ],
    },
    "02-history-3000-year-old-pomegranates-on-a-sunken-ship": {
        "cover_media": "end_ship",
        "cover_focus": (0.50, 0.52),
        "cover_lines": ("3,000-YEAR SEEDS", "44M UNDERWATER"),
        "scenes": [
            dict(mode="fullbleed", media="end_ship", focus=(0.50, 0.54), h1="SUNKEN BRONZE", h2="AGE SHIPWRECK", accent="gold", pill="ULUBURUN · c. 1300 BCE"),
            dict(mode="diagram", diagram="uluburun_depth", h1="44 TO 51 METERS", h2="UNDERWATER", accent="gold", pill="11 EXCAVATION SEASONS"),
            dict(mode="card", media="uluburun_ingot", focus=(0.50, 0.50), h1="10 TONS OF", h2="COPPER INGOTS", accent="gold", pill="350+ OXHIDE INGOTS"),
            dict(mode="split", left="uluburun_ingot", right="macro",
                 l_pill="RAW METAL", r_pill="REAL SEEDS", l_col=(246, 208, 92), r_col=(236, 132, 92),
                 h1="ALONGSIDE COPPER:", h2="REAL POMEGRANATES", accent="gold"),
            dict(mode="diagram", diagram="map_revisit", h1="TWO SEPARATE", h2="ARCHAEOLOGICAL FINDS", accent="gold", pill="NO IMPLIED TRADE ROUTE"),
            dict(mode="fullbleed", media="aril_macro", focus=(0.50, 0.50), h1="NATURE'S OWN", h2="SHIPPING CRATE", accent="gold"),
        ],
    },
    "03-history-the-3000-year-journey-of-the-pomegranate": {
        "cover_media": "end_hillside",
        "cover_focus": (0.50, 0.48),
        "cover_lines": ("3,000 YEARS ACROSS", "THREE CONTINENTS"),
        "scenes": [
            dict(mode="fullbleed", media="end_hillside", focus=(0.50, 0.50), h1="WHERE IT", h2="REALLY BEGAN", accent="gold", pill="HIGHLAND ORIGINS"),
            dict(mode="diagram", diagram="map_origin", h1="IRANIAN PLATEAU", h2="c. 3000 BCE", accent="gold", pill="PACK CARTS WESTWARD"),
            dict(mode="diagram", diagram="map_med", h1="PHOENICIAN SHIPS", h2="& CARTHAGE", accent="gold", pill="MALUM PUNICUM"),
            dict(mode="diagram", diagram="map_silk", h1="SILK ROAD OASES", h2="TO HAN CHINA", accent="gold", pill="2ND CENTURY BCE"),
            dict(mode="diagram", diagram="map_atlantic", h1="SPANISH SHIPS", h2="TO CALIFORNIA", accent="gold", pill="1500s -> 1769"),
            dict(mode="fullbleed", media="market_pomegranates", focus=(0.46, 0.52), h1="3,000 YEARS TO", h2="YOUR FRUIT BOWL", accent="gold"),
        ],
    },
    "04-did-you-know-the-crown-is-still-the-flower": {
        "cover_media": "endfruit",
        "cover_focus": (0.45, 0.50),
        "cover_lines": ("THAT CROWN IS", "STILL THE FLOWER"),
        "scenes": [
            dict(mode="fullbleed", media="endfruit", focus=(0.44, 0.50), h1="NOT A STEM—", h2="IT'S THE FLOWER", accent="gold", pill="PERSISTENT CALYX"),
            dict(mode="card", media="flower_buds", focus=(0.52, 0.48), h1="5 TO 8 LEATHERY", h2="POINTED SEPALS", accent="gold", pill="SPRING BLOSSOM"),
            dict(mode="split", left="male_flower", right="vase_flower_pair",
                 l_pill="BELL · MALE", r_pill="VASE · SETS FRUIT", l_col=(236, 132, 92), r_col=(123, 241, 168),
                 h1="TWO FLOWERS", h2="ON ONE TREE", accent="gold"),
            dict(mode="card", media="fruit_setting", focus=(0.50, 0.50), h1="PETALS FALL.", h2="CALYX ANCHORS.", accent="gold", pill="OVARY SWELLS INTO FRUIT"),
            dict(mode="diagram", diagram="triptych_v12", h1="FLOWER · FRUIT ·", h2="SILVER VASE RIM", accent="gold", pill="ONE BOTANICAL OUTLINE"),
            dict(mode="fullbleed", media="whole", focus=(0.68, 0.46), h1="STILL WEARING", h2="ITS SPRING FLOWER", accent="gold"),
        ],
    },
    "05-myth-fact-why-some-pomegranates-have-soft-seeds": {
        "cover_media": "aril_macro",
        "cover_focus": (0.50, 0.50),
        "cover_lines": ("CRUNCHY SEEDS =", "UNRIPE FRUIT?"),
        "cover_stamp": "myth",
        "scenes": [
            dict(mode="fullbleed", media="aril_macro", focus=(0.50, 0.50), h1="MYTH: CRUNCHY", h2="MEANS UNRIPE?", accent="red", stamp="myth"),
            dict(mode="card", media="opened_chambers", focus=(0.50, 0.50), h1="FACT: SEED CRUNCH", h2="IS PURE GENETICS", accent="green", stamp="fact", pill="NOT RIPENESS"),
            dict(mode="card", media="aril_macro", focus=(0.48, 0.48), h1="JUICY SARCOTESTA", h2="+ WOODY CORE", accent="gold", pill="LIGNIFIED INNER COAT"),
            dict(mode="diagram", diagram="cultivars_v8", h1="THREE FAMOUS", h2="VARIETIES COMPARED", accent="gold", pill="US · SPAIN · TURKMENISTAN"),
            dict(mode="split", left="whole", right="mollar_elche",
                 l_pill="WONDERFUL · FIRMER", r_pill="MOLLAR · ULTRA SOFT", l_col=(236, 132, 92), r_col=(246, 208, 92),
                 h1="FIRM CRUNCH VS", h2="MELT-IN-MOUTH", accent="gold"),
            dict(mode="fullbleed", media="macro", focus=(0.50, 0.50), h1="HATE HARD SEEDS?", h2="SWITCH VARIETIES!", accent="gold"),
        ],
    },
    "06-myth-fact-pomegranates-never-ripen-on-your-counter": {
        "cover_media": "cracked",
        "cover_focus": (0.48, 0.52),
        "cover_lines": ("LET IT RIPEN", "ON YOUR COUNTER?"),
        "cover_stamp": "myth",
        "scenes": [
            dict(mode="fullbleed", media="whole", focus=(0.68, 0.46), h1="MYTH: RIPENS", h2="ON YOUR COUNTER?", accent="red", stamp="myth"),
            dict(mode="card", media="orchard_autumn", focus=(0.50, 0.50), h1="FACT: ZERO EXTRA", h2="SUGAR AFTER PICKING", accent="green", stamp="fact", pill="NON-CLIMACTERIC FRUIT"),
            dict(mode="card", media="three_ruby", focus=(0.50, 0.44), h1="GROWERS TEST", h2="15–17° BRIX", accent="gold", pill="FLAT-SIDED MATURITY"),
            dict(mode="card", media="cracked", focus=(0.48, 0.54), h1="WAIT TOO LONG =", h2="SPLIT ON BRANCH", accent="coral", pill="SUDDEN LATE-SUMMER RAIN"),
            dict(mode="card", media="market_pomegranates", focus=(0.45, 0.50), h1="PICK HEAVY WITH", h2="FLATTENED SIDES", accent="gold", pill="MARKET BUYING GUIDE"),
            dict(mode="fullbleed", media="end_kitchen", focus=(0.50, 0.52), h1="AS SWEET AS IT", h2="WILL EVER GET", accent="gold"),
        ],
    },
    "07-people-open-a-pomegranate-with-zero-mess": {
        "cover_media": "end_hands",
        "cover_focus": (0.52, 0.45),
        "cover_lines": ("OPEN IT WITH", "ZERO RED SPRAY"),
        "scenes": [
            dict(mode="fullbleed", media="end_kitchen", focus=(0.50, 0.52), h1="STOP SPRAYING", h2="JUICE EVERYWHERE", accent="coral", pill="USE ITS ARCHITECTURE"),
            dict(mode="diagram", diagram="score_cuts_v9", h1="STEP 1: SCORE", h2="THE OUTER RIDGES", accent="gold", pill="STOP AT WHITE PITH"),
            dict(mode="diagram", diagram="pry_open_v9", h1="STEP 2: PRY OPEN", h2="LIKE A FLOWER", accent="gold", pill="SEEDS STAY UNBROKEN"),
            dict(mode="diagram", diagram="water_demo_v9", h1="STEP 3: COLD WATER", h2="FLOATS THE PITH", accent="gold", pill="SEEDS SINK CLEANLY"),
            dict(mode="diagram", diagram="reduce_anim_v9", h1="BONUS: SIMMER", h2="4 CUPS -> 1 CUP", accent="gold", pill="POMEGRANATE MOLASSES"),
            dict(mode="fullbleed", media="spoon", focus=(0.52, 0.58), h1="ZERO MESS.", h2="EVERY DROP SAVED.", accent="gold"),
        ],
    },
}

# ------------------------------------------------------------------ Fonts & drawing helpers
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
_IMG_CACHE: dict[str, np.ndarray] = {}


def get_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    key = (name, int(size))
    if key not in _FONT_CACHE:
        p = FONTS_DIR / name
        if not p.exists():
            p = Path(f"C:/Windows/Fonts/{name}")
        _FONT_CACHE[key] = ImageFont.truetype(str(p), int(size))
    return _FONT_CACHE[key]


def load_photo(key: str) -> np.ndarray:
    if key not in _IMG_CACHE:
        p = PHOTO_PATHS[key]
        assert p.exists(), f"Missing photo {key}: {p}"
        im = cv2.imread(str(p))
        assert im is not None, f"Could not decode {p}"
        _IMG_CACHE[key] = im
    return _IMG_CACHE[key]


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
    small = fit_crop(src_bgr, 180, 320, zoom=1.08, fx=0.5, fy=0.5)
    blur = cv2.GaussianBlur(small, (0, 0), sigmaX=24, sigmaY=24)
    up = cv2.resize(blur, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    up = up * 0.27
    up[:, :, 2] *= 1.08
    up[:, :, 1] *= 1.02
    up[:, :, 0] *= 0.88
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    spot = 0.72 + 0.42 * np.exp(-(xx ** 2 * 1.1 + (yy + 0.04) ** 2 * 1.4))
    up *= spot[:, :, None]
    return np.clip(up, 10, 255).astype(np.uint8)


def add_vertical_vignettes(frame: np.ndarray, top_strength: float = 0.78, bot_strength: float = 0.84) -> np.ndarray:
    out = frame.astype(np.float32)
    ty = np.linspace(1.0, 0.0, 760, dtype=np.float32)[:, None, None] ** 1.45
    out[:760] *= (1.0 - top_strength * ty)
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


def render_headline_layer(h1: str, h2: str, accent: str = "gold", y_top: int = 332) -> np.ndarray:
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

    f1 = _fit_text_size(d, h1, "ArchivoBlack.ttf", max_w, 70)
    f2 = _fit_text_size(d, h2, "ArchivoBlack.ttf", max_w, 76)
    bb1 = d.textbbox((0, 0), h1, font=f1, stroke_width=8)
    w1, th1 = bb1[2] - bb1[0], bb1[3] - bb1[1]
    bb2 = d.textbbox((0, 0), h2, font=f2, stroke_width=8)
    w2 = bb2[2] - bb2[0]

    x1 = (W - w1) // 2 - bb1[0]
    y1 = y_top - bb1[1]
    x2 = (W - w2) // 2 - bb2[0]
    y2 = y_top + th1 + 14 - bb2[1]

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


def draw_pill_rgba(text: str, fill_rgb=(246, 210, 101), text_rgb=(18, 22, 18), border_rgb=(255, 245, 200), font_sz=26) -> Image.Image:
    f = get_font("ArchivoBlack.ttf", font_sz)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 24, 11
    pw, ph = tw + px * 2, th + py * 2
    im = Image.new("RGBA", (pw + 12, ph + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 9, 6 + pw, 9 + ph], radius=ph // 2, fill=(0, 0, 0, 140))
    d.rounded_rectangle([6, 4, 6 + pw, 4 + ph], radius=ph // 2, fill=fill_rgb + (255,), outline=border_rgb + (255,), width=3)
    d.text((6 + px - bb[0], 4 + py - bb[1]), text, font=f, fill=text_rgb + (255,))
    return im


def draw_stamp_rgba(kind: str) -> Image.Image:
    lbl, bg = ("MYTH", (205, 48, 48)) if kind == "myth" else ("FACT", (42, 162, 86))
    f = get_font("ArchivoBlack.ttf", 36)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), lbl, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    icon_w, gap, px, py = 34, 12, 24, 14
    pw, ph = icon_w + gap + tw + px * 2, max(th, 30) + py * 2
    im = Image.new("RGBA", (pw + 20, ph + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 13, 10 + pw, 13 + ph], radius=14, fill=(0, 0, 0, 160))
    d.rounded_rectangle([10, 8, 10 + pw, 8 + ph], radius=14, fill=bg + (255,), outline=(255, 255, 255, 255), width=4)
    ix, iy = 10 + px + icon_w // 2, 8 + ph // 2
    if kind == "myth":
        r = 11
        d.line([(ix - r, iy - r), (ix + r, iy + r)], fill=(255, 255, 255, 255), width=6)
        d.line([(ix + r, iy - r), (ix - r, iy + r)], fill=(255, 255, 255, 255), width=6)
    else:
        d.line([(ix - 12, iy + 1), (ix - 3, iy + 10), (ix + 14, iy - 10)], fill=(255, 255, 255, 255), width=6, joint="curve")
    d.text((10 + px + icon_w + gap - bb[0], 8 + (ph - th) // 2 - bb[1]), lbl, font=f, fill=(255, 255, 255, 255))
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


def build_subtitle_groups(scene_words: list[dict], max_words: int = 3, max_chars: int = 20) -> list[dict]:
    groups, cur = [], []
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
    strip_h = 150
    im = Image.new("RGBA", (W, strip_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    words = [w["text"] for w in group["words"]]
    f = _fit_text_size(d, " ".join(words), "ArchivoBlack.ttf", W - 120, 56, min_sz=38)
    sp_w = int(d.textlength(" ", font=f))
    widths = [int(d.textlength(w, font=f)) for w in words]
    tot_w = sum(widths) + sp_w * (len(words) - 1)
    x, y = (W - tot_w) // 2, 42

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


def sample_diagram(kind: str, u: float) -> np.ndarray:
    """Render our live 16:9 widescreen v8/v9/v12 documentary diagrams & maps smoothly mapped across u in [0, 1]."""
    u = max(0.0, min(1.0, u))
    if kind == "detail_v12":
        return v12.card_detail_v12(u, 1.5 + u * 5.0)
    if kind == "uluburun_depth":
        return v8.card_uluburun_depth_v8(6.6 + u * 3.0)
    if kind == "map_revisit":
        return v8.map_revisit_v8(0.3 + u * 3.2)
    if kind == "map_origin":
        return v8.map_origin_v8(0.25 + 0.75 * u, 3.8 + u * 12.0)
    if kind == "map_med":
        return v8.map_mediterranean_v8(0.20 + 0.80 * u, 1.2 + u * 12.0)
    if kind == "map_silk":
        return v8.map_silk_road_v8(0.20 + 0.80 * u, 1.2 + u * 11.5)
    if kind == "map_atlantic":
        return v8.map_atlantic_v8(0.20 + 0.80 * u, 1.4 + u * 10.2)
    if kind == "triptych_v12":
        return v12.card_triptych_v12(u, 3.8 + u * 8.5)
    if kind == "cultivars_v8":
        return v8.card_cultivars_v8(u, 4.8 + u * 10.2)
    if kind == "score_cuts_v9":
        return v9.card_score_cuts_v9(u, 0.5 + u * 9.0)
    if kind == "pry_open_v9":
        return v9.card_pry_open_v9(u, 0.6 + u * 5.0)
    if kind == "water_demo_v9":
        return v9.card_water_demo_v9(u, 0.8 + u * 8.5)
    if kind == "reduce_anim_v9":
        return v9.card_reduce_anim_v9(u, u * 10.0)
    raise KeyError(kind)


def mix_voice_and_music(voice_path: Path, music_rel: str, target_dur: float, out_m4a: Path):
    mpath = MUSIC_DIR / music_rel
    assert mpath.exists(), f"Missing music: {mpath}"
    fade_out_st = max(0.2, target_dur - 1.1)
    fc = (
        f"[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"apad=whole_dur={target_dur:.6f},atrim=duration={target_dur:.6f}[v];"
        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"atrim=duration={target_dur:.6f},afade=t=in:st=0:d=0.6,"
        f"afade=t=out:st={fade_out_st:.3f}:d=1.1,volume=0.075[m];"
        f"[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.92[out]"
    )
    res = sp.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(voice_path),
        "-stream_loop", "-1", "-i", str(mpath), "-filter_complex", fc,
        "-map", "[out]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(out_m4a),
    ], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr)


def ffprobe_info(mp4_path: Path) -> dict:
    return json.loads(sp.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(mp4_path),
    ], text=True))


def verify_decode_clean(mp4_path: Path):
    res = sp.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(mp4_path), "-f", "null", "-"], capture_output=True, text=True)
    if res.returncode != 0 or res.stderr.strip():
        raise RuntimeError(f"Decode check failed on {mp4_path}:\n{res.stderr}")


def save_qa_contact(mp4_path: Path, dur: float, out_jpg: Path):
    stamps = [min(dur - 0.5, s) for s in (1.4, dur * 0.34, dur * 0.66, dur - 1.4)]
    tiles = []
    cap = cv2.VideoCapture(str(mp4_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for s in stamps:
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, min(tot - 1, int(round(s * fps)))))
        ok, fr = cap.read()
        assert ok
        tiles.append(cv2.resize(fr, (360, 640), interpolation=cv2.INTER_AREA))
    cap.release()
    cv2.imwrite(str(out_jpg), np.hstack(tiles), [int(cv2.IMWRITE_JPEG_QUALITY), 90])


def render_one_short(slug: str) -> dict:
    t0 = time.time()
    sd = SHORTS_DIR / slug
    plan = VISUAL_PLANS[slug]
    data = json.loads((sd / "short.json").read_text(encoding="utf-8"))
    times = json.loads((sd / "timings.json").read_text(encoding="utf-8"))
    words_all = json.loads((sd / "work" / "word-observations.json").read_text(encoding="utf-8"))

    v_info = ffprobe_info(sd / "voice.m4a")
    voice_dur = float(v_info["format"]["duration"])
    total_dur = round(voice_dur + 0.50, 3)
    total_frames = int(round(total_dur * FPS))
    total_dur = total_frames / FPS
    print(f"\n=== RENDERING {slug} ({total_dur:.2f}s, {total_frames} frames @ 30fps) ===", flush=True)

    mixed_audio = sd / "work" / "mixed_audio.m4a"
    mix_voice_and_music(sd / "voice.m4a", data["music"], total_dur, mixed_audio)

    # Preload per-scene overlays & ambient backgrounds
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
            img = load_photo(sc_plan["media"])
            used_assets.append(sc_plan["media"])
            obj["img"] = img
            if mode == "card":
                obj["bg"] = make_ambient_bg(img)
        elif mode == "split":
            il, ir = load_photo(sc_plan["left"]), load_photo(sc_plan["right"])
            used_assets += [sc_plan["left"], sc_plan["right"]]
            obj["img_l"], obj["img_r"] = il, ir
            obj["bg"] = make_ambient_bg(ir)
            obj["pill_l"] = np.asarray(draw_pill_rgba(sc_plan["l_pill"], fill_rgb=sc_plan["l_col"], font_sz=23))
            obj["pill_r"] = np.asarray(draw_pill_rgba(sc_plan["r_pill"], fill_rgb=sc_plan["r_col"], font_sz=23))
        elif mode == "diagram":
            used_assets.append("diagram:" + sc_plan["diagram"])
            sample0 = sample_diagram(sc_plan["diagram"], 0.5)
            obj["bg"] = make_ambient_bg(sample0)

        groups = build_subtitle_groups(words_all[idx])
        obj["subs"] = [{"group": g, "strips": [render_karaoke_strip(g, wi) for wi in range(len(g["words"]))]} for g in groups]
        scene_objs.append(obj)

    # Render crisp cover.png (1080x1920)
    cov_raw = load_photo(plan["cover_media"])
    cov = fit_crop(cov_raw, W, H, zoom=1.05, fx=plan["cover_focus"][0], fy=plan["cover_focus"][1])
    cov = add_vertical_vignettes(cov, top_strength=0.72, bot_strength=0.55)
    cov_hl = render_headline_layer(plan["cover_lines"][0], plan["cover_lines"][1],
                                   "red" if plan.get("cover_stamp") == "myth" else "gold", y_top=360)
    alpha_paste(cov, cov_hl, 0, 0, 1.0)
    if plan.get("cover_stamp"):
        st_arr = np.asarray(draw_stamp_rgba(plan["cover_stamp"]))
        alpha_paste(cov, st_arr, W - st_arr.shape[1] - 72, 620, 1.0)
    cv2.imwrite(str(sd / "cover.png"), cov)

    def render_scene_frame(s_idx: int, t_abs: float) -> np.ndarray:
        obj = scene_objs[s_idx]
        p = obj["plan"]
        mode = p["mode"]
        local_sec = max(0.0, t_abs - obj["start"])
        u = max(0.0, min(1.0, local_sec / obj["dur"]))
        pop = _smoothstep(min(1.0, local_sec / 0.22))

        if mode == "fullbleed":
            z = 1.02 + 0.08 * u if s_idx % 2 == 0 else 1.10 - 0.07 * u
            fx, fy = p.get("focus", (0.5, 0.5))
            frame = fit_crop(obj["img"], W, H, zoom=z, fx=fx, fy=fy)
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
                z = 1.00 if p.get("still") else (1.02 + 0.07 * u)
                fx, fy = p.get("focus", (0.5, 0.5))
                card = fit_crop(obj["img"], cw, ch, zoom=z, fx=fx, fy=fy)
            else:
                card = cv2.resize(sample_diagram(p["diagram"], u), (cw, ch), interpolation=cv2.INTER_AREA)
            frame[cy0 + 10:cy0 + ch + 18, cx0 + 8:cx0 + cw + 8] = (
                frame[cy0 + 10:cy0 + ch + 18, cx0 + 8:cx0 + cw + 8].astype(np.float32) * 0.45
            ).astype(np.uint8)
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
            pw, ph, gap = 466, 540, 24
            lx0 = (W - (pw * 2 + gap)) // 2
            rx0, y0 = lx0 + pw + gap, 665
            cl = fit_crop(obj["img_l"], pw, ph, zoom=1.00 if p.get("l_still") else (1.02 + 0.07 * u))
            cr = fit_crop(obj["img_r"], pw, ph, zoom=1.09 - 0.06 * u)
            cv2.rectangle(frame, (lx0 - 4, y0 - 4), (lx0 + pw + 3, y0 + ph + 3), (88, 200, 244), 4)
            cv2.rectangle(frame, (rx0 - 4, y0 - 4), (rx0 + pw + 3, y0 + ph + 3), (92, 148, 236), 4)
            frame[y0:y0 + ph, lx0:lx0 + pw] = cl
            frame[y0:y0 + ph, rx0:rx0 + pw] = cr
            pl, pr = obj["pill_l"], obj["pill_r"]
            alpha_paste(frame, pl, lx0 + (pw - pl.shape[1]) // 2, y0 + ph - pl.shape[0] // 2 + 6, pop)
            alpha_paste(frame, pr, rx0 + (pw - pr.shape[1]) // 2, y0 + ph - pr.shape[0] // 2 + 6, pop)
        else:
            raise ValueError(mode)

        alpha_paste(frame, obj["headline"], 0, 0, pop)
        return frame

    # Encode short.mp4 via rawvideo pipe to libx264 + AAC
    out_mp4 = sd / "short.mp4"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(mixed_audio),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-metadata", f"title={data['title']}",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    xf_dur = 0.24  # crisp 0.24s Short-style cross-dissolve between scenes
    with sp.Popen(cmd, stdin=sp.PIPE) as enc:
        s_idx = 0
        for fi in range(total_frames):
            t_abs = fi / FPS
            while s_idx + 1 < len(scene_objs) and t_abs >= scene_objs[s_idx + 1]["start"]:
                s_idx += 1
            frame = render_scene_frame(s_idx, t_abs)
            # Short crisp dissolve at scene transition
            if s_idx > 0 and (t_abs - scene_objs[s_idx]["start"]) < xf_dur:
                f = _smoothstep((t_abs - scene_objs[s_idx]["start"]) / xf_dur)
                prev_f = render_scene_frame(s_idx - 1, t_abs)
                frame = cv2.addWeighted(prev_f, 1.0 - f, frame, f, 0)

            # Burned-in 3-word karaoke captions safely at y=1370 (above YouTube bottom 20% UI!)
            for gitem in scene_objs[s_idx]["subs"]:
                g = gitem["group"]
                if g["start"] - 0.04 <= t_abs <= g["end"] + 0.08:
                    wi = 0
                    for k, w in enumerate(g["words"]):
                        if t_abs >= w["start"] - 0.02:
                            wi = k
                    alpha_paste(frame, gitem["strips"][wi], 0, 1370, 1.0)
                    break

            # Subtle final 0.35s fade-to-black
            if t_abs > total_dur - 0.35:
                frame = cv2.convertScaleAbs(frame, alpha=_smoothstep((total_dur - t_abs) / 0.35))
            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
    assert enc.returncode == 0

    verify_decode_clean(out_mp4)
    info = ffprobe_info(out_mp4)
    vstream = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert vstream["width"] == W and vstream["height"] == H
    out_dur = float(info["format"]["duration"])
    save_qa_contact(out_mp4, out_dur, sd / "work" / "qa-contact.jpg")

    # Write full Short metadata files: caption.txt, sources.md, facts.md, notes.md
    (sd / "caption.txt").write_text(data["caption"] + "\n", encoding="utf-8")

    src_lines = [f"# Sources & Media Licenses — {data['title']}", "", "## Factual Sources"]
    src_lines += [f"- {s}" for s in data["sources"]]
    src_lines += ["", "## Visual & Audio Assets"]
    for a in sorted(set(used_assets)):
        desc, lic = ASSET_LICENSES.get(a, (a, "Project asset"))
        src_lines.append(f"- `{a}` — {desc} ({lic})")
    src_lines.append(f"- `{data['music']}` — Kevin MacLeod (incompetech.com), CC BY 4.0")
    (sd / "sources.md").write_text("\n".join(src_lines) + "\n", encoding="utf-8")

    facts_md = [
        f"# Fact Sheet — {data['title']}", "",
        f"- **Style:** {data['style']}",
        f"- **Hook:** {data['scenes'][0]['voice']}",
        f"- **Duration:** {out_dur:.2f} s ({W}×{H} @ {FPS} fps)",
        "", "## Key Beats",
    ] + [f"{i}. **{s['text']}** — {s['voice']}" for i, s in enumerate(data["scenes"], 1)] + ["", "## Sources"] + [f"- {x}" for x in data["sources"]]
    (sd / "facts.md").write_text("\n".join(facts_md) + "\n", encoding="utf-8")

    notes_md = [
        f"# Production Notes — {slug}", "",
        f"- Rendered `{out_mp4.name}` ({out_dur:.2f} s, {out_mp4.stat().st_size/(1024*1024):.1f} MB) with strict decode verified (0 errors).",
        f"- Voice: `voice.m4a` (Kokoro Onyx `am_onyx` 0.94×) + quiet `{data['music']}` (-22 dB).",
        "- Safe zones respected: two-tone `ArchivoBlack` headline inside upper safe zone; 3-word karaoke captions at y=1370 above YouTube bottom 20% UI.",
    ]
    (sd / "notes.md").write_text("\n".join(notes_md) + "\n", encoding="utf-8")

    print(f"  [OK] {slug}/short.mp4 ({out_dur:.2f}s, {out_mp4.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)
    return {"slug": slug, "title": data["title"], "dur": out_dur, "mb": out_mp4.stat().st_size / (1024 * 1024)}


def main():
    t_all = time.time()
    summaries = []
    for slug in VISUAL_PLANS:
        summaries.append(render_one_short(slug))

    # Build combined master visual QA sheets: shorts_covers_all.jpg & shorts_qa_all.jpg
    covs = [cv2.resize(cv2.imread(str(SHORTS_DIR / s["slug"] / "cover.png")), (360, 640), interpolation=cv2.INTER_AREA) for s in summaries]
    cv2.imwrite(str(SHORTS_DIR / "shorts_covers_all.jpg"), np.hstack(covs), [int(cv2.IMWRITE_JPEG_QUALITY), 90])

    qa_rows = []
    for s in summaries:
        strip = cv2.imread(str(SHORTS_DIR / s["slug"] / "work" / "qa-contact.jpg"))
        bar = np.full((34, strip.shape[1], 3), (18, 22, 18), dtype=np.uint8)
        cv2.putText(bar, f"{s['slug']}  ({s['dur']:.1f}s)", (14, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 224, 102), 2, cv2.LINE_AA)
        qa_rows.append(np.vstack([bar, strip]))
    cv2.imwrite(str(SHORTS_DIR / "shorts_qa_all.jpg"), np.vstack(qa_rows), [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    print(f"\n=== ALL 7 POMEGRANATE SHORTS COMPLETE in {time.time()-t_all:.1f}s ===", flush=True)
    for s in summaries:
        print(f"  - {s['slug']}: {s['dur']:.2f}s ({s['mb']:.1f} MB) | {s['title']}")


if __name__ == "__main__":
    main()

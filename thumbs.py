"""🖼 Thumbnail designer (plan: channel-log/2026-12-04-thumbnail-designer-plan.md).

The AI paints only the PICTURE (no text, an empty side kept for the words); the browser draws the text with real
fonts (static/fonts) on a 1280x720 canvas and sends the finished image back to be saved. Templates hold everything
except the words and the background, are shared by all projects and live in thumb_templates.json (tracked in git,
so they follow the repo to every computer).

Layer = one line of text. Positions are fractions of the 1280x720 frame; x/y is the anchor point of the line
(its left/centre/right edge, depending on align, and its vertical middle). Words wrapped in *stars* use the
highlight colour.
"""
import json
import re
from io import BytesIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "thumb_templates.json"
FONTS = ["Cinzel", "Playfair Display", "Bebas Neue", "Anton", "Oswald", "Archivo Black"]
W, H = 1280, 720


def L(text, font, size, x, y, color="#ffffff", hi="#ffd400", stroke="#000000", sw=6, shadow=0.6, align="center",
      weight=700, italic=False, upper=True, maxw=0.6):
    return dict(text=text, font=font, size=size, x=x, y=y, color=color, hi=hi, stroke=stroke, sw=sw, shadow=shadow,
                align=align, weight=weight, italic=italic, upper=upper, maxw=maxw)


def T(id, name, best, layers, bg, side="right", character="none", darken="none", strength=0.0, vignette=0.25,
      band=None, divider=False):
    return dict(id=id, name=name, best=best, layers=layers, bg=bg, side=side, character=character,
                fx=dict(darken=darken, strength=strength, vignette=vignette, band=band, divider=divider))


MACRO = ("a photorealistic close-up of {topic}: several whole pieces and one cut open to show the inside, fresh leaves, "
         "rich natural colours, soft daylight, shallow depth of field")

STARTERS = [
    T("classic-history", "Classic History", "The current brand; a famous person in the story",
      [L("THE *SECRET* HISTORY", "Cinzel", 64, .66, .30, maxw=.58), L("of", "Playfair Display", 46, .66, .45,
       italic=True, upper=False, weight=400, sw=4), L("{FRUIT}", "Cinzel", 120, .66, .62, maxw=.6)],
      MACRO + "; on the LEFT THIRD {character}, painted in the traditional art style of that culture and era, waist up, "
              "as a clean cut-out over the photo", side="right", character="script", darken="right", strength=.45),
    T("big-hook", "Big Hook", "A strong number: \"300X SWEETER\"",
      [L("*300X*", "Anton", 210, .70, .40, maxw=.55, sw=8), L("SWEETER", "Anton", 120, .70, .68, maxw=.55, sw=8)],
      "a bright, vivid photorealistic macro of {topic} filling the frame, punchy saturated colours, the main fruit on "
      "the LEFT half", side="right", darken="right", strength=.5),
    T("curiosity-closeup", "Curiosity Close-up", "A strange inside: \"ZERO JUICE?\"",
      [L("ZERO JUICE*?*", "Bebas Neue", 170, .30, .78, hi="#ff2d2d", align="center", maxw=.55, sw=7)],
      "an extreme dramatic close-up of {topic} cut open, the strange inside detail sharp, dark moody background, "
      "subject on the RIGHT side", side="left", darken="left", strength=.35, vignette=.45),
    T("versus", "Versus", "Wild vs supermarket, then vs now",
      [L("WILD", "Archivo Black", 96, .25, .80, hi="#ffd400", maxw=.42), L("*VS*", "Archivo Black", 120, .5, .50,
       color="#ffd400", sw=10, maxw=.2), L("FARMED", "Archivo Black", 96, .75, .80, color="#7CFF6B", maxw=.42)],
      "two-panel split image of {topic}: LEFT half the wild / old form, RIGHT half the modern / cultivated form, "
      "same lighting, clearly different", side="center", divider=True, darken="bottom", strength=.45),
    T("surprise-character", "Surprise Character", "Odd history links (the cosmonaut)",
      [L("SPACE *FOOD*", "Oswald", 130, .68, .40, maxw=.55, sw=7), L("OF THE USSR", "Oswald", 76, .68, .62,
       weight=600, maxw=.55)],
      MACRO + "; on the LEFT THIRD {character}, photorealistic, an unexpected figure next to the fruit, waist up",
      side="right", character="script", darken="right", strength=.45),
    T("ancient-scroll", "Ancient Scroll", "Origin stories, the Silk Road, ancient China",
      [L("Born on the *Silk Road*", "Playfair Display", 78, .64, .45, color="#3b2412", hi="#8a1c12", stroke="#f3e3c0",
         sw=3, shadow=0.0, italic=True, upper=False, maxw=.6)],
      "{topic} resting on old parchment paper with a faded ink map and Chinese ink-brush painting, warm sepia tones, "
      "empty pale parchment on the RIGHT side", side="right", vignette=.35),
    T("dark-secret", "Dark Secret", "Poison, scandal, \"dark history\"",
      [L("THE *DARK* SIDE", "Cinzel", 92, .68, .42, hi="#e0141e", maxw=.58), L("OF {FRUIT}", "Cinzel", 70, .68, .60,
       maxw=.58)],
      "low-key dramatic photo of {topic} in near darkness, a single hard light, deep shadows, ominous mood, subject on "
      "the LEFT", side="right", darken="right", strength=.55, vignette=.6),
    T("map-journey", "Map Journey", "How it spread across the world",
      [L("HOW IT *CONQUERED*", "Oswald", 78, .5, .87, maxw=.9, weight=700), ],
      "a vintage world map with a dotted travel route and arrows, {topic} as a cut-out at the end of the route, aged "
      "paper colours", side="bottom", band=dict(y=.87, h=.20, color="#000000", alpha=.62)),
    T("number-card", "Number Card", "\"1 CLONE\", \"4,000 YEARS\", \"53 MG\"",
      [L("*4,000*", "Anton", 230, .68, .42, hi="#ffd400", maxw=.55, sw=9), L("YEARS OLD", "Oswald", 80, .68, .70,
       weight=600, maxw=.55)],
      "one clean perfect {topic} on a plain soft-coloured studio background, on the LEFT third, lots of empty space",
      side="right"),
    T("question-face", "Question Face", "Taste and smell: \"WHY SO SOUR?\"",
      [L("WHY SO *SOUR?*", "Bebas Neue", 150, .68, .78, color="#ffd400", hi="#ffffff", maxw=.6, sw=7)],
      "a person (no famous or real identifiable person) tasting {topic} with a strong surprised face, the fruit in "
      "hand, shallow focus, person on the LEFT half", side="right", darken="bottom", strength=.4),
    T("museum-label", "Museum Label", "Prestige: \"Fruit of the Gods\", royal fruit",
      [L("FRUIT OF THE *GODS*", "Playfair Display", 72, .5, .86, color="#e8c46a", hi="#ffffff", stroke="#000000",
         sw=2, shadow=.4, maxw=.8)],
      "{topic} displayed as a precious exhibit on a black museum plinth, gallery spotlight, dark elegant room",
      side="bottom", band=dict(y=.86, h=.16, color="#000000", alpha=.8), vignette=.5),
    T("before-after", "Before / After", "Domestication, breeding, \"how it changed\"",
      [L("THEN", "Archivo Black", 80, .25, .14, maxw=.4), L("*→*", "Archivo Black", 140, .5, .5, color="#39d353",
       hi="#39d353", maxw=.2, sw=8), L("NOW", "Archivo Black", 80, .75, .14, maxw=.4)],
      "two-panel comparison of {topic}: LEFT the small wild ancestor, RIGHT the big modern variety, same lighting",
      side="center", divider=True, darken="top", strength=.4),
]


def load_templates():
    if not TEMPLATES.exists():
        save_templates(STARTERS)
    return json.loads(TEMPLATES.read_text(encoding="utf-8"))


def save_templates(items):
    TEMPLATES.write_text(json.dumps(items, indent=1, ensure_ascii=False), encoding="utf-8")


def upsert_template(t):
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,60}", t.get("id") or ""):
        raise ValueError("bad template id")
    items = [x for x in load_templates() if x["id"] != t["id"]]
    items.append(t)
    save_templates(items)
    return items


def delete_template(tid):
    items = [x for x in load_templates() if x["id"] != tid]
    save_templates(items)
    return items


# ----------------------------------------------------------------- AI prompts
HOOKS_PROMPT = """You write YouTube thumbnail hooks for a fruit history documentary: "{title}" (topic: {topic}).
A hook is 2-3 BIG words on the thumbnail that make a scroller curious. It must NOT repeat the video title's words
(the title already sits under the thumbnail); it adds something new: a number, a contrast, a strange fact, a question.
Good: "ONLY ONE CLONE", "300X SWEETER", "ZERO JUICE?", "BANNED IN 1920". Every hook must be true to the story.

Story:
{story}

Return ONLY a JSON array of 5 in a code block:
[{{"hook": "2-3 WORDS", "why": "one short line: the fact behind it"}}]"""

CHARACTERS_PROMPT = """You pick the person to show on a YouTube thumbnail for "{title}" (topic: {topic}).
From the story below, list 4-6 people or figures that could stand next to the fruit. Prefer a SURPRISING contrast
(e.g. a Soviet cosmonaut next to berries) over a generic one (a farmer). No living famous people.

Story:
{story}

Return ONLY a JSON array in a code block:
[{{"name": "short name", "era": "period and place", "look": "English description for an image AI: who, clothing, era, \
pose (waist up)", "why": "why it works on this thumbnail", "surprising": true}}]"""

PLAN_PROMPT = """You design the YouTube thumbnail for a fruit history documentary: "{title}" (topic: {topic}).
Decide three things from the story below.
1. HOOKS: 5 hooks of 2-3 BIG words that make a scroller curious. A hook must NOT repeat the title's words (the title
   sits under the thumbnail); it adds something new: a number, a contrast, a strange fact, a question. Good: "ONLY ONE
   CLONE", "300X SWEETER", "ZERO JUICE?", "BANNED IN 1920". Every hook must be true to the story. Put the best first.
2. TEMPLATE: the layout that suits the best hook, one id from this list:
{templates}
3. CHARACTER: if the template shows a person, one person or figure from the story to stand next to the fruit; prefer
   a SURPRISING contrast over a generic one; no living famous people. English description for an image AI: who,
   clothing, era, pose (waist up), holding or looking at the {topic}. Empty string if the template has no person.

The story, part by part:
{story}

Return ONLY JSON in a code block:
{{"hooks": [{{"hook": "2-3 WORDS", "why": "the fact behind it"}}], "template": "<id>", "character": "<description or empty>",
 "why": "one line: why this hook + layout + person will make people click"}}"""

BG_PROMPT = """Create the BACKGROUND PICTURE for a YouTube thumbnail, 16:9 landscape (1280x720), full frame.
Topic: {topic}. Scene: {scene}.
Composition: {side_rule}
ABSOLUTELY NO TEXT anywhere: no letters, words, numbers, captions, signs, logos or watermark. No borders, no black
bars, fill the whole frame edge to edge. High detail, sharp focus on the subject, rich contrast so it reads at
phone size."""

SIDE_RULE = {
    "right": "keep the RIGHT 55% of the frame calm and uncluttered (it will hold big text); the subject sits left.",
    "left": "keep the LEFT 55% of the frame calm and uncluttered (it will hold big text); the subject sits right.",
    "bottom": "keep the BOTTOM quarter calm and uncluttered (it will hold a text band).",
    "top": "keep the TOP quarter calm and uncluttered (it will hold text).",
    "center": "keep the centre and the bottom fifth calm (text goes there).",
}


def bg_prompt(template, topic, character=""):
    scene = template["bg"].replace("{topic}", topic).replace(
        "{character}", character or "a historical person from the story")
    if "{character}" not in template["bg"] and character:
        scene += f"; include {character}"
    return BG_PROMPT.format(topic=topic, scene=scene, side_rule=SIDE_RULE.get(template.get("side"), SIDE_RULE["right"]))


# ----------------------------------------------------------------- image cleanup
def trim_bars(img, dark=18, min_frac=0.97):
    """Cut black (letterbox / pillarbox) bars: rows/columns at the edges that are almost all near-black."""
    g = img.convert("L")
    w, h = g.size
    px = g.load()
    step = max(1, w // 400)

    def dark_row(y):
        n = sum(1 for x in range(0, w, step) if px[x, y] < dark)
        return n / len(range(0, w, step)) >= min_frac

    def dark_col(x):
        n = sum(1 for y in range(0, h, step) if px[x, y] < dark)
        return n / len(range(0, h, step)) >= min_frac

    top = 0
    while top < h // 4 and dark_row(top):
        top += 1
    bot = h - 1
    while bot > h * 3 // 4 and dark_row(bot):
        bot -= 1
    left = 0
    while left < w // 4 and dark_col(left):
        left += 1
    right = w - 1
    while right > w * 3 // 4 and dark_col(right):
        right -= 1
    if (top, left, bot, right) == (0, 0, h - 1, w - 1):
        return img
    return img.crop((left, top, right + 1, bot + 1))


def clean_background(data, crop_watermark=False):
    """AI picture -> 1280x720 JPEG bytes: black bars trimmed, optionally the bottom-right watermark corner zoomed
    away (Gemini puts a small sparkle there), then filled to 16:9."""
    from PIL import Image, ImageOps
    img = trim_bars(Image.open(BytesIO(data)).convert("RGB"))
    if crop_watermark:  # zoom ~7% toward the top-left: the bottom-right corner leaves the frame, aspect kept
        w, h = img.size
        img = img.crop((0, 0, round(w * 0.93), round(h * 0.93)))
    img = ImageOps.fit(img, (W, H), Image.LANCZOS)
    out = BytesIO()
    img.save(out, "JPEG", quality=92)
    return out.getvalue()


def save_jpeg(img, f: Path):
    """1280x720 JPEG under YouTube's 2 MB limit."""
    from PIL import Image, ImageOps
    img = img.convert("RGB")
    if img.size != (W, H):
        img = ImageOps.fit(img, (W, H), Image.LANCZOS)
    f.parent.mkdir(parents=True, exist_ok=True)
    for q in (92, 85, 75, 65):
        img.save(f, "JPEG", quality=q, optimize=True)
        if f.stat().st_size < 2_000_000:
            break
    return f

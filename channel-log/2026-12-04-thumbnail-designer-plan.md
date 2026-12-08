# Thumbnail designer: plan (not built yet)

Date: 2026-12-04. Status: built 2026-12-04 (all six steps), not yet used on a published video. Pilot video: yuzu.

Where it lives: `thumbs.py` (templates, prompts, cleanup), `static/thumbs.js` (canvas editor), endpoints in
`app.py`, fonts in `static/fonts/`. Templates are in `thumb_templates.json` at the repo root, not `data/`, because
`data/` is git-ignored and the templates must reach every computer.

## Why

A YouTube review of the last four thumbnails said they all follow one formula: a fruit macro, a historical
figure cut out on the left, and a serif "THE ___ HISTORY of ___" title on the right.

| Video | CTR | Views at the time | Meaningful? |
|---|---|---|---|
| Sea Buckthorn (Soviet cosmonaut on the left) | 4.32% | 1,197 | yes |
| Persimmon (scholar) | 3.96% | 14,310 | yes, best performer |
| Mango | 2.84% (first 48h) | 58 | no, too few views |
| Monk Fruit | 0.53% (first 24h) | 14 | no, too few views |

What we took from it:
- The text repeats the title, so the thumbnail tells a scroller nothing new. Use 2–3 word hooks instead,
  e.g. "ONLY ONE CLONE", "300X SWEETER", "ZERO JUICE?".
- A surprising character (the cosmonaut next to berries) beats a generic one. That isn't proven: the
  Persimmon scholar also did well. Test it rather than assume it.
- Black letterbox bars (Monk Fruit) and the AI watermark in the corner are bugs the app should fix.

The root problem in the app: the image AI paints the text itself. That causes misspellings, gives no font
choice, and makes every thumbnail look the same.

## Core idea

The AI makes only the picture, with no text and an empty side left for it. The app adds the text with real
fonts. You design and preview the thumbnail first, using a stand-in background, before spending any AI time.

## Flow

### Step 1: design and preview (no AI image yet)
- A 1280×720 canvas in the 🖼 Thumbnail card, plus a phone-size copy (168×94) to check readability.
- Stand-in background: any project picture (`pics/`), a frame from the rendered video, an earlier AI
  background, or an upload.
- Text: 1–3 lines.
  - 💡 Hook ideas: the AI reads the script and suggests 5 hooks of 2–3 words (text only).
  - A warning appears if a hook repeats words from the video title.
- Styling: font, size, colour, outline, shadow, a highlighted word in a second colour, drag to place.
- Safe-zone overlay: keep text out of the bottom-right corner, where YouTube shows the video length.

### Step 2: AI background
- 🎨 Tạo nền builds the prompt from the design: layout, chosen character (or none), which side to leave
  empty for the text, and "no text, no watermark, full frame".
- It makes 2–4 versions, each dropped into the saved design so you compare them with the text on.
- Automatic cleanup: trim black bars, crop the watermark corner.

### Step 3: save
- 💾 Lưu exports exactly what is on the canvas: 1280×720 JPG, under 2 MB, to `output/thumbnails/`.
- The design is saved too (JSON), so the text can change later without a new background.

## Fonts (bundled, free OFL licence, safe for a monetized channel)

The same font files are used in the browser preview and the saved image.
- Cinzel (the current serif look)
- Playfair Display
- Bebas Neue
- Anton
- Oswald
- Archivo Black

## Templates (pre-defined styles, one-click start)

A template saves everything except the words and the background picture:
- layout, text box positions and sizes;
- font and size for each line, colours and highlight colour, outline and shadow, alignment;
- character setting: pick from the script, none, or a fixed kind;
- background prompt style;
- extras: a channel mark (optional), edge darkening, safe-zone rules.

How templates are used:
- A gallery shows every template as a small preview card drawn on the current video's picture and hook.
- One click applies a template. ⭐ Lưu thành mẫu saves the current design as a new template.
- Templates are shared across all projects, in a channel-wide file such as `data/thumb_templates.json`.
- Templates can be renamed, updated, copied and deleted.

### 12 starter templates

| # | Template | Layout | Font / text style | Background style | Best for |
|---|---|---|---|---|---|
| 1 | Classic History | Character on the left third, 3-line title on the right | Cinzel, white, dark outline | Photoreal macro of the fruit | The current brand; a famous person in the story |
| 2 | Big Hook | Fruit fills the frame, 2–3 huge words | Anton, white, yellow highlight word | Bright macro, darkened behind the text | A strong number: "300X SWEETER" |
| 3 | Curiosity Close-up | One dramatic detail, short question | Bebas Neue, white plus a red "?" | Extreme close-up, cut fruit, dark background | A strange inside: "ZERO JUICE?" |
| 4 | Versus | Split frame, "VS" in the middle | Archivo Black, two colours | Two subjects side by side | Wild vs supermarket, then vs now |
| 5 | Surprise Character | Unexpected figure next to the fruit, 2-word hook | Oswald bold, high contrast | Fruit plus an out-of-place figure | Odd history links (the cosmonaut) |
| 6 | Ancient Scroll | Fruit on old paper or a map, ink-brush title | Playfair Display italic, dark brown | Parchment, map, ink painting | Origin stories, the Silk Road, ancient China |
| 7 | Dark Secret | Low-key moody light, small red hook | Cinzel, red and white | Dark, dramatic shadows | Poison, scandal, "dark history" |
| 8 | Map Journey | Old world map with an arrow path, fruit at the end | Oswald, white on a dark band | Vintage map plus fruit cut-out | How it spread across the world |
| 9 | Number Card | One giant number plus a short label | Anton number, Oswald label | Clean fruit, plain background | "1 CLONE", "4,000 YEARS", "53 MG" |
| 10 | Question Face | Person reacting (tasting, surprised), question text | Bebas Neue, yellow | Person plus fruit, shallow focus | Taste and smell: "WHY SO SOUR?" |
| 11 | Museum Label | Fruit as an exhibit on a plinth, plaque-style text | Playfair Display, gold on black | Museum or gallery lighting | Prestige: "Fruit of the Gods", royal fruit |
| 12 | Before / After | Left wild or old, right modern, arrow | Archivo Black, white plus a green arrow | Two-panel comparison | Domestication, breeding, "how it changed" |

## Character picker

The AI pulls 4–6 candidates from the script, each with its era and why it would stand out
(e.g. "cosmonaut + berries = unexpected"). Each is marked as a surprising contrast or a generic figure.
Options: pick one, type your own, or choose no character.

## Test & Compare pack

Tick any 3 templates and the app makes one thumbnail from each with the same hook, ready for YouTube's
3-way Test & Compare. The default trio is Classic History, Big Hook and Curiosity Close-up. Note the
winners per video in this channel log, so the best template becomes the default over time.

## What changes in the app

| Part | Change |
|---|---|
| `static/fonts/` | The six OFL font files (with their licence files) |
| 🖼 Thumbnail card (`static/index.html`) | Rebuilt around the canvas preview, template gallery and controls |
| `THUMB_PROMPT` (`app.py`) | Picture only: layout hint, empty side for text, chosen character, no text |
| New endpoints | hook ideas, AI background, save composed thumbnail, templates (list/save/delete) |
| Kept | Existing thumbnails, and the old "AI draws everything" mode as a fallback |

## Build order

1. Fonts, canvas preview with project pictures as backgrounds, and save.
2. The template system with the 12 starter templates.
3. 💡 Hook ideas and the title-repeat warning.
4. AI backgrounds that follow each template's layout and style.
5. Character picker.
6. Test & Compare pack.

Steps 1–2 give fonts, exact spelling and one-click styles. Yuzu is the first video to use it.

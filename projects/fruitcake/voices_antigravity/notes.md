# Voice Directing Notes — `fruitcake`

## Overall Approach
- **Persona (George, curious food detective):** Kept delivery calm, warm, and unhurried for both US and non-native English viewers in Southeast Asia. Most blocks stay in `0.95–1.05` speed (full range `0.89–1.06`) and at `pitch: 0` (68 of 111 lines unchanged).
- **Thought blocks & contrast:** Replaced uniform `speed: 1.0` / `pause: 0.35s` lines with flowing 2–3 sentence thought blocks contrasted against isolated short turns, dry punchlines, and viewer questions.
- **Pitch highs and lows:** Applied restrained semitone shifts (`-1.3` to `+1.1`, staying strictly inside `±1.5` so rubberband never sounds processed) to 2–3 key lines per part:
  - **Up (`+0.6` to `+1.1`):** viewer questions, curious pivots, bright reveals, dry-wit surprises.
  - **Down (`-0.5` to `-1.3`):** sober historical facts, myth-busting corrections, grounded sensory setups, weighty conclusions.
  - **Never two lines in a row shifted in the same direction**; always returned to `0` or pivoted directly across a twist (`-` → `+` or `+` → `-`).
- **Pauses & constraints:**
  - `texts/script.md` has **no** `[pause 1s]` (or longer) markers (only `[pause 0.3s]` and `[pause 0.5s]`). All script pause markers were kept at block boundaries with equal or longer pauses, and **every pause across all 15 parts is strictly under `0.9s`** (max `0.75s`).
  - No two consecutive pauses repeat within any part.
  - All 15 parts rendered with zero word/range errors and landed within **±7.0%** of their current lengths (well inside ±10%).
- **Second voice (`bm_fable`):** Not used. No part of the script presents a direct quote, journal excerpt, poem, or proverb read aloud as someone else's words.

## Duration Summary

| Part | Current | Directed | Diff | % Change |
|---:|---:|---:|---:|---:|
| 1 | 48.6s | 45.8s | -2.8s | -5.8% |
| 2 | 53.4s | 53.2s | -0.2s | -0.4% |
| 3 | 61.3s | 57.0s | -4.3s | -7.0% |
| 4 | 51.0s | 51.0s | 0.0s | 0.0% |
| 5 | 52.2s | 53.0s | +0.8s | +1.5% |
| 6 | 51.8s | 50.9s | -0.9s | -1.7% |
| 7 | 52.6s | 50.3s | -2.3s | -4.4% |
| 8 | 54.5s | 54.1s | -0.4s | -0.7% |
| 9 | 56.7s | 56.6s | -0.1s | -0.2% |
| 10 | 61.0s | 59.0s | -2.0s | -3.3% |
| 11 | 51.6s | 50.6s | -1.0s | -1.9% |
| 12 | 52.5s | 55.0s | +2.5s | +4.8% |
| 13 | 57.3s | 55.0s | -2.3s | -4.0% |
| 14 | 48.8s | 47.6s | -1.2s | -2.5% |
| 15 | 46.2s | 46.6s | +0.4s | +0.9% |

## Changes Per Part

- **Part 1 (The Cake That Refused to Die):** Slowed and lowered the dry sensory bite (`0.92`, `pitch -0.7`, `0.62s` pause) with an ellipsis beat (`Honestly...`). Returned to `0` for the strange history setup, lifted the central question (`0.92`, `pitch +1.0`, `0.75s` pause), slowed `"nearly two thousand years ago"` (`0.94`), and dropped the closing detective hook (`0.91`, `pitch -0.8`).
- **Part 2 (What Romans Actually Ate on Long Journeys):** Kept the opening journey and ration list brisk (`1.04–1.05`, `pitch 0`). Lifted slightly on introducing `satura` (`0.95`, `pitch +0.6`, `0.60s`), dropped for the myth-busting distinction (`0.94`, `pitch -0.9`, `0.65s`), returned to `0` for the takeaway, and lifted gently on the closing teaser (`0.97`, `pitch +0.7`).
- **Part 3 (The Recipe Behind the Roman Legend):** Kept the Roman pantry explanation calm (`0.98–0.99`, `pitch 0`). Used a `-` → `+` → `-` contour across the central twist: grounded sensory payoff `"dense, sweet, and filling"` (`0.91`, `pitch -0.6`, `0.72s`), curious question (`0.94`, `pitch +1.0`, `0.62s`), and isolated dry punchline `"Not necessarily."` (`0.90`, `pitch -0.9`, `0.55s`), then returned to `0`.
- **Part 4 (When Dried Fruit Became a Luxury):** Contrasted brisk merchant setup (`1.04`) with slightly heavier scarcity (`0.98`, `pitch -0.6`). Lifted the viewer question (`0.94`, `pitch +1.0`, `0.65s`), returned to `0` for status, and dropped for the weighty conclusion `"Fruit became a sign of wealth, not just a source of sweetness."` (`0.91`, `pitch -0.9`, `0.60s`).
- **Part 5 (Sugar Changes the Entire Recipe):** Added a `0.50s` pause after introducing sugar, then used the deepest, calmest drop in the episode (`0.89`, `pitch -1.3`, `0.72s` pause) for `"And much of that production depended on the forced labour of enslaved Africans."` Returned to `0` for kitchen chemistry, then lifted (`0.92`, `pitch +0.8`) for the bright sensory transformation (`"sweet, bright, and luxurious"`).
- **Part 6 (From Porridge to Something You Could Slice):** Kept medieval pottage and recipe evolution flowing at `pitch 0` (`1.02–1.04`), paused `0.50s` at `[pause 0.3s]`, then lifted `"And what about the word plum?"` (`0.95`, `pitch +0.9`, `0.60s`), dipped slightly for the calm explanation (`0.93`, `pitch -0.5`), and lifted the dry punchline `"So a plum cake could contain no actual plums."` (`0.92`, `pitch +0.9`, `0.62s`).
- **Part 7 (The Fruit Behind the Colourful Pieces):** Opened slower (`0.95`, `pitch 0`) for the dawn orchard, sped up slightly (`1.04`) for peel-boiling steps, then slowed and warmed (`0.90`, `pitch -0.6`, `0.55s`) for `"Slowly, it becomes sweet, translucent, and chewy."` Lifted the synthesis (`0.93`, `pitch +0.7`, `0.58s`), returned to `0` for the trade journey, and grounded the closing (`0.97`, `pitch -0.6`).
- **Part 8 (How Fruitcake Crossed the Oceans):** Brisk cargo list (`1.05`) and transatlantic comparison (`1.00–1.03`) all at `pitch 0`, building to a `0.55s` pause before the weighty isolated turn `"Fruitcake was no longer one fixed recipe."` (`0.91`, `pitch -0.9`, `0.62s`). Returned to `0`, then lifted the closing bridge question (`0.94`, `pitch +0.9`).
- **Part 9 (Queen Victoria and the Christmas Table):** Warm setup (`1.01`) and Victorian context (`1.04`, `0.52s`), then dropped for the myth-busting turn `"But fruitcake didn't begin with Queen Victoria."` (`0.92`, `pitch -0.9`). Lightened slightly on marzipan/icing visuals (`1.02`, `pitch +0.6`, `0.55s` at `[pause 0.3s]`), returned to `0`, and dropped for the ominous-curious teaser `"— the cake that could survive almost anything."` (`0.92`, `pitch -0.8`).
- **Part 10 (The Science of a Cake That Lasts):** Slowed the sensory cupboard opening (`0.94`, `0.50s`), lifted the central question (`0.93`, `pitch +1.0`, `0.68s`), and kept the water-activity science clear at `pitch 0`. Paused `0.55s` before dropping the isolated reality check `"Fruitcake isn't immortal."` (`0.90`, `pitch -1.0`, `0.62s`), returned to `0`, lifted the follow-up question (`0.95`, `pitch +0.8`, `0.58s`), and landed warmly at `pitch 0`.
- **Part 11 (The Strange Tradition of Feeding a Cake):** Measured concept intro (`0.96`) and brisk spirits list (`1.06`) at `pitch 0`, then slowed and deepened (`0.92`, `pitch -0.6`, `0.50s`) for the sensory tasting block (softer fruit, spices, warmth, aroma). Returned to `0`, lifted the dry-wit houseplant question (`0.95`, `pitch +1.1`, `0.72s`), and dropped back to a grounded closing reminder (`0.97`, `pitch -0.6`).
- **Part 12 (Why Fruitcake Became a Joke):** Used `"There's a pause..."` (`0.95`, `0.55s`) for the awkward gift beat, lifted the central question (`0.94`, `pitch +1.0`, `0.68s`), and paired a lower commercial-cake setup (`1.01`, `pitch -0.6`, `0.52s`) directly with the lifted dry punchline `"And honestly, the joke practically wrote itself."` (`0.93`, `pitch +0.9`, `0.65s`), returning to `0` for the hopeful close.
- **Part 13 (Every Country Has Its Own Festive Cake):** Kept the Caribbean sensory opening (`0.94`) and German/Italian tour (`0.96–0.98`) calm at `pitch 0`. Lifted `"Are all these foods fruitcakes?"` (`0.95`, `pitch +1.0`, `0.62s`), dropped the isolated dry answer `"Not quite."` (`0.91`, `pitch -0.9`, `0.50s`), returned to `0`, lifted `"So why do they feel connected?"` (`0.94`, `pitch +0.8`, `0.60s`), and closed at `0`.
- **Part 14 (Finding a Fruitcake Worth Eating):** Visual setup (`1.02`, `0.48s`) into lifted viewer question `"Which one would you choose?"` (`0.93`, `pitch +1.0`, `0.68s`). Sensory buying checks (`0.95–0.96`) and brisk shopping/storage (`1.06`) stay at `pitch 0`. Lowered slightly for the calm insider room-temperature tip (`0.94`, `pitch -0.6`, `0.55s`), then lifted warmly on `"Would you try one?"` (`0.92`, `pitch +0.9`).
- **Part 15 (Two Thousand Years in One Slice):** Warm callback (`1.01`, `0.48s`) into a gently lifted reveal (`0.94`, `pitch +0.7`, `0.42s`). Sweeping history list (`1.05`), modern nuance (`1.00`), and sensory invitation (`0.93`, `0.58s`) at `pitch 0`, followed by a weighty drop on the thesis `"It's a piece of food history."` (`0.90`, `pitch -1.0`, `0.65s`) and a warm lifted outro (`0.97`, `pitch +0.8`).

## Uncertainties & Calm Defaults Chosen
- **Pitch magnitude restraint:** Capped all non-zero shifts between `-1.3` and `+1.1` (instead of pushing near `±1.5` or `±2.0`) to avoid any processed rubberband artifacts while keeping clear highs and lows.
- **End-of-part questions (Parts 8 and 14):** Kept their trailing `pause` at `0.0s` (matching `init` so `pad_end` handles the cut gap cleanly) while giving both a `+0.9` pitch lift so they still feel questioning at the end of the clip.
- **Mid-block `"Why?"` (Part 14) and `"There's a pause..."` (Part 12):** Kept inside their surrounding thought blocks with punctuation (`—`, `...`) rather than splitting into 1–3 word Kokoro calls so intonation doesn't reset abruptly; easy to split if a sharper deadpan stop is preferred after listening.
- **Part 6 dry punchline (`"So a plum cake could contain no actual plums."`):** Chose a lifted twist (`+0.9` after a `-0.5` setup) following the brief's twist pattern; if a deadpan drop (`-0.7`) fits better on ear check, swapping its sign is a single-line change.

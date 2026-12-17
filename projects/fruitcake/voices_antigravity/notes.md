# Voice Direction Notes — `fruitcake`

## Overall approach
- **Persona & rhythm**: Directed George (`bm_george`) as a calm, warm food detective with dry wit. Kept flowing 2–3 sentence thought blocks for setup, lists, and transitions (`1.00–1.07`), contrasted with isolated short lines slowed down (`0.89–0.95`) for central questions, twists, sensory impressions, and dry-wit punchlines.
- **No second voice (`bm_fable`)**: The script contains no direct quotes, journals, proverbs, or ancient texts presented as someone else's words, so every line stays in George's voice.
- **Pause discipline**: `texts/script.md` contains no `[pause 1s]` (or longer) markers — only `[pause 0.3s]` (Parts 1, 2, 6, 9) and `[pause 0.5s]` (Parts 1, 3). Every pause in `sheet.json` is kept strictly under `0.9s` (max `0.75s`), with no three consecutive identical pause values anywhere.
- **Punctuation**: Replaced several colons (`:`) before reveals with em-dashes (`—`) and added two ellipses (`...` in Part 1's closing hook and Part 12's `"There's a pause..."`) to help Kokoro phrase beats naturally without changing a single word.
- **Second pass**: After the initial render, Parts 4 (`61.3s`, +11.3%) and 15 (`57.1s`, +10.7%) slightly exceeded the +10% limit, and Parts 5, 9, and 12 sat close to the ceiling. Gently sped up their setup/list blocks and tightened non-turn pauses (and swapped Part 4's closing `...` for `—`) so all 15 parts land cleanly within `+3.7%` to `+8.7%` of current lengths.

## Timing summary

| Part | Current | Rendered | Delta | Status |
|---|---:|---:|---:|---|
| 1 | 51.6s | 53.5s | +3.7% | Within ±10% |
| 2 | 58.9s | 63.2s | +7.3% | Within ±10% |
| 3 | 65.6s | 68.0s | +3.7% | Within ±10% |
| 4 | 55.1s | 59.9s | +8.7% | Within ±10% |
| 5 | 59.3s | 63.5s | +7.1% | Within ±10% |
| 6 | 57.7s | 62.3s | +8.0% | Within ±10% |
| 7 | 58.2s | 61.4s | +5.5% | Within ±10% |
| 8 | 61.3s | 65.1s | +6.2% | Within ±10% |
| 9 | 61.9s | 66.6s | +7.6% | Within ±10% |
| 10 | 64.6s | 69.4s | +7.4% | Within ±10% |
| 11 | 56.4s | 61.0s | +8.2% | Within ±10% |
| 12 | 59.9s | 64.2s | +7.2% | Within ±10% |
| 13 | 61.0s | 64.6s | +5.9% | Within ±10% |
| 14 | 54.0s | 58.0s | +7.4% | Within ±10% |
| 15 | 51.6s | 55.7s | +7.9% | Within ±10% |

## Per-part direction

- **Part 1 (The Cake That Refused to Die)**: Brisk opening scene (`1.03`), then slowed (`0.95`) for the sensory bite + dry aside (`"Honestly, it's not a promising start."`). Built momentum across the preservation list (`1.04`) into a `0.55s` beat before isolating the central question (`0.92`, `0.75s` pause). Closed with a calm `...` beat before `"stranger than you might expect."` (`0.94`).
- **Part 2 (What Romans Actually Ate on Long Journeys)**: Flowing travel setup and supply list (`1.01–1.04`), slowed (`0.94`) to introduce `satura` clearly, paused `0.6s`, then delivered the myth-busting distinction calmly and slowly (`0.93`, `0.7s` pause) before landing the takeaway with an em-dash.
- **Part 3 (The Recipe Behind the Roman Legend)**: Brisk explanation of dried grapes (`1.03`), slowed for the sensory payoff (`"The result was dense, sweet, and filling."` at `0.91`, `0.7s` pause), then isolated both the skeptical question (`0.94`, `0.65s`) and the dry two-word answer (`"Not necessarily."` at `0.92`, `0.6s`).
- **Part 4 (When Dried Fruit Became a Luxury)**: Brisk port scene and wealthy-kitchen list (`1.06`), isolated the viewer question (`"Why spend so much..."` at `0.95`, `0.6s`), let the key thesis (`"Fruit became a sign of wealth..."`) land alone (`0.93`, `0.6s`), and ended calmly on `"— sugar."` (`0.93`).
- **Part 5 (Sugar Changes the Entire Recipe)**: Kept the sixteenth-century setup flowing (`1.01–1.04`), then slowed sharply (`0.90`) with a respectful `0.75s` silence after `"And much of that production depended on the forced labour of enslaved Africans."` Rebuilt pace on the syrup mechanics (`1.05`), isolated `"The difference was huge."` (`0.91`, `0.6s`), and lingered on `"sweet, bright, and luxurious."` (`0.93`).
- **Part 6 (From Porridge to Something You Could Slice)**: Measured opening on medieval plum pottage (`0.96–1.00`), sped slightly through recipe evolution (`1.04`), paused `0.6s`, then isolated the word-detective question (`"And what about the word plum?"` at `0.93`, `0.65s`) and dry punchline (`"So a plum cake could contain no actual plums."` at `0.91`, `0.75s`).
- **Part 7 (The Fruit Behind the Colourful Pieces)**: Atmospheric, unhurried orchard opening (`0.96`), crisp candying process (`1.04`), then slowed to `0.89` with a `0.65s` pause on the sensory centerpiece (`"Slowly, it becomes sweet, translucent, and chewy."`). Isolated the connecting summary (`0.94`) before widening out to global trade.
- **Part 8 (How Fruitcake Crossed the Oceans)**: Flowing cargo list and transatlantic comparison (`1.01–1.03`), paused `0.55s` to isolate the main thesis (`"Fruitcake was no longer one fixed recipe."` at `0.91`, `0.7s`), and ended slowly on the cliffhanger question (`0.93`, `0.1s` pause + `0.6s` pad_end).
- **Part 9 (Queen Victoria and the Christmas Table)**: Flowing Victorian scene and holiday context (`1.05`), `0.5s` beat into the historical correction (`"But fruitcake didn't begin with Queen Victoria..."` at `0.94`, `0.55s`), brisk practical reasons (`1.05`), calmer decoration detail (`0.99`), and slow dry cliffhanger (`"— the cake that could survive almost anything."` at `0.93`).
- **Part 10 (The Science of a Cake That Lasts)**: Sensory cupboard opening (`0.96`), isolated central question (`0.93`, `0.65s`), measured explanation of `water activity` (`0.94`), brisker preservation mechanics (`1.00–1.03`), then a `0.55s` beat into the isolated punchline (`"Fruitcake isn't immortal."` at `0.90`, `0.7s`) and the closing aging question (`0.94`, `0.6s`) + flavour reveal (`0.95`).
- **Part 11 (The Strange Tradition of Feeding a Cake)**: Calm kitchen opening (`1.01`) and definition (`0.97`), brisk spirits list (`1.03`), then slowed to `0.91` for the three-sentence sensory block (`"The fruit becomes softer. The spices blend together. The alcohol adds warmth and a deep aroma."`), followed by a `0.5s` setup into the dry houseplant joke (`0.95`, `0.75s` pause).
- **Part 12 (Why Fruitcake Became a Joke)**: Brisk present-unwrapping setup (`1.05`) with a `0.5s` beat into `"There's a pause..."` (`0.98`), isolated central question (`0.93`, `0.7s`), brisk twentieth-century taste shift (`1.06`), isolated dry punchline (`"And honestly, the joke practically wrote itself."` at `0.93`, `0.7s`), and calm pivot back to hope (`0.95`).
- **Part 13 (Every Country Has Its Own Festive Cake)**: Slow, sensory Caribbean opening (`0.94`), clear measured pacing across foreign cake names (`stollen`, `marzipan`, `panforte` at `0.95–0.99`), isolated both questions (`"Are all these foods fruitcakes?"` at `0.95`, `0.6s`; `"So why do they feel connected?"` at `0.93`, `0.65s`), and landed the global takeaway slowly (`0.93`).
- **Part 14 (Finding a Fruitcake Worth Eating)**: Clean 2+2 setup of the three cakes leading into the direct viewer question (`"Which one would you choose?"` at `0.92`, `0.75s`). Contrasted slower sensory guidance (`0.96–0.98`) with a brisk logistics block (`1.05`), isolated the room-temperature tip (`0.93`), and closed softly on `"Would you try one?"` (`0.92`, `0.1s` pause + `0.6s` pad_end).
- **Part 15 (Two Thousand Years in One Slice)**: Callback scene (`1.04`) into the warm turn (`"But now you know what's inside that stubborn slice."` at `0.95`, `0.55s`), sweeping historical recap at `1.07` so the list glides cleanly, slowed for the sensory tasting invitation (`0.95`, `0.55s`), isolated the thematic landing (`"It's a piece of food history."` at `0.91`, `0.7s`), and ended with friendly viewer questions (`0.99`, `0.55s`) and a calm sign-off.

## Uncertainties / trade-offs
- **Kokoro ellipsis & em-dash phrasing**: Ellipses (`...` in Part 1 line 7 and Part 12 line 2) and em-dashes (`—` replacing `:` in several reveals) were used to shape calmer beats without adding extra splits. Because I cannot listen to the rendered `.m4a` files directly, worth spot-checking those two ellipsis lines first — if Kokoro pauses too awkwardly on `...`, replacing `...` with `—` or `,` is a one-character fix.
- **Part 13 `"Not quite."`**: Kept `"Not quite."` attached to the following sentence (`"Not quite. They're related festive baking traditions..."`) to avoid repeating the exact standalone pattern used for `"Not necessarily."` in Part 3 and to keep Part 13 from feeling overly choppy alongside its two questions. Splitting `"Not quite."` onto its own line with a `0.5s` pause is an easy alternative if you want a sharper comedic beat there.
- **Overall duration drift (+3.7% to +8.7%)**: Every part runs slightly longer than the flat baseline (still safely inside ±10%) because intentional dramatic pauses and slower delivery on key facts/sensory moments add net time. If the picture edit feels tighter on Part 4 (+8.7%) or Part 11 (+8.2%), bumping their non-turn blocks by `+0.03` will bring them closer to +4–5% without losing the contrast.
- **Closing questions on Parts 8 and 14**: Used `pause: 0.1` on the final line of Parts 8 and 14 so that combined with `pad_end: 0.6s` from `voice.json`, the viewer gets ~0.7s of silence after the question before the next part starts.

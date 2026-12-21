# Voice direction notes: cranberry

## Overview & global choices

- **Persona & pacing:** Directed for George as a calm, warm food detective with dry wit. Most lines remain near neutral speed (`0.95–1.05`) and pitch (`0`), reserving slower delivery (`0.89–0.94`) for sensory moments, names/numbers, and key turns, and brisker delivery (`1.03–1.07`) for light lists, scene-setting, and escalation.
- **Thought blocks & contrast:** Kept 1–3 connected sentences together so Kokoro's intonation flows naturally, splitting out short punchlines, turns, and viewer questions to land on their own after longer flowing blocks.
- **Pitch restraint:** All pitch shifts stay within `-1.1` to `+1.0` semitones, never shifting two consecutive lines in the same direction, and leaving most lines at `0`.
- **Pauses:** `texts/script.md` has no `[pause 1s]` (or longer) markers (only `0.3s` and `0.5s`), so every pause is kept strictly under `0.9s` (max `0.75s`), varied so no three consecutive lines share the same pause, with `0.0s` on the final line of each part (letting `pad_end: 0.6s` handle the natural ending breath).
- **Second voice (`bm_fable`):** Not used. The script has no direct historical quotes, journal entries, poems, or proverbs read aloud as someone else's words (only foreign/historical terms and a nickname spoken by the narrator).
- **Script/init cleanups (punctuation only, exact words unchanged):**
  - Fixed `init`'s accidental sentence split inside `"Senator John F."` / `"Kennedy"` in Part 10 so the name reads smoothly in one breath.
  - Stripped stray markdown italics `*` from `*ibimi*` (Part 2) and `*Shlurp.*` (Part 8) so Kokoro does not stumble on asterisks.

## Length check (all within ±10%)

| Part | Target | Rendered (ffprobe) | Diff |
|---|---:|---:|---:|
| 1 | 50.0s | 53.2s | +6.4% |
| 2 | 66.7s | 68.2s | +2.2% |
| 3 | 61.3s | 62.8s | +2.4% |
| 4 | 52.2s | 56.3s | +7.9% |
| 5 | 49.5s | 50.8s | +2.6% |
| 6 | 61.4s | 64.0s | +4.2% |
| 7 | 55.8s | 58.2s | +4.3% |
| 8 | 55.4s | 55.5s | +0.2% |
| 9 | 56.9s | 61.3s | +7.7% |
| 10 | 62.7s | 64.6s | +3.0% |
| 11 | 51.9s | 54.6s | +5.2% |
| 12 | 59.2s | 61.7s | +4.2% |

## Changes per part

- **Part 1 (`53.2s`):** Slowed the raw-bite sensory description (`0.93–0.95`) with an em-dash before `"almost as acidic as a lemon"`; split out the dry-wit line (`"Honestly, it feels like..."`) alone at `+0.7` with a `0.55s` setup pause and `0.70s` after; sped up the Christmas dinner list (`1.05`); slowed and lifted the central question (`0.92`, `+0.8`, `0.75s` pause); dropped the opening investigative hook (`0.93`, `-0.8`).
- **Part 2 (`68.2s`):** Brisker wetland scene-setting (`1.02`), slowed the close-up berry description (`0.95`) and Indigenous names/translation (`0.93`, removed `*` around `ibimi`); isolated the twist (`"Instead, they turned that harsh sourness into a superpower."`) at `+0.9` after a `0.60s` pause; separated `"Why add berries to meat?"` at `+0.8` with a `0.65s` pause; grounded the closing rhetorical question slightly lower (`0.95`, `-0.6`).
- **Part 3 (`62.8s`):** Kept the crane-flower origin flowing (`1.02`), gave `"Over time, people got lazy..."` a dry-wit lift (`1.04`, `+0.7`); lowered and slowed the 1621 Thanksgiving myth-bust (`0.95`, `-0.7`); pivoted cleanly into the whaler/scurvy story (`0.65s` pause before); lifted the closing Atlantic snack question (`0.95`, `+0.9`).
- **Part 4 (`56.3s`):** Split `"You'll find four tiny, hollow air pockets."` onto its own slow, lifted beat (`0.89`, `+0.8`, `0.55s` before, `0.70s` after); kept the underwater myth-bust brisk (`1.04`); dropped pitch (`-0.7`, `0.94`) on farmers flooding their own fields so the standalone question `"Why would anyone drown their own harvest?"` pops up (`+1.0`, `0.70s` pause); flowed briskly through the paddle/boom harvest (`1.04`) and landed the admiring closer softly (`0.95`, `-0.5`).
- **Part 5 (`50.8s`):** Opened with a lifted surprise beat on the rubber-ball bounce (`0.94`, `+0.8`, `0.65s` pause); kept the 1880s Peg-Leg Webb story steady (`1.0`) and bounce-board mechanics brisk (`1.04`); split out `"Believe it or not, modern packing houses still sort cranberries by bounce today."` slow and matter-of-fact (`0.92`, `-0.6`) before lifting the final grocery-floor question (`0.98`, `+0.9`).
- **Part 6 (`64.0s`):** Warm, brisk living-room scene-setting (`1.03`); split `"Why were people sewing swamp berries onto Christmas trees?"` on its own curious beat (`0.94`, `+0.9`, `0.70s` pause); slowed slightly for the snowy-white/bright-red sensory contrast (`0.95`); isolated `"Zero waste, zero plastic."` as a crisp, grounded punchline (`0.91`, `-0.7`, `0.65s` pause) before the warm closing question (`0.97`, `+0.7`).
- **Part 7 (`58.2s`):** Contrasted the problem setup (`0.99`, `1.04`) against a standalone heavy line `"Every year, mountains of fruit simply rotted."` (`0.91`, `-0.9`, `0.50s` before, `0.70s` after); kept Marcus Urann's 1912 fix clear (`0.97`), slowed slightly for natural pectin (`0.94`), and lifted the holiday-icon payoff (`0.98`, `+0.8`).
- **Part 8 (`55.5s`):** Slowed the sensory can-opening invitation (`0.94`, `0.55s` anticipation pause); removed `*` from `Shlurp.` and delivered the glossy cylinder reveal slowly with a light playful lift (`0.93`, `+0.7`); isolated the packaging dry-wit line (`1.0`, `0.60s` pause); kept the 1930 Ocean Spray history steady (`0.98`); split out the playful ridge-slicing question (`0.99`, `+0.8`, `0.75s` pause) to create maximum contrast with the ominous 1959 cliffhanger (`0.90`, `-1.1`, adding `...` after `"booming"`).
- **Part 9 (`61.3s`):** Opened slow and serious on the date stamp (`0.90`, `-0.9`); delivered the Washington press room bombshell clearly and briskly (`1.01`, `0.60s` pause) so the standalone ironic twist `"Almost the entire American crop was completely clean."` pops cleanly (`0.94`, `+0.9`, `0.70s` pause); sped up the overnight panic (`1.07`), then slowed and lowered Black Monday's toll (`0.97`, `-0.8`); lifted the closing dilemma question (`0.96`, `+0.7`). Re-rendered once to trim total duration from `62.1s` (+9.1%) down to `61.3s` (+7.7%) for safer timing margin.
- **Part 10 (`64.6s`):** Merged the broken `"Senator John F." / "Kennedy"` split into one lively political-spectacle block (`1.03`); isolated `"Imagine a swamp berry turning into a presidential campaign stunt."` at `+0.9`; lowered the near-bankruptcy pivot (`0.96`, `-0.7`); kept the year-round product expansion brisk (`1.03`, `0.60s` pause); lifted and slowed the ironic July payoff (`0.92`, `+0.8`), then settled back to neutral (`0.96`, `0`) for the warm closing aside.
- **Part 11 (`54.6s`):** Steady, relaxed 2020 longboard intro (`1.01`), brisk viral-reach lines (`1.04`), dry callback to flooded bogs (`0.97`, `0.65s` pause); split out the shopping question (`0.95`, `+0.8`, `0.60s` pause); slowed slightly for the sensory buying guide & farmer's test (`0.96`, `0.55s` pause); landed `"If it bounces, it's fresh."` alone, crisp and grounded (`0.90`, `-0.7`).
- **Part 12 (`61.7s`):** Brisk storage tips (`1.04`); slowed the simmering/popping sensory cooking moment (`0.94`); steady full-circle recap (`1.01`, `0.65s` pause); slowed further like a field explorer for the final sniff/taste description (`0.91`, `0.60s` pause); gave `"Not bad for a berry from a swamp."` its own slow, resonant beat (`0.90`, `-0.8`, `0.70s` pause); closed with a warm, lifted comment CTA (`0.98`, `+0.8`).

## Uncertainties & judgement calls

- **Pronunciation of uncommon words (`ibimi`, `Wampanoag`, `Algonquian`, `aminotriazole`, `Urann`, `Apodaca`, `Shlurp`):** `voice.json` has an empty `lexicon`, and per the brief I did not touch `voice.json` or change any script words. I slowed those lines slightly (`0.93–0.97`) for clarity, especially for non-native English listeners; if any specific word sounds awkward in playback, a lexicon override in `voice.json` may help.
- **Part 8 `"Shlurp."`:** Stripped markdown asterisks and kept it attached to `"A glossy, dark-red cylinder..."` at `0.93` speed and `+0.7` pitch so Kokoro treats it as a crisp playful sound beat rather than an isolated one-word restart. If you want an even longer comedic beat right after `"Shlurp."`, it could be split onto its own line with a `0.3s` pause.
- **Part 8 `"Everything was booming... Until one Monday in 1959..."`:** Kept both sentences in one slow, low block (`0.90`, `-1.1`) with an ellipsis instead of splitting `"Everything was booming."` onto a brighter line; I chose the calmer, more ominous transition into Part 9.
- **Part 4 (`+7.9%`) and Part 9 (`+7.7%`):** Both are safely inside the ±10% window, leaning slightly slower than the flat baseline because of intentional dramatic pauses before twists and questions. If the picture edit needs them even closer to 0% delta, nudging the longer explanatory blocks by `+0.02` speed would bring them within ~4%.

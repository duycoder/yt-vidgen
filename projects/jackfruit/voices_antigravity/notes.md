# Voice Direction Notes: jackfruit

## Global Decisions & Uncertainties

- **No `[pause 1s]` markers in script:** `texts/script.md` only contains `[pause 0.3s]` and `[pause 0.5s]` markers (no `[pause 1s]` or longer). Per the fixed constraint ("Everywhere else, keep pauses under 0.9s"), all pauses across the sheet are capped at `0.70s` (with key turns/punchlines/questions at `0.50–0.70s` and normal transitions at `0.20–0.45s`).
- **Second voice (`voice` field):** None used. The script has no direct quotes or archival passages read aloud. (Note also that the project's existing `voice.json` already defaults to `bm_fable`; per the brief, `voice.json` was left untouched.)
- **Italic asterisks stripped:** Removed literal markdown `*...*` around `Artocarpus heterophyllus` (Part 2) and `jaca` / `chakka` (Part 8) so Kokoro phonemizes them cleanly without punctuation artifacts. All words pass `voice_tool.py` exact-word validation.
- **Minimal punctuation edits:** Added a trailing ellipsis in Part 1 (`"But here's the strange part..."`) before the central mystery questions, and one sensory comma in Part 3 (`"a mild taste, and a meaty, fibrous texture"`). Chose the calmer option whenever a line could go either way.
- **Part 5 pacing uncertainty:** Part 5's baseline length (`39.9s` for ~120 words) is unusually brisk compared with the other parts. To stay safely inside `±10%` (`43.5s`, `+9.0%`) while still isolating `cauliflory`, the question, and the dry-wit beat, its descriptive lines run slightly faster (`1.06–1.12`) than the rest of the episode (where 69% of all lines sit in `0.95–1.05`). If Part 5 feels a touch quick relative to Parts 4 and 6, merging lines 5–6 would allow slower speeds within the same duration.
- **Foreign/scientific pronunciation:** `Artocarpus heterophyllus` (Part 2), `cauliflory` (Part 5), and `jaca` / `chakka` (Part 8) were slowed (`0.89–0.97`) for clarity for non-native English listeners; Kokoro's default pronunciation of `chakka` and `Artocarpus heterophyllus` should be spot-checked by ear since `lexicon` in `voice.json` is empty.

---

## Rendered Lengths vs. Target (±10%)

| Part | Target | Rendered | Delta | Lines |
|---:|---:|---:|---:|---:|
| 1 | 45.5s | 42.2s | -7.3% | 6 |
| 2 | 51.4s | 49.5s | -3.7% | 8 |
| 3 | 46.3s | 47.7s | +3.0% | 8 |
| 4 | 46.4s | 46.7s | +0.6% | 8 |
| 5 | 39.9s | 43.5s | +9.0% | 7 |
| 6 | 53.5s | 53.5s | 0.0% | 9 |
| 7 | 49.5s | 48.7s | -1.6% | 8 |
| 8 | 56.4s | 52.4s | -7.1% | 8 |
| 9 | 48.2s | 51.3s | +6.4% | 7 |
| 10 | 50.1s | 50.6s | +1.0% | 8 |
| 11 | 47.5s | 46.4s | -2.3% | 7 |
| 12 | 55.1s | 54.1s | -1.8% | 7 |
| 13 | 48.7s | 50.6s | +3.9% | 8 |
| 14 | 51.0s | 50.0s | -2.0% | 7 |
| 15 | 48.7s | 49.6s | +1.8% | 7 |

---

## Per-Part Directing Changes

- **Part 1 — The Fruit That Takes Two People:** Kept the opening market and cutting scenes in three flowing thought blocks (`1.03` → `0.99`), then slowed the sensory taste/smell block (`0.94`, `0.65s` pause) so the reveal (`"This is jackfruit. The world's largest tree-borne fruit."`, `0.91`, `0.70s`) lands on its own. Used an ellipsis (`"But here's the strange part..."`) to bridge smoothly into the episode's central questions (`0.96`, `0.65s`) and isolated the closing viewer question.
- **Part 2 — A Forest Before the Supermarket:** Brisker scene-setting (`1.04`), then isolated the dry-wit aside (`"Not exactly convenient decoration."`, `0.96`, `0.65s` after a `0.55s` setup pause). Slowed `Artocarpus heterophyllus` (`0.89`) before pivoting to the human turn (`"But nobody in that forest needed a scientific name. They needed food."`, `0.94`, `0.60s`), followed by the dry-wit payoff and closing question.
- **Part 3 — A Fruit With Many Uses:** Brisk cooking list (`1.05`, `0.55s` pause before the turn), then slowed for the core insight (`0.95`) and sensory contrast between young and ripe jackfruit (`0.91`, comma added before `"and a meaty, fibrous texture"`). Gave the mid-part viewer question a `0.65s` wait, let the chestnut comparison flow (`1.03`), and slowed the `"Nothing needs to go to waste."` takeaway (`0.94`, `0.60s`).
- **Part 4 — The Secret Inside the Giant:** Brisk list of what the latex clings to (`1.05`, `0.50s` setup pause) into the standalone dry-wit punchline (`"Honestly, this fruit comes with its own glue."`, `0.94`, `0.65s`). Gave the central puzzle question (`"So why does the tree produce such an enormous package?"`, `0.95`, `0.60s`) room to breathe, slowed the key insight (`"the tree's way of travelling"`, `0.93`, `0.65s`), and isolated the open-loop teaser into Part 5.
- **Part 5 — Why Does It Grow From the Trunk?:** Kept brisker scene-setting (`1.11`) and context (`1.10`, `1.12`) to stay within the tight `39.9s` baseline, while contrasting with a deliberate slowdown on `cauliflory` (`0.97`, `0.55s`), a standalone detective question (`"So why grow fruit there?"`, `0.50s`), a dry-wit beat (`"reconsider buying three"`, `0.35s`), and a steadier closing turn (`1.06`).
- **Part 6 — The Flowers Nobody Notices:** Flowing setup of trunk flower clusters and pollination (`1.03`, `0.99`, `0.98`), then paused (`0.60s`) after `"So which flower becomes that giant fruit?"` so `"It's the female one."` (`0.91`, `0.65s`) lands cleanly. Built through the insect-pollination bridge (`1.03`, `0.55s`) into the big reveal (`"many fused flowers"`, `0.90`, `0.70s`), followed by the dry-wit reflection and closing question.
- **Part 7 — The Harvest Is a Sticky Business:** Measured sensory opening (`1.01`) and brisk list of grower cues (`1.05`, `0.50s`). Isolated the viewer question (`"Why not just pull it off when it looks big?"`, `0.60s`) and its short punchy answer (`"Because size doesn't mean ripeness."`, `0.91`, `0.65s`). Separated `"Then comes the real headache: the latex. It sticks to everything."` (`0.93`, `0.60s`) before the practical oil tip and transition to market.
- **Part 8 — A Name That Crossed Oceans:** Brisk Indian Ocean port buildup (`1.04`, `0.55s` pause on `"And among them?"`) so the one-word reveal `"Jackfruit."` (`0.90`, `0.65s`) lands alone. Slowed the etymology chain (`jackfruit` ← `jaca` ← `chakka`, `0.91`, `0.55s`) and let `"Three languages, one fruit. Isn't that amazing?"` (`0.93`, `0.65s`) sit cleanly before the ocean-crossing question (`0.55s`) and historical answer.
- **Part 9 — The Fruit Finds a New Home:** Flowing colonial Brazil setup (`1.04`, `1.02`, `0.55s` before the question), isolated `"why did this Asian tree adapt so well?"` (`0.96`, `0.60s`), measured climate facts (`0.95`), brisk orchard context (`1.04`, `0.55s`), and slowed the cliffhanger (`"Its journey wasn't finished. Not even close."`, `0.91`, `0.65s`) before the closing question.
- **Part 10 — The Mystery of the Missing Meat:** Brisk restaurant setup (`1.04`, `0.50s`) into slower sensory texture transformation (`"long, fibrous strands... pulled pork"`, `0.94`, `0.65s`). Split `"So is jackfruit actually meat?"` (`0.55s`) from its dry standalone answer `"Not quite."` (`0.91`, `0.50s`), kept the protein clarification calm (`0.96`), sped up the dish list (`1.05`), and separated the two closing questions (`0.65s` after the first).
- **Part 11 — How to Choose a Good Jackfruit:** Flowing grocery scene (`1.03`), isolated `"Which one should you buy?"` (`0.60s`) and `"It depends on what you're cooking."` (`0.94`, `0.45s`). Slowed the sensory selection cues (`0.93`, `0.55s`), brisked the canned-jackfruit shopping note (`1.04`), kept storage steps clear (`0.99`), and slowed the closing sweet-or-savoury choice (`0.95`).
- **Part 12 — Can One Tree Feed a Family?:** Warm Bangladesh farm opening (`1.02`) and brisk list of uses (`1.06`, `0.55s`), steady food-security point (`0.96`, `0.60s`), then slowed the grounded realism turn (`"But let's be realistic. Jackfruit isn't a magic solution to hunger."`, `0.91`, `0.65s`). Contrasted the crisp logistics list (`1.03`, `0.45s`) with the dry truth (`"A giant fruit is only useful if people can actually get it."`, `0.93`, `0.60s`).
- **Part 13 — What Scientists Are Still Studying:** Brisk lab overview (`1.04`, `0.50s`), standalone detective question (`"Why focus on the seeds?"`, `0.55s`), flowing nutrient and product overview (`1.01`, `1.03`, `0.60s`), then isolated the pivot `"But there's a catch."` (`0.91`, `0.55s`). Grounded the transport reality (`0.97`) and slowed the resonant summary (`"The future depends on more than biology."`, `0.92`, `0.65s`).
- **Part 14 — The Problem With Being So Big:** Flowing roadside-market scene (`1.03`, `0.55s`), slowed the core irony (`"Its size is impressive, but inconvenient."`, `0.92`, `0.65s`), brisker lists of spoilage and processing requirements (`1.02`, `1.05`, `0.55s`), then gave the big question (`"So can this giant really become a global food?"`, `0.95`, `0.65s`) and measured answer (`"Perhaps. But it won't happen simply because the fruit is big."`, `0.92`, `0.60s`) space to land.
- **Part 15 — The Answer Inside the Golden Flesh:** Warm, unhurried return to the opening market (`0.98`) and sweeping global summary (`1.03`, `0.65s`). Isolated the returning central question (`"So why could jackfruit help feed the world?"`, `0.93`, `0.60s`) and its calm, clear answer (`0.94`, `0.55s`). Kept the sensory tasting invitation gentle (`0.96`), slowed the final punchline (`"It's a giant with a surprisingly simple secret: food grows on trees."`, `0.91`, `0.70s`), and ended naturally on the comment prompt (`1.0`).

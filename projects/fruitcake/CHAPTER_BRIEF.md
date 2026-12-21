# Chapter brief: fruitcake

**Project folder:** `D:/MMO/social tools/yt-vidgen/projects/fruitcake`. Work inside it; every relative path in this brief is relative to it (`cd` there first if
your session started somewhere else). Work on your own: nobody can answer questions. When unsure, choose the simpler
option and write it in `output/chapters_notes.md`.

## Your task
This documentary ("Fruitcake: The 2,000-Year Journey from Roman Soldiers to Christmas Tables") is told in 15 parts of about one minute each. Group them into
**story chapters** so the viewer feels the big movements of the story (for example: the ancient beginnings, the
medieval luxury years, how it reached England, the modern day). Each chapter opens with:
1. a **title card**: only the chapter's title, centred, on a blurred and darkened picture from that chapter;
2. a **spoken intro**: one short line read by the narrator's own voice over the card.

## Rules
- Read `texts/script.md` (the whole narration) first. Chapters follow the story's real turns, not equal sizes.
- Chapters hold **consecutive whole parts**; every part belongs to exactly one chapter, in order. Usually 3-6
  chapters; a chapter has at least 2 parts unless the story clearly needs a short one (an opening or an ending).
- **Title**: 2-5 words, evocative and specific to this story (like a documentary chapter: "The Roman Roots",
  "A Taste of Empire"). **No numbering**: never "Chapter one", "Part 2", "I.", "1:". Title Case. No emoji.
- **Intro** (`intro`): what the narrator says over the card: the title or a variation of it, then a short lead line
  that makes the viewer curious about the chapter. 8-20 words in total, plain spoken English, no numbering, and it
  must not repeat the first sentence of the chapter's first part. Example: "The Roman Roots. Where a soldier's snack
  began a two-thousand-year story."
- **Background** (`background`): one picture from `pics/` that belongs to the chapter's parts (files are named
  `pNN_sMM*.jpg` by part number) and sums the chapter up; a clear, recognisable scene works best (it is blurred).
- **Look**: by default every card uses the same look: `Georgia Bold`, grey `#b9b9b9`, on the picture blurred
  (14) and darkened to 0.28 brightness. Keep it unless the story's tone clearly asks for
  another; then set it once in `style` (all chapters alike). Fonts available: `Georgia Bold`, `Georgia`, `Georgia Bold Italic`, `Times New Roman Bold`, `Palatino Bold`, `Book Antiqua Bold`, `Bookman Bold`, `Cambria Bold`, `Constantia Bold`, `Garamond Semibold`, `Arial Bold`. Colours as `#rrggbb`; keep
  strong contrast on the dark background.
- Do **not** change or delete anything in `texts/`, `voices/`, `pics/`, `prompts.json` or `output/plan.json`.

## The parts
| Part | Title | Length | Pictures | Opening words |
|---|---|---|---|---|
| 1 | The Cake That Refused to Die | 51s | 10 | A man cuts into a Christmas fruitcake. The knife barely moves. He pushes harder, takes a bite, and… |
| 2 | What Romans Actually Ate on Long Journeys | 56s | 10 | Imagine preparing food for a journey across the Roman Empire. Fresh fruit won't last forever. Bread can go… |
| 3 | The Recipe Behind the Roman Legend | 60s | 11 | A Roman household prepares food for a celebration. On the table are raisins, nuts, honey, and grains. These… |
| 4 | When Dried Fruit Became a Luxury | 54s | 10 | A medieval merchant unloads his goods at a European port. Among the sacks are raisins, dates, figs, and… |
| 5 | Sugar Changes the Entire Recipe | 57s | 7 | A European cook stands beside a wooden table during the sixteenth century. In front of her are raisins,… |
| 6 | From Porridge to Something You Could Slice | 57s | 11 | An English household prepares its Christmas meal. On the stove, a thick mixture of meat, grains, dried fruit,… |
| 7 | The Fruit Behind the Colourful Pieces | 57s | 10 | A farmer walks through a citrus orchard at dawn. Orange trees stand in neat rows, their green leaves… |
| 8 | How Fruitcake Crossed the Oceans | 58s | 10 | A merchant ship reaches an American port. Its cargo includes flour, sugar, dried grapes, spices, and preserved citrus… |
| 9 | Queen Victoria and the Christmas Table | 61s | 9 | In nineteenth-century Britain, a family gets ready for Christmas. The dining table is carefully arranged. There are decorations,… |
| 10 | The Science of a Cake That Lasts | 60s | 10 | A baker opens a cupboard and checks a fruitcake wrapped in cloth. It's been resting for weeks. The… |
| 11 | The Strange Tradition of Feeding a Cake | 56s | 13 | In an English kitchen, a baker unwraps a Christmas fruitcake. She pours a little brandy over its surface,… |
| 12 | Why Fruitcake Became a Joke | 61s | 12 | An American family opens its Christmas presents. Someone unwraps a heavy box. Inside is a fruitcake. There's a… |
| 13 | Every Country Has Its Own Festive Cake | 57s | 9 | A baker in the Caribbean prepares a Christmas cake. The kitchen smells of cinnamon, nutmeg, and fruit that's… |
| 14 | Finding a Fruitcake Worth Eating | 53s | 8 | A baker places three fruitcakes on a wooden counter. One is pale and light. Another is dark and… |
| 15 | Two Thousand Years in One Slice | 48s | 8 | Remember that man struggling to cut his Christmas fruitcake? The knife barely moved. He expected a terrible dessert.… |

## Output: `output/chapters.json`
```json
{
  "style": {"font": "Georgia Bold", "color": "#b9b9b9", "size": 110, "blur": 14, "darkness": 0.28},
  "chapters": [
    {"title": "The Roman Roots", "parts": [1, 2, 3], "background": "pics/p02_s01.jpg",
      "intro": "The Roman Roots. Where a soldier's snack began a two-thousand-year story.",
      "why": "one line: why these parts belong together"}
  ]
}
```

## Build and check
```
"C:/Python312/python.exe" "D:/MMO/social tools/yt-vidgen/chapters.py" check "D:/MMO/social tools/yt-vidgen/projects/fruitcake"     # validates chapters.json
"C:/Python312/python.exe" "D:/MMO/social tools/yt-vidgen/chapters.py" build "D:/MMO/social tools/yt-vidgen/projects/fruitcake"     # writes output/chapters/ch_NN.png (cards), ch_NN.m4a (intros), output/chapters_youtube.txt
```
Open every `output/chapters/ch_NN.png` and look at it: the title must be readable, not cut, and the picture must fit
the chapter. Fix `chapters.json` and build again until all cards are right. The build must end without errors.

## Reply
The chapter list (title, parts, intro) and anything uncertain.

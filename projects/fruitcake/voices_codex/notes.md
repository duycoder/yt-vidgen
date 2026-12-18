# Fruitcake voice-over notes

George reads all 15 parts. Related sentences flow in thought blocks, with a separate beat for each main reveal. Sensory details get a slower read and viewer questions get time to land.

| Part | Encoded length | From reference | Direction |
| --- | ---: | ---: | --- |
| 1 | 51.6 s | +9.32% | **The cake was made to last.** Moved through the opening struggle, slowed the dry, heavy, bitter bite, then held before the historical reveal and after the central question. |
| 2 | 58.1 s | +9.83% | **The Roman ration caveat.** Put the travel supplies in flowing blocks and used a beat before the evidence caveat. Gave the first mention of *satura* its own block. |
| 3 | 65.0 s | +9.61% | **The uncertain family tree.** Let the kitchen and ingredient details flow, then isolated the ancestry question and the short reply. Kept the reply understated. |
| 4 | 54.5 s | +9.66% | **Dried fruit signaled wealth.** Read the market lists briskly and gave the cost question and the status reveal separate beats. Held at the handoff to sugar. |
| 5 | 58.3 s | +10.00% | **Sugar’s human cost and what it changed.** Made space around the line on the forced labour of enslaved Africans. Kept the historical delivery sober and slowed the candied-fruit payoff. |
| 6 | 57.2 s | +9.79% | **Plum could mean raisins.** Grouped the recipe changes, paused after the question about *plum*, and let the no-plums punchline land dryly. |
| 7 | 58.5 s | +9.76% | **Two fruits, one preservation idea.** Slowed the orchard and chewy peel, moved through the preparation steps, and held around the comparison with grapes. |
| 8 | 60.3 s | +9.84% | **One cake became a family of recipes.** Carried the shipping and regional lists in connected blocks. Isolated the one-recipe reversal and left a beat after the Christmas question. |
| 9 | 60.9 s | +9.93% | **Victoria helped strengthen an existing tradition.** Kept Victoria and Albert in one continuous thought, put space before the historical correction, and gave the survival tease a separate beat. |
| 10 | 65.5 s | +9.90% | **Water activity explains the long shelf life.** Slowed the smell and the opening question, grouped the explanation, and gave the spoilage reminder its own matter-of-fact beat. |
| 11 | 56.4 s | +9.94% | **A cake can be fed like a houseplant.** Gave the softer fruit, spices and aroma a flowing sensory block. Held on both sides of the houseplant question. |
| 12 | 59.4 s | +9.80% | **An expensive cake became a gag gift.** Left room for the box reveal, the question about changing tastes and the dry line about the joke writing itself. |
| 13 | 61.3 s | +9.86% | **Festive cakes share ingredients and keep distinct identities.** Slowed the Caribbean kitchen and the Italian cake. Gave the classification question and “Not quite” separate beats. |
| 14 | 54.7 s | +9.62% | **A good slice is worth tasting slowly.** Kept the shopping and storage advice moving, slowed the smell and texture, and held around the room-temperature tip. |
| 15 | 51.1 s | +9.42% | **One slice carries centuries of history.** Echoed the opening, moved through the historical sweep, held around the payoff, and left a beat after each closing question. |

## Timing and delivery

The renderer verified the script words. FFprobe measured all 15 files within the ±10% tolerance. The sheet preserves the six short script cue boundaries. The longest directed pause is 0.66 s, and FFmpeg detected a longest quiet gap of 0.72 s at −45 dB. The script contains zero cues of one second or longer.

64 of 119 blocks use the preferred 0.95–1.05 speed range. Some connective passages reach 1.15 to fit the picture timings. I kept the Roman caveats and the houseplant joke understated. The pronunciation of *satura*, *stollen*, and *panforte* is still uncertain.

## Re-rendering

The project defaults to Alice. This pass selected George (`bm_george`) at render time and set the extra end padding to 0.08 s. Run this from the project folder to reproduce those settings.

```powershell
@'
from pathlib import Path
import sys

project = Path.cwd()
sys.path.insert(0, str(project.parents[1]))
import voice_tool

project_config = voice_tool.studio.voice_cfg

def george_config(project=None, override=None):
    settings = {**(override or {}), 'voice': 'bm_george', 'pad_end': 0.08}
    return project_config(project, settings)

voice_tool.studio.voice_cfg = george_config
voice_tool.render(project, project / 'voices_codex' / 'sheet.json')
'@ | & 'C:/Python312/python.exe' -B -u -
```

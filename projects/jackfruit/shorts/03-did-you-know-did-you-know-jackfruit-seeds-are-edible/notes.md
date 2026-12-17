# Edit notes

**Format** — Vertical YouTube Short, 1080 × 1920, 30 fps, H.264/AAC, 36.43 s.  
**Voice** — bf_isabella, original AAC from `voice.m4a`. The file ends at 35.91 s and the video ends 0.52 s later. The supplied scene timing marks the final line through 35.21 s, with the source file carrying the remaining tail.  
**Related video** — The History of Jackfruit: The Giant Fruit That Could Feed the World. The URL comes from the project's documentary review. Check that the intended cut is visible in YouTube Studio when selecting it. [Long video](https://www.youtube.com/watch?v=iaD0MKmv3CI)

| Scene | Voice window | On-screen text | Edit |
| --- | --- | --- | --- |
| 1 | 0.25–4.28 s | JACKFRUIT HAS A SECRET! | Opens on a knife splitting golden jackfruit and a bouncing jackfruit mascot. Cuts to a photograph of a split fruit at 2.20 s. |
| 2 | 4.58–9.38 s | EVERYONE WANTS THE GOLDEN FLESH | A hand lifts a bulb from the fruit. Cuts to a close view of ripe bulbs at 7.00 s. |
| 3 | 9.68–13.50 s | BUT WHAT ABOUT THE SEEDS? | A hand holds an opened bulb over loose seeds. A photograph shows the seed and bulb together from 11.73 s. |
| 4 | 13.80–18.24 s | THE SEEDS ARE EDIBLE! | Seeds beside golden flesh, then a closer crop at 16.20 s. The second line pops at 17.30 s as the narrator says “edible.” |
| 5 | 18.54–24.26 s | BOIL THEM. ROAST THEM. EAT THEM. | Pot of boiling seeds, roasting pan at 20.60 s, then a tight crop of cooked seeds on a plate at 22.60 s. |
| 6 | 24.56–29.96 s | NOTHING GOES TO WASTE! | The full plate pairs ripe bulbs and cooked seeds, with a closer angle from 27.30 s. |
| 7 | 30.26–35.21 s | THE FULL STORY IS ON THE CHANNEL, then WOULD YOU TRY THEM? | Whole and split fruit plus cooked seeds in a tropical setting. The closing question appears at 33.07 s, then the opening fruit returns for the loop. |

The first visual starts at 0.00 s. Later scene openings land on the first 30 fps frame at or after their timing markers. Subtitle wording follows the supplied lines, with word highlights aligned locally to the recording. The headline teases the secret first and follows the supplied voice for the reveal. The cover is the 2.00 s frame with the headline and mascot.

FFprobe confirms 1,093 frames at 30 fps with H.264 High, `yuv420p` and mono AAC-LC at 48 kHz. The MP4 contains a front-loaded `moov` atom. The original and exported AAC packet hashes match, as do the decoded audio hashes. FFmpeg decoded the full export without errors. The opening, middle, closing and cover frames were inspected for typography, subtitle placement and crop. [Frame check](work/final-frames.jpg)

Run `python -B work/render.py` from this folder to recreate the MP4 and cover from the preserved images and alignment files. `--preview` generates a contact sheet.

## Upload copy

**Title**

```text
Jackfruit Is Hiding an Edible Secret 🤯 #shorts
```

Paste [caption.txt](caption.txt) into the description field to carry over the hashtags and photo credits.

**Pinned comment**

```text
Would you try them? 😋 Yes / 🙅 No
▶ Watch the full story: https://www.youtube.com/watch?v=iaD0MKmv3CI
```

Post and pin the comment after upload, reply to the first comments, and choose the documentary under **Related video** in YouTube Studio.

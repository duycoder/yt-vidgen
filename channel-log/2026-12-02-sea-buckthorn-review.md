# 2026-12-02: Sea buckthorn: "AI slop" comments and the v2 re-edit

## Context
- The video "The Toxic-Looking Berry That Fuelled Soviet Cosmonauts" reached about 1K views.
- Two comments worried us:
  > "Pure shit AI slop."
  >
  > "…it sounds a lot like an AI voice over for a wikipedia page about sea buckthorn!"
- How the video was made: AI voice (Kokoro, `bm_fable`), automatic motion effects, and images suggested by AI then checked by a human.

## What the YouTube review found
- **Wrong history pictures.** NASA astronauts at 0:07, where the narration says *Soviet* cosmonauts. A WWI soldier at 7:43, where it talks about 1991. A NASA lab photo was used for "scientists in Moscow".
- **Foreign-language graphics.** A Korean vitamin C chart at 5:20 (and a Hungarian ice-age map at about 1:00).
- **Same motion everywhere.** Almost every picture zooms in slowly, and there's a whip-blur at 0:44.
- **Wikipedia tone.** Long, formal sentences like "botanists trace its origins" and "possesses an even more remarkable secret". No contractions, no questions, no reactions.
- **Voice.** The same pace for every paragraph. Recording our own voice would remove most of the "AI" complaints.

## What we changed (v2)
- **Script fully rewritten to be spoken:**
  - short sentences and contractions
  - questions to the viewer ("Would you…?", "Is any of it true?")
  - small reactions ("Honestly? It looks a little dangerous.", "You can. Just maybe not twice.")
  - many more pauses, of different lengths
- **Claims made safer:**
  - The space story is now "according to Soviet-era accounts", instead of naming one cosmonaut and a year.
  - Tibetan medicine is now "dozens of remedies", not "dozens of chapters".
  - No more "potent shield against cellular damage".
  - "Classified research" is now "easier for the rest of the world to reach".
- **Pictures:**
  - 0:07 → a real Soviet Soyuz capsule.
  - The NASA lab → a Soviet 1969 cosmonaut stamp.
  - 1991 → tanks in Moscow, August 1991.
  - The flower-shop photo → a real sea buckthorn plantation.
  - The branded supplement bottle → plain juice.
  - Removed: the Korean chart, the Hungarian map, and a confusing microscope image.
- **Vitamin C:** now an English bar card (orange ~53 mg, kiwi ~93 mg, sea buckthorn 200–1,500 mg per 100 g, depending on variety).
- **Omega fact:** a text label, "OMEGA 3 · 6 · 7 · 9 / all four in one fruit".
- **Motion:** every transition is a cross-fade. Effects now mix pans and zooms instead of the same zoom-in.
- **Music:** a calm classical playlist (Bach, Satie, Chopin) at −18 dB under the voice. The old video had no music.
- **Ending:** "another fruit with a surprising past" now names a specific video, *Persimmon*, with an end card.
- **Backups:**
  - the whole v1 project → `sea buckthorn/_backup_v1/`
  - the old video → `output/video_v1.mp4`

**Result:**
- `sea buckthorn/output/video.mp4` runs 10:07.6 (v1 was 10:21.6).
- The end card starts at 9:51.

**Chapters:**

| Time | Chapter |
|---|---|
| 0:00 | A Bright Berry in the Cold |
| 1:12 | Born from the Ice |
| 2:06 | Horses That Shone Like Gold |
| 3:03 | Remedies of the High Plateau |
| 4:04 | Armour, Thorns, and Nitrogen |
| 5:10 | Inside the Sour Drop |
| 6:10 | The Soviet Space Secret |
| 7:07 | Crossing Borders and Oceans |
| 8:06 | From Pharmacy to Pantry |
| 9:05 | A Quiet Survivor |

## What's still not fixed (important)
- **The voice is still AI.** A better script helps, but no text-to-speech fully removes the "robotic" feel. The real fix is a human voice; see Phase 1 in [the plan](2026-12-02-persimmon-review-and-phase-plan.md).
- **Image licences.** Most pictures were pasted in from web searches (`"source": "upload"`), so we don't know their licence. On a monetized channel, that risks copyright claims. Going forward, use only the built-in sources (Wikimedia, Openverse) or our own photos and footage, and keep the licence for every picture.
- **No real video clips yet.** The renderer only handles stills. Phase 2 adds clip support.

## Lessons for every future video
1. **Check history pictures against the narration.** Same country, same decade, same people. A mismatched photo destroys trust faster than anything.
2. **No foreign-language screenshots.** Make a simple English card instead.
3. **Read the script out loud before making the voice.** If it sounds like an encyclopedia, rewrite it.
4. **Ask the viewer at least one question per part, and react at least once.**
5. **Name a specific next video at the end.**

## Questions for the next review
- Do the v2 comments still say "AI" or "Wikipedia"? Compare with persimmon.
- Does 30-second retention improve with the new opening?

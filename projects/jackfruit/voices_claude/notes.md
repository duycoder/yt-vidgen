# Voice direction notes: jackfruit

All 10 parts rendered from `voices_claude/sheet.json` with `voice_tool.py render`, with no errors (word check passed).
No words changed; only punctuation (a few "...", one "—", one comma) was added.

## Lengths (limit ±10% of the current length)

| Part | Current | New | Limit (+10%) |
|---|---|---|---|
| 1 | 44.8 | 48.6 | 49.3 |
| 2 | 50.7 | 52.8 | 55.8 |
| 3 | 54.0 | 57.2 | 59.4 |
| 4 | 39.9 | 43.0 | 43.9 |
| 5 | 46.1 | 49.3 | 50.7 |
| 6 | 52.4 | 55.6 | 57.6 |
| 7 | 50.4 | 53.8 | 55.4 |
| 8 | 48.8 | 51.9 | 53.7 |
| 9 | 44.2 | 47.4 | 48.6 |
| 10 | 50.7 | 54.5 | 55.8 |

Every part is longer than before, because of the added pauses around the twists. Parts 1 and 4 are within 1s of the limit.

## Pauses
The script has no `[pause 1s]` (or longer) markers. The only marker is `[pause 0.5s]` in part 1, which became a 0.6s pause
after "...shredded meat.". So there are no long cuts: every pause is ≤ 0.7s (all under 0.9s). Normal gaps are
0.2-0.45s. Pauses around twists and after questions are 0.5-0.7s.

## General approach
- Narrator delivery: scene-setting and light lists run at 1.03-1.10. Key facts, the punchline/bold lines and the central
  questions are slowed to 0.90-0.95. Most other lines are 0.96-1.04.
- Each bold "turn" line stands alone, with a 0.45-0.55s pause before it and a 0.6-0.7s pause after it.
- Viewer questions end in "?" and are followed by a 0.55-0.7s pause.
- Sensory lines (bite, smell, texture) are slowed to 0.91-0.95, with "..." or commas between the impressions.
- No second voice: the script has no real quotes or old texts.

## Per part
1. Hook: the bite and smell are slowed (0.95). The central question "How can one fruit become two...?" is at 0.93,
   followed by a 0.6s pause. The kitchen list is quick (1.08) and leads into "...barbecue sandwich." The punchline
   "One fruit. Two completely different identities." is at 0.92 and stands alone (the init sheet had split it across two lines).
2. "This is jackfruit country." and "One mature tree can produce a lot of food." stand alone, slowed. The backyard
   question is followed by a pause. The "useful neighbour" aside is light (1.03). The cliffhanger is slightly slowed.
3. The names (chakka, panasa, kathal, nangka, khanun, mít) are read slower (0.93-0.94) so non-native viewers can catch them.
   "Different languages, familiar fruit." is its own line. "And that changed everything." is the closing beat (0.92).
4. The kitchen scene is fast (1.08-1.10). "Inside, the flesh is pale and firm..." is slightly slower.
   The turn, "This isn't a meat substitute. It's traditional food.", is at 0.93 with a 0.65s pause after it.
   To fit the length limit, "For generations..." shares a line with the closing question.
5. "The texture does the convincing... not the flavour." is the punchline (0.92, 0.7s pause after). The barbecue question
   is slowed and followed by a pause.
6. Cooking sounds ("Onions sizzle. Garlic follows...") are read as a slowed sensory list. "It's vegan pulled pork." lands alone.
   "But here's the catch." comes before the slowed nutrition caveat, which is a key fact.
7. The curry texture is sensory (0.95). The country tour is light (1.03-1.07). "Same tree, very different meals." lands alone.
   The question to the viewer is followed by a pause.
8. The smell description is sensory (0.94). The buying tips are brisk. The canned "young green jackfruit... — not syrup"
   tip is slowed as the key practical fact. To fit the length limit, the buying options and the ripe-fruit tips share a line.
9. "But let's be careful." comes before the turn "Jackfruit isn't a miracle solution to hunger." (0.92, 0.65s pause after).
   The needs list and the spoilage line are merged to fit the length limit.
10. The opening callback is one slowed sensory block. "It was never trying to become meat." and "One tree. Two very
    different experiences." are the two slowed landing lines. The comment prompt is at normal speed.

## Uncertain
- **Narrator voice:** the brief calls the narrator "George" and says to use `bm_fable` only as a second voice. But this
  project's voice config (`studio.voice_cfg`) already uses `bm_fable` (mixed 0.3 with no voice2, so it is effectively pure bm_fable)
  as the main voice. I didn't change the config, as the brief says not to touch anything else. If the narrator should be
  `bm_george`, the config needs updating, and the lengths would shift a little.
- **Speed control:** Kokoro's speed has a weak effect. Changing every line from 0.9 to 1.1 changed part 5 by only about 5s
  (51.1s → 46.1s). The contrast therefore comes mostly from the line breaks and pauses, not from speed.
- **Merged lines:** to stay within +10%, some secondary lines were merged back together (parts 4, 8, 9, 10). If more
  breathing room is wanted, the lengths limit is what's holding it back.
- I haven't listened to the audio. I checked the word match, the lengths and the pause ranges, not how it sounds. Pronunciation of
  "mít", "khanun", "erissery", "gudeg" and "Yogyakarta" is whatever Kokoro does by default (no lexicon is set).

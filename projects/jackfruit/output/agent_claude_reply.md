I directed all 10 parts with `voices_claude/sheet.json` and rendered them to `voices_claude/part 1.m4a` … `part 10.m4a`. Every part rendered without errors and passed the tool's word check. The notes are in `voices_claude/notes.md`, and nothing outside `voices_claude/` was touched.

**What I changed:**
- **Turns stand alone:** each part's twist or punchline is its own line, read slower (0.90–0.95) with a 0.6–0.7s pause after it. Examples: "One fruit. Two completely different identities.", "This isn't a meat substitute…", "The texture does the convincing… not the flavour.", "Jackfruit isn't a miracle solution to hunger." and "It was never trying to become meat."
- **Contrast:** scene-setting and lists run a bit faster (1.03–1.10). Questions to the viewer end in "?" and get a 0.55–0.7s pause. The taste, smell and texture moments are slower, with "..." or commas between the impressions. The fruit's names in other languages (chakka, nangka, mít…) are read slower for non-native viewers.
- **Words:** no words changed, only punctuation. No second voice, because the script has no real quotes.
- **Length:** every part is within +10% (all are 3–4s longer than before). Parts 1 (48.6s, limit 49.3s) and 4 (43.0s, limit 43.9s) are close to the limit. To fit, I merged a few minor lines back together in parts 4, 8, 9 and 10.
- **Pauses:** the script has no `[pause 1s]` markers, so there are no long pauses; the longest is 0.7s. Part 1's one `[pause 0.5s]` became 0.6s.

**Uncertain:**
- **Narrator voice:** the brief calls the narrator "George" and reserves `bm_fable` for quoted voices. But this project's voice settings already use `bm_fable` as the main narrator. I left the settings alone because the brief says not to touch them. If the narrator should be `bm_george`, the settings need changing and the lengths will shift a little.
- **Speed has a weak effect:** in Kokoro, changing every line from 0.9 to 1.1 shortened part 5 by only about 10%. So most of the contrast comes from where the lines split and from the pauses, not from speed.
- **Not listened to:** I checked the word match, lengths and pauses, not the sound. How it pronounces "mít", "khanun", "erissery", "gudeg" and "Yogyakarta" is unchecked; the project has no custom pronunciations set.
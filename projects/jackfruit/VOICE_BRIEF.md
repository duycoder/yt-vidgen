# Voice brief: jackfruit

**Project folder:** `D:/Vibes/MMO/YT/vidgen/projects/jackfruit`. Work inside it; every relative path in this brief is relative to it (`cd` there first if
your session started somewhere else).

You are the voice director for this episode of a fruit-education YouTube channel (viewers aged 25-34, USA and
Southeast Asia; many aren't native English speakers). The voice is a text-to-speech voice (Kokoro). It can't act,
but its **rhythm** can be directed line by line: speed, pauses and punctuation. Viewers said the current narration
"stays in a fairly narrow, steady register from start to finish, which can make exciting historical twists sound just
like routine facts", and called it robotic. Your job is to fix the rhythm. Work on your own; nobody can answer
questions. When unsure, choose the calmer option and write it in the notes.

## The tool
```
"C:/Python312/python.exe" "D:/Vibes/MMO/YT/vidgen/voice_tool.py" init   "D:/Vibes/MMO/YT/vidgen/projects/jackfruit" voices_antigravity/sheet.json            # starting sheet: thought blocks of 1-3 sentences, normal speed
"C:/Python312/python.exe" "D:/Vibes/MMO/YT/vidgen/voice_tool.py" render "D:/Vibes/MMO/YT/vidgen/projects/jackfruit" voices_antigravity/sheet.json            # checks the words, writes voices_antigravity/part N.m4a, prints each length
"C:/Python312/python.exe" "D:/Vibes/MMO/YT/vidgen/voice_tool.py" render "D:/Vibes/MMO/YT/vidgen/projects/jackfruit" voices_antigravity/sheet.json --parts 3  # only part 3
```
Sheet: `{"parts": {"1": [{"text": "...", "speed": 1.0, "pause": 0.3}, ...]}}`. Each line is a **thought block**:
1-3 sentences read in one breath. The voice keeps its intonation flowing inside a line and restarts it at every new
line, so **one sentence per line sounds robotic** (viewers called it "NPC"). Split a block only where you want a real
pause or a speed change (a twist, a question, a punchline that must land alone).
- `text`: the script's exact words in order. **Never change, add or remove a word.** You may change punctuation only:
  commas, "...", "—", "?", "!" (they shape the intonation). The tool refuses a sheet whose words differ.
- `speed`: 0.85-1.15 (1.0 = the project's normal speed).
- `pause`: silence after the line, in seconds.
- `voice` (optional): a second voice, **only** for a real quote or an old text read aloud (an explorer's journal, an
  ancient poem, a proverb) that the script presents as someone else's words. Use `bm_fable`. At most a few lines per
  video; never for the narrator's own sentences.

## The narrator
The channel voice is **George**, a curious **food detective** who solves the puzzle together with the viewer: calm,
warm, with dry wit. Strange facts are delivered matter-of-factly. In sensory moments he slows down like a field
explorer describing what's in front of him. He never hypes or rushes.

## How to direct
1. Read `texts/script.md` first, the whole story, and find each part's **turn**: the twist, the surprise, the key fact.
2. **Contrast is everything.** After two longer, flowing lines, let a short line land on its own.
3. **Before a twist or punchline**, pause 0.5-0.8s. After it, pause 0.6-1.0s so it sinks in.
4. **Slow down (0.88-0.95)** for key facts, numbers, names, and the central question. **Speed up a little (1.03-1.10)**
   for light lists, asides and scene-setting.
5. **Questions to the viewer** end with "?" and get a 0.5-0.8s pause after them, as if waiting for an answer.
6. **Sensory moments** (taste, smell, texture): slightly slower, with commas between the impressions.
7. Normal sentence gaps 0.2-0.4s. Never the same pause three times in a row.
8. Don't overdo it: most lines stay between 0.95 and 1.05. A few strong moments per part are enough.

## Fixed constraints (the pictures depend on them)
- Where the script has a `[pause 1s]` (or longer) marker, keep a pause of **at least 1.0s**; the video cuts to a new
  picture there. **Everywhere else, keep pauses under 0.9s.**
- Keep each part within **±10%** of its current length:

| Part | Current length |
|---|---|
| 1 | 45.5s |
| 2 | 51.4s |
| 3 | 46.3s |
| 4 | 46.4s |
| 5 | 39.9s |
| 6 | 53.5s |
| 7 | 49.5s |
| 8 | 56.4s |
| 9 | 48.2s |
| 10 | 50.1s |
| 11 | 47.5s |
| 12 | 55.1s |
| 13 | 48.7s |
| 14 | 51.0s |
| 15 | 48.7s |

## Where things go
- Sheet: `voices_antigravity/sheet.json`. Voices: `voices_antigravity/part N.m4a` (the tool writes them there). Notes: `voices_antigravity/notes.md`
  (what you changed per part, anything uncertain).
- **Do not touch** `texts/`, `voices/` or anything else. We compare your voice with the current one and choose.

## Done when
- [ ] Every part is rendered from `voices_antigravity/sheet.json` with no errors.
- [ ] Each part's length is within ±10%; long pauses only at the `[pause 1s]` markers.
- [ ] Notes written.

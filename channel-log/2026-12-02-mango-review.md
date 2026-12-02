# 2026-12-02 — Mango: YouTube review ("slideshow feel")

Video: *The History of Mango: Why You Only Ever Eat One Clone* (uploaded, so it isn't re-edited).

## What the review said
- **Worked:** the sensory opening (knife, juice, reaction shot at 0:00–0:09); the central question at 0:15; the ending
  that calls back to the juice and asks "Which mango did you grow up with?"; the practical "how to pick" part.
- **Long stills lose viewers.**
  - Mango 0:16–0:22: one supermarket photo stays on screen while the narration names New York, London and Singapore.
  - Mango 4:36–5:10: one map of the Philippines for 20s+, while the narration names four regions.
  - Persimmon had the same pattern, and its retention data shows the drop: viewers left at 0:16–0:27
    (slow fades between stills in the setup) and at 1:59–2:26 (one painting held while explaining history).
- **Lists need text on screen:** city names, variety names, the Tommy Atkins pros ("Tough skin", "Handles shipping"…).
- **Sound:** add quiet sound effects (knife slice, ocean waves, market chatter).
- **Ending:** "Thanks for watching" ends passively. The review suggests pointing to another fruit video.

## What we changed in the tool (future videos)
| Lesson | Change |
|---|---|
| Long stills lose viewers | 🧩 Chia ý asks for a picture every ~5–8s (3–5s in the first 30s), one per item in a list; up to 6 pictures per scene (was 3, at least 8s each) |
| Easy to miss | The render log lists every picture held >6s in the hook or >10s later, with timestamps. Tested on the existing timelines: it flags mango 4:41 (25s) and 0:14, and persimmon 0:14 and 0:27, the same spots the review named |
| Lists need text | 🧩 Chia ý also proposes a short on-screen label (place, variety, key number, list item); the renderer draws it automatically |
| Passive ending | The script ends on the comment question; no "Thanks for watching" |

## Decision: the voice-over doesn't name another video
The review suggests the voice point to the persimmon video. We decided earlier that the voice-over never mentions other
videos. That job goes to the **YouTube end screen** (set in Studio at upload), which also works on old videos.

## Still open (Phase 2)
- Animated map routes for "how it spread" parts.
- A licensed sound-effects library (CC0 / royalty-free) and a way to place effects on a shot.
- Buttons to edit or remove labels in the app (right now they only come from 🧩 Chia ý or `prompts.json`).

## For the next review
- Do the first 30 seconds keep more viewers now that pictures change faster? Compare retention at 0:15–0:30 with persimmon and mango.
- Do the labels help, or do they clutter the screen?

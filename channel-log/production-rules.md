# Production rules (apply to every new video)

These come from the persimmon, sea buckthorn and mango reviews (2026-12-02). Most of them are now **built into the tool**, so new videos follow them automatically. Change this file when a review teaches us something new, and update the tool to match.

## Script: sounds like a person, not an encyclopedia
| Rule | Built in? |
|---|---|
| Open on a concrete moment (a taste, a place, an event), not a summary | ✅ script prompt |
| Short sentences, contractions, talk to "you" | ✅ prompt + read-aloud check |
| Ask questions when they add curiosity. Avoid repeating the same question pattern across chapters. | ✅ script prompt + local review |
| Add sensory detail and let humor arise from specific moments | ✅ prompt |
| No essay words (possesses, remarkable, delve…) | ✅ prompt + check |
| Varied pauses (0.3s / 0.5s / 1s) for rhythm | ✅ prompt + check |
| Include practical advice when it advances the story | ✅ prompt |
| Legends labelled as legends; no medical promises | ✅ prompt |
| Ending should resolve the main question with a memorable observation or an earned question. Avoid generic sign-offs. | ✅ script prompt |
| Attach historical evidence to the project. Check each source before marking it reviewed. | ✅ manual review in the script tab |
| Audience: ages 25–34 in the USA, plus Southeast Asia; everyday words | ✅ prompt |

**Read-aloud check:** it runs after the AI writes a script and again before voices are made. Warnings show in the job log. Fix them before making voices: press **✨ AI sửa chỗ bị cảnh báo** in the script tab (the AI rewrites only the flagged parts and keeps the facts and picture cuts; the old version is saved as `texts/script.md.bak`), or edit by hand.

## Voice
| Rule | Built in? |
|---|---|
| Clipchamp is the default for long-form narration. Start with Adam Multilingual at 1× or reuse the project’s saved voice and pace. Listen before applying. | ✅ Clipchamp first in Giọng đọc |
| Kokoro remains available for local drafts. Keep George as its starting voice. | ✅ collapsed alternative |

## Pictures
| Rule | Built in? |
|---|---|
| Same country, period and people as the narration | ✅ picture prompts |
| Real photos first; never AI images of real people | ✅ picture prompts |
| No foreign-language charts or screenshots; use an English card instead | ✅ picture prompts (making the card is still manual) |
| No brands or logos, no busy collages | ✅ picture prompts |
| A new picture every ~5–8s; every ~3–5s in the first 30s (the hook). Lists of places or varieties get one picture each | ✅ 🧩 Chia ý asks for more, shorter segments + ⚠ render log lists every picture held >6s in the hook or >10s later |
| Every picture has a known licence (monetized channel) | ⚠ the render log warns; fixing is manual |

## Edit
| Rule | Built in? |
|---|---|
| Soft cross-fades only, no whip-blurs | ✅ default transition = fade |
| Mixed pans and zooms, not the same zoom everywhere | ✅ default effects = random |
| On-screen labels when the narration names a place, variety, key number or list item ("New York", "Tommy Atkins", "Tough skin") | ✅ 🧩 Chia ý proposes them, they're drawn automatically (`prompts.json` → `callouts`); check them in the preview; no edit buttons yet |
| "Watch next": YouTube end screen element pointing to another fruit video (never in the voice-over) | ❌ set it in YouTube Studio at upload |
| Calm background music under the voice | ✅ the playlist is remembered per project |

## Not solved by the tool
- **A human voice.** The biggest remaining "AI" signal. See Phase 1 of [the plan](2026-12-02-persimmon-review-and-phase-plan.md).
- **Real video clips.** Supported for individual shots. Review the match to the story.
- **Animated map routes** (a dotted line from India to Southeast Asia, Africa, Brazil…). Phase 2.
- **Quiet sound effects** (knife slice, waves, market chatter) under the music. Phase 2: needs a licensed SFX library.
- **Human check before upload:** watch every history picture with the sound on.

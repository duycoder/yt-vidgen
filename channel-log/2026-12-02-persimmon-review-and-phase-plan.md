# 2026-12-02: Persimmon re-edit and three-phase plan

## Context
- Persimmon is our most-viewed video so far.
- A YouTube review gave timestamped advice on the hook, pacing, labels and ending.
- Viewer comments call it "AI slop" and say the voiceover sounds robotic: no rhythm, no emotion, no pauses.

## What we changed in the persimmon video
Re-rendered at 8:47.6 (was 8:55.7).
- **Hook:** the video now opens on a close-up bite, then the pucker. We cut the slow summary line at 0:16–0:22.
- **Transitions:** every transition is now a plain cross-fade. The whip-blurs are gone.
- **Long stills:** we split them with 14 extra cut-aways (tea, leaves, painting, hoshigaki, salad…).
- **Science labels:**
  - "SOLUBLE TANNINS = chalky, bone-dry mouthfeel"
  - "ACETALDEHYDE LOCKS THE TANNINS = just sweetness"
  - The dense wine-polyphenol diagram is replaced.
- **Comparison card:** Astringent (eat soft) vs Fuyu-type (eat crisp).
- **Ending:** we cut the wind-down sentence. The ending now names a specific next video (Monk Fruit), and an end card starts at about 8:39.
- **Renderer:** callouts now come from `prompts.json` → `"callouts"`, keyed by shot id.

Still open:
- Set the end-screen elements in YouTube Studio.
- Chapters move about 6s earlier.
- The review suggested acoustic guitar; we kept the classical playlist.
- About 20 shots run 8–10s, kept because they have Ken Burns movement.

## What we learned
- A real taste moment in the first seconds is the strongest hook we have.
- Viewers notice an AI-generated person's face, and it hurts trust.
- The robotic voice is the biggest complaint. Kokoro TTS can't carry emotion or rhythm.
- YouTube demonetizes "inauthentic / mass-produced" content. Looking human-made is a long-term survival need, not just style.

## The plan

### Phase 1: earn trust (next 4–6 videos, about 2 months)
1. **Voice**, in order of preference:
   - our own voice (real beats polished)
   - a hired human narrator
   - an expressive AI voice with emotion control
2. **Write scripts for the ear:**
   - short sentences, contractions, questions, "you"
   - planned pauses before each surprise
3. **AI images only where no real photo exists.** Never AI faces of people.
4. **Real video clips:**
   - stock footage (Pexels, Pixabay, Wikimedia; commercial licences only)
   - our own footage: cutting, tasting, texture
5. **Simple, readable visuals:**
   - fades only
   - plain text labels
   - burned-in subtitles (they help Southeast Asian viewers and people watching on mute)

### Phase 2: a repeatable format (months 3–6)
- **Renderer:** support video clips in shot slots, mixed with stills.
- **Episode template:**
  1. taste hook
  2. what it is
  3. why it's strange (science)
  4. pick / eat / store
  5. where to buy in the US
  6. next fruit
- **Southeast Asian fruits as a bridge:** durian, mangosteen, rambutan, salak. Exotic to the US audience, familiar to Southeast Asia.
- **Shorts:** cut 1–2 from every long video.
- **Sources:** list them in each description.

### Phase 3: brand and depth (months 6–12+)
- **A recognisable host:** our voice and hands on camera, a series name, a consistent look.
- **Local reach:** Bahasa Indonesia / Malay subtitles; collaborations with growers and markets in Southeast Asia.
- **Revenue beyond ads,** once trust is built: guides, fruit-seller sponsors.

## Next actions
- [ ] Voice test: the same paragraph in Kokoro, an expressive AI voice, and our own recording.
- [ ] Add video-clip support to the renderer.
- [ ] Set the persimmon end screen and chapters in YouTube Studio.
- [ ] Decide how to sync large videos between computers (mp4 is gitignored).

## Questions for the next review
- Did the new persimmon hook change 30-second retention?
- After the voice change, do the comments still say "AI" or "robotic"?

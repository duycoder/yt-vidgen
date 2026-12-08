---
name: the-boi-fruit-animation
description: Use when making a TikTok episode (script, storyboard or the finished animated video) for The Boi Fruit - an about 60 s vertical 2D animated story where an original talking-fruit character lives a small adventure that carries 1-3 true fruit facts and points children to a longer video on YouTube @TheBoiFruit. Not for YouTube Shorts. Also for a weekly batch of three episodes about one fruit.
---

# The Boi Fruit: TikTok story episodes

Create production-ready English TikTok scripts, storyboards and finished animations about fruit. Each episode
is a small animated movie of about 60 seconds: the fruit's own talking character lives a short adventure, and the
story carries one to three true facts. It ends by pointing interested viewers to a relevant longer video on
YouTube @TheBoiFruit (https://www.youtube.com/@TheBoiFruit).

These are not YouTube Shorts. A Short is a fast fact video; a TikTok episode is a story with characters.

## Audience and language

- Write all spoken lines, on-screen text, captions and calls to action in English, even when the production
  request is written in Vietnamese.
- Write for elementary-school children and families. Use short sentences, familiar words and a warm, curious
  tone. Explain unfamiliar words through dialogue or action.
- Give viewers the answer inside the episode. Use the YouTube CTA to offer a related story, experiment or
  historical detail, never the missing answer.

## Visual direction

- Original 2D educational cartoon characters: bold outlines, bright flat colours, expressive faces, simple
  backgrounds. Never copy or imitate an existing cartoon character or studio style.
- Use reaction shots, visual jokes and short comedic pauses to make the explanation fun. Keep the comedy
  friendly: no mean jokes, no gross-out, nothing scary.
- Give each fruit a recognizable shape, colour, face and personality, botanically right (true shape, skin,
  colour, inside). Reuse its character description across every shot and every episode.
- Compose for vertical 9:16. Keep faces and important action away from the interface edges (see safe zones).
- Generate visuals without text. Subtitles and on-screen text are added in editing.

## Episode structure

Default to about 60 seconds (45-90), 7-10 shots, a narrator plus the hero and at most two side characters.

1. Hook (0-3 s): drop into a moment of surprise, trouble or a funny question. No intro, no title card.
2. Setup (3-12 s): who the hero is, where they are and what they want.
3. Problem and journey (12-35 s): something goes wrong or a mystery appears; the hero travels, asks, tries. The
   facts arrive through what happens and what the side characters say, never as a lecture.
4. Twist (35-48 s): the surprising true fact is the turn of the story.
5. Ending (48-55 s): the problem is solved; the hero says the one thing to remember in their own words.
6. CTA (last 3-5 s): one short line naming the specific YouTube story.

Write it as beats: one spoken line by one speaker each (the narrator or a character). Several beats share a
shot. The narrator links the scenes in a warm storyteller voice; the characters speak in their own personality.
Each speaker gets their own voice.

## Fact checking and YouTube destination

- Use the linked YouTube video, its transcript or script, notes, or the supplied reference to connect each
  episode to the longer story. If the video is unavailable, work from the supplied title or summary and flag any
  detail that needs verification.
- Verify scientific and historical claims when sources are available. Never invent facts, dates, numbers or
  details about a video.
- If a matching long video is known, put its exact URL in the production notes. If none is known, use the
  channel URL and flag that the episode still needs a matching destination.
- Say "link in bio" only when a clickable link is confirmed. Otherwise say "Search The Boi Fruit on YouTube" and
  show @TheBoiFruit on screen.

## Output for each episode

1. Episode title, fruit, a one-sentence logline, and the 1-3 facts the story teaches.
2. YouTube destination and the reason to watch the longer story.
3. The cast (hero and side characters, each with a reusable character prompt) and a timed storyboard of beats
   with columns for shot, speaker, line, visuals and on-screen text.
4. One English generation prompt per shot.
5. Clean voice-over text, TikTok caption and end-card text, ready to paste.

When asked for a weekly batch, default to three episodes about one fruit. Each episode is a different story
(place, time or problem) and teaches different facts. Reuse the same character and visual direction across the batch.

## Producing the finished video

Follow this when you are asked to animate an episode whose script and voice-over already exist.

### Character (make once per fruit, then reuse)
- The character lives in the project's `character/` folder: `character.json` (name, personality, the reusable
  character prompt) and transparent PNG parts or poses.
- If `character/` already has the art, reuse it exactly: same shape, colours, face and proportions. Do not
  redraw or "improve" it.
- If it has no art yet, draw it once from the character prompt and save it there for every later episode:
  body, eyes open, eyes closed (blink), mouth closed, 2-3 mouth-open shapes (talking), and poses or expressions
  for happy, surprised, thinking, laughing and proud. Bold dark outline, flat colours, simple shading at most.
- Draw it in code (SVG or Python/Pillow at 2x then downscale, so edges are smooth), or with an image model if one
  is available. Same look in every shot either way.

### Side characters
- Draw them once per episode in the same style as the hero (bold outline, flat colours) and keep them identical
  in every shot. The narrator is heard, not seen.

### Animation
- Only the character who speaks a beat moves their mouth: switch mouth shapes from the voice's loudness (frame RMS), closed in
  silence. Blink every 2-4 s. Gentle idle bob or squash and stretch so the character is never frozen.
- Reactions sell the joke: a pop of scale on surprise, a short hold before the payoff, a small bounce on the
  punchline. Simple flat backgrounds per shot with one or two props that show the fact.
- Shot changes follow the shot start times of the voice. Use simple camera moves (slow push-in, pan across a
  wide background) and small transitions between places so it feels like a movie, not a slideshow. A comedic pause is a visual hold inside a shot;
  never cut or re-time the recorded voice.
- No camera shake, flashes or fast strobing (young viewers).

### Text, safe zones and end card
- Burn in subtitles from the voice lines: big rounded bold font, white with a dark outline, 2 lines at most, timed
  to the voice. Character lines may be tinted with that character's colour; narrator lines stay white.
- TikTok safe zones on 1080x1920: keep faces, subtitles and on-screen text out of the top 160 px, the bottom
  480 px and the right 140 px (buttons and caption cover them).
- The last 2-3 s are the end card: the character waving or pointing, the CTA line, and @TheBoiFruit large and
  readable. Use the end-card text from the script.

### Delivery
- `tiktok.mp4`: 1080x1920, 30 fps, H.264 + AAC, `-pix_fmt yuv420p -movflags +faststart`.
- `cover.png`: a 1080x1920 frame with the hero and the hook.
- `caption.txt`: the TikTok caption, ready to paste.
- `sources.md`: the source of every fact, and every asset with its licence (generated or drawn art included).
- `notes.md`: what you built shot by shot, the destination URL, and anything to verify before posting.
- Before you finish, run `ffprobe` on the video and look at 6 frames (start, four through the story, end). Check that
  subtitles match the voice, nothing important sits in a safe zone, and the character looks the same as in
  `character/`.

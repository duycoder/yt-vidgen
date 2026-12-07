"""🎬 TikTok story episodes for "The Boi Fruit": about 60 s animated mini-movies (not YouTube Shorts).
A narrator and the fruit's own character (plus at most two side characters) tell a small story with a beginning,
a problem, a twist and an ending; the story carries 1-3 true facts and ends by pointing to the long YouTube video.

Flow: 💡 AI suggests story ideas -> ✍ AI writes the episode (beats, cast, shot prompts; editable) -> 🎙 each speaker
gets their own Kokoro voice -> ▶ an agent (Codex / Claude Code / Antigravity) animates tiktok.mp4.
Rules live in the repo skill .claude/skills/the-boi-fruit-animation (inlined for every agent).

Each episode lives in projects/<fruit>/tiktok/NN-slug/; the fruit's character in projects/<fruit>/character/."""
import json
import re
import time
from pathlib import Path

import shorts
import studio
import vidgen

SKILL = "the-boi-fruit-animation"
CHANNEL = "@TheBoiFruit"
CHANNEL_URL = "https://www.youtube.com/@TheBoiFruit"
SECONDS = (45, 90, 60)  # min, max, default
NARRATOR = "Narrator"
VOICE_POOL = ["am_puck", "af_bella", "bm_lewis", "af_sky", "am_echo", "bf_lily"]  # cast, in order
NARRATOR_VOICE = "bm_fable"  # "kể chuyện"


def secs(v):
    lo, hi, d = SECONDS
    return max(lo, min(hi, int(v or d)))


# ----------------------------------------------------------------- character and destination
def character_dir(p: Path):
    """One hero character per fruit, shared by every episode: character.json + the drawn PNG parts/poses."""
    return p / "character"


def character_of(p: Path):
    f = character_dir(p) / "character.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    except ValueError:
        return None


def save_character(p: Path, ch: dict):
    d = character_dir(p)
    d.mkdir(exist_ok=True)
    keep = {k: ch.get(k, "") for k in ("name", "personality", "prompt")}
    (d / "character.json").write_text(json.dumps(keep, ensure_ascii=False, indent=2), encoding="utf-8")
    return keep


def character_art(p: Path):
    d = character_dir(p)
    return sorted(x.name for x in d.glob("*.png")) if d.is_dir() else []


def destination(p: Path):
    """Where the episode sends viewers: the long video's URL if set in youtube.json, else the channel (flagged).
    bio_link: a clickable link in the TikTok bio is confirmed -> the CTA may say 'link in bio'."""
    try:
        yt = json.loads((p / "youtube.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        yt = {}
    url = (yt.get("video_url") or "").strip()
    return {"url": url or CHANNEL_URL, "matched": bool(url), "title": yt.get("title") or f"The History of {p.name}",
            "bio_link": bool(yt.get("bio_link"))}


# ----------------------------------------------------------------- prompts
IDEAS_PROMPT = """You plan TikTok episodes for "The Boi Fruit": about {seconds}-second animated 2D mini-movies for
children and families. In each one, the fruit's own talking character lives a small adventure (a beginning, a problem,
a twist, an ending) and the story carries 1-3 true facts. Each episode ends by pointing to the longer YouTube video
"{title}" on @TheBoiFruit. The fruit is {topic}.
Suggest {n} episodes. Each is a DIFFERENT story (different place, time or problem) built on DIFFERENT true facts from
the long video's script below. Warm, funny and curious; the answer is given inside the story, never held back.

Return ONLY a JSON array in a code block:
[{{"title": "episode title", "logline": "the story in one sentence: who wants what, what goes wrong, how it ends",
  "hook": "the first line in the first 2 seconds", "fact": "the fact(s) the story teaches",
  "why": "the joke, twist or emotional payoff"}}]

Script of the long video:
{script}"""

EPISODE_PROMPT = """{skill}

---
Write ONE episode now, following the guide above. Fruit: {topic}. Length: about {seconds} seconds.
Episode idea: {idea}

Hero character: {character}
Side characters: at most two (another fruit, a farmer, a cook, a child, an animal...), only when the story needs them.
The narrator tells the story between the characters' lines.

YouTube destination: {destination}
CTA rule: {cta_rule}

Write the story as "beats": one beat = one spoken line by ONE speaker ("{narrator}" or a cast name). Several beats can
share a shot ("shot" number); a new shot = a new picture. About {beats} beats in {shots} shots, about {words} spoken
words in total. Lines are short and natural to say aloud; characters speak in their own personality.
"text" is optional on-screen text (max 5 words, added in editing). "visual" says what the viewer sees in that beat.
Each shot also gets an English generation prompt in the first beat of the shot ("prompt": characters + action + place,
no text). Put any claim you could not verify in "verify".

Use the long video's script below as the source of facts.

Return ONLY a JSON object in a code block:
{{"title": "...", "fruit": "{topic}", "logline": "...", "facts": ["the 1-3 facts the story teaches"],
  "destination": {{"url": "...", "reason": "why a child would want to watch the longer story"}},
  "cast": [{{"name": "hero name", "role": "hero", "personality": "...", "prompt": "the reusable character prompt"}},
           {{"name": "...", "role": "side", "personality": "...", "prompt": "..."}}],
  "beats": [{{"shot": 1, "speaker": "{narrator} or a cast name", "line": "...", "text": "...", "visual": "...",
             "prompt": "..."}}],
  "caption": "TikTok caption with 3-5 hashtags", "end_card": "end-card text",
  "verify": ["..."], "sources": ["source - what it supports"]}}

Script of the long video:
{script}"""


def ideas_prompt(p: Path, n=3, seconds=SECONDS[2]):
    return IDEAS_PROMPT.format(seconds=seconds, title=shorts.title_of(p), topic=p.name, n=n,
                               script=shorts.long_script(p))


def episode_prompt(p: Path, idea: str, seconds: int):
    dest = destination(p)
    ch = character_of(p)
    if ch:
        character = ("REUSE this existing character exactly (copy name and prompt word for word as the cast's hero): "
                     + json.dumps(ch, ensure_ascii=False))
    else:
        character = (f"none yet: create an original hero for {p.name} (true shape and colour, simple face, a clear "
                     "personality). It will be reused in every later episode.")
    if dest["matched"]:
        where = f'{dest["url"]} (the long video "{dest["title"]}")'
    else:
        where = (f'no matching long video URL is known yet. The long video is "{dest["title"]}". Use the channel URL '
                 f'{CHANNEL_URL} and add to "verify": "needs the matching long-video URL".')
    cta = ('a clickable link in the TikTok bio is confirmed: the CTA may say "link in bio".' if dest["bio_link"] else
           'no clickable link is confirmed: the CTA says "Search The Boi Fruit on YouTube", and the end card shows '
           f'{CHANNEL}.')
    return EPISODE_PROMPT.format(skill=shorts.skill_text(SKILL) or "", topic=p.name, seconds=seconds, idea=idea,
                                 character=character, destination=where, cta_rule=cta, narrator=NARRATOR,
                                 beats=f"{round(seconds / 5)}-{round(seconds / 3.5)}",
                                 shots=f"{round(seconds / 9)}-{round(seconds / 6)}", words=round(seconds * 2.3),
                                 script=shorts.long_script(p))


# ----------------------------------------------------------------- episodes on disk
def tiktok_dir(p: Path):
    return p / "tiktok"


def speakers(data: dict):
    """Narrator first, then the cast in order, then anyone else who speaks."""
    names = [NARRATOR] + [c.get("name", "") for c in data.get("cast") or [] if c.get("name")]
    for b in data.get("beats") or []:
        if b.get("speaker") and b["speaker"] not in names:
            names.append(b["speaker"])
    return names


def default_voices(data: dict, p: Path = None):
    """Narrator = storyteller voice, each cast member a different voice. Keeps any voice already chosen."""
    old, out, pool = data.get("voices") or {}, {}, iter(VOICE_POOL)
    for s in speakers(data):
        if old.get(s) in studio.VOICES:
            out[s] = old[s]
        elif s == NARRATOR:
            out[s] = NARRATOR_VOICE
        else:
            out[s] = next(pool, "am_eric")
    return out


def clean(data: dict):
    """The AI's episode -> what we keep: beats with a line, shot numbers that never go back, a voice per speaker."""
    beats, shot = [], 0
    for b in data.get("beats") or []:
        if not (b.get("line") or "").strip():
            continue
        try:
            n = int(b.get("shot") or shot or 1)
        except (TypeError, ValueError):
            n = shot or 1
        shot = max(shot, n)
        beats.append({"shot": shot, "speaker": (b.get("speaker") or NARRATOR).strip(), "line": b["line"].strip(),
                      "text": b.get("text", ""), "visual": b.get("visual", ""), "prompt": b.get("prompt", "")})
    data = {**data, "beats": beats}
    data["voices"] = default_voices(data)
    return data


def hero(data: dict):
    cast = data.get("cast") or []
    return next((c for c in cast if c.get("role") == "hero"), cast[0] if cast else {})


def new_episode(p: Path, data: dict):
    """Create tiktok/NN-slug/episode.json (next free number, never reuses a folder)."""
    d = tiktok_dir(p)
    d.mkdir(exist_ok=True)
    nums = [int(m.group(1)) for x in d.iterdir() if x.is_dir() for m in [re.match(r"(\d+)-", x.name)] if m]
    slug = re.sub(r"[^a-z0-9]+", "-", (data.get("title") or "episode").lower()).strip("-")[:40] or "episode"
    ed = d / f"{max(nums, default=0) + 1:02d}-{slug}"
    ed.mkdir()
    save(ed, {**data, "id": ed.name, "created": time.strftime("%Y-%m-%d %H:%M")})
    return ed


def load(ed: Path):
    return json.loads((ed / "episode.json").read_text(encoding="utf-8"))


def save(ed: Path, data: dict):
    (ed / "episode.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (ed / "script.md").write_text(script_md(data), encoding="utf-8")


def _cell(v):
    return re.sub(r"\s*\n\s*", " / ", str(v or "")).replace("|", "/")


def script_md(data: dict, times=None):
    dest, beats = data.get("destination") or {}, data.get("beats") or []
    out = [f"# {data.get('title', '')}", "", f"Fruit: {data.get('fruit', '')}", f"Story: {data.get('logline', '')}", "",
           "Facts the story teaches:"] + [f"- {x}" for x in data.get("facts") or []] + [
           "", f"YouTube destination: {dest.get('url', '')}", f"Why watch the longer story: {dest.get('reason', '')}", "",
           "## Cast"] + [f"- **{c.get('name', '')}** ({c.get('role', '')}, voice {data.get('voices', {}).get(c.get('name'), '?')}): "
                         f"{c.get('personality', '')}" for c in data.get("cast") or []] + [
           f"- **{NARRATOR}** (voice {data.get('voices', {}).get(NARRATOR, '?')})", "",
           "## Storyboard", "| Shot | Beat | Time | Speaker | Line | On screen | Visual |", "|---|---|---|---|---|---|---|"]
    for i, b in enumerate(beats):
        t = f"{times[i]['start']:.1f}-{times[i]['end']:.1f}s" if times and i < len(times) else ""
        out.append(f"| {b['shot']} | {i + 1} | {t} | {_cell(b['speaker'])} | {_cell(b['line'])} | {_cell(b.get('text'))} | "
                   f"{_cell(b.get('visual'))} |")
    out += ["", "## Character prompts (reuse in every shot)"] + [f"- {c.get('name', '')}: {c.get('prompt', '')}"
                                                                for c in data.get("cast") or []]
    out += ["", "## Shot prompts"] + [f"{b['shot']}. {b['prompt']}" for b in beats if b.get("prompt")]
    out += ["", "## Voice-over"] + [f"{b['speaker']}: {b['line']}" for b in beats]
    out += ["", "## TikTok caption", data.get("caption", ""), "", "## End card", data.get("end_card", ""), "",
            "## To verify"] + [f"- {x}" for x in data.get("verify") or []] + ["", "## Sources"] + \
           [f"- {x}" for x in data.get("sources") or []]
    return "\n".join(out) + "\n"


FILES = (("video", "tiktok.mp4"), ("voice", "voice.m4a"), ("cover", "cover.png"), ("caption", "caption.txt"),
         ("notes", "notes.md"))


def listing(p: Path):
    d, out = tiktok_dir(p), []
    for ed in sorted(d.iterdir() if d.is_dir() else [], reverse=True):
        if not (ed / "episode.json").exists():
            continue
        files = {k: f"tiktok/{ed.name}/{f}" for k, f in FILES if (ed / f).exists()}
        dur = None
        if "voice" in files:
            try:
                dur = round(vidgen.duration(ed / "voice.m4a"), 1)
            except Exception:  # noqa: BLE001
                pass
        out.append({**load(ed), "files": files, "voice_seconds": dur,
                    "mtime": {k: int((p / v).stat().st_mtime) for k, v in files.items()}})
    return out


# ----------------------------------------------------------------- voice: one Kokoro voice per speaker
def make_voice(p: Path, ed: Path, log=print, voices=None, speed=None):
    """Every beat read by its speaker's voice -> voice.m4a + timings.json (start/end, shot and speaker of each beat).
    A short pause between beats of one shot, a longer one at a shot change."""
    import numpy as np
    data = load(ed)
    data["voices"] = default_voices({**data, "voices": {**(data.get("voices") or {}), **(voices or {})}})
    if speed:
        data["speed"] = float(speed)
    studio.kokoro(log)
    sr, t = 24000, 0.3
    pieces, times, cfgs = [np.zeros(int(sr * t), dtype=np.float32)], [], {}
    beats = data["beats"]
    for i, b in enumerate(beats):
        v = data["voices"].get(b["speaker"]) or NARRATOR_VOICE
        if v not in cfgs:
            cfgs[v] = {**studio.voice_cfg(p, {"voice": v, "voice2": "", "speed": data.get("speed")}),
                       "pad_start": 0.0, "pad_end": 0.0}
        wav, sr = studio.synth([(b["line"], 0.0)], cfgs[v])
        times.append({"beat": i + 1, "shot": b["shot"], "speaker": b["speaker"], "start": round(t, 2),
                      "end": round(t + len(wav) / sr, 2), "line": b["line"]})
        gap = 0.6 if i + 1 < len(beats) and beats[i + 1]["shot"] != b["shot"] else 0.3
        pieces += [wav, np.zeros(int(sr * gap), dtype=np.float32)]
        t += len(wav) / sr + gap
        log(f"  {i + 1}. {b['speaker']} ({v}): {len(wav) / sr:.1f}s")
    pieces.append(np.zeros(int(sr * 0.4), dtype=np.float32))
    cfg0 = next(iter(cfgs.values()))
    studio.write_m4a(np.concatenate(pieces), sr, ed / "voice.m4a", cfg0["loudness"])
    (ed / "timings.json").write_text(json.dumps(times, indent=2), encoding="utf-8")
    save(ed, data)
    (ed / "script.md").write_text(script_md(data, times), encoding="utf-8")
    total = vidgen.duration(ed / "voice.m4a")
    log(f"✓ voice.m4a {total:.1f}s, {len(cfgs)} giọng")
    return total


# ----------------------------------------------------------------- agent brief
def handoff(p: Path, ed: Path, agent: str, music_dir: Path):
    """Self-contained prompt for animating one episode (the skill is inlined: Claude Code runs inside
    projects/<fruit>, below the repo's .claude/skills, and Codex / Antigravity don't load skills)."""
    data = load(ed)
    times = json.loads((ed / "timings.json").read_text(encoding="utf-8"))
    total = vidgen.duration(ed / "voice.m4a")
    rel, cd = f"tiktok/{ed.name}", character_dir(p)
    h, art, dest = hero(data), character_art(p), destination(p)
    url = (data.get("destination") or {}).get("url") or dest["url"]
    rows = "\n".join(f"| {t['shot']} | {t['beat']} | {t['start']:.2f}–{t['end']:.2f}s | {_cell(t['speaker'])} | "
                     f"{_cell(b['line'])} | {_cell(b.get('text'))} | {_cell(b.get('visual'))} | {_cell(b.get('prompt'))} |"
                     for t, b in zip(times, data["beats"]))
    shots = {}
    for t in times:
        s = shots.setdefault(t["shot"], [t["start"], t["end"]])
        s[1] = t["end"]
    shot_rows = "\n".join(f"| {n} | {a:.2f}s | {b:.2f}s |" for n, (a, b) in sorted(shots.items()))
    cast = "\n".join(f"- **{c.get('name', '')}** ({c.get('role', '')}): {c.get('personality', '')}. Prompt: "
                     f"{c.get('prompt', '')}" for c in data.get("cast") or [])
    if art:
        char_rule = (f"`{cd.resolve()}` already has {h.get('name', 'the hero')}'s art ({', '.join(art[:14])}"
                     f"{'…' if len(art) > 14 else ''}). Reuse it exactly: same shape, colours and face. Add a missing pose "
                     "only if a shot needs it, in the same style, saved in that folder.")
    else:
        char_rule = (f"`{cd.resolve()}` has no art yet: this is the first episode for {p.name}. Draw "
                     f"{h.get('name', 'the hero')} once (all the parts and poses the guide lists) and save them there "
                     "as transparent PNGs, so every later episode reuses the same character.")
    cta = ('"link in bio" is allowed (a clickable link is confirmed).' if dest["bio_link"] else
           f'say "Search The Boi Fruit on YouTube" (no clickable link is confirmed) and show {CHANNEL} on the end card.')
    return f"""# The Boi Fruit TikTok story: {data.get('title', '')}

Animate a finished vertical TikTok mini-movie (about {total:.0f} s, 2D cartoon story) from the storyboard and voice-over
below. Write only inside `{(p / rel).resolve()}` and `{cd.resolve()}`; read anything else in the project, change
nothing else.

## Story
- Fruit: {data.get('fruit') or p.name}
- Logline: {data.get('logline', '')}
- Facts the story teaches: {'; '.join(data.get('facts') or [])}
- YouTube destination: {url}{'' if dest['matched'] else '  (channel URL: no matching long-video URL is set yet; flag it in notes.md)'}
- Why watch the longer story: {(data.get('destination') or {}).get('reason', '')}
- End card text: {data.get('end_card', '')}
- CTA: {cta}

## Cast (the narrator is heard, not seen)
{cast}
- {char_rule}
- Side characters: draw them once per episode in the same style (bold outline, flat colours), saved in
  `{rel}/work/cast/`, and keep them identical in every shot.

## Files
- Voice-over (final, use as is): `{(ed / 'voice.m4a').resolve()}`, {total:.1f} s. Each speaker has their own voice.
- Beat timings: `{(ed / 'timings.json').resolve()}` (start/end, shot and speaker of every line in the voice file)
- Script and storyboard: `{(ed / 'script.md').resolve()}`
- Long video script (background facts): `{(p / 'texts').resolve()}`
- Music you may use (optional, quiet): `{music_dir.resolve()}`
- Work folder for temporary files: `{(p / rel / 'work').resolve()}`

## Shots (a new picture starts at each shot's start)
| Shot | Start | Last line ends |
|---|---|---|
{shot_rows}

## Beats (timed to the voice)
| Shot | Beat | Time | Speaker | Line | On screen | Visual | Generation prompt |
|---|---|---|---|---|---|---|---|
{rows}

## How to build it
Follow the guide below (the **{SKILL}** skill), section "Producing the finished video". The script, storyboard and
voice are final. Where the guide and this brief disagree, **this brief wins**.

<{SKILL}>
{shorts.skill_text(SKILL)}
</{SKILL}>

## Channel rules (these win over anything else)
- English only on screen. The voice is `voice.m4a` exactly as recorded: no other text-to-speech, no re-timing.
- Only the character who speaks a beat moves their mouth; the narrator has no mouth on screen.
- Each shot starts at its start time above; the end card follows the last line; the video ends about 2.5 s after
  the voice.
- Original characters only. Kid-safe: friendly jokes, no flashes, no shaking camera.
- Music: none, or one quiet track (about -22 dB under the voice), credited in `caption.txt` if its licence asks.
- Never invent facts. If something in the storyboard looks wrong, keep the voice, and flag it in `notes.md`.

## Output (inside `{rel}/`)
| File | What |
|---|---|
| `tiktok.mp4` | 1080x1920, 30 fps, H.264 + AAC, `-pix_fmt yuv420p -movflags +faststart`, {total + 2:.0f}-{total + 3.5:.0f} s |
| `cover.png` | 1080x1920 frame: the hero and the hook |
| `caption.txt` | the TikTok caption, ready to paste: {data.get('caption', '')} |
| `sources.md` | every fact's source; every asset (drawn, generated, music) with its licence |
| `notes.md` | what you built shot by shot, the destination URL, anything to verify before posting |

## Before you return
1. `ffprobe` `tiktok.mp4`: 1080x1920, 30 fps, audio present, the length above.
2. Grab 6 frames (start, four through the story, end card) and look: subtitles match the voice and the speaker,
   nothing important in the TikTok safe zones, the hero matches `character/`, @TheBoiFruit readable on the end card.
3. Fix anything wrong and re-render. Then reply with a short summary and the list of files.
"""

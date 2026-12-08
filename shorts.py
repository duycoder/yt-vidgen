"""📱 Shorts made from a long-video project: AI suggests ideas -> AI writes a 5-8 scene script (editable) ->
the app records it with the long video's voice -> an AI agent animates and renders it.
Claude Code uses the fruit-facts-shorts skill; Codex / Antigravity get the skill's rules inside the prompt.

Each short lives in projects/<fruit>/shorts/<NN-style-slug>/ and is never overwritten by a later one."""
import json
import re
import time
from pathlib import Path

import studio
import vidgen

HERE = Path(__file__).resolve().parent

# style id -> label, what it is, rules for the agent
STYLES = {
    "did-you-know": dict(
        label="Did You Know", desc="One shocking fact, built up and revealed. Fast cuts, big text.",
        rules="Build the whole short around ONE surprising fact: tease it in the hook, add 2-3 supporting beats, reveal it "
              "big (pop-in text or number), then the twist. Cut every 2-3 s. Big bold on-screen text on every scene."),
    "history": dict(
        label="History in 45s", desc="Mini story: then -> turning point -> now. Old maps, paintings, a date counter.",
        rules="Tell it as a tiny story in time order: where/when it started, the turning point, where it is now. Show "
              "the time and place on screen (a year counter or date label, a simple animated map arrow when it travels). "
              "Old paintings / engravings / maps suit the early scenes; modern photos the last ones."),
    "nutrition": dict(
        label="Nutrition Card", desc="Number cards pop in, compared with familiar fruits.",
        rules="Every number comes from USDA FoodData Central (or a national food database), per 100 g, and is listed "
              "in sources.md. Show numbers as clean animated cards or bars that pop in, each compared with a familiar "
              "fruit (e.g. 'Vitamin C: yuzu 40 mg vs lemon 53 mg'). Never say it cures or prevents a disease; separate "
              "proven effects from early research; mention allergies or drug interactions if they matter."),
    "people": dict(
        label="People & Uses", desc="Humans with the fruit: growing, harvesting, cooking, festivals, odd uses.",
        rules="Show people doing things with the fruit: growing, harvesting, selling, cooking, festivals, surprising "
              "uses (dyes, baths, medicine traditions). Label traditional uses vs proven ones. Real photos of people "
              "where licences allow; otherwise AI pictures with no recognisable real person."),
    "myth-fact": dict(
        label="Myth vs Fact", desc="Myth on screen -> ✗ -> the real fact. Two or three rounds.",
        rules="2-3 rounds: the myth appears as on-screen text, a clear ✗ (red) stamps it, then the real fact with a ✓ "
              "(green) and one picture that proves it. Every fact is checkable and in sources.md."),
    "funny-story": dict(
        label="Funny Story", desc="A fruit mascot: setup -> problem -> twist -> punchline, built on a true fact.",
        rules="A cute original fruit mascot (botanically right shape and colour, simple face) in a setup / problem / "
              "twist / punchline plot that is still built on a TRUE fact. Never copy an existing cartoon character."),
    "slideshow": dict(
        label="Slideshow", desc="5-10 beautiful pictures, slow zoom and slides, calm voice.",
        rules="5-10 of the best pictures, one per scene, slow Ken Burns zoom (1.0 -> 1.12) and smooth slide or "
              "crossfade transitions; small clean caption text. Calm pacing that follows the voice."),
    "mix": dict(
        label="Mix (agent chooses)", desc="The agent mixes the styles that fit this fact best.",
        rules="Mix the styles that fit each beat best (fact reveal, number card, mini map, people using it). "
              "Keep one clear spine: the single most surprising fact."),
}

IDEAS_PROMPT = """You plan YouTube Shorts (vertical, 30-60 s, English) for a fruit education channel.
The long video "{title}" is about {topic}. Its script is below.
Suggest {n} different Shorts in the style "{style}" ({desc}). Each must be built on ONE true, surprising fact from
the script (or a well-known checkable fact about {topic}) that makes a viewer think "I never knew that!".
Don't repeat the same hook twice.

Return ONLY a JSON array in a code block:
[{{"title": "short catchy title", "hook": "the first spoken line (max 12 words)", "fact": "the one surprising fact",
  "why": "why it works as a short"}}]

Script of the long video:
{script}"""

SCRIPT_PROMPT = """Write a YouTube Short (vertical 9:16, {seconds} seconds, English) for a fruit education channel.
Topic: {topic}. Style: {style} - {desc}
Idea: {idea}
Style rules: {rules}

Structure, 5-8 scenes of 4-8 s:
1. Hook (0-3 s): curiosity, not generic.
2. Introduce the fruit.  3. Reveal the surprising background.  4. Why it matters (science or history).
5. Twist / unexpected discovery.  6. Memorable ending that points to the full video: "The full story is on the channel."
Short punchy spoken sentences, conversational, never textbook. About {words} spoken words in total.
Facts must be true; never invent events, studies or numbers. On-screen text max 8 words per scene.
Visual: say what the picture shows (concrete: thing, action, place, time), no text inside pictures.

Use the long video's script below as the source of facts.

Return ONLY a JSON object in a code block:
{{"title": "...", "caption": "1-2 sentence YouTube caption ending with 3-5 hashtags",
  "scenes": [{{"voice": "spoken line", "text": "on-screen text", "visual": "what the picture shows"}}],
  "sources": ["source name - what it supports"]}}

Script of the long video:
{script}"""


def long_script(p: Path, limit=14000):
    md = next((p / "texts").glob("*.md"), None)
    return md.read_text(encoding="utf-8")[:limit] if md else "(no script)"


def title_of(p: Path):
    try:
        return json.loads((p / "youtube.json").read_text(encoding="utf-8")).get("title") or f"The History of {p.name}"
    except (OSError, ValueError):
        return f"The History of {p.name}"


def parse_object(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("AI không trả về JSON: " + text[:200])
    return json.loads(m.group(0))


def shorts_dir(p: Path):
    return p / "shorts"


def new_short(p: Path, style: str, data: dict):
    """Create shorts/NN-style-slug/short.json (next free number, never reuses a folder)."""
    d = shorts_dir(p)
    d.mkdir(exist_ok=True)
    nums = [int(m.group(1)) for x in d.iterdir() if x.is_dir() for m in [re.match(r"(\d+)-", x.name)] if m]
    slug = re.sub(r"[^a-z0-9]+", "-", (data.get("title") or "short").lower()).strip("-")[:40] or "short"
    sd = d / f"{max(nums, default=0) + 1:02d}-{style}-{slug}"
    sd.mkdir()
    data = {**data, "id": sd.name, "style": style, "created": time.strftime("%Y-%m-%d %H:%M")}
    save(sd, data)
    return sd


def save(sd: Path, data: dict):
    (sd / "short.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"# {data.get('title', '')}", "", f"Style: {STYLES.get(data.get('style'), {}).get('label', data.get('style'))}", ""]
    for i, s in enumerate(data.get("scenes", []), 1):
        lines += [f"## Scene {i}", f"- Voice: {s.get('voice', '')}", f"- On screen: {s.get('text', '')}",
                  f"- Visual: {s.get('visual', '')}", ""]
    lines += ["## Caption", data.get("caption", ""), "", "## Sources"] + [f"- {x}" for x in data.get("sources", [])]
    (sd / "script.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def load(sd: Path):
    return json.loads((sd / "short.json").read_text(encoding="utf-8"))


def listing(p: Path):
    d = shorts_dir(p)
    out = []
    for sd in sorted(d.iterdir() if d.is_dir() else [], reverse=True):
        if not (sd / "short.json").exists():
            continue
        data = load(sd)
        files = {k: f"shorts/{sd.name}/{f}" for k, f in (("video", "short.mp4"), ("voice", "voice.m4a"),
                                                           ("cover", "cover.png"), ("caption", "caption.txt"),
                                                           ("notes", "notes.md")) if (sd / f).exists()}
        out.append({**data, "files": files, "mtime": {k: int((p / v).stat().st_mtime) for k, v in files.items()}})
    return out


def make_voice(p: Path, sd: Path, log=print, voice=None, speed=None):
    """One voice reads every scene -> voice.m4a + timings.json (start/end of each scene's line).
    Default: the long video's voice (project voice.json); a short can pick its own voice/speed (kept in short.json)."""
    import numpy as np
    data = load(sd)
    if voice:
        data["voice"] = voice
    if speed:
        data["speed"] = float(speed)
    cfg = {**studio.voice_cfg(p, {"voice": data.get("voice"), "speed": data.get("speed")}), "pad_start": 0.0, "pad_end": 0.0}
    studio.kokoro(log)
    pieces, times, t, sr = [], [], 0.25, 24000
    gap = 0.3
    pieces.append(np.zeros(int(sr * t), dtype=np.float32))
    for i, s in enumerate(data["scenes"]):
        wav, sr = studio.synth([(s["voice"].strip(), 0.0)], cfg)
        times.append({"scene": i + 1, "start": round(t, 2), "end": round(t + len(wav) / sr, 2), "voice": s["voice"]})
        pieces += [wav, np.zeros(int(sr * gap), dtype=np.float32)]
        t += len(wav) / sr + gap
        log(f"  cảnh {i + 1}: {len(wav) / sr:.1f}s")
    pieces.append(np.zeros(int(sr * 0.4), dtype=np.float32))
    studio.write_m4a(np.concatenate(pieces), sr, sd / "voice.m4a", cfg["loudness"],
                     constant_level=cfg.get("delivery") == "story")
    (sd / "timings.json").write_text(json.dumps(times, indent=2), encoding="utf-8")
    data["voice_name"] = cfg["voice"]
    save(sd, data)
    total = vidgen.duration(sd / "voice.m4a")
    log(f"✓ voice.m4a {total:.1f}s ({cfg['voice']})")
    return total


def skill_text(name="fruit-facts-shorts"):
    """A Claude skill's instructions, for agents that can't load skills (Codex, Antigravity). Looks in the repo's
    .claude/skills first (travels with git), then the user's ~/.claude/skills."""
    for root in (HERE / ".claude" / "skills", Path.home() / ".claude" / "skills"):
        for f in root.glob(f"**/{name}/SKILL.md"):
            t = f.read_text(encoding="utf-8")
            return re.sub(r"^---.*?---\s*", "", t, flags=re.S).strip()
    return ""


def handoff(p: Path, sd: Path, agent: str, music_dir: Path):
    """Self-contained prompt for one short."""
    data = load(sd)
    st = STYLES.get(data["style"], STYLES["mix"])
    times = json.loads((sd / "timings.json").read_text(encoding="utf-8"))
    total = vidgen.duration(sd / "voice.m4a")
    rel = f"shorts/{sd.name}"
    pics = sorted(x.name for x in (p / "pics").glob("*") if x.suffix.lower() in vidgen.IMG_EXT) if (p / "pics").is_dir() else []
    scenes = "\n".join(f"| {t['scene']} | {t['start']:.2f}–{t['end']:.2f}s | {s.get('voice', '')} | {s.get('text', '')} | {s.get('visual', '')} |"
                       for t, s in zip(times, data["scenes"]))
    if agent == "claude":
        how = ("Use your **fruit-facts-shorts** skill for how to build the visuals, animate, render and check "
               "(its sections 4-6). Its steps 1-3 (questions, research, script) are already done: the script and voice "
               "below are final. Where the skill and this brief disagree, **this brief wins**.")
    else:
        sk = skill_text()
        how = ("Follow the production guide below for how to build the visuals, animate, render and check (its sections "
               "4-6). Its steps 1-3 (questions, research, script) are already done: the script and voice below are final. "
               "Where the guide and this brief disagree, **this brief wins**.\n\n<production-guide>\n" + sk + "\n</production-guide>"
               ) if sk else "Build it with Python (Pillow / moviepy) or Remotion and ffmpeg."
    return f"""# YouTube Short: {data.get('title', '')}

Make a finished vertical YouTube Short for the fruit education channel, from the script and voice-over below.
Work only inside `{(p / rel).resolve()}`; read anything else in the project, change nothing outside that folder.

## Files
- Short folder: `{(p / rel).resolve()}`
- Voice-over (final, use as is): `{(sd / 'voice.m4a').resolve()}`, {total:.1f} s, voice {data.get('voice_name', '')}.
- Scene timings: `{(sd / 'timings.json').resolve()}` (start/end of each scene's line in the voice file)
- Script: `{(sd / 'script.md').resolve()}`
- Pictures of the long video: `{(p / 'pics').resolve()}` ({len(pics)} files) with licences in `pics/credits.json`
- Long video script (background facts): `{(p / 'texts').resolve()}`
- Music you may use (optional, quiet): `{music_dir.resolve()}`
- Work folder for temporary files: `{(p / rel / 'work').resolve()}`

## Style: {st['label']}
{st['desc']}
{st['rules']}

## Script (timed to the voice)
| # | Time | Voice | On screen | Visual |
|---|---|---|---|---|
{scenes}

## How to build it
{how}

## Channel rules (these win over anything else)
- English only: on-screen text, subtitles, caption.
- The voice is `voice.m4a` exactly as recorded. No other text-to-speech, no re-timing of the voice.
- Each scene's visuals change at its start time from `timings.json`; the video ends ~0.5 s after the voice.
- Burn in subtitles from the voice lines (big, bold, white with dark outline), timed to `timings.json`.
- Keep the top 15% and bottom 20% free of key text (YouTube's buttons and caption cover them).
- Pictures: reuse the long video's pictures first (check its licence in `pics/credits.json`). Any new picture must be
  CC0 / public domain / CC BY / CC BY-SA (never NC or ND) or generated by you; list every picture and its licence in
  `sources.md`. Note: pictures credited "licence unknown" may not be safe on a monetized channel; prefer others.
- Music: none, or one quiet track from the music folder (about -20 dB under the voice). Credit it in `caption.txt` if
  its licence asks for credit.
- Never invent facts or numbers. Don't copy existing cartoon characters.

## Output (all inside `{rel}/`)
| File | What |
|---|---|
| `short.mp4` | 1080x1920, 30 fps, H.264 + AAC, `-pix_fmt yuv420p -movflags +faststart`, {total:.0f}-{total + 1:.0f} s |
| `cover.png` | 1080x1920 cover frame with the hook text |
| `caption.txt` | the caption with 3-5 hashtags, plus any music/picture credits |
| `sources.md` | every fact's source and every picture/music file with its licence |
| `facts.md` | fact sheet: title, style, hook, main discovery, key facts, sources |
| `notes.md` | what you built, scene by scene, and anything the creator should check |

## Before you return
1. `ffprobe` `short.mp4`: 1080x1920, 30 fps, audio present, length within 1 s of {total + 0.5:.1f} s.
2. Grab 4 frames (start, two middle, end) with ffmpeg and look at them: text readable, nothing cut off, the fruit
   looks right, subtitles match the voice.
3. Fix anything wrong and re-render. Then reply with a short summary and the list of files.
"""

"""Step ⓪ of the pipeline: topic ideas -> voice-over script -> voices (Kokoro TTS, local & free)."""
import json
import math
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import requests

import vidgen

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
IDEAS_FILE = HERE / "data" / "ideas.json"
KOKORO_FILES = {"kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
                "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"}
VOICES = {  # Kokoro English voices (b = British, a = American; f = female, m = male)
    "bf_emma": "🇬🇧 Emma — nữ, nhẹ nhàng", "bf_isabella": "🇬🇧 Isabella — nữ, rõ ràng", "bf_alice": "🇬🇧 Alice — nữ",
    "bf_lily": "🇬🇧 Lily — nữ, trẻ", "bm_fable": "🇬🇧 Fable — nam, kể chuyện", "bm_george": "🇬🇧 George — nam, trầm",
    "bm_lewis": "🇬🇧 Lewis — nam", "bm_daniel": "🇬🇧 Daniel — nam",
    "af_heart": "🇺🇸 Heart — nữ, ấm (chất lượng cao nhất)", "af_bella": "🇺🇸 Bella — nữ, truyền cảm", "af_nicole": "🇺🇸 Nicole — nữ, thì thầm",
    "af_sarah": "🇺🇸 Sarah — nữ", "af_sky": "🇺🇸 Sky — nữ", "af_nova": "🇺🇸 Nova — nữ", "af_aoede": "🇺🇸 Aoede — nữ",
    "af_kore": "🇺🇸 Kore — nữ", "af_jessica": "🇺🇸 Jessica — nữ", "af_river": "🇺🇸 River — nữ", "af_alloy": "🇺🇸 Alloy — nữ",
    "am_michael": "🇺🇸 Michael — nam, trầm ấm", "am_fenrir": "🇺🇸 Fenrir — nam, mạnh", "am_puck": "🇺🇸 Puck — nam, vui",
    "am_onyx": "🇺🇸 Onyx — nam, trầm", "am_eric": "🇺🇸 Eric — nam", "am_liam": "🇺🇸 Liam — nam", "am_adam": "🇺🇸 Adam — nam",
    "am_echo": "🇺🇸 Echo — nam",
}
VOICE_DEFAULTS = dict(voice="bm_george",  # the channel voice (chosen 2026-12-03); keep it for every episode
                      voice2="", mix=0.3, lang="auto", speed=1.0, sentence_pause=0.25,
                      clause_pause=0.1, pause_scale=1.0, pad_start=0.3, pad_end=0.6, loudness=-16, lexicon="",
                      delivery="story")
VOICE_SAMPLE_LIMIT = 800
VOICE_SAMPLE_VERSION = 4


def voice_cfg(proj: Path = None, override=None):
    """Voice settings: defaults <- project's voice.json <- override (from the UI)."""
    cfg = dict(VOICE_DEFAULTS)
    if proj and (proj / "voice.json").exists():
        cfg.update(json.loads((proj / "voice.json").read_text(encoding="utf-8")))
    cfg.update({k: v for k, v in (override or {}).items() if k in VOICE_DEFAULTS and v is not None})
    for k in ("mix", "speed", "sentence_pause", "clause_pause", "pause_scale", "pad_start", "pad_end", "loudness"):
        cfg[k] = float(cfg[k])
    if cfg["voice"] not in VOICES or (cfg["voice2"] and cfg["voice2"] not in VOICES):
        raise ValueError("unknown voice")
    if cfg["delivery"] not in ("story", "steady"):
        raise ValueError("unknown delivery")
    cfg["speed"] = min(2.0, max(0.5, cfg["speed"]))
    return cfg


def save_voice_cfg(proj: Path, cfg):
    (proj / "voice.json").write_text(json.dumps({k: cfg[k] for k in VOICE_DEFAULTS}, indent=2, ensure_ascii=False),
                                     encoding="utf-8")

# ----------------------------------------------------------------- prompts
# video angle: key -> (Vietnamese label for the UI, what the video is about, what the script's parts should cover)
ANGLES = {
    "auto": ("🎲 AI tự chọn góc hay nhất", "the strongest angle for this fruit (history, surprising facts, science, health, "
             "food & culture or a dark side), whichever makes the best story",
             "whatever this angle needs: pick from origins and legends, how people used it, how it grows, the science, "
             "how it spread, health and modern life"),
    "history": ("📜 Lịch sử", "the history of the fruit: origins, legends, how it spread and changed the world",
                "origins and legends, how people used it, how it grows, the science, how it spread and modern life"),
    "facts": ("🤯 Sự thật bất ngờ", "surprising, little-known true facts about the fruit, each one a small story",
              "one surprising true fact per part, each shown as a scene, building to the most surprising one"),
    "science": ("🔬 Khoa học", "the science of the fruit: how it grows, its chemistry, taste, smell, colour and genetics",
                "how the plant grows and reproduces, the chemistry of taste, smell and colour, breeding and genetics, "
                "what scientists are studying now"),
    "health": ("🥗 Dinh dưỡng & sức khoẻ", "nutrition and health: what is really in the fruit, what research says, "
               "myths and risks (no medical promises)",
               "what is inside the fruit, what studies really show, popular myths, who should be careful, how to eat it well"),
    "culture": ("🍲 Ẩm thực & văn hoá", "food and culture: how different countries eat, cook, celebrate and believe in the fruit",
                "dishes and recipes around the world, festivals and traditions, beliefs and symbols, how to cook it at home"),
    "dark": ("🕵 Mặt tối & bí ẩn", "the dark side or mystery: wars, crime, slavery, disease, bans, scandals or unsolved questions "
             "connected to the fruit (told calmly and accurately)",
             "the hidden or dark events behind the fruit, the people affected, what is still unknown and what changed"),
}


def angle(key):
    return ANGLES.get(key or "auto", ANGLES["auto"])


IDEAS_PROMPT = """Suggest {n} ideas for an 8-10 minute YouTube fruit documentary for an English-speaking audience \
(calm narration, illustrated).
ANGLE: {angle}.
{subject}
Use web search if you can. Every idea must be TRUE and story-rich.
"angle" is one of: history, facts, science, health, culture, dark.
Return ONLY one code block containing a JSON array, no other text:
```json
[{{"fruit": "...", "angle": "history", "title": "catchy YouTube title", "hook": "one-sentence surprising hook", "why_now": "why people care now"}}]
```"""

IDEAS_ANY_FRUIT = """Suggest {n} DIFFERENT fruits (or fruit-like plants). Prefer fruits that are getting attention right now \
(health trends, social media, news, recent YouTube interest) AND fit the angle above.
Do NOT suggest any of these (already made): {done}."""

IDEAS_ONE_FRUIT = """Every idea is about this ONE fruit: "{fruit}". Give {n} clearly DIFFERENT video ideas about it \
(different story, question and title each; mix angles if the angle above lets you), so the creator can pick one."""

RESEARCH_PROMPT = """I want to make an 8-10 minute YouTube documentary about this fruit: "{fruit}",
for an English-speaking audience (calm narration, illustrated). ANGLE: {angle}.

These are the competing long videos already on YouTube (views | minutes | date | channel | title):
{competitors}

Use web search to research "{fruit}" for this angle: history, legends, surprising facts, why people care about it now
(health trends, news, social media, supermarkets), and what the competitors above already cover.
Then answer in JSON:
- "fruit": the fruit's common English name
- "hook": one surprising sentence that makes people want to watch (English)
- "why_now": why it gets attention now (Vietnamese)
- "covered": what the competitors already cover and how (Vietnamese, 1-2 sentences)
- "angle": the unique story angle WE should take that competitors miss (Vietnamese, 1-2 sentences)
- "titles": 3 different catchy titles for our angle (English), each at most {tmax} characters
- "hashtags": 2-3 hashtags, the first is the fruit itself (e.g. "#monkfruit #foodhistory")
RULE: each title + " " + hashtags must be at most 100 characters in total.
Return ONLY one code block with a JSON array of one object, no other text:
```json
[{{"fruit": "...", "hook": "...", "why_now": "...", "covered": "...", "angle": "...", "titles": ["...", "...", "..."], "hashtags": "#a #b"}}]
```"""


def fit_title(title, hashtags, limit=100):
    """Keep title + ' ' + hashtags within limit: drop hashtags from the end first, then shorten the title."""
    title, hs = (title or "").strip(), (hashtags or "").split()
    while hs and len(f"{title} {' '.join(hs)}") > limit:
        hs.pop()
    if len(title) > limit:
        title = title[:limit].rsplit(" ", 1)[0]
    return title, " ".join(hs)


HOOK_STYLES = [
    "start in the middle of a real historical event with a date and a real place (a ship, a royal court, an expedition)",
    "start with one hard-to-believe true number or fact about this fruit, said plainly, then react to it",
    "start with a mistake: someone eats, cuts or cooks this fruit the wrong way and pays for it",
    "start with a common belief about this fruit that turns out to be wrong",
    "start at the tree or the farm: the moment of growing or harvest, told from the plant's side",
    "start with a direct question to the viewer about this fruit that most people get wrong",
    "start with a real, named person from history whose life was changed by this fruit",
    "start with a strange law, ban, price or record connected to this fruit",
    "start in a home kitchen with a family recipe or a grandmother's habit, then twist it",
    "start with the science: what happens inside the fruit (or your mouth) in one second, as a tiny scene",
]


def used_openings(projects_dir: Path, skip: str = "", limit: int = 8):
    """First ~2 sentences of Part 1 of other projects' scripts, so a new script does not open the same way."""
    out = []
    files = sorted(projects_dir.glob("*/texts/script.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    for f in files:
        if f.parent.parent.name == skip:
            continue
        lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        for ln in lines:
            s = ln.strip()
            if s and not s.startswith(("#", "```")) and s.lower() != "markdown":
                s = re.sub(r"\[pause[^\]]*\]|\*\*", "", s)
                sents = re.split(r"(?<=[.!?])\s+", s)
                out.append("  - " + " ".join(sents[:2])[:220])
                break
        if len(out) >= limit:
            break
    return "\n".join(out) or "  - (none yet)"


SCRIPT_PROMPT = """Write the voice-over script for a YouTube fruit documentary: "{title}" (topic: {topic}).
AUDIENCE: curious adults aged 25-34, mostly in the USA, also Southeast Asia. Many are not native English speakers, \
so use everyday words. The goal is to EDUCATE: they should finish knowing something true and useful about this fruit.

LENGTH: about {minutes} minutes in total, exactly {parts} parts, each part 110-140 words (about 50 seconds of speech).
TELL A STORY, NOT A LIST OF FACTS:
- Part 1 = the hook, NOT a summary. THIS episode's opening style: {hook_style}. \
Raise ONE central question or mystery that the whole video answers, specific to THIS fruit.
- The opening must feel fresh: do NOT start with "Imagine", "Picture this" or "You're standing", and do NOT open \
in a market, shop or supermarket. Other episodes of this channel already open like this, so do not copy their \
setting, sentence shape or first words:
{used_openings}
- Every part after that is a SCENE: a specific person, place and moment (a trader in a sixteenth-century port, \
a farmer at dawn, a scientist at a microscope) with something at stake, not a general overview. Show, then explain.
- End each part (except the last) with a small open loop that pulls into the next ("But the ship never arrived.", \
"And that's where things get strange."), and bring the central question back in the middle of the video.
- VIDEO ANGLE: {angle}. Across the parts cover {coverage}, in whatever order makes the best story. \
The last part answers the central question.
- At least one part must be PRACTICAL: what it tastes like, how to pick, eat or store it, where people can buy it.

THE NARRATOR (the same in every episode): a curious FOOD DETECTIVE who solves the puzzle WITH the viewer, \
not someone reading a finished encyclopedia. Calm, warm, a little dry wit: deliver strange facts in a matter-of-fact \
tone and let the absurdity speak for itself. In sensory moments (taste, smell, a kitchen, an orchard) the detective \
slows down like a field explorer describing what's in front of them.
- Think out loud: "So why...?", "Here's the catch.", "Turns out...", "That didn't last.", "Which raises a question."
- Use dashes for pivots: "People thought it was poisonous — until one sailor tried it."
- Never hype ("insane", "mind-blowing"), never shout.

SOUND LIKE A PERSON TALKING TO A FRIEND, NOT AN ENCYCLOPEDIA (viewers call encyclopedia narration "AI slop"):
- Short sentences, mostly under 18 words. Mix very short ones in ("It thrived.").
- Use contractions (it's, didn't, you'd, that's) and talk to the viewer as "you".
- Ask the viewer at least one question in every part ("Would you eat that?", "So where did it come from?").
- React at least once per part, with a little warmth or humour ("Honestly? It looks dangerous.", "You can. Just maybe not twice.").
- Make the question specific to the story and answer it soon after. Let a short reaction or reveal land on its own, \
and place the key word near its end ("It was the seed."). Use longer, flowing sentences around those short beats.
- Mark two to four key phrases per part using **bold**, such as "It travelled **thousands of kilometres**." \
Each marked sentence will be read at a slightly slower pace. Put the surprising word where the sentence \
naturally stresses it, often near the end, and keep the punctuation outside the bold text.
- Use the senses: taste, smell, texture, colour, sound.
- AVOID essay words: possesses, remarkable, renowned, boasts, myriad, testament, delve, tapestry, thus, moreover, \
furthermore, in addition, consequently, "it is worth noting", "botanists trace its origins".
- Write numbers and years as words (it is read by text-to-speech). No lists, no headings inside parts, no emojis, \
no stage directions.

BE ACCURATE (trust is everything): when something is legend or disputed, say so ("the story goes", "historians aren't sure"). \
Never invent names, dates or quotes. No medical promises: say "researchers are studying", not "it cures" or "it protects".

PAUSES: Use [pause 0.3s] for an occasional breath, [pause 0.5s] when a reveal needs a beat, and [pause 1s] \
when the picture should change. Use 3 to 7 picture changes per part at natural shifts in the story. Let punctuation \
carry the other pauses, especially when a question leads straight into its answer.

ENDING (last part): come back to the opening moment of part 1 (same image, now with new meaning), give the viewer one small thing to do next time they meet this fruit, end on a short punchy line, then {next_line} Stop there: do NOT end with "Thanks for watching" (the end screen takes over). Avoid vague morals ("perhaps the best ... is ...").

OUTPUT: ONLY one markdown code block, nothing before or after it, in exactly this format:
```markdown
# {topic}: voice-over

## Part 01. <Part title> (0:00–0:50) · ~120 words

<text with [pause ...] markers>

## Part 02. <Part title> (0:50–1:45) · ~120 words

<text>
```"""

REQUEST_BLOCK = """

THE CREATOR'S REQUEST (follow it; where it clashes with the rules above, the request wins, except the OUTPUT format):
{request}"""

REVISE_PROMPT = """Here is the current voice-over script for a YouTube fruit documentary about {topic}.
Rewrite it following the creator's request below. Keep everything the request doesn't ask to change: the facts, \
the story, the narrator's voice, the [pause ...] markers and the **bold** key phrases. Keep the same style rules: \
short spoken sentences, contractions, talk to "you", numbers and years written as words, no invented names, dates \
or quotes, no medical promises.

THE CREATOR'S REQUEST:
{request}

CURRENT SCRIPT:
```markdown
{script}
```

OUTPUT: ONLY the whole new script as one markdown code block, nothing before or after it, in the same format \
("# ...: voice-over" first line, then "## Part 01. <Part title> (0:00–0:50) · ~120 words" headings)."""

AGENT_SCRIPT_OUT = """

YOU ARE AN AGENT WORKING IN THE PROJECT FOLDER. You may read anything in it (texts/ has the current script) and \
check facts online. Change no existing file. Write the finished script (the markdown only, without the ``` fence) \
to `agent_script/script.md` (UTF-8). Then reply with a 3-line summary of what you wrote or changed."""

IMAGE_RULES = """PICTURE RULES (viewers notice every mistake):
- Match the narration EXACTLY: same country, same period, same people. Soviet cosmonauts are NOT NASA astronauts; \
1991 is not a World War I photo. If no matching real picture exists, show the place, the plant or an object instead.
- Prefer real photos, historical artworks and maps over AI images. Never an AI image of a real, named person.
- No pictures whose main content is text in another language (charts, labels, screenshots), no product brands or logos. \
For numbers and comparisons, describe a simple English chart/card instead (e.g. "card: vitamin C, orange 53 mg vs ...").
- One clear subject per picture; avoid busy collages."""


# ----------------------------------------------------------------- text AI over official APIs (no browser)
API_SITES = {"api_gemini": "GEMINI_API_KEY", "api_openai": "OPENAI_API_KEY"}


def ask_api(site, prompt, keys, log=print):
    t = time.time()
    if site == "api_gemini":
        model = keys.get("GEMINI_TEXT_MODEL") or "gemini-2.5-flash"
        log(f"  Gemini API ({model})…")
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                          params={"key": keys["GEMINI_API_KEY"]}, timeout=600,
                          json={"contents": [{"parts": [{"text": prompt}]}],
                                "tools": [{"google_search": {}}]})
        if not r.ok:
            raise RuntimeError(f"Gemini API {r.status_code}: {r.text[:300]}")
        parts = r.json()["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts)
    elif site == "api_openai":
        model = keys.get("OPENAI_TEXT_MODEL") or "gpt-4.1-mini"
        log(f"  OpenAI API ({model})…")
        r = requests.post("https://api.openai.com/v1/chat/completions", timeout=600,
                          headers={"Authorization": f"Bearer {keys['OPENAI_API_KEY']}"},
                          json={"model": model, "messages": [{"role": "user", "content": prompt}]})
        if not r.ok:
            raise RuntimeError(f"OpenAI API {r.status_code}: {r.text[:300]}")
        text = r.json()["choices"][0]["message"]["content"]
    else:
        raise ValueError(site)
    log(f"  got {len(text)} chars in {time.time() - t:.0f}s")
    m = re.search(r"```(?:\w+)?\n(.*?)```", text, re.S)  # answer is asked to be one code block
    return m.group(1) if m and len(m.group(1)) > 200 else text


JOB_CANCEL = None  # set by the app: () -> True when the job running in this thread was asked to stop


def ask(site, prompt, keys, log=print):
    """Text answer from a web AI (browser) or an API, depending on `site`. ■ Dừng works even when the caller passed
    no _CANCEL: the app's job runner tells us (JOB_CANCEL) which job this thread belongs to."""
    if site in API_SITES:
        if not keys.get(API_SITES[site]):
            raise RuntimeError(f"cần {API_SITES[site]}")
        return ask_api(site, prompt, keys, log)
    import browser_ai
    return browser_ai.ask(site, prompt, log=log, cancel=keys.get("_CANCEL") or JOB_CANCEL,
                          **browser_ai.cfg(keys, site))


SCENE_PROMPT = """You are the picture researcher for a YouTube history documentary: "{title}" (topic: {topic}).
Each scene below is shown on screen while the narrator says its text. Decide what the viewer should SEE.
Use web search when useful to check what the real people, places, plants, objects and periods looked like.

For every scene return:
- "id": the scene id, unchanged
- "query": 2-5 English keywords to find a REAL photo, artwork or historical image on Wikimedia Commons / stock sites \
(concrete nouns, species, place names, objects; no verbs, no abstract words)
- "prompts": exactly n image prompts (n is given per scene) for an AI image generator. Each prompt must stand alone with \
FULL context: main subject, place, period or year, people's appearance and clothing, setting, lighting, camera angle. \
Do NOT write the art style, aspect ratio or "no text" - the app adds these itself (style: {style}). \
For events before photography say which period look fits (antique painting, old engraving, sepia photo). \
Historically and botanically accurate (e.g. what the real fruit, tree and tools look like). No text, no logos, \
no modern objects in historical scenes. When n > 1, make the pictures clearly different (subject, angle or distance).

Video context: {context}

Scenes (id | part | n | narration):
{scenes}

{rules}

Return ONLY one code block containing a JSON array, no other text:
```json
[{{"id": "p01_s01", "query": "...", "prompts": ["..."]}}]
```"""


SUGGEST_PROMPT = """You are the picture researcher for a YouTube history documentary: "{title}" (topic: {topic}).
Part {part}: "{part_title}". The narrator says this while ONE scene is on screen:

"{text}"

(Before it: "{prev}" / After it: "{next}")

Suggest {n} different pictures that would illustrate exactly this passage well. Use web search to check what real
places, people, plants and objects look like, and prefer things that exist as real photos or historical images.
For each picture give:
- "title": short title in Vietnamese
- "desc": one sentence in Vietnamese describing what is in the picture
- "query": 3-6 English keywords to find it as a REAL photo/artwork on Wikimedia Commons or stock sites
- "short": the 2-3 most important of those keywords (free photo archives need short queries)
- "prompt": an English prompt for an AI image generator with FULL context (subject, place, period/year, people and
  clothing, setting, lighting, camera angle), historically accurate; do NOT write art style, aspect ratio or "no text".
Order them from best to least good.
{rules}

Return ONLY one code block with a JSON array, no other text:
```json
[{{"title": "...", "desc": "...", "query": "...", "short": "...", "prompt": "..."}}]
```"""


SEGMENT_PROMPT = """You are the picture editor for a YouTube history documentary: "{title}" (topic: {topic}).
Part {part}: "{part_title}". This narration is ONE scene, about {secs:.0f} seconds on screen:

"{text}"

(Before it: "{prev}" / After it: "{next}")

Split the narration into {lo} to {hi} consecutive segments, one per visual idea, so the picture changes when
the idea changes. Viewers tune out when one still picture stays on screen for long, so aim for a new picture about
every 5-8 seconds (12-20 words){hook}. When the narration lists places, varieties or steps, give each its own
segment where possible. Copy the original words EXACTLY and in order, covering the whole narration with no gaps.
Use web search when useful to check what the real places, people, plants and objects look like.
For each segment give:
- "text": the exact words of that segment
- "title": short title in Vietnamese
- "desc": one sentence in Vietnamese: what the picture shows
- "queries": 2-3 SHORT English searches (2-3 words each) that a free photo archive can actually match. The FIRST one
  shows what happens in the picture (e.g. "scientist microscope", "medieval market"), then the main subject
  (e.g. "sea buckthorn berries"). Never pile everything into one search - nobody has a photo of all of it.
- "query": 3-6 English keywords describing the picture
- "short": the 2-3 most important of those keywords
- "prompt": an English prompt for an AI image generator illustrating exactly that segment, with FULL context
  (subject, place, period/year, people and clothing, setting, lighting, camera angle), historically accurate;
  do NOT write art style, aspect ratio or "no text".
- "label": OPTIONAL on-screen text in English, max 4 words, ONLY when the segment names something the viewer should
  read: a place ("New York"), a variety ("Tommy Atkins"), a key number ("4,000 years ago") or a list item
  ("Tough skin"). Optional "sub": a second line, max 6 words. Leave both empty for most segments.
{rules}

Return ONLY one code block with a JSON array, no other text:
```json
[{{"text": "...", "title": "...", "desc": "...", "queries": ["...", "..."], "query": "...", "short": "...", "prompt": "...", "label": "", "sub": ""}}]
```"""


STORYBOARD_PROMPT = """You are the picture editor for a YouTube history documentary: "{title}" (topic: {topic}).
Every picture is drawn by an AI image generator (photorealistic film stills). Plan the pictures for Part {part}:
"{part_title}". The narration of each scene is read while its pictures are on screen.

(Before this part: "{prev}" / After it: "{next}")

Scenes (id | seconds | words | narration):
{scenes}

STEP 1 - CAST AND SETS. Decide who and where this part shows. Give every recurring person ONE fixed, full description
(age, hair, face, clothing and colours, e.g. "a medieval English cook, a woman with fair hair under a white linen wimple,
dark blue wool gown and brown apron") and every recurring place ONE fixed description (room or landscape, key objects,
light). Keep one main character per place; do not invent extra main people. Never show a real, named person (a king,
a queen, a writer): show an unnamed family or scene of that period instead.

STEP 2 - SPLIT. Split each scene into consecutive segments, one visual idea each, so the picture changes when the idea
changes. Each segment must be on screen at least 3 seconds (use the scene's seconds/words to judge; about 8 words or
more) and at most about 9 seconds. Glue a very short sentence ("Think about what was happening.") onto the segment next
to it. Copy the narration words EXACTLY and in order, covering the whole scene with no gaps; never move words between
scenes.

STEP 3 - PROMPTS. For each segment write an English prompt for the image generator that shows exactly that idea:
- whenever a cast member appears, include their FULL fixed description word for word; when only hands are shown,
  write "the hands and <clothing colour> sleeves of <their description>";
- whenever a set appears, include its FULL fixed description word for word, so the background stays the same;
- consecutive pictures must clearly differ in framing (wide, medium, close-up, over the shoulder) and in action;
- full context: period, place, people, objects, lighting; historically accurate; no modern objects in old scenes;
- do NOT write art style, aspect ratio or "no text": the app adds them.
Optional "label": on-screen English text, max 4 words, only when the segment names something worth reading (a place,
a key term, a key date); optional "sub": second line, max 6 words. Leave both empty for most segments.
{rules}

Return ONLY one code block with a JSON array, one entry per scene, no other text:
```json
[{{"id": "p01_s01", "segments": [{{"text": "...", "prompt": "...", "label": "", "sub": ""}}]}}]
```"""


def segment_times(rows, scene, voice_path, min_len=2.5):
    """Fractions (0..1 of the scene) where each segment starts: by word count, snapped to a real pause in the voice.
    Segments shorter than min_len seconds are merged into the previous one."""
    start, end = scene["start"], scene["end"]
    dur = max(end - start, 0.1)
    counts = [max(1, len((r.get("text") or "").split())) for r in rows]
    total = sum(counts)
    sil = vidgen.silences(voice_path) if voice_path and Path(voice_path).exists() else []
    mids = [(a + b) / 2 for a, b in sil if start + 1.5 < (a + b) / 2 < end - 1.5]
    fr, acc = [0.0], 0
    for c in counts[:-1]:
        acc += c
        t = start + dur * acc / total
        near = min(mids, key=lambda m: abs(m - t), default=None)
        if near is not None and abs(near - t) < 1.5:
            t = near
        fr.append((t - start) / dur)
    keep_rows, keep_fr = [rows[0]], [0.0]
    for r, f in zip(rows[1:], fr[1:]):
        if (f - keep_fr[-1]) * dur < min_len:  # too short: glue its words onto the previous segment
            keep_rows[-1] = {**keep_rows[-1], "text": f'{keep_rows[-1].get("text", "")} {r.get("text", "")}'.strip()}
            continue
        keep_rows.append(r)
        keep_fr.append(f)
    if len(keep_fr) > 1 and (1 - keep_fr[-1]) * dur < min_len:
        last = keep_rows.pop()
        keep_fr.pop()
        keep_rows[-1] = {**keep_rows[-1], "text": f'{keep_rows[-1].get("text", "")} {last.get("text", "")}'.strip()}
    return keep_rows, [round(f, 4) for f in keep_fr]


def real_candidates(row, keys, free, sources, per=4, want=8):
    """Real photos for one picture idea. Searches the AI's short queries in order (action first, then subject);
    results keep that order (best fit first inside each search), so the picture of what HAPPENS comes first.
    Long queries are only shortened as a last resort."""
    words = (row.get("query") or "").split()
    tries = [q for q in (row.get("queries") or []) if isinstance(q, str)]
    tries += [row.get("short", ""), row.get("query", "")]
    out, seen = [], set()

    def run(q):
        got = []
        for src in free[:3]:
            try:
                for c in sources.search(src, q, per, keys)[:per]:
                    if c.get("url") not in seen:
                        seen.add(c.get("url"))
                        c["q"] = q
                        got.append(c)
            except Exception:  # noqa: BLE001
                pass
        return sources.rank(got)

    for q in dict.fromkeys(t.strip() for t in tries if t and t.strip()):
        out += run(q)
        if len(out) >= want and sum(1 for c in out if c.get("fit", 0) >= 0.9) >= 3:
            break
    if not out:  # nothing at all: shorten the long query
        for q in dict.fromkeys(" ".join(words[:n]) for n in (3, 2) if len(words) > n):
            out += run(q)
            if out:
                break
    return out[:want]


def scene_context(plan, sid):
    """(part, scene, previous text, next text) for a scene id."""
    flat = [(pt, s) for pt in plan["parts"] for s in pt["scenes"]]
    for i, (pt, s) in enumerate(flat):
        if s["id"] == sid:
            prev = flat[i - 1][1]["text"] if i else ""
            nxt = flat[i + 1][1]["text"] if i + 1 < len(flat) else ""
            return pt, s, prev[-300:], nxt[:300]
    raise KeyError(sid)


def scene_batches(plan, pr, only_ids=None, size=18):
    """[(scene lines text, {id: n})] in batches small enough for one chat answer."""
    rows = []
    for part in plan["parts"]:
        for s in part["scenes"]:
            if only_ids and s["id"] not in only_ids:
                continue
            n = max(1, int(pr.get("shots", {}).get(s["id"], 1)))
            rows.append((s["id"], f'{s["id"]} | Part {part["num"]}: {part["title"]} | n={n} | {s["text"]}', n))
    return [("\n".join(r[1] for r in rows[i:i + size]), {r[0]: r[2] for r in rows[i:i + size]})
            for i in range(0, len(rows), size)]


def parse_json_block(text):
    m = re.search(r"\[\s*{.*}\s*\]", text, re.S)
    if not m:
        raise ValueError("AI không trả về danh sách JSON: " + text[:200])
    return json.loads(m.group(0))


ESSAY_WORDS = ("possesses", "remarkable", "renowned", "boasts", "myriad", "testament", "delve", "tapestry",
               "moreover", "furthermore", " thus", "in addition,", "consequently", "it is worth noting",
               "trace its origins", "in our next episode")
CONTRACTION = re.compile(r"\b\w+['’](s|t|re|ve|ll|d|m)\b", re.I)


POLISH_PROMPT = """You are editing the voice-over script of a YouTube fruit documentary about {topic}.
A read-aloud check found that some parts sound like an encyclopedia read by a robot. Rewrite ONLY the parts below.

Problems found:
{problems}

HOW TO FIX (sound like a person talking to a friend):
- Short sentences, mostly under 18 words; break up any sentence over 25 words.
- Use contractions (it's, don't, you'd, that's, isn't) and talk to the viewer as "you".
- Include at least one question to the viewer in every part (in the last part, e.g. "Would you try one?").
- Ask about something specific the viewer just heard and follow it with the payoff where the story allows. \
Let a short reaction or reveal land on its own, with the key word near the end. Let surrounding sentences flow.
- Mark two to four short phrases per part using **bold** to have their sentences read slightly slower. \
Choose the words that carry the surprise, contrast or emotion and place punctuation outside the bold text.
- Replace essay words (possesses, remarkable, renowned, boasts, myriad, testament, delve, moreover, furthermore, thus) \
with everyday words.
- Use [pause 0.3s] for an occasional breath and [pause 0.5s] before a reveal that needs a beat. Keep EVERY \
[pause 1s] (or longer) marker exactly where it is, after the same sentence, and add no new ones: each one starts a \
new picture in the video.

KEEP: every fact, name, number and the order of ideas; about the same length (within 10%); numbers written as words; \
the last part's ending (closing question); never add "Thanks for watching" or a mention of another video. Do not add new facts. Do not touch other parts.

Parts to rewrite:
{parts}

OUTPUT: ONLY one markdown code block with the rewritten parts, each starting with its original "## Part NN. Title" line, \
nothing before or after it."""


def long_pauses(body):
    """Words before each [pause >= 1s] marker (the picture cuts), to check a rewrite kept them."""
    return [len(re.findall(r"\w+", body[:m.start()])) for m in re.finditer(r"\[pause\s*([\d.]+)", body) if float(m.group(1)) >= 1]


def part_changes(old, new):
    """Sentence-level differences between two versions of a part: [{"old": "...", "new": "..."}]."""
    import difflib
    def split(t):  # sentences, each keeping the [pause] marker that follows it (pause changes show too)
        out = []
        for s in re.split(r"(?<=[.!?\]])\s+", t.strip()):
            if out and re.fullmatch(r"\[pause[^\]]*\]", s.strip()):
                out[-1] += " " + s.strip()
            elif s.strip():
                out.append(s.strip())
        return out
    a, b = split(old), split(new)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            out.append({"old": " ".join(a[i1:i2]), "new": " ".join(b[j1:j2])})
    return out


def lint_parts(warnings):
    """Part numbers mentioned in script_lint warnings."""
    return sorted({int(m.group(1)) for w in warnings for m in [re.match(r"Part (\d+)", w)] if m})


def part_sections(text):
    """{num: (start, end, header_line, body)} for every '## Part NN.' section of a script."""
    out = {}
    for m in re.finditer(r"^##\s*Part\s*0*(\d+)\.?[^\n]*$(.*?)(?=^##\s*Part|\Z)", text, re.M | re.S):
        out[int(m.group(1))] = (m.start(), m.end(), m.group(0)[:m.start(2) - m.start()].rstrip(), m.group(2))
    return out


def replace_part_bodies(text, bodies):
    """Swap in new bodies {num: body} while keeping each part's original header line."""
    secs = part_sections(text)
    for num in sorted(bodies, reverse=True):
        if num in secs:
            s, e, header, _ = secs[num]
            text = text[:s] + header + "\n\n" + bodies[num].strip() + "\n\n" + text[e:]
    return text.rstrip() + "\n"


def script_lint(md_path):
    """Read-aloud check of a script: flags what makes narration sound like an encyclopedia read by a robot.
    Returns a list of short warnings (empty = looks fine)."""
    out = []
    for part in vidgen.parse_script(Path(md_path)):
        text = " ".join(v for k, v in part["tokens"] if k == "w")
        sents = [x for x in re.split(r"(?<=[.!?])\s+", text) if x]
        long = [x for x in sents if len(x.split()) > 25]
        tag = f"Part {part['num']:02d}"
        if not vidgen.EMPHASIS.search(part["voice_text"]):
            out.append(f"{tag}: chưa đánh dấu từ cần nhấn bằng **chữ đậm**")
        if long:
            out.append(f"{tag}: {len(long)} câu quá dài (>25 từ), vd: \"{' '.join(long[0].split()[:10])}…\"")
        if "?" not in text:
            out.append(f"{tag}: không có câu hỏi nào cho người xem")
        if len(CONTRACTION.findall(text)) < 2:
            out.append(f"{tag}: gần như không dùng it's / don't / you'd… → nghe như văn viết")
        low = " " + text.lower()
        bad = [w.strip() for w in ESSAY_WORDS if w in low]
        if bad:
            out.append(f"{tag}: từ kiểu sách vở: {', '.join(bad)}")
        short_pauses = [v for k, v in part["tokens"] if k == "p" and v < 1]
        if len(short_pauses) > 3 and len(set(short_pauses)) == 1:
            out.append(f"{tag}: lặp nhiều khoảng nghỉ ngắn bằng nhau, nên để dấu câu tạo nhịp ở vài chỗ")
    return out


def normalize_script(text):
    """Clean an AI answer into the vidgen script format."""
    text = re.sub(r"^```(?:markdown|md)?\s*|\s*```\s*$", "", text.strip())
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        # headings sometimes lose their '##' when copied from a rendered answer
        if re.match(r"^(#+\s*)?\**\s*Part\s+\d+\s*[.:]", s, re.I):
            s = re.sub(r"^#+\s*|\*", "", s).strip()
            s = re.sub(r"^Part\s+(\d+)\s*[.:]\s*", lambda m: f"## Part {int(m.group(1)):02d}. ", s, flags=re.I)
        s = re.sub(r"\[\s*pause\s*([\d.]+)\s*s?\s*\]", r"[pause \1s]", s, flags=re.I)
        lines.append(s)
    return "\n".join(lines).strip() + "\n"


def done_topics(root: Path):
    return [p.name for p in root.iterdir() if p.is_dir() and (p / "texts").exists()]


# ----------------------------------------------------------------- YouTube competition check (optional key)
def _plain(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def _seconds(iso):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    d, hh, mm, ss = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + hh * 3600 + mm * 60 + ss


def youtube_check(topic, key):
    """Competition for a long-form '<topic> history' video.
    demand = views of the best relevant long video; competition = how many relevant long videos already did well."""
    r = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=20, params=dict(
        key=key, part="snippet", type="video", q=f'"{topic}" fruit history', order="relevance", maxResults=25,
        relevanceLanguage="en"))
    r.raise_for_status()
    items = r.json().get("items", [])
    ids = [i["id"]["videoId"] for i in items]
    meta = {}
    if ids:
        s = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=20,
                         params=dict(key=key, part="statistics,contentDetails", id=",".join(ids)))
        s.raise_for_status()
        meta = {v["id"]: (int(v["statistics"].get("viewCount", 0)), _seconds(v["contentDetails"].get("duration")))
                for v in s.json().get("items", [])}
    words = [w for w in re.findall(r"\w+", _plain(topic)) if len(w) > 2] or [_plain(topic)]
    vids = []
    for i in items:
        import html
        vid, title = i["id"]["videoId"], html.unescape(i["snippet"]["title"])
        views, secs = meta.get(vid, (0, 0))
        vids.append({"title": title, "channel": html.unescape(i["snippet"]["channelTitle"]), "url": f"https://youtu.be/{vid}",
                     "views": views, "minutes": round(secs / 60, 1), "date": i["snippet"]["publishedAt"][:10],
                     "long": secs >= 180 and "#short" not in _plain(title),
                     "relevant": any(w in _plain(title) for w in words)})
    rel_long = sorted((v for v in vids if v["long"] and v["relevant"]), key=lambda v: -v["views"])
    top = rel_long[0]["views"] if rel_long else 0
    strong = sum(1 for v in rel_long if v["views"] >= 100_000)
    demand = "cao" if top >= 300_000 else "vừa" if top >= 20_000 else "thấp"
    comp = "cao" if strong >= 4 else "vừa" if strong >= 1 else "thấp"
    if demand == "thấp":
        verdict = ("🟡", "Ít người xem chủ đề này dạng dài — dễ chen nhưng chưa chắc có view")
    elif comp == "cao":
        verdict = ("🔴", f"Đã có {strong} video dài >100K view — khó chen, cần góc kể khác hẳn")
    elif comp == "vừa":
        verdict = ("🟢", f"Có nhu cầu, mới {strong} video mạnh — làm hay hơn là có cơ hội")
    else:
        verdict = ("🟢", "Có người xem nhưng chưa ai làm tốt — cơ hội tốt")
    return {"topic": topic, "demand": demand, "competition": comp, "verdict": verdict, "long_count": len(rel_long),
            "strong": strong, "top_long_views": top, "videos": rel_long[:3], "competitors": rel_long[:12],
            "shorts_top": max((v["views"] for v in vids if not v["long"] and v["relevant"]), default=0)}


# ----------------------------------------------------------------- TTS (Kokoro, local)
_KOKORO = None
_KOKORO_LOCK = threading.Lock()


def ensure_models(log):
    MODELS.mkdir(exist_ok=True)
    for name, url in KOKORO_FILES.items():
        f = MODELS / name
        if f.exists() and f.stat().st_size > 1_000_000:
            continue
        log(f"  tải mô hình giọng {name} (một lần)…")
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            tmp = f.with_suffix(".part")
            with open(tmp, "wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    fh.write(chunk)
            tmp.replace(f)


def kokoro(log=print):
    global _KOKORO
    with _KOKORO_LOCK:
        if _KOKORO is None:
            from kokoro_onnx import Kokoro

            ensure_models(log)
            _KOKORO = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
        return _KOKORO


def chunks_of(part, *, keep_emphasis=False):
    """[(text, pause_after_seconds)] split at the [pause] markers."""
    out, cur = [], []
    tokens = part["tokens"]
    if keep_emphasis and "voice_text" in part:
        tokens = vidgen.script_tokens(part["voice_text"], keep_emphasis=True)
    for kind, val in tokens:
        if kind == "w":
            cur.append(val)
        else:
            if cur:
                out.append((" ".join(cur), float(val)))
            elif out:
                out[-1] = (out[-1][0], out[-1][1] + float(val))
            cur = []
    if cur:
        out.append((" ".join(cur), 0.0))
    return out


def apply_lexicon(text, lexicon):
    """'word = how to say it' lines -> plain text replacements (whole words, any case)."""
    for line in (lexicon or "").splitlines():
        if "=" in line:
            a, b = (x.strip() for x in line.split("=", 1))
            if a and b:
                text = re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", b, text, flags=re.I)
    return text


SENTENCE_END = re.compile(r'''[.!?]+["'”’\)\]*]*(?=\s|$)''')
ABBREVIATION = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|Prof|St|vs|e\.g|i\.e|(?:[a-z]\.)*[a-z])\.$", re.I)


def story_phrases(text, sentence_pause):
    """Keep connected prose together and give questions and short beats room to land."""
    sentences = []
    start = 0
    for end in SENTENCE_END.finditer(text):
        candidate = text[start:end.end()].strip()
        if not any(char.isalnum() for char in candidate):
            continue
        if candidate.endswith(".") and ABBREVIATION.search(candidate):
            continue
        sentences.append(candidate)
        start = end.end()
    if text[start:].strip():
        sentences.append(text[start:].strip())

    lengths = [len(sentence.split()) for sentence in sentences]
    prose = []
    for i, (sentence, words) in enumerate(zip(sentences, lengths)):
        ending = sentence.rstrip('"\'”’)]*').rstrip()
        short_beat = words <= 6 and ending.endswith(".") and all(
            count > 6 for count in lengths[max(0, i - 1):i] + lengths[i + 1:i + 2]
        )
        marked = vidgen.EMPHASIS.search(sentence)
        if not (ending.endswith(("?", "!")) or short_beat or marked):
            prose.append(sentence)
            continue
        if prose:
            yield " ".join(prose), 1.04, sentence_pause * 0.35
            prose.clear()
        yield sentence, 0.94 if marked or short_beat else 1.0, sentence_pause * 0.35
    if prose:
        yield " ".join(prose), 1.04, 0.0


def sample_text(part):
    """Use enough of the opening to hear its pauses and any early questions."""
    tokens = vidgen.script_tokens(part["voice_text"], keep_emphasis=True) if "voice_text" in part else part["tokens"]
    text = " ".join(value if kind == "w" else f"[pause {value:g}s]" for kind, value in tokens)
    if len(text) <= VOICE_SAMPLE_LIMIT:
        return text
    end = max((m.end() for m in SENTENCE_END.finditer(text) if m.end() <= VOICE_SAMPLE_LIMIT), default=0)
    if end:
        return text[:end]
    excerpt = text[:VOICE_SAMPLE_LIMIT].rsplit(maxsplit=1)[0]
    if excerpt.rfind("[") > excerpt.rfind("]"):
        excerpt = excerpt[:excerpt.rfind("[")]
    if excerpt.count("**") % 2:
        excerpt = excerpt[:excerpt.rfind("**")]
    return excerpt.rstrip()


def synth(chunks, cfg):
    import numpy as np
    story = cfg.get("delivery", VOICE_DEFAULTS["delivery"]) == "story"
    k = kokoro()
    style = cfg["voice"]
    if cfg.get("voice2") and cfg["mix"] > 0:
        a, b = k.get_voice_style(cfg["voice"]), k.get_voice_style(cfg["voice2"])
        style = (a * (1 - cfg["mix"]) + b * cfg["mix"]).astype(np.float32)
    lang = cfg["lang"] if cfg["lang"] != "auto" else ("en-gb" if cfg["voice"].startswith("b") else "en-us")
    sr = 24000
    pieces = [np.zeros(int(sr * cfg["pad_start"]), dtype=np.float32)]
    sentence_pause = cfg["sentence_pause"]
    for text, pause in chunks:
        phrases = list(story_phrases(text, sentence_pause)) if story else [(text, 1.0, 0.0)]
        for i, (phrase, pace, gap) in enumerate(phrases):
            speed = min(2.0, max(0.5, cfg["speed"] * pace))
            plain = apply_lexicon(vidgen.EMPHASIS.sub(r"\1", phrase), cfg["lexicon"])
            audio, sr = k.create(plain, voice=style, speed=speed, lang=lang,
                                 sentence_pause=sentence_pause, clause_pause=cfg["clause_pause"])
            pieces.append(audio)
            if i < len(phrases) - 1:
                pieces.append(np.zeros(int(sr * gap), dtype=np.float32))
        gap = pause * cfg["pause_scale"] + (0.0 if story else 0.08)
        pieces.append(np.zeros(int(sr * gap), dtype=np.float32))
    pieces.append(np.zeros(int(sr * cfg["pad_end"]), dtype=np.float32))
    return np.concatenate(pieces), sr


def constant_gain(src: Path, loudness):
    """Measure integrated loudness and true peak, then set one level for the whole voice track."""
    r = vidgen.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af",
                    "loudnorm=print_format=json", "-f", "null", "-"])
    if r.returncode:
        raise RuntimeError(r.stderr[-500:])
    stats = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    integrated, peak = float(stats["input_i"]), float(stats["input_tp"])
    gain = min(loudness - integrated, -1.5 - peak) if math.isfinite(integrated) and math.isfinite(peak) else 0.0
    return f"volume={gain:.2f}dB"


def write_m4a(wav, sr, dest: Path, loudness=-16, *, constant_level=False):
    import soundfile as sf
    tmp = dest.with_suffix(".tmp.wav")
    try:
        sf.write(tmp, wav, sr, subtype="FLOAT" if constant_level else "PCM_16")
        level = constant_gain(tmp, loudness) if constant_level else f"loudnorm=I={loudness:g}:TP=-1.5:LRA=11"
        r = vidgen.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp), "-af", level,
                        "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(dest)])
    finally:
        tmp.unlink(missing_ok=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-500:])


def make_voices(proj: Path, cfg, parts=None, log=print):
    """Read the script and write voices/part N.m4a for each part. Existing voices are moved to voices/_old/."""
    md = next((proj / "texts").glob("*.md"), None)
    if not md:
        raise RuntimeError("chưa có kịch bản")
    script = vidgen.parse_script(md)
    vdir = proj / "voices"
    vdir.mkdir(exist_ok=True)
    kokoro(log)
    story = cfg.get("delivery", VOICE_DEFAULTS["delivery"]) == "story"
    for part in script:
        if parts and part["num"] not in parts:
            continue
        t = time.time()
        wav, sr = synth(chunks_of(part, keep_emphasis=True), cfg)
        dest = vdir / f"part {part['num']}.m4a"
        with tempfile.TemporaryDirectory(dir=vdir) as work:
            ready = Path(work) / dest.name
            write_m4a(wav, sr, ready, cfg["loudness"], constant_level=story)
            for old in vdir.glob("*"):
                if old.is_file() and re.search(rf"part\s*0*{part['num']}\b", old.stem, re.I):
                    (vdir / "_old").mkdir(exist_ok=True)
                    old.replace(vdir / "_old" / f"{time.time_ns()}_{old.name}")
            ready.replace(dest)
        log(f"  part {part['num']}: {len(wav) / sr:.0f}s giọng ({time.time() - t:.0f}s) (done in)")


def sample(cfg, text, dest: Path):
    import numpy as np
    import soundfile as sf
    tokens = vidgen.script_tokens(text, keep_emphasis=True)
    wav, sr = synth(chunks_of({"tokens": tokens}), {**cfg, "pad_start": 0.1, "pad_end": 0.2})
    peak = np.max(np.abs(wav), initial=0.0)
    if peak > 0.95:
        wav = wav * (0.95 / peak)
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        output = Path(work) / "sample.wav"
        sf.write(output, wav, sr)
        output.replace(dest)

"""Hand a project to an AI coding agent for one of two tasks:
- voice: direct the voice-over (per-sentence speed and pauses via voice_tool.py) -> voices_<agent>/  (default Antigravity)
- edit:  edit script + voice + pictures into an animated video -> output/video_<agent>.mp4         (default Codex)

Codex runs headless (`codex exec`) as a background job; Antigravity has no headless mode, so we open the project
folder in it and the user tells its agent to follow the brief (VOICE_BRIEF.md / EDIT_BRIEF.md).
"""
import json
import re
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE / "channel-log"
AGENTS = {"codex": "Codex", "claude": "Claude Code", "antigravity": "Antigravity"}
HEADLESS = ("codex", "claude")  # run as a background job; Antigravity needs the prompt pasted by hand
TASKS = {"voice": "Chỉnh giọng đọc", "edit": "Dựng video (hoạt hình, bản đồ)", "improve": "Sửa video theo nhận xét",
         "chapters": "Chia chapter (màn tiêu đề + giọng giới thiệu)", "sound": "Nhạc nền + hiệu ứng âm thanh"}
DEFAULTS = {"voice": "antigravity", "edit": "codex", "improve": "codex", "chapters": "codex", "sound": "codex"}
DEFAULT_KEY = {"voice": "AGENT_VOICE", "edit": "AGENT_EDIT", "improve": "AGENT_IMPROVE", "chapters": "AGENT_CHAPTERS", "sound": "AGENT_SOUND"}


def default_agent(k, task):
    a = (k or {}).get(DEFAULT_KEY[task])
    return a if a in AGENTS else DEFAULTS[task]


def _appx_location(name):
    """Install folder of a Microsoft Store app (WindowsApps can't be listed, only asked)."""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              f"(Get-AppxPackage {name} | Select-Object -First 1).InstallLocation"],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return Path(out) if out else None
    except Exception:  # noqa: BLE001
        return None


def _saved(k, name):
    f = (k or {}).get(name)
    return f if f and Path(f).exists() else None


def find_codex(k=None):
    """codex CLI: the path picked in Settings, on PATH, or the one bundled with the Codex desktop app."""
    exe = _saved(k, "CODEX_PATH") or shutil.which("codex")
    if exe:
        return exe
    loc = _appx_location("OpenAI.Codex")
    f = loc / "app" / "resources" / "codex.exe" if loc else None
    return str(f) if f and f.exists() else None


def find_antigravity(k=None):
    if _saved(k, "ANTIGRAVITY_PATH"):
        return _saved(k, "ANTIGRAVITY_PATH")
    f = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "antigravity" / "Antigravity.exe"
    return str(f) if f.exists() else None


def find_claude(k=None):
    """Claude Code CLI: the path picked in Settings, or on PATH (npm puts claude.cmd next to node)."""
    return _saved(k, "CLAUDE_PATH") or shutil.which("claude.cmd") or shutil.which("claude")


PATH_KEY = {"codex": "CODEX_PATH", "claude": "CLAUDE_PATH", "antigravity": "ANTIGRAVITY_PATH"}
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def status(k):
    """Per agent: found?, the exe used, whether it was picked by hand, and (Codex) whether it is signed in."""
    out = {}
    for a, find in (("codex", find_codex), ("claude", find_claude), ("antigravity", find_antigravity)):
        exe = find(k)
        out[a] = dict(label=AGENTS[a], found=bool(exe), path=exe or "", manual=bool(_saved(k, PATH_KEY[a])))
    if out["codex"]["found"]:
        try:
            r = subprocess.run([out["codex"]["path"], "login", "status"], capture_output=True, text=True, timeout=30,
                               encoding="utf-8", errors="replace", creationflags=NOWIN)
            last = ((r.stdout + r.stderr).strip().splitlines() or [""])[-1]
            out["codex"]["login"] = last
            out["codex"]["logged_in"] = r.returncode == 0 and "logged in" in last.lower() and "not" not in last.lower()
        except Exception as e:  # noqa: BLE001
            out["codex"]["login"], out["codex"]["logged_in"] = str(e), False
    return out


def available(k=None):
    return {"codex": bool(find_codex(k)), "claude": bool(find_claude(k)), "antigravity": bool(find_antigravity(k))}


def claude_cmd(exe, music_dir=None, read_only=False):
    """Headless Claude Code: prompt on stdin, JSON events on stdout. It may edit files in the project and run
    commands (ffmpeg, node, python) without asking: nobody is there to click 'allow'."""
    tools = "Read Glob Grep" if read_only else "Read Write Edit Glob Grep Bash WebFetch WebSearch TodoWrite Skill"
    cmd = [exe, "-p", "--output-format", "stream-json", "--verbose", "--allowedTools", tools]
    if not read_only:
        cmd += ["--permission-mode", "acceptEdits"]
    if music_dir:
        cmd += ["--add-dir", str(music_dir)]
    return cmd


def test_claude(k, emit):
    exe = find_claude(k)
    if not exe:
        raise RuntimeError("Không tìm thấy Claude Code")
    emit("Hỏi Claude một câu ngắn…")
    r = subprocess.run([exe, "-p", "--output-format", "text"], input="Reply with just: OK", capture_output=True,
                       text=True, timeout=300, encoding="utf-8", errors="replace", creationflags=NOWIN)
    emit((r.stdout + r.stderr).strip()[-1500:])
    if r.returncode != 0 or "OK" not in r.stdout:
        raise RuntimeError("Claude chưa chạy được — xem log (thường là chưa đăng nhập: mở terminal, gõ claude, đăng nhập)")
    emit("✓ Claude chạy được")


def pick_exe(title):
    """Native Windows 'open file' dialog (the server runs on this computer). Separate process: Tk wants its own main thread."""
    import sys
    code = ("import tkinter as t, tkinter.filedialog as f; r=t.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            f"print(f.askopenfilename(title={title!r}, filetypes=[('Program', '*.exe *.cmd *.bat'), ('All', '*.*')]))")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=600)
    return r.stdout.strip()


def test_codex(k, emit):
    """Tiny prompt in an empty temp folder: proves Codex starts, is signed in and answers without asking anything."""
    exe = find_codex(k)
    if not exe:
        raise RuntimeError("Không tìm thấy Codex")
    import tempfile
    emit("Hỏi Codex một câu ngắn…")
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([exe, "exec", "--cd", d, "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "-"],
                           input="Reply with just: OK", capture_output=True, text=True, timeout=300, encoding="utf-8",
                           errors="replace", creationflags=NOWIN)
    emit((r.stdout + r.stderr).strip()[-1500:])
    if r.returncode != 0 or "OK" not in r.stdout:
        raise RuntimeError("Codex chưa chạy được — xem log (thường là chưa đăng nhập)")
    emit("✓ Codex chạy được")


def login_codex(k, emit):
    """`codex login`: opens the browser to sign in with ChatGPT; waits until it's done."""
    exe = find_codex(k)
    if not exe:
        raise RuntimeError("Không tìm thấy Codex")
    emit("Đang mở trình duyệt để đăng nhập ChatGPT… (đăng nhập xong quay lại đây)")
    proc = subprocess.Popen([exe, "login"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", creationflags=NOWIN)
    for line in proc.stdout:
        if line.strip():
            emit(line.rstrip()[:500])
    if proc.wait() != 0:
        raise RuntimeError("Đăng nhập chưa xong")
    emit("✓ Đã đăng nhập")


def outputs(agent, task="edit"):
    if task == "improve":
        return {"video": f"output/video_{agent}_v2.mp4", "edit": f"output/edit_{agent}_v2.json",
                "facts": f"output/facts_{agent}_v2.md", "notes": f"output/notes_{agent}_v2.md", "work": f"improve_{agent}/"}
    return {"video": f"output/video_{agent}.mp4", "edit": f"output/edit_{agent}.json",
            "facts": f"output/facts_{agent}.md", "notes": f"output/notes_{agent}.md", "work": f"edit_{agent}/"}


def write_brief(p: Path, agent: str, music_dir: Path, render_opts: dict):
    """EDIT_BRIEF.md in the project folder: the task, this project's facts, and the full rules inline
    (the project may live outside the repo, so the agent can't be expected to find channel-log/)."""
    plan = json.loads((p / "output" / "plan.json").read_text(encoding="utf-8"))
    o = outputs(agent)
    try:
        playlist = json.loads(render_opts.get("o_music_list") or "[]")
    except ValueError:
        playlist = []
    playlist = playlist or ([render_opts["o_music"]] if render_opts.get("o_music") else [])
    parts = "\n".join(f"| {pt['num']} | {pt['title']} | `voices/{pt['voice']}` | {pt['duration']:.1f}s | {len(pt['scenes'])} |"
                      for pt in plan["parts"])
    total = sum(pt["duration"] for pt in plan["parts"]) + 0.5 * (len(plan["parts"]) - 1) + 10
    music = "\n".join(f"- `{(music_dir / m).as_posix()}`" for m in playlist) or "- (none chosen: edit without music)"
    rules = (LOG / "phase-2-agent-editing-rules.md").read_text(encoding="utf-8")
    prod = (LOG / "production-rules.md").read_text(encoding="utf-8")
    text = f"""# Edit brief: {p.name}

**Project folder:** `{p.resolve().as_posix()}`. Work inside it; every relative path in this brief is relative to it
(`cd` there first if your session started somewhere else).

You are the video editor for this episode. Read this whole file first, then work until the checklist at the end of
the rules is done. Work on your own: there is nobody to answer questions, so when unsure, choose the safer option
and write it in the notes.

## Your task
Edit this project into a finished, animated documentary following **the editing rules below**. Use any tools you
like (Remotion, ffmpeg, Python, HTML/canvas rendered to video…). ffmpeg is installed.

## Where things go (these names override section 10 of the rules)
| What | Path |
|---|---|
| Your working files (code, downloaded clips, map data) | `{o['work']}` |
| Final video | `{o['video']}` |
| Edit list | `{o['edit']}` |
| Fact list | `{o['facts']}` |
| Notes (anything uncertain) | `{o['notes']}` |
| New asset credits | add lines to `output/credits.txt` (same format as the existing lines) |

**Do not change or delete** anything in `texts/`, `voices/`, `pics/`, `prompts.json`, `output/plan.json` or
`output/video.mp4` (that's our own render). Only add files.

## This project
- Title: {json.dumps(_title(p))}
- Expected length: about {total:.0f}s (voice parts + 0.5s gaps + 10s end-screen tail)

| Part | Title | Voice file | Length | Scenes |
|---|---|---|---|---|
{parts}

Music (playlist order; files are outside this folder, read them from there):
{music}

---

{rules}

---

{prod}
"""
    f = p / "EDIT_BRIEF.md"
    f.write_text(text, encoding="utf-8")
    return f


def _title(p: Path):
    try:
        return json.loads((p / "youtube.json").read_text(encoding="utf-8")).get("title") or p.name
    except (OSError, ValueError):
        return p.name


BRIEF = {"edit": "EDIT_BRIEF.md", "voice": "VOICE_BRIEF.md", "improve": "IMPROVE_PROMPT.md",
         "chapters": "CHAPTER_BRIEF.md", "sound": "SOUND_BRIEF.md"}
_ASK = {
    "edit": ("edit this project into the finished animated video, following every rule in it. Write all outputs to "
             "the paths it gives. When you are done, reply with a short summary: what you built, the output paths, "
             "and anything uncertain."),
    "improve": ("re-edit the video as that prompt describes, make the revised cut, check it against the brief "
                "and reply with the summary it asks for."),
    "voice": ("direct the voice-over of every part with the performance sheet and render it with the tool it "
              "describes. Write all outputs to the paths it gives. When you are done, reply with a short summary of "
              "what you changed and anything uncertain."),
    "chapters": ("group the parts into chapters as it describes, write output/chapters.json, build the title cards "
                 "and intro voices with the tool it gives, look at every card, and reply with the chapter list and "
                 "anything uncertain."),
    "sound": ("choose the music for each chapter and the sound effects for each part as it describes, get or make "
              "the sound files, write output/sound.json, check and build it with the tool it gives, and reply with "
              "the summary it asks for."),
}


def prompt(task, p: Path):
    """The instruction for the agent, with absolute paths: it works from any session/workspace (Antigravity may
    not open the project folder itself)."""
    d = p.resolve().as_posix()
    return (f"The project folder is {d} . Read {d}/{BRIEF[task]} and do exactly what it says: " + _ASK[task])


DIRECTOR_PROMPT = """You are the director of a faceless YouTube documentary channel about fruit ("{title}"). \
For this one video, write the editing brief that a coding agent (Codex or Claude Code) will follow to re-edit the \
current cut. Your job is to decide what THIS video needs. The agent's job is to implement the edit, render it and \
check the result.

How to decide:
- Turn the feedback into specific editorial goals. Say what the viewer should get from each change.
- Choose the editing approach per scene. Where the visuals stop adding information (narration over a slideshow), \
suggest what helps the viewer there: a cutaway, a real clip, a demonstration, a simple diagram or map, an on-screen \
label, or a change in timing. Choose techniques that fit this video; don't use a technique just because it exists.
- Keep still images where they work. Say so explicitly for scenes that should stay as they are. Calm is fine.
- Fewer, well-placed changes beat effects everywhere. Never ask for motion, labels or cuts "throughout".
- Use timestamps or shot ids only when you can verify them in the timeline below. Never invent one.
- Keep the creator's requirements separate from your own suggestions. Requirements are only what the creator \
wrote, or what the feedback clearly demands. Everything else is a suggestion the agent may adapt or skip once it \
sees the footage.
- The voice-over and the script words do not change. If a note can only be fixed in the script, voice, title or \
thumbnail, list it under "Needs the creator" instead.
- Scope: the editorial goals come from the feedback and the creator's notes, nothing else. Don't take on work \
nobody asked for: no "fix every long still", no "replace every picture".
- The automatic checks are hints from a script, not orders. Make one a goal only when the feedback or the creator \
points at the same problem. Otherwise put it, in one line, under "Suggestions the agent can adapt" or (for a \
licence or end-screen problem) under "Needs the creator".

Write in English, in Markdown, with exactly these sections and nothing before or after them:

## What the revised cut should accomplish
(2-4 sentences)

## Editorial goals
(numbered; each: the goal, where (timestamp + shot id when verifiable, otherwise describe the moment), and why)

## Scene plan
(only the scenes that change, in order, with the suggested treatment; then one line listing the scenes to keep as \
they are)

## Creator's requirements (must do)
(bullets; write "None beyond the goals above" if the creator gave none)

## Suggestions the agent can adapt
(bullets)

## What the agent decides
(bullets: the choices left to the agent once it sees the footage, e.g. exact cut points, which clip or diagram style)

## Checks for this video
(bullets: what to verify in the rendered cut before returning it, specific to these goals)

## Needs the creator
(bullets, or "Nothing")

Do not write file paths, output names or general editing rules: the app adds those.

=== CREATOR'S REQUIREMENTS AND NOTES ===
{notes}

=== SECTIONS TO FOCUS ON ===
{focus}

=== FEEDBACK (reviewer / YouTube, verbatim) ===
{review}

=== AUTOMATIC CHECKS (hints) ===
{checks}

=== SCRIPT (narration, by part) ===
{script}

=== TIMELINE OF THE CURRENT CUT (time | shot | picture | narration start) ===
{timeline}
"""


SECTIONS = ["What the revised cut should accomplish", "Editorial goals", "Scene plan",
            "Creator's requirements (must do)", "Suggestions the agent can adapt", "What the agent decides",
            "Checks for this video", "Needs the creator"]


def clean_direction(text):
    """The director's answer as Markdown. Web AIs come back as page text (the '## ' marks are gone), so the known
    section titles are turned back into headings, and anything before the first one is dropped."""
    text = re.sub(r"^```(?:markdown|md)?\s*|\s*```$", "", text.strip()).strip()
    keys = {re.sub(r"[^a-z]", "", s.lower()): s for s in SECTIONS}
    lines, found = [], set()
    for ln in text.splitlines():
        k = re.sub(r"[^a-z]", "", ln.lower())
        if k in keys and len(ln) < 60:
            ln = "## " + keys[k]
            found.add(k)
        lines.append(ln)
    text = "\n".join(lines)
    i = text.find("## ")
    return (text[i:] if i > 0 else text).strip(), len(found)


def director_prompt(p: Path, review, notes, focus, checks, timeline, script):
    tl = "\n".join(f"{r['time']} | {r['shot']} | {r['file']} | {r['text']}" for r in timeline)
    return DIRECTOR_PROMPT.format(
        title=_title(p), notes=(notes or "").strip() or "(none)", focus=(focus or "").strip() or "(whole video)",
        review=(review or "").strip() or "(no feedback pasted: work from the creator's notes)",
        checks="\n".join(f"- {c}" for c in checks) or "(none)", script=script.strip(), timeline=tl)


def handoff(p: Path, agent: str, music_dir: Path, render_opts: dict, source: str, direction: str, timeline: list):
    """The complete, self-contained prompt for the agent: this video's brief (written by the director, edited by the
    creator) inside a fixed frame of paths, outputs and checks. The channel's shared rules are only a reference."""
    o = outputs(agent, "improve")
    d = p.resolve().as_posix()
    try:
        playlist = json.loads(render_opts.get("o_music_list") or "[]")
    except ValueError:
        playlist = []
    playlist = playlist or ([render_opts["o_music"]] if render_opts.get("o_music") else [])
    music = "\n".join(f"  - `{(music_dir / m).as_posix()}`" for m in playlist) or "  - (no music chosen)"
    texts = sorted((p / "texts").glob("*.md"))
    script = f"`{d}/texts/{texts[0].name}`" if texts else "(none)"
    tl = "\n".join(f"| {r['time']} | {r['shot']} | `{r['file']}` | {r['text']} |" for r in timeline)
    brief = re.sub(r"(?m)^(#{1,2}) ", lambda m: "#" * (len(m.group(1)) + 1) + " ", direction.strip())  # nest under it
    keep = "`output/video.mp4`" + ("" if source == "output/video.mp4" else f" or `{source}`")
    own = "" if source == "output/video.mp4" else (
        f"\nThis cut was made by an agent; its edit list `{source.replace('video_', 'edit_').replace('.mp4', '.json')}` "
        "has its real shot times. The timeline at the end is from the app's plan: use it to match narration to time.\n")
    return f"""# Re-edit: {_title(p)}

You are the video editor for this episode. Work on your own: nobody can answer questions, so when unsure choose
the safer option and write it in the notes.

## The video and its files
- Project folder: `{d}` (`cd` there first; relative paths below are relative to it)
- Current cut to improve: `{d}/{source}`
- Narration script: {script}
- Voice-over: `{d}/voices/` (one file per part) · pictures: `{d}/pics/` · picture credits: `{d}/pics/credits.json`
- Shot plan of the app's render: `{d}/output/plan.json`
- Music (playlist order):
{music}
{own}
## Brief for this video
{brief}

## Constraints
- Make the edit in the project, as new files. **Do not change or delete** `texts/`, `voices/`, `pics/`,
  `prompts.json`, `render.json`, `output/plan.json`, {keep}.
- Keep the voice-over exactly as it is (same files, same timing).
- Leave the channel's shared rules and the app's project defaults untouched. If you want to use the channel
  guide (`{LOG.as_posix()}/phase-2-agent-editing-rules.md`), treat it as background only: this brief wins.
- New pictures or clips must be CC0, public domain, CC BY or CC BY-SA (never NC/ND); add each one to
  `output/credits.txt` in the same format as the existing lines.

## Output
| What | Path |
|---|---|
| Working files (code, clips, frame grabs) | `{o['work']}` |
| Revised cut | `{o['video']}` (1920×1080, 30 fps, H.264 + AAC) |
| Edit list | `{o['edit']}` |
| Notes: each goal → what you did, or why not | `{o['notes']}` |

## Before you return
1. Render the revised cut and check it plays from start to end.
2. Grab frames (ffmpeg) at every spot you changed and at each timestamp in the brief; compare them with the goals
   and the checks above. Fix what doesn't match, then render again.
3. Confirm the length is within 1s of the current cut unless the brief asks otherwise, and the voice is unchanged.
4. Reply with a short summary: what changed for each goal, the output paths, and anything you couldn't do.

## Timeline of the current cut (from the app's plan)
| Time | Shot | Picture | Narration (start) |
|---|---|---|---|
{tl}
"""


def voice_dir(agent):
    return f"voices_{agent}"


def write_voice_brief(p: Path, agent: str):
    """VOICE_BRIEF.md: direct the Kokoro voice line by line (speed, pauses, punctuation) without changing a word."""
    import sys
    plan = json.loads((p / "output" / "plan.json").read_text(encoding="utf-8")) if (p / "output" / "plan.json").exists() else None
    lengths = {pt["num"]: pt["duration"] for pt in plan["parts"]} if plan else {}
    d = voice_dir(agent)
    tool = f'"{Path(sys.executable).as_posix()}" "{(HERE / "voice_tool.py").as_posix()}"'
    parts = "\n".join(f"| {n} | {s:.1f}s |" for n, s in sorted(lengths.items())) or "| (no voice yet) | |"
    pp = p.resolve().as_posix()
    text = f"""# Voice brief: {p.name}

**Project folder:** `{pp}`. Work inside it; every relative path in this brief is relative to it (`cd` there first if
your session started somewhere else).

You are the voice director for this episode of a fruit-education YouTube channel (viewers aged 25-34, USA and
Southeast Asia; many aren't native English speakers). The voice is a text-to-speech voice (Kokoro). It can't act,
but its **rhythm** can be directed line by line: speed, pauses and punctuation. Viewers said the current narration
"stays in a fairly narrow, steady register from start to finish, which can make exciting historical twists sound just
like routine facts", and called it robotic. Your job is to fix the rhythm. Work on your own; nobody can answer
questions. When unsure, choose the calmer option and write it in the notes.

## The tool
```
{tool} init   "{pp}" {d}/sheet.json            # starting sheet: thought blocks of 1-3 sentences, normal speed
{tool} render "{pp}" {d}/sheet.json            # checks the words, writes {d}/part N.m4a, prints each length
{tool} render "{pp}" {d}/sheet.json --parts 3  # only part 3
```
Sheet: `{{"parts": {{"1": [{{"text": "...", "speed": 1.0, "pause": 0.3}}, ...]}}}}`. Each line is a **thought block**:
1-3 sentences read in one breath. The voice keeps its intonation flowing inside a line and restarts it at every new
line, so **one sentence per line sounds robotic** (viewers called it "NPC"). Split a block only where you want a real
pause or a speed change (a twist, a question, a punchline that must land alone).
- `text`: the script's exact words in order. **Never change, add or remove a word.** You may change punctuation only:
  commas, "...", "—", "?", "!" (they shape the intonation). The tool refuses a sheet whose words differ.
- `speed`: 0.85-1.15 (1.0 = the project's normal speed).
- `pause`: silence after the line, in seconds.
- `pitch` (optional): semitones, -2 to +2 (0 = normal). The voice has no emotion setting; pitch is how a line gets
  **higher or lower** than its neighbours. Up (+0.5 to +1.5): curiosity, surprise, a light aside, a question.
  Down (-0.5 to -1.5): a serious or ominous fact, a weighty conclusion. Leave most lines at 0.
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
8. **Highs and lows with pitch:** lift the surprise or the question (+1), drop the heavy fact or the dark turn (-1),
   then come back to 0. A twist often works as: slower and lower for the setup, a pause, then a short line at +1.
   Never shift two lines in a row the same way; beyond ±1.5 the voice starts to sound processed.
9. Don't overdo it: most lines stay between 0.95 and 1.05 speed and at pitch 0. A few strong moments per part are enough.

## Fixed constraints (the pictures depend on them)
- Where the script has a `[pause 1s]` (or longer) marker, keep a pause of **at least 1.0s**; the video cuts to a new
  picture there. **Everywhere else, keep pauses under 0.9s.**
- Keep each part within **±10%** of its current length:

| Part | Current length |
|---|---|
{parts}

## Where things go
- Sheet: `{d}/sheet.json`. Voices: `{d}/part N.m4a` (the tool writes them there). Notes: `{d}/notes.md`
  (what you changed per part, anything uncertain).
- **Do not touch** `texts/`, `voices/` or anything else. We compare your voice with the current one and choose.

## Done when
- [ ] Every part is rendered from `{d}/sheet.json` with no errors.
- [ ] Each part's length is within ±10%; long pauses only at the `[pause 1s]` markers.
- [ ] Notes written.
"""
    f = p / "VOICE_BRIEF.md"
    f.write_text(text, encoding="utf-8")
    (p / d).mkdir(exist_ok=True)
    return f


def write_chapter_brief(p: Path, agent: str):
    """CHAPTER_BRIEF.md: group whole parts into story chapters, each opened by a title card and a spoken intro."""
    import sys
    sys.path.insert(0, str(HERE))
    import chapters
    plan = json.loads((p / "output" / "plan.json").read_text(encoding="utf-8"))
    pp = p.resolve().as_posix()
    tool = f'"{Path(sys.executable).as_posix()}" "{(HERE / "chapters.py").as_posix()}"'
    rows = []
    for pt in plan["parts"]:
        words = " ".join(s["text"] for s in pt["scenes"]).split()
        pics = sorted(f.name for f in (p / "pics").glob(f"p{pt['num']:02d}_s*.*")
                      if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
        rows.append(f"| {pt['num']} | {pt['title']} | {pt['duration']:.0f}s | {len(pics)} | "
                    f"{' '.join(words[:18])}… |")
    fonts = ", ".join(f"`{f}`" for f in chapters.FONTS)
    st = chapters.STYLE
    text = f"""# Chapter brief: {p.name}

**Project folder:** `{pp}`. Work inside it; every relative path in this brief is relative to it (`cd` there first if
your session started somewhere else). Work on your own: nobody can answer questions. When unsure, choose the simpler
option and write it in `output/chapters_notes.md`.

## Your task
This documentary ("{_title(p)}") is told in {len(plan['parts'])} parts of about one minute each. Group them into
**story chapters** so the viewer feels the big movements of the story (for example: the ancient beginnings, the
medieval luxury years, how it reached England, the modern day). Each chapter opens with:
1. a **title card**: only the chapter's title, centred, on a blurred and darkened picture from that chapter;
2. a **spoken intro**: one short line read by the narrator's own voice over the card.

The video opens on its **main title card** (silent, picture + title effect only), then the **opening**: the hook
part(s) that pull the viewer in (usually part 1: a scene, a puzzle, "the answer begins two thousand years ago"), and
only then the first chapter's card.

## Rules
- Read `texts/script.md` (the whole narration) first. Chapters follow the story's real turns, not equal sizes.
- **Opening** (`opening`): the leading part(s) that work as the hook, usually just part 1 (take part 2 as well only if
  part 1 alone doesn't reach the question the video answers). `title`: the video's main title, short and big (the
  subject, e.g. "Fruitcake"); `subtitle`: the promise of the video in a few words (e.g. "The 2,000-Year Journey"),
  taken from the YouTube title when it fits. `background`: a striking picture from the opening part(s). No voice.
- Chapters hold **consecutive whole parts** after the opening; every part belongs to exactly one chapter, in order. Usually 3-6
  chapters; a chapter has at least 2 parts unless the story clearly needs a short one (an opening or an ending).
- **Title**: 2-5 words, evocative and specific to this story (like a documentary chapter: "The Roman Roots",
  "A Taste of Empire"). **No numbering**: never "Chapter one", "Part 2", "I.", "1:". Title Case. No emoji.
- **Intro** (`intro`): what the narrator says over the card: the title or a variation of it, then a short lead line
  that makes the viewer curious about the chapter. 8-20 words in total, plain spoken English, no numbering, and it
  must not repeat the first sentence of the chapter's first part. Example: "The Roman Roots. Where a soldier's snack
  began a two-thousand-year story."
- **Background** (`background`): one picture from `pics/` that belongs to the chapter's parts (files are named
  `pNN_sMM*.jpg` by part number) and sums the chapter up; a clear, recognisable scene works best (it is blurred).
- **Look**: by default every card uses the same look: `{st['font']}`, grey `{st['color']}`, on the picture blurred
  ({st['blur']:g}) and darkened to {st['darkness']:g} brightness. Keep it unless the story's tone clearly asks for
  another; then set it once in `style` (all chapters alike). Fonts available: {fonts}. Colours as `#rrggbb`; keep
  strong contrast on the dark background.
- Do **not** change or delete anything in `texts/`, `voices/`, `pics/`, `prompts.json` or `output/plan.json`.

## The parts
| Part | Title | Length | Pictures | Opening words |
|---|---|---|---|---|
{chr(10).join(rows)}

## Output: `output/chapters.json`
```json
{{
  "style": {{"font": "{st['font']}", "color": "{st['color']}", "size": {st['size']}, "blur": {st['blur']}, "darkness": {st['darkness']}}},
  "opening": {{"parts": [1], "title": "Fruitcake", "subtitle": "The 2,000-Year Journey", "background": "pics/p01_s01.jpg"}},
  "chapters": [
    {{"title": "The Roman Roots", "parts": [2, 3], "background": "pics/p02_s01.jpg",
      "intro": "The Roman Roots. Where a soldier's snack began a two-thousand-year story.",
      "why": "one line: why these parts belong together"}}
  ]
}}
```

## Build and check
```
{tool} check "{pp}"     # validates chapters.json
{tool} build "{pp}"     # writes output/chapters/ch_00.png (main title), ch_NN.png (cards), ch_NN.m4a (intros),
                          # output/chapters_youtube.txt
```
Open `output/chapters/ch_00.png` and every `ch_NN.png` and look at it: the title must be readable, not cut, and the picture must fit
the chapter. Fix `chapters.json` and build again until all cards are right. The build must end without errors.

## Reply
The opening (parts, title, subtitle), the chapter list (title, parts, intro) and anything uncertain.
"""
    f = p / "CHAPTER_BRIEF.md"
    f.write_text(text, encoding="utf-8")
    return f


def write_sound_brief(p: Path, agent: str):
    """SOUND_BRIEF.md: background music per chapter (from the shared library) + sound effects per scene."""
    import sys
    sys.path.insert(0, str(HERE))
    import chapters
    import sound
    plan = json.loads((p / "output" / "plan.json").read_text(encoding="utf-8"))
    pp = p.resolve().as_posix()
    py = f'"{Path(sys.executable).as_posix()}"'
    tool = f'{py} "{(HERE / "sound.py").as_posix()}"'
    try:
        pr = json.loads((p / "prompts.json").read_text(encoding="utf-8")).get("scenes", {})
    except (OSError, ValueError):
        pr = {}
    b = chapters.built(p)
    if b:
        op = b.get("opening")
        chap = ([f"| opening | {op['title']} (main title card + the hook) | {', '.join(map(str, op['parts']))} |"]
                if op else []) + [f"| {c['num']} | {c['title']} | {c['parts'][0]}–{c['parts'][-1]} |" for c in b["chapters"]]
        chap_txt = "| chapter | Title | Parts |\n|---|---|---|\n" + "\n".join(chap)
    else:
        chap_txt = "(no chapters built yet: stop and say so in your reply; chapters come first)"
    try:
        lib_credits = json.loads((sound.MUSIC_DIR / "credits.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        lib_credits = {}
    import vidgen
    lib = "\n".join(f"| `{t}` | {vidgen.duration(sound.MUSIC_DIR / t) / 60:.1f} min | "
                    f"{(lib_credits.get(Path(t).name) or '').splitlines()[0] if lib_credits.get(Path(t).name) else ''} |"
                    for t in sound.music_tracks())
    parts = []
    for pt in plan["parts"]:
        rows = "\n".join(f"| {s['id']} | {s['start']:.1f}–{s['end']:.1f} | {s['text']} | "
                          f"{(pr.get(s['id']) or '')[:140]} |" for s in pt["scenes"])
        parts.append(f"### Part {pt['num']}: {pt['title']} ({pt['duration']:.1f}s)\n"
                     f"| Scene | Seconds | Narration | Picture |\n|---|---|---|---|\n{rows}")
    lo = sound.LIMITS
    text = f"""# Sound brief: {p.name}

**Project folder:** `{pp}`. Work inside it; every relative path in this brief is relative to it (`cd` there first if
your session started somewhere else). Work on your own: nobody can answer questions. When unsure, choose the quieter,
simpler option and write it in `output/sound_notes.md`.

## Your task
Give this documentary ("{_title(p)}") its sound: **background music for each story chapter** and **sound effects for
the scenes**, so it feels like a real history documentary. The narration stays the star: nothing may cover the voice.

## 1. Music: one track per chapter
- Pick from the channel's music library only (below; the files are licensed and credited). One track for the
  `opening` (the main title card + the hook) and one for every chapter. The track changes with a soft 3s crossfade
  when the chapter's title card appears; it loops if the chapter is longer.
- Match the chapter's mood and era: ancient/medieval chapters → calm, older-sounding pieces; festive chapters →
  warm; a mystery or turning point → more tension. Neighbouring chapters should not use the same track; a track may
  come back later (e.g. the ending echoes the opening).
- `db` (optional, default {sound.DEFAULT_DB['music']:g}): music level under the voice, {lo['music'][0]:g} to {lo['music'][1]:g}. The
  music is also pushed down automatically while the narrator speaks.

| Track (`track` value) | Length | Credit |
|---|---|---|
{lib}

## 2. Sound effects: medium density
About **3 effects per part** (2-5; the tool refuses more than {sound.PER_PART}). Not every scene: choose the moments where a
sound makes the picture feel real. Two kinds:
- `ambient`: a quiet bed under a whole scene or most of it (sea and creaking ship, busy market, crackling kitchen
  fire, wind, rain, church bells far away, a crowd at a feast). 6-20s, `dur` required, fades in and out by itself,
  `db` {lo['ambient'][0]:g} to {lo['ambient'][1]:g} (default {sound.DEFAULT_DB['ambient']:g}).
- `spot`: one short sound on an action the narration or the picture shows (a knife cutting the cake, a door, coins,
  a pot lid, a horse, a cork, a page turning, a bell). Place `at` on the word or just after it; keep it under 3s;
  `db` {lo['spot'][0]:g} to {lo['spot'][1]:g} (default {sound.DEFAULT_DB['spot']:g}).
- `cards` (optional): one soft whoosh or low swell played on every title card, `db` {lo['card'][0]:g} to {lo['card'][1]:g}.
- No cartoon sounds, no laughter, no music stings, nothing that sounds like speech or singing. Real-world sounds
  that fit the era (no cars or phones in Roman scenes).
- `at` is seconds inside the part (the "Seconds" column below is where each scene sits in its part). Inside a
  scene the narrator speaks at an even pace, so a word's time ≈ scene start + (its position in the scene's words /
  the number of words) × the scene's length.

## 3. Where the sound files come from (in this order)
1. **Real recordings with a free licence**, downloaded into `sounds/` (make the folder):
   - Openverse audio API, no key: `https://api.openverse.org/v1/audio/?q=ocean%20waves&license=cc0,by&page_size=20`
     (results have `url`, `title`, `creator`, `license`, `foreign_landing_url`).
   - Wikimedia Commons audio (`https://commons.wikimedia.org/w/api.php`, search in File: namespace, CC0 / public
     domain / CC BY only).
   Only **CC0, public domain or CC BY**: never NC (non-commercial) or ND. Listen to nothing you can't check: read the
   title and tags, and check the length. Convert to 48 kHz WAV with ffmpeg, cut silence and anything that doesn't fit,
   keep files short (ambient ≤ 30s, spot ≤ 5s). Name files by what they are (`sounds/ship_creak_waves.wav`).
   For every downloaded file add one line to `credits`: `"<title>" by <creator>, <licence>, <landing page URL>`.
2. **Made in code** when nothing fitting is found: synthesize it with Python + numpy (soundfile is installed), for
   example noise beds (wind, sea, fire, market murmur), whooshes, soft taps. A working example of such a generator:
   `{(HERE / "data" / "mango-upgrade" / "sfx_engine.py").as_posix()}` (read it, copy what helps; don't import it).
   Made sounds need no credit.

## The story
{chap_txt}

{chr(10).join(parts)}

## Output: `output/sound.json`
```json
{{
  "music": [{{"chapter": "opening", "track": "Ambient/Healing.mp3"}},
            {{"chapter": 1, "track": "Classical/Satie - Gnossienne No 1.mp3", "db": -19}}],
  "cards": {{"file": "sounds/soft_whoosh.wav", "db": -16}},
  "sfx": [{{"part": 2, "at": 3.2, "file": "sounds/sea_waves.wav", "kind": "ambient", "dur": 9, "db": -20,
           "why": "ship crossing the sea"}},
          {{"part": 2, "at": 14.6, "file": "sounds/knife_cut.wav", "kind": "spot", "db": -10, "why": "the knife"}}],
  "credits": ["\"Sea waves\" by Someone, CC0, https://openverse.org/audio/..."]
}}
```

## Check, build and listen
```
{tool} check   "{pp}"        # validates sound.json
{tool} build   "{pp}"        # marks it ready for the render (must end without errors)
{tool} preview "{pp}" 2      # output/sound/preview_p02.m4a: part 2 with its music + effects, and loudness numbers
```
Preview at least three parts with different kinds of sound. The mixed level should stay within about 1-2 dB of the
voice alone; if an effect pushes it higher, lower that effect's `db`. Do **not** change or delete anything in
`texts/`, `voices/`, `pics/`, `prompts.json`, `output/plan.json`, `output/chapters.json` or the music library.

## Reply
The music per chapter, how many effects per part, which sounds were downloaded vs made, and anything uncertain.
"""
    f = p / "SOUND_BRIEF.md"
    f.write_text(text, encoding="utf-8")
    (p / "sounds").mkdir(exist_ok=True)
    return f


def _want(agent, task):
    if task == "chapters":
        return "output/chapters/built.json"
    if task == "sound":
        return "output/sound/built.json"
    return outputs(agent, task)["video"] if task in ("edit", "improve") else f"{voice_dir(agent)}/part 1.m4a"


def run_agent(agent, p: Path, music_dir: Path, emit, job, k=None, task="edit", text=None, want=None, reply=None):
    """Run a headless agent (Codex or Claude) in the project folder with `text` as the whole instruction
    (default: the short 'read the brief file' sentence). Streams progress to the job log; ■ Dừng kills it."""
    if task in ("edit", "improve", "voice"):
        (p / (outputs(agent, task)["work"] if task in ("edit", "improve") else voice_dir(agent))).mkdir(exist_ok=True)
    reply = reply or p / "output" / f"agent_{agent}_reply.md"
    if agent == "codex":
        exe = find_codex(k)
        if not exe:
            raise RuntimeError("Không tìm thấy Codex — vào ⚙ Cài đặt → AI agent để chọn")
        cmd = [exe, "exec", "--cd", str(p), "--skip-git-repo-check", "--sandbox", "workspace-write",
               "-c", "sandbox_workspace_write.network_access=true",  # npm install, stock clips, map data
               "--add-dir", str(music_dir), "-o", str(reply), "-"]
    elif agent == "claude":
        exe = find_claude(k)
        if not exe:
            raise RuntimeError("Không tìm thấy Claude Code — vào ⚙ Cài đặt → AI agent để chọn")
        cmd = claude_cmd(exe, music_dir)
    else:
        raise RuntimeError(f"{agent} không chạy nền được")
    wait = {"voice": "khoảng 10–30 phút", "script": "thường 3–15 phút", "chapters": "thường 3–10 phút", "sound": "thường 15–40 phút"}.get(task, "có thể mất 20–60 phút")
    emit(f"▶ {AGENTS[agent]} ({wait}; xem log ở đây)")
    proc = subprocess.Popen(cmd, cwd=p, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    proc.stdin.write(text or prompt(task, p))
    proc.stdin.close()
    final = None
    for line in proc.stdout:
        if job.get("cancel"):
            proc.kill()
            raise RuntimeError("đã huỷ")
        line = line.rstrip()
        if not line:
            continue
        if agent == "claude":
            shown, final = _claude_event(line, final)
            if shown:
                emit(shown[:500])
        else:
            emit(line[:500])
    if proc.wait() != 0:
        raise RuntimeError(f"{AGENTS[agent]} dừng với mã {proc.returncode}")
    if final:
        reply.write_text(final, encoding="utf-8")
        emit("— trả lời cuối —\n" + final[:2000])
    want = want or _want(agent, task)
    if not (p / want).exists():
        raise RuntimeError(f"{AGENTS[agent]} chạy xong nhưng không có {want} (xem log / notes)")
    emit(f"✓ {want}")


def _claude_event(line, final):
    """One stream-json line from `claude -p` -> a short log line (its words, the tools it runs) and the final answer."""
    try:
        ev = json.loads(line)
    except ValueError:
        return line, final
    if ev.get("type") == "result":
        return f"■ xong ({ev.get('num_turns', '?')} lượt, {ev.get('duration_ms', 0) / 60000:.0f} phút)", ev.get("result") or final
    if ev.get("type") != "assistant":
        return None, final
    out = []
    for c in (ev.get("message") or {}).get("content") or []:
        if c.get("type") == "text" and c.get("text", "").strip():
            out.append(c["text"].strip())
        elif c.get("type") == "tool_use":
            inp = c.get("input") or {}
            what = inp.get("command") or inp.get("file_path") or inp.get("pattern") or inp.get("url") or ""
            out.append(f"  · {c.get('name')}: {str(what)[:200]}")
    return ("\n".join(out) or None), final


def run_codex(p: Path, music_dir: Path, emit, job, k=None, task="edit"):
    run_agent("codex", p, music_dir, emit, job, k, task)


def open_antigravity(p: Path, k=None):
    exe = find_antigravity(k)
    if not exe:
        raise RuntimeError("Không tìm thấy Antigravity — vào ⚙ Cài đặt → AI agent để chọn")
    subprocess.Popen([exe, str(p)], cwd=p, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))

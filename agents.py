"""Hand a project to an AI coding agent for one of two tasks:
- voice: direct the voice-over (per-sentence speed and pauses via voice_tool.py) -> voices_<agent>/  (default Antigravity)
- edit:  edit script + voice + pictures into an animated video -> output/video_<agent>.mp4         (default Codex)

Codex runs headless (`codex exec`) as a background job; Antigravity has no headless mode, so we open the project
folder in it and the user tells its agent to follow the brief (VOICE_BRIEF.md / EDIT_BRIEF.md).
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE / "channel-log"
AGENTS = {"codex": "Codex", "antigravity": "Antigravity"}
TASKS = {"voice": "Chỉnh giọng đọc", "edit": "Dựng video (hoạt hình, bản đồ)"}
DEFAULTS = {"voice": "antigravity", "edit": "codex"}
DEFAULT_KEY = {"voice": "AGENT_VOICE", "edit": "AGENT_EDIT"}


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


PATH_KEY = {"codex": "CODEX_PATH", "antigravity": "ANTIGRAVITY_PATH"}
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def status(k):
    """Per agent: found?, the exe used, whether it was picked by hand, and (Codex) whether it is signed in."""
    out = {}
    for a, find in (("codex", find_codex), ("antigravity", find_antigravity)):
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
    return {"codex": bool(find_codex(k)), "antigravity": bool(find_antigravity(k))}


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


def outputs(agent):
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


BRIEF = {"edit": "EDIT_BRIEF.md", "voice": "VOICE_BRIEF.md"}
_ASK = {
    "edit": ("edit this project into the finished animated video, following every rule in it. Write all outputs to "
             "the paths it gives. When you are done, reply with a short summary: what you built, the output paths, "
             "and anything uncertain."),
    "voice": ("direct the voice-over of every part with the performance sheet and render it with the tool it "
              "describes. Write all outputs to the paths it gives. When you are done, reply with a short summary of "
              "what you changed and anything uncertain."),
}


def prompt(task, p: Path):
    """The instruction for the agent, with absolute paths: it works from any session/workspace (Antigravity may
    not open the project folder itself)."""
    d = p.resolve().as_posix()
    return (f"The project folder is {d} . Read {d}/{BRIEF[task]} and do exactly what it says: " + _ASK[task])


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


def run_codex(p: Path, music_dir: Path, emit, job, k=None, task="edit"):
    """Run `codex exec` in the project folder, streaming its output to the job log. Kills it if the job is cancelled."""
    exe = find_codex(k)
    if not exe:
        raise RuntimeError("Không tìm thấy Codex — vào ⚙ Cài đặt → AI agent để chọn")
    (p / (outputs("codex")["work"] if task == "edit" else voice_dir("codex"))).mkdir(exist_ok=True)
    cmd = [exe, "exec", "--cd", str(p), "--skip-git-repo-check", "--sandbox", "workspace-write",
           "-c", "sandbox_workspace_write.network_access=true",  # npm install, stock clips, map data
           "--add-dir", str(music_dir), "-o", str(p / "output" / "agent_codex_reply.md"), "-"]
    emit("▶ codex exec (" + ("có thể mất 20–60 phút" if task == "edit" else "khoảng 10–30 phút") + "; xem log ở đây)")
    proc = subprocess.Popen(cmd, cwd=p, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    proc.stdin.write(prompt(task, p))
    proc.stdin.close()
    for line in proc.stdout:
        if job.get("cancel"):
            proc.kill()
            raise RuntimeError("đã huỷ")
        line = line.rstrip()
        if line:
            emit(line[:500])
    if proc.wait() != 0:
        raise RuntimeError(f"Codex dừng với mã {proc.returncode}")
    want = outputs("codex")["video"] if task == "edit" else f"{voice_dir('codex')}/part 1.m4a"
    if not (p / want).exists():
        raise RuntimeError(f"Codex chạy xong nhưng không có {want} (xem log / notes)")
    emit(f"✓ {want}")


def open_antigravity(p: Path, k=None):
    exe = find_antigravity(k)
    if not exe:
        raise RuntimeError("Không tìm thấy Antigravity — vào ⚙ Cài đặt → AI agent để chọn")
    subprocess.Popen([exe, str(p)], cwd=p, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))

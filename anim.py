"""🎞 Animated version of a project (the slideshow render stays as it is).

Per part: the project's own voice (voices/part N.m4a) + scene times from output/plan.json -> a toondoc project in
animation/partNN/ (voice.wav, timing.js, env.js, lines.json) -> an agent (Codex / Claude, headless) writes the scenes
(index.html) with the toondoc skill in the chosen style -> toondoc build.py renders out.mp4 -> all parts are joined
into output/video_anim.mp4. Characters and props shared by all parts live in animation/shared.js + CAST.md."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

SKILLS = Path(os.environ.get("CLAUDE_SKILLS_DIR", Path.home() / ".claude" / "skills"))
TD = Path(os.environ.get("TOONDOC_DIR", SKILLS / "toondoc"))
SR, FPS = 22050, 30
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# key -> (label, look-and-feel for the agent, skill whose look to borrow or None)
STYLES = {
    "toondoc": ("🎭 Hoạt hình nhân vật 2D (toondoc)",
                "the toondoc house style: flat colours, thick dark outlines, expressive cartoon characters that act out "
                "the narration, parallax backgrounds, iris transitions", None),
    "kurzgesagt": ("🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm)",
                   "a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft "
                   "glows, objects lit from one side, cute simple creatures, bright rounded label tags", "kurzgesagt"),
    "vox": ("📰 Cắt dán giấy kiểu Vox (thử nghiệm)",
            "a Vox-like paper-collage look: paper texture backgrounds, cut-out shapes with white scissor edges and "
            "soft shadows, halftone greys with flat yellow and red accents, maps with red routes, serif headlines "
            "with a highlighter swipe, stop-motion feel", "vox"),
    "stick": ("✏️ Người que (thử nghiệm)",
              "a bright stick-figure explainer look: stick people with big round white heads and simple faces, thick "
              "outlines, bold flat backgrounds, playful props, constant gentle camera motion", "stick-figure"),
    # styles borrowed from the claude-animation-skills pack (reel skills, 9:16 4 s demos) -> agent re-creates the look
    # at 16:9 for the whole part, keeping the seek(t) contract; 3D ones use three.js from the pack's kit
    "anthropic": ("🌅 Đường chân trời điện ảnh (thử nghiệm)",
                  "a quiet, film-like 'locked horizon' look: one curved horizon held on the same pixels while whole "
                  "worlds hard-cut around it, a tiny traveller walking, soft grain, white serif titles", "anthropic"),
    "dan-koe": ("🌳 Nét mảnh đen trắng kiểu Dan Koe (thử nghiệm)",
                "minimal black-and-white hairline art: white thin lines on pure black, things that grow and branch, "
                "small glowing dots, pulse rings, one quiet lowercase line of text", "dan-koe"),
    "minimal": ("▫️ Đồ hoạ tối giản đen trắng (thử nghiệm)",
                "minimal black-and-white line art: thin outlined shapes that build up step by step, a small white dot "
                "that moves between them, orbits, one quiet lowercase line of text", "minimalistic-graphics"),
    "graph": ("📈 Biểu đồ đường + số đếm (thử nghiệm)",
              "minimal data look: smooth lines that draw themselves, one big number counting up with the tip, clean "
              "white or black background, every fact and number in the narration becomes a chart or counter", "graph"),
    "map-route": ("🗺️ Bản đồ 3D có đường đi (thử nghiệm)",
                  "a clean 3D map look: white land, parks and rivers, coloured routes that draw themselves while the "
                  "camera follows, pins that drop with a bounce, info cards; places in the story become map moves",
                  "map-route"),
    "low-poly": ("🕹️ 3D low-poly PS1/N64 (thử nghiệm)",
                 "PS1/N64-era low-poly 3D: chunky low-res pixels, wobbly vertices, dithering, flat warm light, small "
                 "yellow captions with a thin black outline", "low-poly"),
    "ps2": ("🎮 Game PS2 thập niên 2000 (thử nghiệm)",
            "a PlayStation-2-era game look: soft low-res 3D, low-poly people with painted textures, fog, interlace "
            "lines, a game HUD and big gold titles", "ps2"),
    "minecraft": ("🧱 Khối vuông voxel (thử nghiệm)",
                  "a blocky voxel look: worlds built block by block with a bounce, 16x16 pixel textures, blocky trees "
                  "and clouds, pixel-font words", "minecraft"),
    "roblox": ("🧸 3D nhựa khối kiểu Roblox (thử nghiệm)",
               "a Roblox-like 3D look: blocky game people of soft rounded plastic with simple drawn faces, bright "
               "clean sets, one-word white captions", "roblox"),
    "sims": ("🏠 Game mô phỏng đời sống 2004 (thử nghiệm)",
             "a 2004 life-sim game look: rooms with walls cut away seen from above, slightly stiff game people, a "
             "floating crystal over the head, glossy need bars and pop-up game messages", "sims"),
    "zach-d-films": ("💥 3D hoạt hình 'what if' (thử nghiệm)",
                     "a 3D cartoon 'what if' explainer look: procedural cartoon people and props, blue studio sky, "
                     "slow-motion impacts, quick whip cuts, 1–3 word captions", "zach-d-films"),
    "breakdown": ("🔧 Tách lớp 3D có chú thích (thử nghiệm)",
                  "a 3D exploded-view studio look: objects float on a dark backdrop and come apart layer by layer, "
                  "thin leader lines with labels; use it to take apart the fruit, a plant, a crate, a ship",
                  "breakdown"),
}
THREE_D = {"map-route", "low-poly", "ps2", "minecraft", "roblox", "sims", "zach-d-films", "breakdown"}
# the animation-skills pack ships three.js + GSAP in its kit; its skills' build.py look for it next to them
KIT = Path(os.environ.get("ANIM_KIT", r"D:/MMO/social tools/claude-animation-skills/kit"))


def anim_dir(p: Path) -> Path:
    return p / "animation"


def part_dir(p: Path, num: int) -> Path:
    return anim_dir(p) / f"part{num:02d}"


def final_video(p: Path) -> Path:
    return p / "output" / "video_anim.mp4"


def available():
    return (TD / "scripts" / "build.py").exists()


def styles():
    return {k: v[0] for k, v in STYLES.items() if not v[2] or (SKILLS / v[2] / "SKILL.md").exists()}


# ------------------------------------------------------------------ voice + timing from the project
SENT = re.compile(r"(?<=[.!?…])[\"”’)]*\s+(?=[\"“‘(]*[A-Z0-9])")


def sentences(text):
    return [s.strip() for s in SENT.split(re.sub(r"\s+", " ", text or "").strip()) if s.strip()]


def scene_letters(n):
    """a..z, then aa, ab… (toondoc ids are <scene letters><sentence number>)."""
    out = []
    for i in range(n):
        s, k = "", i
        while True:
            s = chr(97 + k % 26) + s
            k = k // 26 - 1
            if k < 0:
                break
        out.append(s)
    return out


def load_audio(src: Path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True, creationflags=NOWIN).stdout
    return np.frombuffer(raw, "<i2").astype(np.float32) / 32768


def split_scene(x, a, b, texts):
    """Sentence times inside one scene [a, b]: cut at the longest quiet stretches nearest to where the characters
    say a sentence should end; fall back to the character share."""
    if len(texts) == 1:
        return [(a, b)]
    hop = int(0.02 * SR)
    seg = x[int(a * SR):int(b * SR)]
    n = len(seg) // hop
    rms = np.sqrt(np.mean(seg[:n * hop].reshape(n, hop) ** 2, axis=1)) if n else np.zeros(0)
    quiet = rms < max(0.012, 0.18 * (np.percentile(rms, 90) if n else 0))
    total = sum(len(t) for t in texts)
    cuts, acc = [], 0
    for t in texts[:-1]:
        acc += len(t)
        guess = (b - a) * acc / total
        best, best_d = None, 1e9
        i = 0
        while i < n:  # each quiet run: its middle is a candidate cut
            if quiet[i]:
                j = i
                while j < n and quiet[j]:
                    j += 1
                if j - i >= 5:  # >= 0.1 s of quiet
                    mid = (i + j) / 2 * 0.02
                    d = abs(mid - guess)
                    if d < best_d and d < 2.5 and (not cuts or mid > cuts[-1] + 0.4):
                        best, best_d = mid, d
                i = j
            else:
                i += 1
        cuts.append(best if best is not None else guess)
    edges = [0.0] + cuts + [b - a]
    out = []
    for i in range(len(texts)):
        s, e = a + edges[i], a + edges[i + 1]
        k0, k1 = int((s - a) / 0.02), int((e - a) / 0.02)
        loud = np.where(~quiet[k0:k1])[0] if n else []
        if len(loud):  # trim the silence after the sentence (word times spread over speech only)
            e = min(e, a + (k0 + loud[-1] + 1) * 0.02 + 0.05)
            s = max(s, a + (k0 + loud[0]) * 0.02 - 0.05)
        out.append((round(s, 3), round(e, 3)))
    return out


def prepare(p: Path, part: dict, emit=print, lead=0.3, tail=1.2):
    """animation/partNN with project.json, lines.json, voice.wav, timing.js/json, env.js from the project's voice.
    Re-done only when the voice file or the plan changed."""
    d = part_dir(p, part["num"])
    if d.exists() and any(d.iterdir()) and not (d / "prepared.json").exists():
        keep = d.with_name(d.name + "_manual")  # made by hand (e.g. a toondoc pilot with its own voice): keep it aside
        k = 2
        while keep.exists():
            keep, k = d.with_name(f"{d.name}_manual{k}"), k + 1
        d.rename(keep)
        emit(f"  {d.name} cũ (làm tay, giọng khác) → cất vào {keep.name}")
    d.mkdir(parents=True, exist_ok=True)
    src = p / "voices" / part["voice"]
    stamp = {"voice": src.stat().st_mtime, "scenes": part["scenes"], "lead": lead, "tail": tail}
    sf = d / "prepared.json"
    if sf.exists() and (d / "timing.json").exists():
        try:
            if json.loads(sf.read_text(encoding="utf-8")) == json.loads(json.dumps(stamp)):
                return d
        except ValueError:
            pass
    x = load_audio(src)
    voice_len = len(x) / SR
    lines, segs = [], []
    for letter, sc in zip(scene_letters(len(part["scenes"])), part["scenes"]):
        texts = sentences(sc["text"]) or [sc["text"]]
        for k, ((a, b), t) in enumerate(zip(split_scene(x, sc["start"], min(sc["end"], voice_len), texts), texts), 1):
            sid = f"{letter}{k}"
            lines.append({"id": sid, "text": t})
            segs.append({"id": sid, "text": t, "start": round(a + lead, 3), "end": round(b + lead, 3)})
    total = voice_len + lead + tail
    buf = np.zeros(int(total * SR) + 1, np.float32)
    buf[int(lead * SR):int(lead * SR) + len(x)] = x
    import wave
    with wave.open(str(d / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(buf, -1, 1) * 32767).astype("<i2").tobytes())
    hop = SR / FPS
    n = int(total * FPS) + 2
    env = np.array([np.sqrt(np.mean(buf[int(i * hop):int((i + 1) * hop)] ** 2)) if int(i * hop) < len(buf) - 1 else 0
                    for i in range(n)])
    env = np.nan_to_num(env)
    env = np.clip(env / (np.percentile(env[env > 0.01], 90) if (env > 0.01).any() else 1), 0, 1)
    out = {"total": round(total, 3), "segs": segs}
    proj = {"title": f"{p.name} · Part {part['num']}. {part['title']}", "size": [1920, 1080], "fps": FPS,
            "voice": {"engine": "files", "note": "voice comes from the vidgen project (voices/), do not regenerate"}}
    (d / "project.json").write_text(json.dumps(proj, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=1), encoding="utf-8")
    # timing after lines: build.py only re-runs its own voice step when lines.json is newer than timing.json
    (d / "timing.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "timing.js").write_text("window.TIMING=" + json.dumps(out, ensure_ascii=False) + ";", encoding="utf-8")
    (d / "env.js").write_text("window.ENV=[" + ",".join(f"{e:.2f}" for e in env) + "];", encoding="utf-8")
    sf.write_text(json.dumps(stamp), encoding="utf-8")
    emit(f"  part {part['num']}: {len(segs)} câu, {total:.1f}s (giọng của project)")
    return d


# ------------------------------------------------------------------ the agent's brief
def shared_files(p: Path):
    a = anim_dir(p)
    a.mkdir(parents=True, exist_ok=True)
    if not (a / "shared.js").exists():
        (a / "shared.js").write_text(
            "/* Characters, props and colours shared by every part of this film (loaded after lib/cast.js and\n"
            "   lib/props.js). Define each recurring character's options ONCE here, e.g.\n"
            "   const CAST_OPTS = { president: { top:'suit', sash:['#4ba3e3','#fff'] } };\n"
            "   and add new props as functions on Props / new characters on Cast. */\n"
            "window.CAST_OPTS = window.CAST_OPTS || {};\n", encoding="utf-8")
    # libraries for the borrowed-look styles: animation/vendor/{gsap.min.js, three/three.module.js}
    for src, dst in ((KIT / "vendor" / "gsap.min.js", a / "vendor" / "gsap.min.js"),
                     (KIT / "node_modules" / "three" / "build" / "three.module.js",
                      a / "vendor" / "three" / "three.module.js")):
        if src.exists() and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    if not (a / "CAST.md").exists():
        (a / "CAST.md").write_text("# Cast of this film\n\nOne line per recurring character: name · who they are · "
                                   "the Cast call + options (kept in shared.js) · first part.\n\n", encoding="utf-8")


def brief(p: Path, part: dict, style: str, script_title: str):
    label, look, skill = STYLES.get(style, STYLES["toondoc"])
    d = part_dir(p, part["num"])
    rel = d.name
    timing = json.loads((d / "timing.json").read_text(encoding="utf-8"))
    rows = "\n".join(f"| {s['id']} | {s['start']:.2f}–{s['end']:.2f} | {s['text']} |" for s in timing["segs"])
    look_skill = ""
    if skill:
        sd = SKILLS / skill
        tpl = sd / "template.html"
        look_skill = (f"\nRead `{(sd / 'SKILL.md').as_posix()}`"
                      + (f" and its demo `{tpl.as_posix()}`" if tpl.exists() else "")
                      + " for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 "
                      "reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, "
                      "telling what the narration says. You may reuse and adapt its drawing code.\n"
                      "The page must still follow the toondoc page contract, because toondoc's build.py renders it: "
                      "`window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no "
                      "requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, "
                      "`DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep "
                      "`T.captions()` style subtitles or draw your own synced to the sentence times.\n"
                      "Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with "
                      "`tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with "
                      "`<script type=\"importmap\">{\"imports\":{\"three\":\"../vendor/three/three.module.js\"}}</script>`"
                      " and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in "
                      f"`{(KIT / 'node_modules' / 'three' / 'examples' / 'jsm').as_posix()}`: copy only the files you "
                      "need into `../vendor/three/addons/`. Never load anything from the internet.")
        if style in THREE_D:
            look_skill += " This is a 3D style: build the sets and characters in three.js."
    done = sorted(f"{x.parent.name}/index.html" for x in anim_dir(p).glob("part*/index.html")
                  if re.fullmatch(r"part\d\d", x.parent.name) and x.parent.name != rel)
    return f"""# Animation brief: {p.name} · Part {part['num']}. {part['title']}

Working folder: `{anim_dir(p).resolve().as_posix()}` (cd there first). The film is "{script_title}".
You write the animated scenes for **Part {part['num']} only**: the file `{rel}/index.html`.

## How
Use the toondoc skill: read `{(TD / 'SKILL.md').as_posix()}` and `{(TD / 'references' / 'ky-thuat.md').as_posix()}`
first, and look at the full example `{(TD / 'templates' / 'example-banana-16x9' / 'index.html').as_posix()}`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: {label} = {look}.{look_skill}

## Already prepared in `{rel}/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
{rows}

Total length: {timing['total']:.2f}s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): {', '.join(done) or 'none yet, you set the look'}.

## Check before you stop
1. `python -X utf8 "{(TD / 'scripts' / 'build.py').as_posix()}" {rel} --preview` with 8-12 times spread over the part,
   then Read `{rel}/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `{rel}/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.
"""


# ------------------------------------------------------------------ render + join
def build(d: Path, emit, job):
    cmd = [sys.executable, "-X", "utf8", str(TD / "scripts" / "build.py"), str(d)]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", creationflags=NOWIN, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    for line in proc.stdout:
        if job.get("cancel"):
            proc.kill()
            raise RuntimeError("đã dừng theo yêu cầu")
        if line.strip():
            emit("  " + line.rstrip()[:300])
    if proc.wait() or not (d / "out.mp4").exists():
        raise RuntimeError(f"toondoc build lỗi ở {d.name} (xem log)")


def fresh(d: Path):
    """out.mp4 exists and is newer than everything that shapes it."""
    out = d / "out.mp4"
    if not out.exists():
        return False
    deps = [d / "index.html", d / "timing.json", d.parent / "shared.js"]
    return all(out.stat().st_mtime >= f.stat().st_mtime for f in deps if f.exists())


def join(p: Path, nums, emit):
    lst = anim_dir(p) / "film.txt"
    lst.write_text("".join(f"file '{part_dir(p, n).as_posix()}/out.mp4'\n" for n in nums), encoding="utf-8")
    out = final_video(p)
    out.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True, creationflags=NOWIN)
    emit(f"✓ {out.relative_to(p).as_posix()} ({len(nums)} part)")
    return out


def status(p: Path, plan):
    rows = []
    for part in plan.get("parts", []):
        d = part_dir(p, part["num"])
        rows.append({"num": part["num"], "title": part["title"], "duration": part["duration"],
                     "scenes": (d / "index.html").exists(), "video": (d / "out.mp4").exists(), "fresh": fresh(d),
                     "url": f"animation/{d.name}/out.mp4" if (d / "out.mp4").exists() else "",
                     "sheet": f"animation/{d.name}/preview/sheet.png" if (d / "preview" / "sheet.png").exists() else ""})
    return rows

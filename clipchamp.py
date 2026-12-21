"""Clipchamp text-to-speech for a project's parts -> <project>/voices_clipchamp/part N.m4a, compared and adopted in the
app's Voice tab like an agent's take.

Clipchamp has no API: tools/clipchamp_tts.mjs drives the Clipchamp web editor in the Edge that the Google Flow tool
uses (remote debugging on port 9222, started if needed), presses Preview in its text-to-speech panel and saves the
MP3 it synthesises. Sign in to Clipchamp once in that Edge window.

    voices_clipchamp/texts/part N.txt   what Clipchamp reads: the script's words, punctuation set for delivery
    voices_clipchamp/raw/part N.mp3     Clipchamp's audio
    voices_clipchamp/part N.m4a         trimmed, padded and levelled like the project's other voices

CLI:  python clipchamp.py <project dir> [--voice "Adam Multilingual"] [--parts 1-3] [--pace 1.0] [--polish gemini]
      python clipchamp.py <project dir> --sample "text" --voices "Adam Multilingual,Fable Turbo"
"""
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

import numpy as np

import studio
import vidgen

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "tools" / "clipchamp_tts.mjs"
DIR = "voices_clipchamp"
DEFAULT_VOICE = "Adam Multilingual"
# tried on the fruitcake video; Adam was picked for history narration
VOICES = ["Adam Multilingual", "Samuel Multilingual", "Christopher Multilingual", "Andrew Multilingual",
          "Brian Multilingual", "Fable Turbo Multilingual", "Onyx Turbo Multilingual", "Nova Turbo Multilingual",
          "Ava Multilingual", "Serena Multilingual"]
SR = 24000

POLISH_PROMPT = """You prepare narration text for a text-to-speech voice (Microsoft neural voice in Clipchamp) so that it \
sounds like a storyteller, not a newsreader. Change ONLY punctuation and line breaks. Never add, remove, reorder or \
change a single word, number or apostrophe.

How the voice reads:
- a blank line = a longer pause: put one at a change of idea or scene
- "..." = a short suspense pause, before a reveal ("Then one ingredient changed everything...\\n\\nSugar.")
- put questions and punchlines on their own line, so the voice rises and then rests
- break lists of adjectives into short sentences ("The cake is dry. Heavy. And strangely bitter.")
- "!" on a few surprising or funny lines only
- no em dashes: use "." or "..." instead
Do not overdo it: most sentences stay as they are.

Return ONLY a JSON object {{"parts": {{"1": "text", "2": "text", ...}}}} with every part below, same numbers.

{parts}"""


def words(s):
    return re.findall(r"[A-Za-z0-9']+", s.lower().replace("’", "'"))


def plain_texts(p: Path):
    """{part number: the script's words for that part}, a blank line where the script pauses 0.6 s or more."""
    out = {}
    for part in vidgen.parse_script(next((p / "texts").glob("*.md"))):
        t = ""
        for text, pause in studio.chunks_of(part):
            t += text.replace("**", "") + ("\n\n" if pause >= 0.6 else " ")
        out[part["num"]] = re.sub(r"[ \t]+", " ", t).strip()
    return out


def prepare_texts(p: Path, site=None, keys=None, log=print, force=False):
    """Write voices_clipchamp/texts/part N.txt for parts that have none (force: all). With an AI site, the AI sets the
    punctuation for delivery; a part whose words changed keeps the plain text."""
    d = p / DIR / "texts"
    d.mkdir(parents=True, exist_ok=True)
    plain = plain_texts(p)
    todo = {n: t for n, t in plain.items() if force or not (d / f"part {n}.txt").exists()}
    if not todo:
        log(f"Chữ đọc: dùng {len(plain)} file có sẵn trong {DIR}/texts (sửa tay được; xoá file để soạn lại)")
        return plain
    better = {}
    if site:
        log(f"AI ({site}) đặt dấu câu, ngắt dòng cho {len(todo)} part để giọng có nhấn nhá (không đổi chữ)…")
        try:
            body = "\n\n".join(f"### Part {n}\n{t}" for n, t in sorted(todo.items()))
            ans = studio.parse_json_block(studio.ask(site, POLISH_PROMPT.format(parts=body), keys or {}, log=log))
            better = {int(k): str(v).strip() for k, v in (ans.get("parts") or {}).items()}
        except Exception as e:  # noqa: BLE001
            log(f"  ⚠ AI không trả được ({str(e)[:200]}), dùng chữ gốc")
    for n, t in sorted(todo.items()):
        b = better.get(n, "")
        if b and words(b) == words(t):
            t = b.replace("—", "...").replace(" ...", "...")
        elif b:
            log(f"  ⚠ part {n}: AI đổi chữ, giữ chữ gốc")
        (d / f"part {n}.txt").write_text(t + "\n", encoding="utf-8")
    log(f"✓ Đã soạn chữ cho {len(todo)} part ({DIR}/texts)")
    return plain


def check_texts(p: Path):
    """Part numbers whose text file no longer says the script's words."""
    d = p / DIR / "texts"
    return [n for n, t in plain_texts(p).items()
            if (d / f"part {n}.txt").exists() and words((d / f"part {n}.txt").read_text(encoding="utf-8")) != words(t)]


def _node(args, log, cancel=None, on_line=None, keys=None):
    """Run the browser script, pass its lines to log; raise on failure.
    keys: the app settings; FLOW_MCP_DIR there says where Playwright and the Edge launcher are on this machine."""
    import os
    d = (keys or {}).get("FLOW_MCP_DIR") or os.environ.get("FLOW_MCP_DIR")
    env = {**os.environ, **({"FLOW_MCP_DIR": str(d)} if d else {})}
    proc = subprocess.Popen(["node", str(SCRIPT), *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", cwd=str(ROOT), env=env)
    stop = threading.Event()

    def watch():
        while not stop.wait(2):
            if cancel and cancel():
                proc.kill()
                return
    threading.Thread(target=watch, daemon=True).start()
    last = ""
    try:
        for line in proc.stdout:
            line = line.rstrip()
            if not line:
                continue
            last = line
            log("  " + line)
            if on_line:
                on_line(line)
    finally:
        stop.set()
    if proc.wait():
        if cancel and cancel():
            raise RuntimeError("đã dừng")
        msg = last.split("ERROR", 1)[-1].strip() if "ERROR" in last else last
        if "not signed in" in last:
            msg = "Clipchamp chưa đăng nhập: đăng nhập một lần trong cửa sổ Edge vừa mở rồi chạy lại"
        raise RuntimeError(msg or "clipchamp_tts.mjs failed")


def synthesize(p: Path, voice=DEFAULT_VOICE, parts=None, pace=None, force=False, log=print, cancel=None, on_part=None,
               keys=None):
    """Clipchamp reads texts/part N.txt -> raw/part N.mp3. parts: (lo, hi) or None for all."""
    d = p / DIR
    args = ["--texts", str(d / "texts"), "--out", str(d / "raw"), "--voice", voice]
    if parts:
        args += ["--parts", f"{parts[0]}-{parts[1]}"]
    if pace:
        args += ["--pace", str(pace)]
    if force:
        args.append("--force")

    def seen(line):
        m = re.search(r"done part (\d+)", line)
        if m and on_part:
            on_part(int(m.group(1)))
    _node(args, log, cancel, seen, keys)


def finish(p: Path, log=print, force=False, parts=None):
    """raw/part N.mp3 -> part N.m4a: trim the edge silence, pad and level like voice.json says.
    force redoes the parts in range (parts=(lo, hi), None = all)."""
    cfg = studio.voice_cfg(p)
    d = p / DIR
    done = []
    for f in sorted((d / "raw").glob("part *.mp3"), key=lambda f: int(re.search(r"\d+", f.stem).group())):
        dest = d / (f.stem + ".m4a")
        n = int(re.search(r"\d+", f.stem).group())
        redo = force and (not parts or parts[0] <= n <= parts[1])
        if dest.exists() and dest.stat().st_mtime > f.stat().st_mtime and not redo:
            continue
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                             capture_output=True, check=True).stdout
        a = np.frombuffer(raw, dtype=np.float32)
        on = np.flatnonzero(np.abs(a) > 0.01)
        if not len(on):
            log(f"  ⚠ {f.name}: im lặng, bỏ qua")
            continue
        a = a[max(0, on[0] - int(0.05 * SR)): on[-1] + int(0.15 * SR)]
        a = np.concatenate([np.zeros(int(SR * cfg["pad_start"]), np.float32), a,
                            np.zeros(int(SR * cfg["pad_end"]), np.float32)])
        studio.write_m4a(a, SR, dest, cfg["loudness"], constant_level=True)
        done.append(dest.name)
        log(f"  {dest.name}  {len(a) / SR:.1f}s")
    return done


def samples(p: Path, voices, text, log=print, cancel=None, keys=None):
    """Read one text with several voices -> voices_clipchamp/samples/<voice>.mp3; returns the file names."""
    out = p / DIR / "samples"
    out.mkdir(parents=True, exist_ok=True)
    got = []

    def seen(line):
        m = re.search(r"sample (.+?) -> (.+)$", line)
        if m:
            got.append(Path(m.group(2).strip()).name)
    _node(["--sample", text, "--voices", ",".join(voices), "--out", str(out)], log, cancel, seen, keys)
    return got


def run(p: Path, voice=DEFAULT_VOICE, parts=None, pace=None, site=None, keys=None, force=False, log=print,
        cancel=None, on_part=None):
    """Everything: texts (AI punctuation if site), Clipchamp reads them, finished part N.m4a."""
    prepare_texts(p, site, keys, log)
    bad = check_texts(p)
    if bad:
        log(f"⚠ part {', '.join(map(str, bad))}: chữ trong {DIR}/texts khác kịch bản (kịch bản đã sửa?). "
            f"Xoá file đó để soạn lại.")
    log(f"Clipchamp đọc bằng giọng {voice}{f', tốc độ {pace}x' if pace else ''} (cửa sổ Edge, đừng bấm vào trong lúc chạy)…")
    synthesize(p, voice, parts, pace, force, log, cancel, on_part, keys)
    log("Cắt khoảng lặng, cân âm lượng…")
    return finish(p, log, force=force, parts=parts)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--parts", help="e.g. 3 or 2-5")
    ap.add_argument("--pace", type=float)
    ap.add_argument("--polish", help="AI site for punctuation (gemini, chatgpt, api_gemini, ...)")
    ap.add_argument("--force", action="store_true", help="read again even if raw/part N.mp3 exists")
    ap.add_argument("--sample")
    ap.add_argument("--voices", default=DEFAULT_VOICE)
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    if a.sample:
        print(samples(proj, [v.strip() for v in a.voices.split(",") if v.strip()], a.sample))
        sys.exit()
    rng = None
    if a.parts:
        lo, _, hi = a.parts.partition("-")
        rng = (int(lo), int(hi or lo))
    settings = ROOT / "settings.json"
    k = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
    run(proj, a.voice, rng, a.pace, a.polish, k, a.force)

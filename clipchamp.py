"""Clipchamp text-to-speech for a project's parts -> <project>/voices_clipchamp/part N.m4a, compared and adopted in the
app's Voice tab like an agent's take.

The app drives Clipchamp through tools/clipchamp_tts.mjs. It can use a connected browser or
a dedicated persistent browser profile. Sign in once if prompted.

    voices_clipchamp/texts/part N.txt   what Clipchamp reads: the script's words, punctuation set for delivery
    voices_clipchamp/raw/part N.mp3     Clipchamp's audio
    voices_clipchamp/part N.m4a         trimmed, padded and levelled like the project's other voices

CLI:  python clipchamp.py <project dir> [--voice "Adam Multilingual"] [--parts 1-3] [--pace 1.0] [--polish gemini]
      python clipchamp.py <project dir> --sample "text" --voices "Adam Multilingual,Fable Turbo"
"""
import hashlib
import json
import shutil
import tempfile
import time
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
CATALOG = ROOT / "data" / "clipchamp-voices.json"
BUNDLED_CATALOG = ROOT / "tools" / "clipchamp_en_US.json"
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


def _fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _file_hash(path):
    if not path.is_file() or not path.stat().st_size:
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _files(p, n):
    d = p / DIR
    return (d / "texts" / f"part {n}.txt", d / "raw" / f"part {n}.mp3", d / f"part {n}.m4a")


def _record(p, n):
    return p / DIR / "cache" / f"part {n}.json"


def _read_record(p, n):
    try:
        row = json.loads(_record(p, n).read_text(encoding="utf-8"))
        return row if isinstance(row, dict) else {}
    except (OSError, ValueError):
        return {}


def _text(path):
    return path.read_text(encoding="utf-8-sig").strip() if path.exists() else ""


def is_outdated(p, n, plain):
    """Allow legacy comparisons, but never apply a take known to have different words."""
    if n not in plain:
        return True
    txt, _, take = _files(p, n)
    record = _read_record(p, n)
    if record:
        return (record.get("source") != _fingerprint(plain[n]) or
                record.get("text") != _fingerprint(_text(txt)) or
                record.get("take") != _file_hash(take))
    return txt.exists() and words(_text(txt)) != words(plain[n])


def _polish(todo, site, keys, log):
    if not site or not todo:
        return {}
    log(f"AI ({site}) đặt dấu câu cho {len(todo)} part…")
    body = "\n\n".join(f"### Part {n}\n{t}" for n, t in sorted(todo.items()))
    try:
        answer = studio.ask(site, POLISH_PROMPT.format(parts=body), keys or {}, log=log)
        data, _ = json.JSONDecoder().raw_decode(answer[answer.index("{"):])
        suggestions = data["parts"]
        return {n: b.strip().replace("—", "...").replace(" ...", "...") for n, t in todo.items()
                if isinstance(b := suggestions.get(str(n)), str) and b.strip() and words(b) == words(t)}
    except (ValueError, AttributeError, KeyError, TypeError) as e:
        log(f"⚠ Không đọc được dấu câu từ AI ({str(e)[:120]}).")
        return {}


def _prepare(p, selected, site, keys, force, log):
    """Build an in-memory plan. Never change source files before a successful take."""
    todo, rows = {}, {}
    for n, source in selected.items():
        txt, raw, take = _files(p, n)
        old = _read_record(p, n)
        current = _text(txt)
        source_id = _fingerprint(source)
        edited = bool(current) and (old.get("manual") or
                                    (old.get("text") != _fingerprint(current) if old else current != source))
        conflict = edited and words(current) != words(source)
        if conflict and not force:
            raise ValueError(f"Part {n}: lời sửa tay khác kịch bản. Kiểm tra {txt.name} trong {DIR}/texts "
                             "hoặc chọn riêng part này và bật Đọc lại để lưu bản cũ rồi dùng kịch bản.")
        manual = bool(edited and not conflict)
        files = [_file_hash(f) for f in (txt, raw, take)]
        if old and not force and any(h and h != old.get(k) for k, h in zip(("raw", "take"), files[1:])):
            raise ValueError(f"Part {n}: file giọng đã được sửa ngoài ứng dụng. Bật Đọc lại để lưu bản cũ và thay thế.")
        same = current and old.get("source") == source_id and old.get("polish") == site
        if not manual and not same:
            todo[n] = source
        rows[n] = dict(source=source_id, manual=manual, polish=site, old=old, files=files,
                       text=current if manual or same else source)
    better = _polish(todo, site, keys, log)
    for n in todo:
        if site and n not in better:
            log(f"⚠ Part {n}: AI không giữ nguyên lời, dùng chữ gốc.")
            rows[n]["polish"] = None
        rows[n]["text"] = better.get(n, todo[n])
    return rows


def _catalog(data):
    if not isinstance(data, dict) or not isinstance(data.get("voices"), list):
        raise ValueError("Không đọc được danh sách giọng Clipchamp.")
    names = {}
    for value in data["voices"]:
        if isinstance(value, str) and (name := " ".join(value.split())):
            names.setdefault(name.casefold(), name)
    if len(names) < 2:
        raise ValueError("Clipchamp trả về quá ít giọng. Xóa bộ lọc trong Clipchamp rồi đồng bộ lại.")
    return dict(voices=sorted(names.values(), key=str.casefold), language=str(data.get("language") or ""),
                default=DEFAULT_VOICE, synced=True)


def voice_catalog():
    try:
        return _catalog(json.loads(CATALOG.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {**_catalog(json.loads(BUNDLED_CATALOG.read_text(encoding="utf-8"))), "synced": False}


def sync_voices(log, cancel, keys):
    rows = []

    def collect(line):
        if line.startswith("VIDGEN_VOICES="):
            rows.append(line.partition("=")[2])

    _node(["--list-voices-json"], log, cancel, collect, keys)
    if cancel():
        raise RuntimeError("đã dừng")
    if len(rows) != 1:
        raise RuntimeError("Không lấy được danh sách giọng từ Clipchamp.")
    result = _catalog(json.loads(rows[0]))
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    tmp = CATALOG.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    tmp.replace(CATALOG)
    log(f"Đã đồng bộ {len(result['voices'])} giọng Clipchamp.")
    return result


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
            if not line.startswith("VIDGEN_VOICES="):
                log("  " + line)
            if on_line:
                on_line(line)
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    finally:
        stop.set()
    if proc.wait():
        if cancel and cancel():
            raise RuntimeError("đã dừng")
        msg = last.split("ERROR", 1)[-1].strip() if "ERROR" in last else last
        if "not signed in" in last:
            msg = "Clipchamp chưa đăng nhập: đăng nhập một lần trong cửa sổ trình duyệt vừa mở rồi chạy lại"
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
        if parts and not parts[0] <= n <= parts[1]:
            continue
        redo = force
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


def samples(p: Path, voices, text, log=print, cancel=None, keys=None, pace=1):
    """Read one text with several voices -> voices_clipchamp/samples/<voice>.mp3; returns the file names."""
    out = p / DIR / "samples"
    out.mkdir(parents=True, exist_ok=True)
    got = []

    def seen(line):
        m = re.search(r"sample (.+?) -> (.+)$", line)
        if m:
            got.append(Path(m.group(2).strip()).name)
    _node(["--sample", text, "--voices", ",".join(voices), "--pace", str(pace), "--out", str(out)], log, cancel, seen, keys)
    return got


def _publish(p, stage, n, row, raw_changed):
    """Keep the previous set together. A failed write cannot produce a valid cache hit."""
    files = _files(p, n)
    staged = _files(stage, n)
    meta = _record(p, n)
    data = {key: row[key] for key in ("source", "manual", "polish", "speech", "mix")}
    data.update(text=_fingerprint(row["text"]), raw=_file_hash(staged[1]), take=_file_hash(staged[2]))
    if not data["raw"] or not data["take"]:
        raise RuntimeError(f"Part {n}: chưa có bản thu hợp lệ.")
    if (row["source"] != _fingerprint(plain_texts(p).get(n)) or
            row["files"] != [_file_hash(f) for f in files]):
        raise RuntimeError(f"Part {n}: dữ liệu thay đổi khi đang đọc. Giữ bản hiện tại.")
    backup = p / DIR / "_old" / f"{time.time_ns()}-{n}"
    if any(row["files"]):
        backup.mkdir(parents=True)
        for f in (*files, meta):
            if f.is_file():
                shutil.copy2(f, backup / f.name)
    for i, f in enumerate(files):
        if (i == 1 and not raw_changed) or (i == 0 and _text(f) == row["text"]):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        staged[i].replace(f)
    meta.parent.mkdir(exist_ok=True)
    temp = stage / f"{n}.json"
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    temp.replace(meta)


def run(p: Path, voice=DEFAULT_VOICE, parts=None, pace=None, site=None, keys=None, force=False, log=print,
        cancel=None, on_part=None):
    """Synthesize sparse updates in a single browser session. Commit completed parts independently."""
    pace = 1.0 if pace is None else float(pace)
    voice = voice.strip()
    if not voice or not 0.5 <= pace <= 2:
        raise ValueError("Kiểm tra giọng và tốc độ Clipchamp.")
    selected = {n: t for n, t in plain_texts(p).items() if not parts or parts[0] <= n <= parts[1]}
    if not selected or any(not t for t in selected.values()):
        raise ValueError("Không có lời đọc cho part đã chọn.")
    cfg = studio.voice_cfg(p)
    mix = _fingerprint([1, SR, cfg["pad_start"], cfg["pad_end"], cfg["loudness"]])
    rows = _prepare(p, selected, site, keys, force, log)
    pending, done = set(), []
    d = p / DIR
    d.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".work-", dir=d) as work:
        stage = Path(work)
        (stage / DIR / "texts").mkdir(parents=True)
        (stage / DIR / "raw").mkdir()
        studio.save_voice_cfg(stage, cfg)

        def complete(n):
            if cancel and cancel():
                raise RuntimeError("đã dừng")
            output = finish(stage, log, force=True, parts=(n, n))
            if not output:
                raise RuntimeError(f"Part {n}: không có tiếng. Giữ bản cũ.")
            _publish(p, stage, n, rows[n], n in pending)
            pending.discard(n)
            done.extend(output)
            if on_part:
                on_part(n)

        for n, row in rows.items():
            old = row["old"]
            row["speech"] = _fingerprint([1, row["text"], voice, pace])
            row["mix"] = mix
            _, raw_id, take_id = row["files"]
            same = (not force and row["files"][0] and old.get("speech") == row["speech"] and
                    old.get("source") == row["source"] and old.get("polish") == row["polish"] and
                    old.get("manual") == row["manual"])
            text_file, raw_file, _ = _files(stage, n)
            if same and take_id and old.get("take") == take_id and old.get("mix") == mix:
                log(f"Part {n}: giữ bản thu không đổi.")
                if on_part:
                    on_part(n)
                continue
            text_file.write_text(row["text"] + "\n", encoding="utf-8")
            if same and raw_id and old.get("raw") == raw_id:
                shutil.copy2(_files(p, n)[1], raw_file)
                complete(n)
                text_file.unlink(missing_ok=True)
            else:
                pending.add(n)
        if pending:
            log(f"Clipchamp · {voice} · {pace:g}× · đọc part {', '.join(map(str, sorted(pending)))}")
            synthesize(stage, voice=voice, pace=pace, log=log, cancel=cancel, on_part=complete, keys=keys)
            if pending:
                raise RuntimeError(f"Chưa đọc xong các part {sorted(pending)}.")
        else:
            log("Không cần mở Clipchamp.")
    return done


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

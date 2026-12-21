"""Google Flow (Nano Banana) as an AI picture source, style presets, the style anchor picture, and moving clips made
from a shot's picture (Veo) that the render uses instead of the still (pics/<shot>.mp4).

Flow is driven through tools/flow_image.mjs (the google-flow-browser-mcp handlers, Edge on port 9222). Lessons from the
fruitcake video, built in here:
- one Flow project per vidgen project (output/flow.json keeps its URL)
- the style anchor (output/style_anchor.jpg) goes along as a reference image, so every picture keeps one look
- human pace: a random 40-80 s between generations (FLOW_GAP in settings, "min-max" seconds); Flow flagged
  "unusual activity" after ~130 images at a 30 s cadence
- a download that looks like a picture already in pics/ is a wrong tile: rejected, and the run stops
- the first failure stops an auto-fill run (FlowStop), so a blocked account is not hammered; a Flow warning about
  unusual activity / limits is caught the moment it shows (GOOGLE_LIMIT_REACHED) and recorded in flow.json
- now and then a longer break (5-15 min after every 8-15 pictures), like a person stepping away
"""
import json
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "tools" / "flow_gen.mjs"
MODEL = "Nano Banana 3"  # Nano Banana Pro is retired in Flow on 2026-12-22
VIDEO_MODEL = "Veo 3.1 - Lite"  # 5 credits per 8 s clip
MOTION_RULES = ("Slow, subtle animation only. Keep the exact look of the image: same style, faces, clothes and "
                "colours; no text, no new people, no camera cuts.")
NO_TEXT = "Absolutely no writing, labels, letters or numbers anywhere in the image."

# style presets: (label, style text). The style text goes at the end of every AI prompt.
STYLES = {
    "realistic": ("Ảnh thật kiểu phim lịch sử",
                  "photorealistic cinematic film still, shot on 35mm film, natural light, realistic skin texture and "
                  "fabric, authentic period costumes and props, shallow depth of field, warm natural colour grading, "
                  "looks like a high-budget historical drama, not a painting, not an illustration, not a 3D render, "
                  "not CGI, no text, no letters, no logos, no watermark"),
    "documentary": ("Ảnh tài liệu / phóng sự",
                    "documentary photograph, National Geographic style, natural available light, candid moment, "
                    "true colours, fine film grain, sharp detail, no text, no logos, no watermark"),
    "food": ("Ảnh món ăn / trái cây cận cảnh",
             "professional food photography, close-up, soft window light, shallow depth of field, rich natural "
             "colours, rustic wooden surface, appetising detail, no text, no logos, no watermark"),
    "gouache": ("Tranh gouache poster cổ điển",
                "vintage mid-century gouache illustration, flat matte colours, visible brush texture, warm muted "
                "palette, simple bold shapes, storybook poster look, no text, no letters, no logos"),
    "watercolor": ("Tranh màu nước",
                   "delicate watercolour painting, soft washes, paper texture, gentle light, loose edges, "
                   "no text, no letters, no logos"),
    "oil": ("Tranh sơn dầu cổ điển",
            "classical oil painting in the style of the old masters, rich chiaroscuro, visible brushwork, "
            "museum quality, no text, no letters, no logos"),
    "engraving": ("Tranh khắc / bản in cổ",
                  "antique hand-coloured copper engraving, fine cross-hatching, aged paper, 18th-century print look, "
                  "no text, no letters, no captions"),
    "3d": ("Hoạt hình 3D",
           "stylised 3D animation still, soft global illumination, rounded friendly shapes, vivid colours, "
           "cinematic framing, no text, no logos"),
}

_last = {"t": 0.0, "n": 0, "next_break": random.randint(8, 15)}
_lock = threading.Lock()


class FlowStop(RuntimeError):
    """A Flow failure that should stop the whole run (not just this picture)."""


def gap_range(keys):
    m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", str((keys or {}).get("FLOW_GAP") or "40-80"))
    lo = int(m.group(1)) if m else 40
    hi = int(m.group(2) or lo) if m else 80
    return lo, max(lo, hi)


def _wait_turn(keys, log):
    lo, hi = gap_range(keys)
    gap = random.uniform(lo, hi)
    if time.time() - _last["t"] > 1800:  # idle for a while: a fresh session, count again
        _last["n"] = 0
    long_break = hi > 0 and _last["n"] >= _last["next_break"]
    if long_break:
        gap = random.uniform(300, 900)
        _last["n"], _last["next_break"] = 0, random.randint(8, 15)
    wait = _last["t"] + gap - time.time()
    if _last["t"] and wait > 0:
        log(f"  ☕ Flow: nghỉ dài {wait / 60:.0f} phút như người dùng thật…" if long_break
            else f"  ⏳ Flow: chờ {wait:.0f}s cho nhịp giống người dùng…")
        end = time.time() + wait
        cancel = (keys or {}).get("_CANCEL")
        while time.time() < end:
            if cancel and cancel():
                raise FlowStop("đã dừng")
            time.sleep(1)


def anchor_path(p: Path):
    return p / "output" / "style_anchor.jpg"


def _thumb(f):
    from PIL import Image
    return list(Image.open(f).convert("L").resize((16, 9)).getdata())


def _near_dup(f: Path, pics: Path):
    t = _thumb(f)
    # subfolders too (pics/_removed, pics/_old_script…): Flow can hand back an older tile whose picture was moved aside
    for g in list(pics.rglob("*.jpg")) + list(pics.rglob("*.png")) + list(pics.rglob("*.webp")):
        try:
            if sum(abs(a - b) for a, b in zip(t, _thumb(g))) / 144 < 3:
                return g.stem
        except Exception:  # noqa: BLE001
            continue
    return None


def _state(p: Path):
    f = p / "output" / "flow.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _save_state(p: Path, d):
    f = p / "output" / "flow.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, indent=1), encoding="utf-8")


def run_flow(p: Path, prompt, refs, keys, log=print, ratio="16:9", video_from=None):
    """One Flow picture (or with video_from=<picture>, an 8 s clip of it) -> the file path. Waits its turn (pace);
    raises FlowStop on failure."""
    with _lock:
        _wait_turn(keys, log)
        st = _state(p)
        out = Path(tempfile.mkdtemp(prefix="flow_", dir=str(p / "output")))
        if video_from:
            job = dict(kind="video", prompt=prompt, out_dir=str(out), ratio=ratio, start_frame=str(Path(video_from).resolve()),
                       model=(keys or {}).get("FLOW_VIDEO_MODEL") or VIDEO_MODEL, duration=8, max_credits=10,
                       project_url=st.get("project_url"))
        else:
            job = dict(prompt=prompt, out_dir=str(out), ratio=ratio, model=(keys or {}).get("FLOW_MODEL") or MODEL,
                       references=_ref_copies(refs, out),
                       project_url=st.get("project_url"))
        jf = out / "job.json"
        jf.write_text(json.dumps(job), encoding="utf-8")
        try:
            r = subprocess.run(["node", str(SCRIPT), str(jf)], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=1200, cwd=str(ROOT), env=_env(keys))
        finally:
            _last["t"] = time.time()
            _last["n"] += 1
        line = next((ln for ln in reversed(r.stdout.splitlines()) if ln.startswith("RESULT ")), None)
        res = json.loads(line[7:]) if line else {"ok": False, "error": (r.stdout + r.stderr)[-400:]}
        if res.get("project_url") and res["project_url"] != st.get("project_url"):
            _save_state(p, {**st, "project_url": res["project_url"]})
        if not res.get("ok"):
            _cleanup(out)
        if res.get("signin"):
            raise FlowStop("Flow chưa đăng nhập Google: đăng nhập trong cửa sổ Edge (Flow) rồi chạy lại")
        if res.get("code") == "GOOGLE_LIMIT_REACHED":
            _save_state(p, {**_state(p), "limit_at": time.strftime("%Y-%m-%d %H:%M"), "limit_msg": res.get("error")})
            raise FlowStop(f"⛔ {res.get('error')} — đã tự dừng để không bị khoá tài khoản. Nên nghỉ vài tiếng "
                           "rồi bấm lại (ảnh đã làm sẽ được giữ, chạy tiếp từ chỗ dừng)")
        if not res.get("ok"):
            raise FlowStop(f"Flow không tạo được {'clip' if video_from else 'ảnh'}: {res.get('error')}")
        f = Path(res["files"][0])
        if video_from:
            return f
        dup = _near_dup(f, p / "pics")
        if dup:
            _cleanup(out)
            raise FlowStop(f"Flow tải về ảnh giống {dup} (tải nhầm ô ảnh cũ) — dừng để kiểm tra")
        trim_black(f)
        return f


def _env(keys):
    """FLOW_MCP_DIR (settings): where the google-flow-browser-mcp checkout is on this machine."""
    import os
    d = (keys or {}).get("FLOW_MCP_DIR") or os.environ.get("FLOW_MCP_DIR")
    return {**os.environ, **({"FLOW_MCP_DIR": str(d)} if d else {})}


def open_flow(p: Path, keys):
    """Open (or bring to the front) the Flow window on this project's Flow project. No credits."""
    st = _state(p)
    out = Path(tempfile.mkdtemp(prefix="flow_", dir=str(p / "output")))
    jf = out / "job.json"
    jf.write_text(json.dumps(dict(kind="open", out_dir=str(out), project_url=st.get("project_url"))), encoding="utf-8")
    try:
        r = subprocess.run(["node", str(SCRIPT), str(jf)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=180, cwd=str(ROOT), env=_env(keys))
    finally:
        _cleanup(out)
    line = next((ln for ln in reversed(r.stdout.splitlines()) if ln.startswith("RESULT ")), None)
    res = json.loads(line[7:]) if line else {"ok": False, "error": (r.stdout + r.stderr)[-400:]}
    if res.get("project_url") and res["project_url"] != st.get("project_url"):
        _save_state(p, {**_state(p), "project_url": res["project_url"]})
    if res.get("signin"):
        raise FlowStop("Flow chưa đăng nhập Google: đăng nhập trong cửa sổ Edge (Flow) vừa mở")
    if not res.get("ok"):
        raise FlowStop(f"Không mở được Flow: {res.get('error')}")
    return {"ok": True, "project_url": res.get("project_url")}


def shot_motion(p: Path, slot: str):
    """The shot's own motion for its clip (output/clip_motions.json: {"p01_s01": "The soldier chews…"}), or ""."""
    f = p / "output" / "clip_motions.json"
    try:
        return str(json.loads(f.read_text(encoding="utf-8")).get(slot) or "").strip() if f.exists() else ""
    except (ValueError, OSError):
        return ""


def trim_black(f: Path):
    """Cut the thin black bars Flow sometimes leaves on a picture's edges (rows/columns that are almost pure black)."""
    from PIL import Image, ImageStat
    im = Image.open(f).convert("RGB")
    w, h = im.size
    g = im.convert("L")
    dark = lambda box: ImageStat.Stat(g.crop(box)).mean[0] < 14  # noqa: E731
    t = 0
    while t < h // 10 and dark((0, t, w, t + 1)):
        t += 1
    b = h
    while h - b < h // 10 and dark((0, b - 1, w, b)):
        b -= 1
    l = 0
    while l < w // 10 and dark((l, 0, l + 1, h)):
        l += 1
    r = w
    while w - r < w // 10 and dark((r - 1, 0, r, h)):
        r -= 1
    if (t, b, l, r) != (0, h, 0, w):
        im.crop((l, t, r, b)).save(f, format="JPEG" if f.suffix.lower() in (".jpg", ".jpeg") else None, quality=95)
        return True
    return False


def with_style(subject, style):
    """The picture's subject joined with the style. A style may hold [SUBJECT] where the subject goes
    ("Flat 2D illustration of [SUBJECT], ..."); otherwise the style follows the subject."""
    subject = (subject or "").strip().rstrip(".")
    if "[SUBJECT]" in (style or ""):
        return style.replace("[SUBJECT]", subject)
    return f"{subject}. {style}"


def _ref_copies(refs, out: Path):
    """Copies of the reference pictures named after their content: Flow reuses an earlier upload with the same
    file name, so a changed style_anchor.jpg must not keep its old name."""
    import hashlib
    res = []
    for r in refs:
        r = Path(r)
        if r.exists():
            h = hashlib.md5(r.read_bytes()).hexdigest()[:8]
            c = out / f"{r.stem}_{h}{r.suffix}"
            shutil.copy2(r, c)
            res.append(str(c.resolve()))
    return res


def full_prompt(prompt, has_refs):
    ref = (" Use the reference image only for the look: style, lighting and colour grading; do not copy its "
           "composition or subject.") if has_refs else ""
    return f"{prompt.rstrip('. ')}.{ref} {NO_TEXT}"


def flow_image(prompt, keys):
    """sources.py AI source: prompt (already with the style) -> image bytes. keys: _PROJECT (Path), _ASPECT, _CANCEL."""
    import vidgen
    p = (keys or {}).get("_PROJECT")
    if not p:
        raise RuntimeError("Flow cần project (_PROJECT)")
    p = Path(p)
    refs = [anchor_path(p)] if anchor_path(p).exists() else []
    try:
        f = run_flow(p, full_prompt(prompt, bool(refs)), refs, keys, vidgen.log, keys.get("_ASPECT") or "16:9")
    except FlowStop as e:
        # Flow sometimes finishes the picture but it shows up on the page too late for the tool, or retypes the
        # prompt wrong: one more try instead of stopping the whole batch
        if not any(s in str(e) for s in ("no images were detected", "doesn't match what was sent", "connectOverCDP")):
            raise
        vidgen.log(f"  ↻ Flow lỗi tạm thời ({str(e)[:80]}…) — chờ 20s rồi thử lại 1 lần")
        time.sleep(20)
        f = run_flow(p, full_prompt(prompt, bool(refs)), refs, keys, vidgen.log, keys.get("_ASPECT") or "16:9")
    data = f.read_bytes()
    _cleanup(f.parent)
    return data


def _cleanup(d: Path):
    import shutil
    shutil.rmtree(d, ignore_errors=True)


def make_anchor(p: Path, style: str, subject: str, keys, log=print, ratio="16:9"):
    """The style anchor: one picture in the project's style that every later Flow picture copies the look of."""
    prompt = f"{with_style(subject, style).rstrip('. ')}. {NO_TEXT}"
    keys = {**(keys or {}), "FLOW_GAP": "0"}  # the user asked for it now
    f = run_flow(p, prompt, [], keys, log, ratio)
    dest = anchor_path(p)
    dest.parent.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    Image.open(f).convert("RGB").save(dest, quality=92)
    _cleanup(f.parent)
    return dest


def clip_path(p: Path, slot: str):
    return p / "pics" / f"{slot}.mp4"


def make_clip(p: Path, slot: str, motion: str, keys, log=print, ratio="16:9"):
    """An 8 s Veo clip that starts on the shot's picture -> pics/<slot>.mp4 (render uses it instead of the still).
    Costs Flow credits (Veo 3.1 Lite: 5 per clip)."""
    import vidgen
    img = vidgen.find_image(p / "pics", slot)
    if not img:
        raise RuntimeError(f"{slot}: chưa có ảnh để làm clip")
    motion = (motion or "").strip() or "Gentle slow camera push-in with subtle natural movement in the scene."
    f = run_flow(p, f"{motion.rstrip('. ')}. {MOTION_RULES}", [], keys, log, ratio, video_from=img)
    dest = clip_path(p, slot)
    import shutil
    shutil.copy(f, dest)
    _cleanup(f.parent)
    return dest

"""
vidgen GUI - local web app.  Run:  python app.py   then open http://127.0.0.1:18765
Projects live as sub-folders of the parent directory (e.g. d:/Vibes/MMO/YT/monk fruit).
"""
import io
import sys
import json
import re
import shutil
import threading
import time
import traceback
import uuid
from pathlib import Path
from types import SimpleNamespace

import requests
import uvicorn
from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

import agents
import editorial
import chapters
import sound
import clipchamp
import flow_images
import anim
import shorts
import sources
import studio
import thumbs
import tiktok
import vidgen

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # older projects live next to vidgen/ (local only)
PROJECTS = HERE / "projects"  # projects inside the repo: committed to git, editable on any computer
ROOTS = [PROJECTS, ROOT]  # search order; new projects are created in PROJECTS


def done_all():
    return sorted({t for r in ROOTS if r.exists() for t in studio.done_topics(r)})
SETTINGS = HERE / "settings.json"
app = FastAPI(title="vidgen")

RENDER_DEFAULTS = dict(width=1920, height=1080, fps=30, xfade=0.8, transition="fade", effects="random", seed=1,
                       zoom=1.15, gap=0.5,
                       titles=False, font="C:/Windows/Fonts/georgia.ttf", parts=None, preset="medium",
                       crf=20, output="video.mp4", force=False, music="", music_db=-18.0, music_mode="playlist",
                       chapter_cards=True, chapter_voice=True, sound="agent")
MUSIC_DIR = HERE / "music"  # shared background tracks for every project
PLAN_DEFAULTS = dict(split_pause=1.0, max_scene=25.0, min_scene=12.0)


# ----------------------------------------------------------------- helpers
def keys():
    return json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}


def proj_dir(name: str) -> Path:
    if not re.fullmatch(r"[\w .\-()]+", name or "") or name.strip(" .") != name or name in ("vidgen", "projects"):
        raise HTTPException(400, "bad project name")
    for r in ROOTS:
        if (r / name).is_dir():
            return (r / name).resolve()
    return (PROJECTS / name).resolve()  # not found anywhere -> a new project goes into the repo


def read_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def prompts_of(p: Path):
    d = read_json(p / "prompts.json", {})
    d.setdefault("style", vidgen.DEFAULT_STYLE)
    d.setdefault("scenes", {})
    d.setdefault("queries", {})
    return d


def base_sid(sid: str) -> str:
    """p01_s02_3 -> p01_s02 (scene id of an image slot)."""
    return re.sub(r"_\d+$", "", sid)


def prompt_for(pr, sid):
    return pr["scenes"].get(sid) or pr["scenes"].get(base_sid(sid), "")


def gen_prompt(pr, sid, topic=""):
    """Prompt for an AI picture, built around the narration line it illustrates (from 🧩 Chia ý) so the picture shows
    what the voice actually means; the stored visual prompt is only a hint. Falls back to the visual prompt alone."""
    said = pr.get("shot_text", {}).get(sid, "").strip()
    idea = prompt_for(pr, sid).strip().rstrip(".")
    style = re.sub(r",?\s*\b16:9\b", "", pr["style"]).strip().rstrip(".")  # the shape is asked for separately
    style = style.replace("[SUBJECT]", "the subject described here")
    if not said:
        return f"{idea}. Style: {style}. Sharp focus, highest resolution, landscape."
    base, k = (sid.rsplit("_", 1) if re.search(r"_s\d+_\d+$", sid) else (sid, "1"))
    prev = pr.get("shot_text", {}).get(base if k == "2" else f"{base}_{int(k) - 1}", "").strip() if k != "1" else ""
    return (f"One picture for this moment of a documentary{f' about {topic}' if topic else ''}. "
            + (f'The narrator has just said: "{prev}" ' if prev else "")
            + f'Now the narrator says: "{said}" '
            "The picture must show what this line actually means: the specific thing, action, place, people and time "
            "it talks about, so a viewer hearing it sees exactly that. If it names a place, a person, an event or a "
            "use, show that, not just the fruit on a table. If it is a comparison or a feeling, show it concretely. "
            f"Visual idea (use it only if it fits the line, otherwise change it): {idea}. "
            f"Style: {style}. Sharp focus, highest resolution.")


def slots_of(pr, sid):
    return [vidgen.shot_id(sid, k) for k in range(1, max(1, int(pr.get("shots", {}).get(sid, 1))) + 1)]


def credits_of(p: Path):
    return read_json(p / "pics" / "credits.json", {})


def save_image(p: Path, sid: str, data: bytes, credit: dict):
    pics = p / "pics"
    pics.mkdir(exist_ok=True)
    img = Image.open(io.BytesIO(data)).convert("RGB")
    if img.width > 2560:
        img = img.resize((2560, round(img.height * 2560 / img.width)), Image.LANCZOS)
    for ext in vidgen.IMG_EXT:  # replace any previous image of this scene
        (pics / f"{sid}{ext}").unlink(missing_ok=True)
    img.save(pics / f"{sid}.jpg", quality=92)
    d = prompts_of(p)
    if d.get("framing", {}).pop(sid, None) is not None:  # new image -> old crop no longer applies
        write_json(p / "prompts.json", d)
    c = credits_of(p)
    c[sid] = credit
    write_json(pics / "credits.json", c)


BROWSER_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/130.0 Safari/537.36", "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"}


def download(url: str) -> bytes:
    r = requests.get(url, headers=sources.UA, timeout=120)
    if r.status_code in (401, 403, 406, 429):  # some sites refuse non-browser clients for a pasted link
        r = requests.get(url, headers=BROWSER_UA, timeout=120)
    r.raise_for_status()
    if not r.headers.get("content-type", "").startswith("image"):
        raise RuntimeError(f"link không phải ảnh ({r.headers.get('content-type')}) - hãy copy địa chỉ HÌNH ẢNH, không phải trang")
    return r.content


# ----------------------------------------------------------------- background jobs
JOBS = {}
LOCK = threading.Lock()  # one heavy job at a time (vidgen.log is global)


JOB_LABEL = {"plan": "phân cảnh", "generate": "tạo ảnh AI", "autofill": "auto-fill ảnh", "preview": "render nháp",
             "render": "render video", "ideas": "gợi ý chủ đề", "youtube": "kiểm tra YouTube", "script": "viết kịch bản",
             "prompts": "AI nghiên cứu cảnh", "suggest": "AI gợi ý ảnh", "segment": "chia ý", "voices": "tạo giọng đọc",
             "thumbnail": "tạo thumbnail", "tags": "tạo tags", "director": "soạn chỉ đạo dựng", "agent": "AI agent", "clipchamp": "giọng Clipchamp", "short": "Shorts", "tiktok": "TikTok",
             "thumb_hooks": "gợi ý hook", "thumb_chars": "gợi ý nhân vật"}


_THREAD_JOB = threading.local()  # the job the current thread is running (so deep AI calls can see ■ Dừng)
studio.JOB_CANCEL = lambda: bool(getattr(_THREAD_JOB, "job", None) and _THREAD_JOB.job.get("cancel"))


def start_job(kind, fn, key=None, heavy=True):
    """Background job. Heavy jobs run one at a time (LOCK); others wait in line and say so.
    key: the same key already running/waiting -> return that job instead of starting a duplicate.
    heavy=False: runs at once, outside the line (an outside agent working for an hour must not block the app)."""
    if key:
        for j in JOBS.values():
            if j.get("key") == key and j["status"] == "running":
                return j
    jid = uuid.uuid4().hex[:8]
    job = JOBS[jid] = dict(id=jid, kind=kind, key=key, status="running", logs=[], progress=0.0, error=None,
                           started=False, cancel=False)

    def emit(*a, **k):
        line = " ".join(str(x) for x in a)
        job["logs"].append(line)
        line = time.strftime("[%H:%M:%S] ") + line  # clock in the console window, to follow long jobs
        try:
            print(line, flush=True)
        except UnicodeEncodeError:
            print(line.encode("ascii", "replace").decode(), flush=True)

    def runner():
        _THREAD_JOB.job = job
        if not heavy:
            job["started"] = True
            try:
                fn(job, emit)
                job["status"], job["progress"] = "done", 1.0
            except Exception as e:  # noqa: BLE001
                job["status"], job["error"] = "error", str(e)
                emit(traceback.format_exc())
            return
        if LOCK.locked():
            busy = [JOB_LABEL.get(j["kind"], j["kind"]) for j in JOBS.values()
                    if j["status"] == "running" and j.get("started")]
            emit(f"⏳ đang chờ {', '.join(busy) or 'việc khác'} xong…")
        with LOCK:
            if job["cancel"]:
                job["status"], job["error"] = "error", "đã huỷ"
                return
            job["started"] = True
            vidgen.log = emit
            try:
                fn(job, emit)
                if job["cancel"]:
                    job["status"], job["error"] = "error", "đã dừng theo yêu cầu"
                    emit("■ Đã dừng theo yêu cầu")
                else:
                    job["status"], job["progress"] = "done", 1.0
            except Exception as e:  # noqa: BLE001
                job["status"], job["error"] = "error", ("đã dừng theo yêu cầu" if job["cancel"] else str(e))
                emit("■ Đã dừng theo yêu cầu" if job["cancel"] else traceback.format_exc())
            finally:
                vidgen.log = print

    threading.Thread(target=runner, daemon=True).start()
    return job


@app.get("/api/status")
def status():
    running = [{"id": j["id"], "kind": j["kind"], "waiting": not j.get("started")}
               for j in JOBS.values() if j["status"] == "running"]
    return {"busy": bool(running), "running": running}


@app.post("/api/jobs/{jid}/cancel")
def cancel_job(jid: str):
    """Stop a job: a waiting one at once; a running one at its next check (AI image waits check every few seconds)."""
    j = JOBS.get(jid)
    if not j:
        raise HTTPException(404, "no such job")
    j["cancel"] = True
    if not j.get("started") and j["status"] == "running":
        j["status"], j["error"] = "error", "đã huỷ"
    return {"ok": True, "started": j.get("started")}


@app.get("/api/jobs/{jid}")
def job_status(jid: str, since: int = 0):
    j = JOBS.get(jid) or HTTPException(404)
    if isinstance(j, HTTPException):
        raise j
    return {**j, "logs": j["logs"][since:], "log_count": len(j["logs"])}


# ----------------------------------------------------------------- settings / sources
@app.get("/api/settings")
def get_settings():
    k = keys()
    return {"keys": {n: ("•••" + k[n][-4:] if k.get(n) and "KEY" in n else k.get(n, "")) for n in sources.KEY_NAMES},
            "sources": sources.available(k)}


@app.put("/api/settings")
def put_settings(data: dict = Body(...)):
    k = keys()
    for n, v in data.items():
        if n in sources.KEY_NAMES and not str(v).startswith("•••"):
            if v:
                k[n] = v.strip()
            else:
                k.pop(n, None)
    write_json(SETTINGS, k)
    return get_settings()


# ----------------------------------------------------------------- projects
@app.get("/api/projects")
def list_projects():
    PROJECTS.mkdir(exist_ok=True)
    names = {d.name for r in ROOTS for d in r.iterdir()
             if d.is_dir() and d.name not in ("vidgen", "projects") and ((d / "texts").exists() or (d / "voices").exists())}
    return sorted(names, key=str.lower)


@app.post("/api/projects")
def create_project(name: str = Body(..., embed=True)):
    p = proj_dir(name.strip())
    for sub in ("texts", "voices", "pics"):
        (p / sub).mkdir(parents=True, exist_ok=True)
    return {"name": p.name}


@app.get("/api/projects/{name}")
def project_state(name: str):
    p = proj_dir(name)
    texts = sorted((p / "texts").glob("*.md")) if (p / "texts").exists() else []
    voices = [f for f in sorted((p / "voices").iterdir()) if f.suffix.lower() in vidgen.AUDIO_EXT] \
        if (p / "voices").exists() else []
    parts, parse_error = [], None
    if texts:
        try:
            for part in vidgen.parse_script(texts[0]):
                v = vidgen.find_voice(p / "voices", part["num"]) if voices else None
                parts.append(dict(num=part["num"], title=part["title"],
                                  words=sum(1 for t in part["tokens"] if t[0] == "w"),
                                  pauses=sum(1 for t in part["tokens"] if t[0] == "p"),
                                  voice=v.name if v else None,
                                  duration=round(vidgen.duration(v), 2) if v else None))
        except Exception as e:  # noqa: BLE001
            parse_error = str(e)
    plan = read_json(p / "output" / "plan.json", None)
    pr, cr = prompts_of(p), credits_of(p)
    if plan:
        for part in plan["parts"]:
            for s in part["scenes"]:
                img = vidgen.find_image(p / "pics", s["id"])
                s["prompt"] = pr["scenes"].get(s["id"], "")
                s["query"] = pr["queries"].get(s["id"]) or sources.auto_query(s["prompt"] or s["text"])
                s["image"] = f"/files/{name}/pics/{img.name}?v={int(img.stat().st_mtime)}" if img else None
                s["credit"] = cr.get(s["id"]) if img else None
                s["shots"] = []
                slots = slots_of(pr, s["id"])
                ft = pr.get("shot_times", {}).get(s["id"])
                ft = ft if ft and len(ft) == len(slots) else [j / len(slots) for j in range(len(slots))]
                for j, slot in enumerate(slots):
                    info = (dict(
                        text=pr.get("shot_text", {}).get(slot, ""), query=pr.get("shot_query", {}).get(slot, ""),
                        t0=round(s["start"] + ft[j] * (s["end"] - s["start"]), 2),
                        t1=round(s["start"] + (ft[j + 1] if j + 1 < len(ft) else 1) * (s["end"] - s["start"]), 2)))
                    im = vidgen.find_image(p / "pics", slot)
                    s["shots"].append(dict(id=slot, prompt=pr["scenes"].get(slot, "") if slot != s["id"] else s["prompt"],
                                           image=f"/files/{name}/pics/{im.name}?v={int(im.stat().st_mtime)}" if im else None,
                                           credit=cr.get(slot) if im else None,
                                           clip=(lambda c: f"/files/{name}/pics/{c.name}?v={int(c.stat().st_mtime)}" if c else None)(vidgen.find_clip(p / "pics", slot)),
                                           framing=pr.get("framing", {}).get(slot),
                                           auto=vidgen.default_framing(im, 1920, 1080) if im else None, **info))
    video = p / "output" / "video.mp4"
    return dict(name=name, texts=[t.name for t in texts], voices=[v.name for v in voices], parts=parts,
                parse_error=parse_error, plan=plan, style=pr["style"], aspect=pr.get("aspect", "16:9"),
                chapters=get_chapters(name, timing=False) if plan else None,
                video=f"/files/{name}/output/video.mp4?v={int(video.stat().st_mtime)}" if video.exists() else None,
                agent_videos=[dict(agent=a, label=agents.AGENTS[a] + (" (bản sửa)" if t == "improve" else ""),
                                   path=agents.outputs(a, t)["video"], notes=agents.outputs(a, t)["notes"],
                                   video=f"/files/{name}/{agents.outputs(a, t)['video']}?v={int(f.stat().st_mtime)}")
                              for a in agents.AGENTS for t in ("edit", "improve")
                              for f in [p / agents.outputs(a, t)["video"]] if f.exists()],
                render_opts=read_json(p / "render.json", {}))


@app.put("/api/projects/{name}/render_opts")
def save_render_opts(name: str, body: dict = Body(...)):
    """Render tab settings (music, volume, playlist, Ken Burns…) saved WITH the project (render.json),
    so they travel with the project folder instead of living only in one browser."""
    p = proj_dir(name)
    cur = read_json(p / "render.json", {})
    cur.update({k: str(v) for k, v in body.items() if k.startswith("o_") and len(k) < 40 and len(str(v)) < 4000})
    write_json(p / "render.json", cur)
    return cur


@app.post("/api/projects/{name}/upload")
async def upload(name: str, kind: str = Form(...), files: list[UploadFile] = File(...)):
    p = proj_dir(name)
    dest = p / ("texts" if kind == "text" else "voices")
    dest.mkdir(parents=True, exist_ok=True)
    if kind == "text":  # one script per project
        for old in dest.glob("*.md"):
            old.replace(old.with_suffix(".md.bak"))
    saved = []
    for f in files:
        fn = Path(f.filename).name
        if kind == "text" and not fn.endswith(".md"):
            fn = Path(fn).stem + ".md"
        (dest / fn).write_bytes(await f.read())
        saved.append(fn)
    return {"saved": saved}


@app.post("/api/projects/{name}/script")
def paste_script(name: str, text: str = Body(..., embed=True)):
    p = proj_dir(name)
    (p / "texts").mkdir(parents=True, exist_ok=True)
    f = p / "texts" / "script.md"
    unchanged = False
    for old in (p / "texts").glob("*.md"):
        if old.name == "script.md" and old.read_text(encoding="utf-8") == text:
            unchanged = True
            break
        old.replace(old.with_suffix(".md.bak"))  # replace(): overwrites an older .bak (rename() fails on Windows)
    if not unchanged:
        f.write_text(text, encoding="utf-8")
    return {"ok": True, "unchanged": unchanged, **script_summary(f)}


def script_summary(f: Path):
    """Parts / words / minutes of a script, or the reason it can't be read (no '## Part NN.' headings)."""
    try:
        parts = vidgen.parse_script(f)
    except Exception:  # noqa: BLE001
        return {"parts": 0, "words": 0, "minutes": 0, "format_error": "Không thấy tiêu đề '## Part 01. …' — app không đọc được kịch bản này"}
    return {**studio.estimate(f.parent.parent, parts), "format_error": None}


@app.post("/api/projects/{name}/plan")
def run_plan(name: str, opts: dict = Body(default={})):
    p = proj_dir(name)
    args = SimpleNamespace(**{**PLAN_DEFAULTS, **{k: v for k, v in opts.items() if k in PLAN_DEFAULTS}})
    return start_job("plan", lambda job, emit: vidgen.cmd_plan(p, args))


@app.post("/api/projects/{name}/scene/{slot}/clip")
def make_clip(name: str, slot: str, body: dict = Body(default={})):
    """Flow (Veo) turns the shot's picture into an 8 s moving clip -> pics/<slot>.mp4, used by the render. 5 credits."""
    p = proj_dir(name)
    if not vidgen.find_image(p / "pics", slot):
        raise HTTPException(400, "ô này chưa có ảnh")
    motion = str(body.get("motion") or "").strip() or flow_images.shot_motion(p, slot)

    def work(job, emit):
        emit(f"{slot}: Flow (Veo) làm clip 8s từ ảnh — {motion or 'camera đẩy chậm, chuyển động nhẹ'}")
        flow_images.make_clip(p, slot, motion, {**keys(), "_CANCEL": lambda: job["cancel"]}, emit,
                              prompts_of(p).get("aspect") or "16:9")
        emit(f"{slot}: ✓ clip đã lưu, render sẽ dùng clip thay ảnh tĩnh")

    return start_job("generate", work, key=f"clip:{name}:{slot}", heavy=False)


@app.post("/api/projects/{name}/clips")
def make_clips(name: str, body: dict = Body(default={})):
    """Clips for several shots in a row (opts.slots, or opts.which="part_starts": the first shot of every part)."""
    p = proj_dir(name)
    state = project_state(name)
    if not state.get("plan"):
        raise HTTPException(400, "chưa phân cảnh")
    slots = [str(x) for x in body.get("slots") or []]
    if body.get("which") == "part_starts":
        slots = [part["scenes"][0]["shots"][0]["id"] for part in state["plan"]["parts"] if part["scenes"]]
    if body.get("part"):  # every shot of one part (the per-part clip button)
        slots = [sh["id"] for part in state["plan"]["parts"] if part["num"] == int(body["part"])
                 for sc in part["scenes"] for sh in sc["shots"]]
    slots = [x for x in slots if vidgen.find_image(p / "pics", x) and (body.get("redo") or not vidgen.find_clip(p / "pics", x))]
    if not slots:
        raise HTTPException(400, "không có ô nào cần làm clip (chưa có ảnh, hoặc đã có clip)")
    motion = str(body.get("motion") or "").strip()

    def work(job, emit):
        emit(f"Flow (Veo) làm {len(slots)} clip, ~{5 * len(slots)} credit, nghỉ 40–80s giữa các clip: {', '.join(slots)}")
        k = {**keys(), "_CANCEL": lambda: job["cancel"]}
        for i, slot in enumerate(slots):
            if job["cancel"]:
                break
            m = motion or flow_images.shot_motion(p, slot)  # one motion for all, else each shot's own
            emit(f"{slot} ({i + 1}/{len(slots)}): {m or 'camera đẩy chậm, chuyển động nhẹ'}")
            flow_images.make_clip(p, slot, m, k, emit, prompts_of(p).get("aspect") or "16:9")
            emit(f"{slot}: ✓")
            job["progress"] = (i + 1) / len(slots)

    return start_job("generate", work, key=f"clips:{name}", heavy=False)


@app.post("/api/projects/{name}/flow/open")
def open_flow(name: str):
    """Bring the Flow window (the Edge profile the app drives) to the front, on this project's Flow project."""
    p = proj_dir(name)
    try:
        return flow_images.open_flow(p, keys())
    except flow_images.FlowStop as e:
        raise HTTPException(400, str(e))


@app.delete("/api/projects/{name}/scene/{slot}/clip")
def delete_clip(name: str, slot: str):
    p = proj_dir(name)
    c = vidgen.find_clip(p / "pics", slot)
    if c:
        c.rename(c.with_name(f"{c.stem}.{int(time.time())}.bak{c.suffix}"))
    return {"ok": True}


@app.get("/api/image_styles")
def image_styles():
    return [dict(id=k, label=v[0], style=v[1]) for k, v in flow_images.STYLES.items()]


def anchor_info(name, p):
    f = flow_images.anchor_path(p)
    return {"exists": f.exists(),
            "url": f"/files/{name}/output/style_anchor.jpg?v={int(f.stat().st_mtime)}" if f.exists() else None}


@app.get("/api/projects/{name}/style_anchor")
def style_anchor(name: str):
    return anchor_info(name, proj_dir(name))


@app.post("/api/projects/{name}/style_anchor/generate")
def style_anchor_generate(name: str, body: dict = Body(default={})):
    """Flow makes one picture in the project's style; every later Flow picture uses it as the look reference."""
    p = proj_dir(name)
    pr = prompts_of(p)
    subject = str(body.get("subject") or "").strip() or next(iter(pr.get("scenes", {}).values()), "") or p.name

    def work(job, emit):
        emit(f"Flow tạo ảnh mẫu style: {subject[:200]}")
        flow_images.make_anchor(p, pr["style"], subject, {**keys(), "_CANCEL": lambda: job["cancel"]}, emit,
                                pr.get("aspect") or "16:9")
        job["result"] = anchor_info(name, p)
        emit("✓ xong — mọi ảnh Flow sau sẽ theo ảnh mẫu này")

    return start_job("generate", work, key=f"anchor:{name}")


@app.post("/api/projects/{name}/style_anchor/upload")
async def style_anchor_upload(name: str, file: UploadFile = File(...)):
    """Your own picture as the style reference (a poster, a frame from a film...)."""
    p = proj_dir(name)
    from PIL import Image
    import io
    dest = flow_images.anchor_path(p)
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        Image.open(io.BytesIO(await file.read())).convert("RGB").save(dest, quality=92)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"không đọc được ảnh: {e}")
    return anchor_info(name, p)


@app.delete("/api/projects/{name}/style_anchor")
def style_anchor_delete(name: str):
    p = proj_dir(name)
    f = flow_images.anchor_path(p)
    if f.exists():
        f.rename(f.with_name(f"style_anchor.{int(time.time())}.bak.jpg"))
    return anchor_info(name, p)


@app.put("/api/projects/{name}/style")
def put_style(name: str, style: str = Body(..., embed=True)):
    p = proj_dir(name)
    d = prompts_of(p)
    d["style"] = style
    write_json(p / "prompts.json", d)
    return {"ok": True}


@app.put("/api/projects/{name}/scene/{sid}")
def put_scene(name: str, sid: str, data: dict = Body(...)):
    p = proj_dir(name)
    d = prompts_of(p)
    if "prompt" in data:
        d["scenes"][sid] = data["prompt"]
    if "query" in data:
        d["queries"][sid] = data["query"]
    write_json(p / "prompts.json", d)
    return {"ok": True}


@app.put("/api/projects/{name}/scene/{sid}/shots")
def set_shots(name: str, sid: str, n: int = Body(..., embed=True)):
    p = proj_dir(name)
    d = prompts_of(p)
    d.setdefault("shots", {})[sid] = max(1, min(8, int(n)))
    d.setdefault("shot_times", {}).pop(sid, None)
    write_json(p / "prompts.json", d)
    return {"ok": True, "n": d["shots"][sid]}


@app.put("/api/projects/{name}/scene/{sid}/framing")
def set_framing(name: str, sid: str, fr: dict = Body(...)):
    """fit: cover (fx, fy = crop position 0..1) | contain (blurred background) | scroll (dir: fwd/back);
    effect: optional Ken Burns override. Empty body = back to automatic."""
    p = proj_dir(name)
    d = prompts_of(p)
    clean = {k: fr[k] for k in ("fit", "fx", "fy", "effect", "dir") if fr.get(k) not in (None, "")}
    if clean.get("fit") not in (None, "cover", "contain", "scroll"):
        raise HTTPException(400, "fit must be cover, contain or scroll")
    if clean.get("effect") and clean["effect"] not in vidgen.EFFECTS + ["static"]:
        raise HTTPException(400, "unknown effect")
    if clean:
        d.setdefault("framing", {})[sid] = clean
    else:
        d.setdefault("framing", {}).pop(sid, None)
    write_json(p / "prompts.json", d)
    return {"ok": True, "framing": clean or None}


def _shot_times(d, sid, n):
    """Start fractions (0..1) of the n image slots of a scene; equal split when none are stored."""
    ft = d.get("shot_times", {}).get(sid)
    return list(ft) if ft and len(ft) == n else [j / n for j in range(n)]


def _move_slot(p, d, c, src, dst):
    """Move everything of image slot src to dst (image file, credit, prompt, framing, idea text, query)."""
    pics = p / "pics"
    for ext in vidgen.IMG_EXT:
        (pics / f"{dst}{ext}").unlink(missing_ok=True)
    img = vidgen.find_image(pics, src)
    if img:
        img.rename(pics / f"{dst}{img.suffix}")
    if src in c:
        c[dst] = c.pop(src)
    else:
        c.pop(dst, None)
    for key in ("scenes", "framing", "shot_text", "shot_query"):
        m = d.setdefault(key, {})
        if key == "scenes" and base_sid(src) == src:  # slot 1's prompt is the scene prompt: copy, keep
            if src in m:
                m[dst] = m[src]
            continue
        if src in m:
            m[dst] = m.pop(src)
        else:
            m.pop(dst, None)


@app.delete("/api/projects/{name}/scene/{sid}/shot/{k}")
def remove_shot(name: str, sid: str, k: int):
    """Remove image slot k and shift the following slots down. Its time and narration go to the neighbour,
    so the other images keep their timing (🧩 Chia ý)."""
    p = proj_dir(name)
    d, c = prompts_of(p), credits_of(p)
    n = max(1, int(d.get("shots", {}).get(sid, 1)))
    if n == 1:
        raise HTTPException(400, "cảnh phải có ít nhất 1 ảnh")
    ft = _shot_times(d, sid, n)
    texts = d.setdefault("shot_text", {})
    gone_text = texts.get(vidgen.shot_id(sid, k), "")
    nb = vidgen.shot_id(sid, k - 1 if k > 1 else 2)  # neighbour that takes over the time
    if gone_text and texts.get(nb) and gone_text != texts[nb]:
        texts[nb] = f"{texts[nb]} {gone_text}" if k > 1 else f"{gone_text} {texts[nb]}"
    pics = p / "pics"
    for ext in vidgen.IMG_EXT:
        (pics / f"{vidgen.shot_id(sid, k)}{ext}").unlink(missing_ok=True)
    c.pop(vidgen.shot_id(sid, k), None)
    for key in ("framing", "shot_text", "shot_query"):
        d.setdefault(key, {}).pop(vidgen.shot_id(sid, k), None)
    if k > 1:
        d["scenes"].pop(vidgen.shot_id(sid, k), None)
    for j in range(k + 1, n + 1):
        _move_slot(p, d, c, vidgen.shot_id(sid, j), vidgen.shot_id(sid, j - 1))
    ft.pop(k - 1)
    ft[0] = 0.0
    d["shots"][sid] = n - 1
    d.setdefault("shot_times", {})[sid] = ft
    write_json(p / "prompts.json", d)
    write_json(pics / "credits.json", c)
    return {"ok": True}


def _word_fracs(p, part, scene, idxs, total):
    """Scene fractions (0..1) where word index i starts: by word position, snapped to a real pause in the voice."""
    start, end = scene["start"], scene["end"]
    dur = max(end - start, 0.1)
    vp = p / "voices" / part["voice"]
    sil = vidgen.silences(vp) if vp.exists() else []
    mids = [(a + b) / 2 for a, b in sil if start < (a + b) / 2 < end]
    out = []
    for i in idxs:
        if i <= 0:
            out.append(0.0)
            continue
        if i >= total:
            out.append(1.0)
            continue
        t = start + dur * i / total
        near = min(mids, key=lambda m: abs(m - t), default=None)
        if near is not None and abs(near - t) < 1.0:
            t = near
        out.append(round((t - start) / dur, 4))
    return out


@app.post("/api/projects/{name}/scene/{sid}/select")
def select_words(name: str, sid: str, body: dict = Body(...)):
    """The user highlighted words w0..w1 (end exclusive) of the scene's narration -> that passage gets its OWN image
    slot, timed to when those words are read. Images around it are trimmed (an image that spans the whole passage
    shows before and after it); images fully inside the passage are removed (kept in pics/_removed).
    Every slot's highlighted text is rebuilt from the new cuts."""
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    base = base_sid(sid)
    try:
        part, scene, _, _ = studio.scene_context(plan, base)
    except (KeyError, TypeError):
        raise HTTPException(404, "scene not found")
    words = scene["text"].split()
    total = len(words)
    w0, w1 = max(0, int(body.get("w0", 0))), min(total, int(body.get("w1", 0)))
    if w1 - w0 < 1:
        raise HTTPException(400, "hãy bôi đen ít nhất 1 từ")
    d, c = prompts_of(p), credits_of(p)
    n = max(1, int(d.get("shots", {}).get(base, 1)))
    slots = [vidgen.shot_id(base, j) for j in range(1, n + 1)]
    ft = _shot_times(d, base, n)
    # old slots as word ranges
    counts = [len(d.get("shot_text", {}).get(sl, "").split()) for sl in slots]
    if all(counts) and sum(counts) == total:  # exact word split from 🧩 Chia ý / earlier selections
        wb = [0]
        for k in counts:
            wb.append(wb[-1] + k)
    else:
        wb = [0] + [min(total, max(0, round(f * total))) for f in ft[1:]] + [total]
    old = [(wb[j], wb[j + 1], slots[j]) for j in range(n)]
    new, removed, used = [], [], set()
    for ws, we, sl in old:
        if ws < w0 and we > ws:
            new.append([ws, min(we, w0), sl, sl in used])
            used.add(sl)
        if we > w1:
            new.append([max(ws, w1), we, sl, sl in used])
            used.add(sl)
        if ws >= w0 and we <= w1 and we > ws:
            removed.append(sl)
    new.append([w0, w1, None, False])
    new = sorted((x for x in new if x[1] > x[0]), key=lambda x: x[0])
    if len(new) > 8:
        raise HTTPException(400, "tối đa 8 ảnh mỗi cảnh — bỏ bớt ảnh trước")
    pics = p / "pics"
    trash = pics / "_removed"
    keys_ = ("scenes", "framing", "shot_query")
    snap = {sl: {k: d.setdefault(k, {}).get(sl) for k in keys_} for sl in slots}
    snap_c = {sl: c.get(sl) for sl in slots}
    # 1) park every old image under a temp name (so renames never collide)
    tmp = {}
    for sl in slots:
        img = vidgen.find_image(pics, sl)
        if img:
            t = pics / f"_tmp_{sl}{img.suffix}"
            img.rename(t)
            tmp[sl] = t
    for sl in removed:
        if sl in tmp and sl not in used:
            trash.mkdir(exist_ok=True)
            tmp[sl].rename(trash / f"{sl}_{time.strftime('%H%M%S')}{tmp[sl].suffix}")
            tmp.pop(sl)
    # 2) clear old entries
    for sl in slots:
        c.pop(sl, None)
        for k in keys_ + ("shot_text",):
            if not (k == "scenes" and sl == base):
                d[k].pop(sl, None)
    # 3) build the new slots
    import shutil
    new_slot = None
    for j, (ws, we, src, is_copy) in enumerate(new, 1):
        dst = vidgen.shot_id(base, j)
        d["shot_text"][dst] = " ".join(words[ws:we])
        if src is None:
            new_slot = j
            q = next((snap[sl]["shot_query"] for a, b, sl in old if a <= w0 < b and snap[sl]["shot_query"]), None)
            if q:
                d["shot_query"][dst] = q
            if dst != base:
                d["scenes"].pop(dst, None)
            continue
        for k in keys_:
            v = snap[src][k]
            if k == "scenes" and is_copy and v:
                v += " Different composition and camera angle from the previous shot."
            if v:
                d[k][dst] = v
        if snap_c[src]:
            c[dst] = snap_c[src]
        if src in tmp:
            t = tmp[src]  # copy (not move): a picture that spans the passage is shown before AND after it
            shutil.copyfile(t, pics / f"{dst}{t.suffix}")
    for t in tmp.values():
        t.unlink(missing_ok=True)
    nb = len(new)
    d["shots"][base] = nb
    d.setdefault("shot_times", {})[base] = _word_fracs(p, part, scene, [x[0] for x in new], total)
    d["shot_times"][base][0] = 0.0
    write_json(p / "prompts.json", d)
    write_json(pics / "credits.json", c)
    return {"ok": True, "n": nb, "k": new_slot, "removed": [s for s in removed if s not in used]}


@app.post("/api/projects/{name}/scene/{sid}/shot/{k}/split")
def split_shot(name: str, sid: str, k: int):
    """Add one more image for the SAME narration as slot k: its time is cut in half, the new slot k+1 shares
    its highlighted text and search words; the other images keep their timing."""
    p = proj_dir(name)
    d, c = prompts_of(p), credits_of(p)
    n = max(1, int(d.get("shots", {}).get(sid, 1)))
    if not 1 <= k <= n:
        raise HTTPException(404, "không có ô ảnh này")
    if n >= 8:
        raise HTTPException(400, "tối đa 8 ảnh mỗi cảnh")
    ft = _shot_times(d, sid, n)
    for j in range(n, k, -1):  # make room: k+1.. -> k+2..
        _move_slot(p, d, c, vidgen.shot_id(sid, j), vidgen.shot_id(sid, j + 1))
    src, new = vidgen.shot_id(sid, k), vidgen.shot_id(sid, k + 1)
    for key in ("shot_text", "shot_query"):
        m = d.setdefault(key, {})
        if src in m:
            m[new] = m[src]
    if d["scenes"].get(src):
        d["scenes"][new] = d["scenes"][src] + " Different composition and camera angle from the previous shot."
    end = ft[k] if k < n else 1.0
    ft.insert(k, round((ft[k - 1] + end) / 2, 4))
    d["shots"][sid] = n + 1
    d.setdefault("shot_times", {})[sid] = ft
    write_json(p / "prompts.json", d)
    write_json(p / "pics" / "credits.json", c)
    return {"ok": True, "n": n + 1, "slot": new}


@app.get("/api/search")
def search(source: str, q: str, n: int = 20):
    if source not in sources.SOURCES or sources.SOURCES[source]["kind"] != "search":
        raise HTTPException(400, "unknown search source")
    try:
        return sources.search(source, q, n, keys())
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"{source}: {e}")


@app.post("/api/projects/{name}/scene/{sid}/pick")
def pick(name: str, sid: str, cand: dict = Body(...)):
    p = proj_dir(name)
    try:
        save_image(p, sid, download(cand["url"]), {k: cand.get(k) for k in
                                                   ("source", "title", "author", "license", "page", "url")})
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"download failed: {e}")
    return {"ok": True}


@app.post("/api/projects/{name}/scene/{sid}/generate")
def generate(name: str, sid: str, source: str = Body(..., embed=True), aspect: str = Body(None, embed=True)):
    """AI generation can take minutes (web chats) -> background job."""
    p = proj_dir(name)
    if sources.SOURCES.get(source, {}).get("kind") != "ai":
        raise HTTPException(400, "unknown AI source")
    pr = prompts_of(p)
    aspect = aspect or pr.get("aspect") or "16:9"
    prompt = gen_prompt(pr, sid, p.name)
    if sid != base_sid(sid) and sid not in pr["scenes"]:  # extra slot without its own prompt: vary the framing
        prompt += " Different composition and camera angle from the previous shot."

    def work(job, emit):
        emit(f"{sid}: {source}, khổ {aspect}")
        emit(f"prompt: {prompt}")
        data = sources.generate(source, prompt, {**keys(), "_ASPECT": aspect, "_CANCEL": lambda: job["cancel"], "_PROJECT": p})
        save_image(p, sid, data, {"source": source, "title": "AI generated", "license": "AI generated",
                                  "prompt": prompt})
        emit(f"{sid}: saved")

    return start_job("generate", work, key=f"gen:{name}:{sid}")


@app.get("/api/browser/status")
def browser_status():
    import browser_ai
    k = keys()
    c = browser_ai.cfg(k)
    return {"port": c["port"], "alive": browser_ai.cdp_alive(c["port"]),
            "browser": c["browser_path"] or "auto (Chrome/Edge)",
            "profile": c["user_data_dir"] + (f" › {c['profile']}" if c["profile"] else ""),
            "sites": browser_ai.status(k), "brave": browser_ai.BRAVE if Path(browser_ai.BRAVE).exists() else None}


@app.post("/api/browser/open")
def browser_open(sites: list = Body(None, embed=True)):
    import browser_ai
    try:
        how = browser_ai.open_login_tabs(keys(), sites)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, str(e))
    return {"how": how}


@app.post("/api/projects/{name}/scene/{sid}/upload")
async def upload_scene(name: str, sid: str, file: UploadFile = File(...)):
    save_image(proj_dir(name), sid, await file.read(), {"source": "upload", "title": file.filename})
    return {"ok": True}


@app.delete("/api/projects/{name}/scene/{sid}/image")
def delete_image(name: str, sid: str):
    p = proj_dir(name)
    for ext in vidgen.IMG_EXT:
        (p / "pics" / f"{sid}{ext}").unlink(missing_ok=True)
    c = credits_of(p)
    c.pop(sid, None)
    write_json(p / "pics" / "credits.json", c)
    return {"ok": True}


@app.post("/api/projects/{name}/autofill")
def autofill(name: str, opts: dict = Body(...)):
    """For every scene without an image, try the chosen sources in order; take the first good landscape image."""
    p = proj_dir(name)
    order, overwrite = opts.get("sources", ["wikimedia", "openverse"]), opts.get("overwrite", False)
    # "restyle": redo every image with the current style, skipping ones an AI already made in this style
    # (so a stopped run resumes); replaced images are kept in pics/_old/
    restyle = bool(opts.get("restyle"))

    def work(job, emit):
        state = project_state(name)
        # every image slot of every scene (a scene can have several shots)
        only = {int(x) for x in opts.get("parts") or []}  # e.g. [1]: just part 1 (the per-part Flow button)
        slots = [(s, sh, j) for part in state["plan"]["parts"] if not only or part["num"] in only
                 for s in part["scenes"] for j, sh in enumerate(s["shots"], 1)]
        if not slots:
            emit("Không có ô ảnh nào trong part đã chọn")
            return
        used = {c.get("url") for c in credits_of(p).values()}
        k = keys()
        cache = {}  # (source, query) -> candidates, so extra slots of a scene take the next result
        k["_CANCEL"] = lambda: job["cancel"]
        k["_PROJECT"] = p
        for i, (s, sh, j) in enumerate(slots):
            if job["cancel"]:
                break
            job["progress"] = i / len(slots)
            if sh["image"] and restyle:
                cr = credits_of(p).get(sh["id"], {})
                if cr.get("source") in order and cr.get("style") == state["style"]:
                    continue
            elif sh["image"] and not overwrite:
                continue
            done = False
            for src in order:
                meta = sources.SOURCES[src]
                try:
                    if meta["kind"] == "ai":
                        prompt = flow_images.with_style(sh['prompt'] or s['prompt'], state['style'])
                        if j > 1 and not sh["prompt"]:
                            prompt += " Different composition and camera angle from the previous shot."
                        data = sources.generate(src, prompt, k)
                        if restyle and sh["image"]:
                            old = vidgen.find_image(p / "pics", sh["id"])
                            if old:
                                (p / "pics" / "_old").mkdir(exist_ok=True)
                                shutil.copy2(old, p / "pics" / "_old" / old.name)
                        save_image(p, sh["id"], data, {"source": src, "title": "AI generated",
                                                       "license": "AI generated", "style": state["style"]})
                        emit(f"{sh['id']}: AI image from {src}")
                        done = True
                        break
                    if (src, s["query"]) not in cache:
                        cache[(src, s["query"])] = sources.search(src, s["query"], 20, k)
                    good = [c for c in cache[(src, s["query"])] if c["url"] not in used and c.get("width")
                            and c.get("height") and c["width"] >= 1000 and c["width"] >= c["height"] * 1.15]
                    if not good:
                        continue
                    c = good[0]
                    save_image(p, sh["id"], download(c["url"]), {kk: c.get(kk) for kk in
                                                                 ("source", "title", "author", "license", "page", "url")})
                    used.add(c["url"])
                    emit(f"{sh['id']}: [{src}] {c['title'][:60]}")
                    done = True
                    break
                except flow_images.FlowStop as e:
                    emit(f"{sh['id']}: ■ {e}")
                    raise
                except Exception as e:  # noqa: BLE001
                    emit(f"{sh['id']}: {src} failed: {e}")
            if not done:
                emit(f"{sh['id']}: no image found for '{s['query']}' - edit the query and search manually")

    return start_job("autofill", work, key=f"autofill:{name}")


@app.post("/api/projects/{name}/preview")
def preview(name: str, opts: dict = Body(default={})):
    """Quick low-res render of one part or one scene into output/preview/ (never touches the real parts)."""
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "run plan first")
    scene = opts.get("scene")
    if scene and not re.fullmatch(r"p\d+_s\d+", scene):
        raise HTTPException(400, "bad scene id")
    num = int(opts.get("part") or (int(scene[1:].split("_")[0]) if scene else 0))
    idx = next((k for k, x in enumerate(plan["parts"]) if x["num"] == num), None)
    if idx is None:
        raise HTTPException(400, f"no part {num}")
    keep = {k: v for k, v in opts.items() if k in RENDER_DEFAULTS and k not in ("width", "height", "preset", "crf", "parts", "output")}
    args = SimpleNamespace(**{**RENDER_DEFAULTS, **keep, "width": 854, "height": 480, "fps": 25, "preset": "ultrafast", "crf": 28})
    offset = sum(len(x["scenes"]) for x in plan["parts"][:idx])
    out = p / "output" / "preview"
    out.mkdir(parents=True, exist_ok=True)
    fname = f"preview_{scene or f'p{num:02d}'}.mp4"

    def work(job, emit):
        t = time.time()
        emit(f"Xem thử {'cảnh ' + scene if scene else f'part {num}'} (480p)...")
        vidgen.render_part(p, plan["parts"][idx], p / "pics", out, args, offset, scene=scene, out_name=fname)
        emit(f"xong sau {time.time() - t:.0f}s")
        f = out / fname
        job["result"] = f"/files/{name}/output/preview/{fname}?v={int(f.stat().st_mtime)}"

    return start_job("preview", work, key=f"preview:{name}:{fname}")


@app.post("/api/projects/{name}/timeline")
def timeline(name: str, opts: dict = Body(default={})):
    """What the renderer would do for one part (shots, timings, effects, framing) -> instant browser preview."""
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "run plan first")
    num = int(opts.get("part") or 0)
    idx = next((k for k, x in enumerate(plan["parts"]) if x["num"] == num), None)
    if idx is None:
        raise HTTPException(400, f"no part {num}")
    args = SimpleNamespace(**{**RENDER_DEFAULTS, **{k: v for k, v in opts.items() if k in RENDER_DEFAULTS}})
    part = plan["parts"][idx]
    offset = sum(len(x["scenes"]) for x in plan["parts"][:idx])
    dur, shots = vidgen.part_timeline(p, part, p / "pics", args, offset)
    url = lambda f: f"/files/{name}/pics/{f.name}?v={int(f.stat().st_mtime)}" if f else None
    return {"num": num, "title": part["title"], "duration": dur, "xfade": args.xfade, "zoom": args.zoom,
            "titles": bool(args.titles), "voice": f"/files/{name}/voices/{part['voice']}",
            "shots": [{**{k: sh[k] for k in ("id", "text", "start", "end", "effect", "transition", "framing")},
                       "image": url(sh["image"])} for sh in shots]}


MUSIC_UPLOADS = "My uploads"  # group (sub-folder) that ⬆ uploads go to


def music_file(rel: str) -> Path:
    """'Group/track.mp3' (or a bare 'track.mp3' from older settings) -> the file inside music/. 404 if missing."""
    rel = (rel or "").replace("\\", "/").strip("/")
    f = (MUSIC_DIR / rel).resolve()
    if MUSIC_DIR.resolve() not in f.parents or not f.is_file():
        hits = sorted(MUSIC_DIR.rglob(Path(rel).name)) if rel else []  # old bare name: find it in any group
        if not hits:
            raise HTTPException(404, f"không thấy file nhạc {rel} trong {MUSIC_DIR}")
        f = hits[0]
    return f


@app.get("/api/music")
def list_music():
    """Tracks grouped by sub-folder of music/ (one level): music/Classical/x.mp3 -> group 'Classical'."""
    MUSIC_DIR.mkdir(exist_ok=True)
    fs = sorted((f for f in MUSIC_DIR.rglob("*") if f.is_file() and f.suffix.lower() in vidgen.AUDIO_EXT
                 and len(f.relative_to(MUSIC_DIR).parts) <= 2),
                key=lambda f: (len(f.relative_to(MUSIC_DIR).parts) == 1, str(f.relative_to(MUSIC_DIR)).lower()))
    tracks = []
    for f in fs:
        rel = f.relative_to(MUSIC_DIR).as_posix()
        tracks.append({"id": rel, "name": f.stem, "group": f.parent.name if f.parent != MUSIC_DIR else "",
                       "secs": round(vidgen.duration(f)), "url": "/api/music/" + rel})
    return {"dir": str(MUSIC_DIR), "tracks": tracks}


@app.get("/api/music/{fname:path}")
def get_music(fname: str):
    return FileResponse(music_file(fname))


@app.get("/api/projects/{name}/music_test")
def music_test(name: str, music: str, db: float = -18.0, part: int = 1, secs: float = 30.0):
    """30s of the real narration + the music at this volume, mixed exactly like the final render."""
    p = proj_dir(name)
    f = music_file(music)
    plan = read_json(p / "output" / "plan.json", None)
    parts = (plan or {}).get("parts") or []
    pt = next((x for x in parts if x.get("num") == part), parts[0] if parts else None)
    vp = p / "voices" / pt["voice"] if pt else None
    out = p / "output" / "_music_test.mp3"
    out.parent.mkdir(exist_ok=True)
    db = max(-40.0, min(0.0, db))
    if vp and vp.exists():
        D = min(secs, vidgen.duration(vp))
        gain = vidgen.music_gain(vp, f, db)
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-t", f"{D:.2f}", "-i", str(vp),
               "-stream_loop", "-1", "-i", str(f), "-filter_complex", vidgen.music_chain(gain, D),
               "-map", "[a]", "-t", f"{D:.2f}", "-b:a", "160k", str(out)]
    else:  # no voice yet: music alone at that level
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-t", f"{secs:.0f}", "-i", str(f),
               "-af", f"volume={-16 + db - vidgen.mean_db(f):.1f}dB", "-b:a", "160k", str(out)]
    r = vidgen.run(cmd)
    if r.returncode:
        raise HTTPException(500, r.stderr[-800:])
    return FileResponse(out, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/music")
async def upload_music(file: UploadFile = File(...)):
    name = Path(file.filename or "").name
    if Path(name).suffix.lower() not in vidgen.AUDIO_EXT:
        raise HTTPException(400, "chỉ nhận " + ", ".join(sorted(vidgen.AUDIO_EXT)))
    up = MUSIC_DIR / MUSIC_UPLOADS
    up.mkdir(parents=True, exist_ok=True)
    (up / name).write_bytes(await file.read())
    return {**list_music(), "id": f"{MUSIC_UPLOADS}/{name}"}


@app.get("/api/agents")
def agents_status():
    k = keys()
    return {"agents": agents.status(k), "tasks": agents.TASKS,
            "defaults": {t: agents.default_agent(k, t) for t in agents.TASKS}}


@app.post("/api/agents/defaults")
def agents_set_defaults(body: dict = Body(...)):
    """{"voice": "antigravity", "edit": "codex"}: which agent each 🤖 button uses (saved for this computer)."""
    k = keys()
    for t, a in body.items():
        if t in agents.TASKS and a in agents.AGENTS:
            k[agents.DEFAULT_KEY[t]] = a
    write_json(SETTINGS, k)
    return agents_status()


@app.post("/api/agents/{agent}/path")
def agents_set_path(agent: str, body: dict = Body(default={})):
    """pick=true: open the Windows file dialog on this computer; path="": forget the saved path (auto-detect again)."""
    if agent not in agents.PATH_KEY:
        raise HTTPException(400, "unknown agent")
    path = agents.pick_exe(f"Chọn file chạy {agents.AGENTS[agent]}") if body.get("pick") else (body.get("path") or "")
    k = keys()
    if body.get("pick") and not path:
        return agents_status()  # dialog cancelled
    if path and not Path(path).is_file():
        raise HTTPException(400, "không thấy file: " + path)
    if path:
        k[agents.PATH_KEY[agent]] = path
    else:
        k.pop(agents.PATH_KEY[agent], None)
    write_json(SETTINGS, k)
    return agents_status()


@app.post("/api/agents/{agent}/{action}")
def agents_action(agent: str, action: str):
    k = keys()
    if agent == "codex" and action in ("test", "login"):
        fn = agents.test_codex if action == "test" else agents.login_codex
        return start_job("agent", lambda job, emit: fn(k, emit), key=f"agent:codex:{action}", heavy=False)
    if agent == "claude" and action == "test":
        return start_job("agent", lambda job, emit: agents.test_claude(k, emit), key="agent:claude:test", heavy=False)
    if agent == "antigravity" and action == "test":
        exe = agents.find_antigravity(k)
        if not exe:
            raise HTTPException(400, "Không tìm thấy Antigravity")
        import subprocess
        subprocess.Popen([exe], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        return {"opened": True}
    raise HTTPException(400, "unknown action")


@app.get("/api/projects/{name}/chapters")
def get_chapters(name: str, timing: bool = True):
    """The story chapters (output/chapters.json) and whether their cards/intros are built and current.
    timing: also each chapter's start in the final video (reads every rendered part's length)."""
    p = proj_dir(name)
    try:
        data = chapters.load(p)
    except ValueError as e:
        return {"chapters": [], "built": False, "errors": [f"chapters.json lỗi JSON: {e}"]}
    if not data:
        return {"chapters": [], "built": False, "errors": []}
    b = chapters.built(p)
    rows, _ = chapters.starts(p, gap=RENDER_DEFAULTS["gap"]) if b and timing else ([], False)
    at = {c["num"]: t for c, t in rows}
    mode = chapters.voice_on(p)  # True spoken intro, False silent card, None no cards
    out = []
    for i, ch in enumerate(data.get("chapters") or [], 1):
        bc = (b or {}).get("chapters", [None] * i)[i - 1] if b else None
        v = int((p / bc["card"]).stat().st_mtime) if bc else 0
        out.append({"num": i, "title": ch.get("title", ""), "parts": ch.get("parts", []), "intro": ch.get("intro", ""),
                    "why": ch.get("why", ""), "card": f"/files/{name}/{bc['card']}?v={v}" if bc else "",
                    "voice": f"/files/{name}/{bc['voice']}?v={v}" if bc else "", "secs": chapters.secs_of(bc, mode is not False) if bc else 0,
                    "time": ts(at[i]) if i in at else ""})
    op, bo = data.get("opening"), (b or {}).get("opening")
    opening = None
    if op:  # hook parts first, then the video's main title card (silent), then the first chapter
        opening = {"title": op.get("title", ""), "subtitle": op.get("subtitle", ""), "parts": op.get("parts", []),
                   "card": f"/files/{name}/{bo['card']}?v={int((p / bo['card']).stat().st_mtime)}" if bo else "",
                   "secs": chapters.MAIN, "time": "0:00", "title_at": "start" if chapters.title_first(op) else "after"}
    return {"chapters": out, "opening": opening, "built": bool(b), "errors": chapters.check(p, data),
            "mode": {True: "voice", False: "silent", None: "off"}[mode]}


@app.get("/api/projects/{name}/sound")
def get_sound(name: str):
    """The agent's sound plan (output/sound.json): music per chapter, effects per part, and whether it is ready."""
    p = proj_dir(name)
    try:
        data = sound.load(p)
    except ValueError as e:
        return {"music": [], "parts": [], "built": False, "errors": [f"sound.json lỗi JSON: {e}"]}
    if not data:
        return {"music": [], "parts": [], "built": False, "errors": []}
    b = chapters.built(p) or {"chapters": []}
    titles = {c["num"]: c["title"] for c in b["chapters"]}
    music = [{"chapter": m.get("chapter"), "title": "Mở đầu" if m.get("chapter") == "opening" else titles.get(m.get("chapter"), "?"),
              "track": m.get("track", ""), "db": m.get("db", sound.DEFAULT_DB["music"])}
             for m in sorted(data.get("music") or [], key=lambda m: -1 if m.get("chapter") == "opening" else m.get("chapter") or 0)]
    per = {}
    for s in data.get("sfx") or []:
        per.setdefault(s.get("part"), []).append({"at": s.get("at"), "kind": s.get("kind"), "dur": s.get("dur"),
                                                  "db": s.get("db"), "why": s.get("why", ""),
                                                  "file": s.get("file", ""), "url": f"/files/{name}/{s.get('file', '')}"})
    parts = [{"num": n, "sfx": sorted(v, key=lambda x: x["at"] or 0)} for n, v in sorted(per.items(), key=lambda kv: kv[0] or 0)]
    pv = {int(f.stem[9:]): f"/files/{name}/output/sound/{f.name}?v={int(f.stat().st_mtime)}"
          for f in sound.out_dir(p).glob("preview_p*.m4a")}
    for x in parts:
        x["preview"] = pv.get(x["num"], "")
    return {"music": music, "parts": parts, "cards": data.get("cards"), "credits": data.get("credits") or [],
            "built": bool(sound.built(p)), "errors": sound.check(p, data)}


@app.post("/api/projects/{name}/sound/build")
def build_sound(name: str):
    p = proj_dir(name)

    def work(job, emit):
        sound.build(p, emit)

    return start_job("sound", work, key=f"sound:{name}")


@app.post("/api/projects/{name}/sound/preview")
def preview_sound(name: str, body: dict = Body(...)):
    """One part with its chapter's music + its effects -> output/sound/preview_pNN.m4a, to listen to."""
    p = proj_dir(name)
    num = int(body.get("part") or 0)

    def work(job, emit):
        f = sound.preview(p, num, emit)
        job["result"] = f"/files/{name}/output/sound/{f.name}?v={int(f.stat().st_mtime)}"

    return start_job("sound", work, key=f"sound:{name}:{num}", heavy=False)


@app.post("/api/projects/{name}/chapters/build")
def build_chapters(name: str):
    """Rebuild the title cards and intro voices from output/chapters.json (after editing it by hand)."""
    p = proj_dir(name)

    def work(job, emit):
        chapters.build(p, emit)

    return start_job("chapters", work, key=f"chapters:{name}")


@app.post("/api/projects/{name}/agent/{task}")
def run_agent(name: str, task: str, body: dict = Body(default={})):
    """Hand the project to an AI agent for one task (voice | edit | improve). Codex runs headless as a job; Antigravity is
    opened on the folder and the user pastes the returned sentence into its agent panel."""
    if task not in agents.TASKS:
        raise HTTPException(400, "task must be " + "/".join(agents.TASKS))
    k = keys()
    agent = body.get("agent") or agents.default_agent(k, task)
    if agent not in agents.AGENTS:
        raise HTTPException(400, "agent must be " + "/".join(agents.AGENTS))
    p = proj_dir(name)
    if not (p / "output" / "plan.json").exists():
        raise HTTPException(400, "chưa có giọng đọc / plan — tạo giọng đọc trước")
    music = HERE / "music"
    ro = read_json(p / "render.json", {})
    full = None  # the improve task sends its whole prompt; the others send "read <brief file>"
    if task == "improve":
        source = body.get("source") or "output/video.mp4"
        if source not in improve_sources(p):
            raise HTTPException(400, "chưa có video này — render trước")
        direction = (body.get("direction") or "").strip()
        if not direction:
            raise HTTPException(400, "chưa có chỉ đạo dựng — bấm 📝 Soạn chỉ đạo trước (hoặc tự viết vào ô)")
        (p / "output" / "improve_direction.md").write_text(direction, encoding="utf-8")
        plan = read_json(p / "output" / "plan.json", {})
        full = agents.handoff(p, agent, music, ro, source, direction, timeline_rows(p, plan, ro))
        brief = p / agents.BRIEF["improve"]
        brief.write_text(full, encoding="utf-8")
        (p / agents.outputs(agent, "improve")["work"]).mkdir(exist_ok=True)
    elif task == "edit":
        brief = agents.write_brief(p, agent, music, ro)
    elif task == "chapters":
        brief = agents.write_chapter_brief(p, agent)
    elif task == "sound":
        if not chapters.built(p):
            raise HTTPException(400, "chia chapter trước (📚 Chapter) — nhạc nền đi theo chapter")
        brief = agents.write_sound_brief(p, agent)
    else:
        brief = agents.write_voice_brief(p, agent)
    if body.get("prompt_only") or agent not in agents.HEADLESS:  # the prompt to paste into the agent by hand
        opened = False
        if agent == "antigravity" and not body.get("prompt_only"):
            try:
                agents.open_antigravity(p, k)
                opened = True
            except RuntimeError as e:
                raise HTTPException(400, str(e))
        return {"opened": opened, "prompt_only": not opened, "agent": agent, "brief": brief.name,
                "folder": str(p.resolve()), "ask": agents.prompt(task, p), "full": full}

    def work(job, emit):
        emit(f"✓ Đã viết {brief.name}")
        if task == "chapters":  # the agent must build again: an old built.json can't count as its result
            (chapters.out_dir(p) / "built.json").unlink(missing_ok=True)
        if task == "sound":
            (sound.out_dir(p) / "built.json").unlink(missing_ok=True)
        agents.run_agent(agent, p, music, emit, job, k, task, text=full)

    return start_job("agent", work, key=f"agent:{task}:{name}", heavy=False)


# ----------------------------------------------------------------- 📱 Shorts
def short_dir(p: Path, sid: str):
    sd = shorts.shorts_dir(p) / Path(sid).name
    if not (sd / "short.json").exists():
        raise HTTPException(404, "không có short này")
    return sd


@app.get("/api/projects/{name}/shorts")
def get_shorts(name: str):
    p = proj_dir(name)
    ideas = read_json(shorts.shorts_dir(p) / "ideas.json", {})
    return {"styles": [{"id": k, "label": v["label"], "desc": v["desc"], "needs": v.get("needs")}
                       for k, v in shorts.STYLES.items()],
            "items": shorts.listing(p), "ideas": ideas.get("ideas", []), "ideas_style": ideas.get("style", ""),
            "agents": agents.available(keys()), "voices": studio.VOICES, "project_voice": studio.voice_cfg(p)["voice"]}


def write_short(p: Path, style: str, site: str, idea: str, secs: int, k: dict, emit):
    """AI writes one short -> shorts/NN-style-slug/. Returns its folder."""
    st = shorts.STYLES[style]
    prompt = shorts.SCRIPT_PROMPT.format(seconds=secs, topic=p.name, style=st["label"], desc=st["desc"],
                                         rules=st["rules"], idea=idea, words=round(secs * 2.4),
                                         script=shorts.long_script(p))
    data = shorts.parse_object(studio.ask(site, prompt, k, log=emit))
    if not data.get("scenes"):
        raise RuntimeError("AI không trả về cảnh nào")
    return shorts.new_short(p, style, {**data, "idea": idea, "seconds": secs})


def short_secs(style, v):
    return max(20, min(60, int(v or 45)))


@app.post("/api/projects/{name}/shorts/ideas")
def short_ideas(name: str, opts: dict = Body(default={})):
    """💡 AI suggests short ideas in one style from the long video's script."""
    p = proj_dir(name)
    style, site = opts.get("style", "did-you-know"), opts.get("site", "chatgpt")
    if style not in shorts.STYLES or site not in AI_SITES:
        raise HTTPException(400, "style / site không hợp lệ")
    st = shorts.STYLES[style]

    def work(job, emit):
        prompt = shorts.IDEAS_PROMPT.format(title=shorts.title_of(p), topic=p.name, n=4, style=st["label"],
                                            desc=st["desc"], script=shorts.long_script(p))
        ideas = studio.parse_json_block(studio.ask(site, prompt, {**keys(), "_CANCEL": lambda: job["cancel"]}, log=emit))
        shorts.shorts_dir(p).mkdir(exist_ok=True)
        write_json(shorts.shorts_dir(p) / "ideas.json", {"style": style, "ideas": ideas})
        job["result"] = {"ideas": ideas}
        emit(f"✓ {len(ideas)} ý tưởng")

    return start_job("short", work, key=f"short_ideas:{name}", heavy=False)


@app.post("/api/projects/{name}/shorts")
def short_create(name: str, opts: dict = Body(default={})):
    """✍ AI writes a 5-8 scene short script for one idea -> shorts/NN-style-slug/ (editable before anything else)."""
    p = proj_dir(name)
    style, site, idea = opts.get("style", "did-you-know"), opts.get("site", "chatgpt"), (opts.get("idea") or "").strip()
    if style not in shorts.STYLES or site not in AI_SITES:
        raise HTTPException(400, "style / site không hợp lệ")
    if not idea:
        raise HTTPException(400, "chọn hoặc nhập 1 ý tưởng")
    st, secs = shorts.STYLES[style], short_secs(style, opts.get("seconds"))

    def work(job, emit):
        emit(f"AI ({site}) viết kịch bản short {secs}s, kiểu {st['label']}…")
        sd = write_short(p, style, site, idea, secs, {**keys(), "_CANCEL": lambda: job["cancel"]}, emit)
        job["result"] = {"id": sd.name}
        emit(f"✓ {len(shorts.load(sd)['scenes'])} cảnh → shorts/{sd.name}/script.md — đọc, sửa, rồi 🎙 thu giọng")

    return start_job("short", work, key=f"short_new:{name}", heavy=False)


@app.put("/api/projects/{name}/shorts/{sid}")
def short_save(name: str, sid: str, body: dict = Body(...)):
    p = proj_dir(name)
    sd = short_dir(p, sid)
    data = shorts.load(sd)
    old = data.get("scenes") or []
    for k in ("title", "caption", "scenes", "sources"):
        if k in body:
            data[k] = body[k]
    if "scenes" in body:  # the editor sends voice/text/visual only: keep each scene's other fields
        data["scenes"] = [{**(old[i] if i < len(old) else {}), **s} for i, s in enumerate(data["scenes"])]
    data["scenes"] = [s for s in data["scenes"] if (s.get("voice") or "").strip()]
    shorts.save(sd, data)
    return {"ok": True}


@app.post("/api/projects/{name}/shorts/{sid}/voice")
def short_voice(name: str, sid: str, body: dict = Body(default={})):
    """🎙 Read the short aloud -> voice.m4a + timings.json. body {voice, speed}: default = the long video's voice."""
    p = proj_dir(name)
    sd = short_dir(p, sid)
    voice, speed = body.get("voice") or None, body.get("speed") or None
    if voice and voice not in studio.VOICES:
        raise HTTPException(400, "giọng không hợp lệ")

    def work(job, emit):
        shorts.make_voice(p, sd, log=emit, voice=voice, speed=speed)

    return start_job("short", work, key=f"short_voice:{name}:{sid}")


@app.post("/api/projects/{name}/shorts/{sid}/agent")
def short_agent(name: str, sid: str, body: dict = Body(default={})):
    """▶ The whole short prompt to Claude Code (uses the fruit-facts-shorts skill) / Codex (headless) or shown to paste."""
    p = proj_dir(name)
    sd = short_dir(p, sid)
    if not (sd / "voice.m4a").exists():
        raise HTTPException(400, "chưa có giọng đọc — bấm 🎙 Thu giọng trước")
    k = keys()
    agent = body.get("agent") or "claude"
    if agent not in agents.AGENTS:
        raise HTTPException(400, "agent must be " + "/".join(agents.AGENTS))
    music = HERE / "music"
    full = shorts.handoff(p, sd, agent, music)
    (sd / "SHORT_PROMPT.md").write_text(full, encoding="utf-8")
    (sd / "work").mkdir(exist_ok=True)
    if body.get("prompt_only") or agent not in agents.HEADLESS:
        opened = ""
        if agent == "antigravity" and not body.get("prompt_only"):
            try:
                agents.open_antigravity(p, k)
                opened = "Antigravity"
            except Exception as e:
                opened = f"(không mở được Antigravity: {e})"
        short = (f"Read shorts/{sd.name}/SHORT_PROMPT.md and follow it exactly. "
                 f"Write every output file inside shorts/{sd.name}/ and change nothing else.")
        return {"prompt_only": True, "agent": agent, "brief": "SHORT_PROMPT.md", "folder": str(sd.resolve()),
                "full": full, "short": short, "opened": opened}

    def work(job, emit):
        emit(f"✓ Đã viết shorts/{sd.name}/SHORT_PROMPT.md")
        agents.run_agent(agent, p, music, emit, job, k, task="short", text=full,
                         want=f"shorts/{sd.name}/short.mp4", reply=sd / f"agent_{agent}_reply.md")

    return start_job("agent", work, key=f"agent:short:{name}:{sid}", heavy=False)


# ----------------------------------------------------------------- 🎬 TikTok story episodes (not Shorts)
def tk_dir(p: Path, eid: str):
    ed = tiktok.tiktok_dir(p) / Path(eid).name
    if not (ed / "episode.json").exists():
        raise HTTPException(404, "không có tập này")
    return ed


@app.get("/api/projects/{name}/tiktok")
def get_tiktok(name: str):
    p = proj_dir(name)
    ideas = read_json(tiktok.tiktok_dir(p) / "ideas.json", {})
    return {"items": tiktok.listing(p), "ideas": ideas.get("ideas", []), "seconds": tiktok.SECONDS,
            "destination": tiktok.destination(p), "character": tiktok.character_of(p),
            "character_art": tiktok.character_art(p), "voices": studio.VOICES, "narrator": tiktok.NARRATOR,
            "agents": agents.available(keys())}


@app.put("/api/projects/{name}/tiktok/settings")
def tiktok_settings(name: str, body: dict = Body(...)):
    """Where episodes send viewers: the long video's YouTube URL and whether a clickable bio link is confirmed."""
    p = proj_dir(name)
    url = (body.get("video_url") or "").strip()
    if url and not re.match(r"https://(www\.)?(youtube\.com|youtu\.be)/", url):
        raise HTTPException(400, "link phải là https://youtube.com/… hoặc https://youtu.be/…")
    yt = read_json(p / "youtube.json", {})
    yt.update(video_url=url, bio_link=bool(body.get("bio_link")))
    write_json(p / "youtube.json", yt)
    return tiktok.destination(p)


def write_episode(p: Path, site: str, idea: str, secs: int, k: dict, emit):
    """AI writes one ~60 s story episode -> tiktok/NN-slug/. The first episode of a fruit fixes its hero."""
    data = tiktok.clean(shorts.parse_object(studio.ask(site, tiktok.episode_prompt(p, idea, secs), k, log=emit)))
    if not data["beats"]:
        raise RuntimeError("AI không trả về lời thoại nào")
    h = tiktok.hero(data)
    if h and not tiktok.character_of(p):
        tiktok.save_character(p, h)
        emit(f"✓ nhân vật {h.get('name')} lưu ở character/character.json (mọi tập sau dùng lại)")
    return tiktok.new_episode(p, {**data, "idea": idea, "seconds": secs})


def _ai_site(opts):
    site = opts.get("site", "chatgpt")
    if site not in AI_SITES:
        raise HTTPException(400, "site không hợp lệ")
    return site


@app.post("/api/projects/{name}/tiktok/ideas")
def tiktok_ideas(name: str, opts: dict = Body(default={})):
    """💡 AI suggests 3 story ideas (different story, different facts) from the long video's script."""
    p, site, secs = proj_dir(name), _ai_site(opts), tiktok.secs(opts.get("seconds"))

    def work(job, emit):
        ideas = studio.parse_json_block(studio.ask(site, tiktok.ideas_prompt(p, 3, secs),
                                                   {**keys(), "_CANCEL": lambda: job["cancel"]}, log=emit))
        tiktok.tiktok_dir(p).mkdir(exist_ok=True)
        write_json(tiktok.tiktok_dir(p) / "ideas.json", {"ideas": ideas})
        job["result"] = {"ideas": ideas}
        emit(f"✓ {len(ideas)} ý tưởng")

    return start_job("tiktok", work, key=f"tiktok_ideas:{name}", heavy=False)


@app.post("/api/projects/{name}/tiktok")
def tiktok_create(name: str, opts: dict = Body(default={})):
    """✍ AI writes one story episode for an idea (editable before the voice)."""
    p, site, secs = proj_dir(name), _ai_site(opts), tiktok.secs(opts.get("seconds"))
    idea = (opts.get("idea") or "").strip()
    if not idea:
        raise HTTPException(400, "chọn hoặc nhập 1 ý tưởng")

    def work(job, emit):
        emit(f"AI ({site}) viết tập TikTok ~{secs}s…")
        ed = write_episode(p, site, idea, secs, {**keys(), "_CANCEL": lambda: job["cancel"]}, emit)
        job["result"] = {"id": ed.name}
        emit(f"✓ {len(tiktok.load(ed)['beats'])} câu thoại → tiktok/{ed.name}/script.md — đọc, sửa, rồi 🎙 thu giọng")

    return start_job("tiktok", work, key=f"tiktok_new:{name}", heavy=False)


@app.post("/api/projects/{name}/tiktok/batch")
def tiktok_batch(name: str, opts: dict = Body(default={})):
    """📦 Weekly batch: 3 episodes of one fruit, one after another (the first fixes the hero the next ones reuse).
    Uses the saved ideas, else asks for 3 first."""
    p, site, secs = proj_dir(name), _ai_site(opts), tiktok.secs(opts.get("seconds"))

    def work(job, emit):
        k = {**keys(), "_CANCEL": lambda: job["cancel"]}
        ideas = read_json(tiktok.tiktok_dir(p) / "ideas.json", {}).get("ideas")
        if not ideas:
            emit("AI gợi ý 3 câu chuyện…")
            ideas = studio.parse_json_block(studio.ask(site, tiktok.ideas_prompt(p, 3, secs), k, log=emit))
            tiktok.tiktok_dir(p).mkdir(exist_ok=True)
            write_json(tiktok.tiktok_dir(p) / "ideas.json", {"ideas": ideas})
        made = []
        for i, x in enumerate(ideas[:3]):
            if job["cancel"]:
                emit("đã dừng theo yêu cầu")
                break
            job["progress"] = i / 3
            emit(f"── tập {i + 1}/3: {x.get('title', '')}")
            try:
                ed = write_episode(p, site, tiktok_idea_text(x), secs, k, emit)
                made.append(ed.name)
                emit(f"✓ tiktok/{ed.name}/")
            except Exception as e:  # noqa: BLE001
                emit(f"tập {i + 1}: lỗi — {e}")
        job["result"] = {"ids": made}
        emit(f"✓ xong {len(made)}/3 tập — đọc, sửa từng tập, rồi 🎙 thu giọng và ▶ dựng")

    return start_job("tiktok", work, key=f"tiktok_batch:{name}", heavy=False)


def tiktok_idea_text(x: dict):
    return (f"{x.get('title', '')} — {x.get('logline', '')} Facts: {x.get('fact', '')}. "
            f"Hook: {x.get('hook', '')}. Payoff: {x.get('why', '')}")


@app.put("/api/projects/{name}/tiktok/{eid}")
def tiktok_save(name: str, eid: str, body: dict = Body(...)):
    """The editor sends title, caption, end_card, voices and beats (shot, speaker, line, text, visual); each beat
    keeps its generation prompt by position. A beat with an empty line is dropped."""
    p = proj_dir(name)
    ed = tk_dir(p, eid)
    data = tiktok.load(ed)
    old = data.get("beats") or []
    for k in ("title", "caption", "end_card", "logline"):
        if k in body:
            data[k] = body[k]
    if "beats" in body:
        data["beats"] = [{**(old[i] if i < len(old) else {}), **b} for i, b in enumerate(body["beats"])]
    if isinstance(body.get("voices"), dict):
        data["voices"] = {s: v for s, v in body["voices"].items() if v in studio.VOICES}
    tiktok.save(ed, tiktok.clean(data))
    return {"ok": True}


@app.post("/api/projects/{name}/tiktok/{eid}/voice")
def tiktok_voice(name: str, eid: str, body: dict = Body(default={})):
    """🎙 Every line read by its speaker's voice -> voice.m4a + timings.json."""
    p = proj_dir(name)
    ed = tk_dir(p, eid)
    voices = {s: v for s, v in (body.get("voices") or {}).items() if v in studio.VOICES}

    def work(job, emit):
        tiktok.make_voice(p, ed, log=emit, voices=voices, speed=body.get("speed") or None)

    return start_job("tiktok", work, key=f"tiktok_voice:{name}:{eid}")


@app.post("/api/projects/{name}/tiktok/{eid}/agent")
def tiktok_agent(name: str, eid: str, body: dict = Body(default={})):
    """▶ Codex / Claude Code animate the episode in the background, or Antigravity gets a one-line prompt to paste."""
    p = proj_dir(name)
    ed = tk_dir(p, eid)
    if not (ed / "voice.m4a").exists():
        raise HTTPException(400, "chưa có giọng đọc — bấm 🎙 Thu giọng trước")
    k = keys()
    agent = body.get("agent") or "codex"
    if agent not in agents.AGENTS:
        raise HTTPException(400, "agent must be " + "/".join(agents.AGENTS))
    music = HERE / "music"
    full = tiktok.handoff(p, ed, agent, music)
    (ed / "TIKTOK_PROMPT.md").write_text(full, encoding="utf-8")
    (ed / "work").mkdir(exist_ok=True)
    if body.get("prompt_only") or agent not in agents.HEADLESS:
        opened = ""
        if agent == "antigravity" and not body.get("prompt_only"):
            try:
                agents.open_antigravity(p, k)
                opened = "Antigravity"
            except Exception as e:  # noqa: BLE001
                opened = f"(không mở được Antigravity: {e})"
        short = (f"Read tiktok/{ed.name}/TIKTOK_PROMPT.md and follow it exactly. Write every output file inside "
                 f"tiktok/{ed.name}/ (and the character art in character/) and change nothing else.")
        return {"prompt_only": True, "agent": agent, "brief": "TIKTOK_PROMPT.md", "folder": str(ed.resolve()),
                "full": full, "short": short, "opened": opened}

    def work(job, emit):
        emit(f"✓ Đã viết tiktok/{ed.name}/TIKTOK_PROMPT.md")
        agents.run_agent(agent, p, music, emit, job, k, task="tiktok", text=full,
                         want=f"tiktok/{ed.name}/tiktok.mp4", reply=ed / f"agent_{agent}_reply.md")

    return start_job("agent", work, key=f"agent:tiktok:{name}:{eid}", heavy=False)


# voices to compare and adopt: the agents' takes plus voices_clipchamp/ (Clipchamp text-to-speech)
VOICE_SOURCES = {**agents.AGENTS, "clipchamp": "Clipchamp"}


@app.get("/api/projects/{name}/agent_voices")
def agent_voices(name: str):
    """Voices made by agents (voices_<agent>/part N.m4a) next to the current ones, to compare before adopting."""
    p = proj_dir(name)
    out = []
    for a in sorted(VOICE_SOURCES, key=lambda item: item != "clipchamp"):
        d = p / agents.voice_dir(a)
        files = {int(m.group(1)): f for f in d.glob("part *.m4a") for m in [re.match(r"part (\d+)\.m4a$", f.name)] if m} if d.is_dir() else {}
        if not files:
            continue
        rows = []
        cc = clipchamp.plain_texts(p) if a == "clipchamp" and any((p / "texts").glob("*.md")) else None
        for n, f in sorted(files.items()):
            if cc is not None and n not in cc:
                continue
            cur = vidgen.find_voice(p / "voices", n)
            import filecmp
            rows.append(dict(num=n, url=f"/files/{name}/{agents.voice_dir(a)}/{f.name}?v={int(f.stat().st_mtime)}",
                             stale=cc is not None and clipchamp.is_outdated(p, n, cc),
                             in_use=bool(cur) and filecmp.cmp(cur, f, shallow=False),
                             secs=round(vidgen.duration(f), 1),
                             current=f"/files/{name}/voices/{cur.name}?v={int(cur.stat().st_mtime)}" if cur else None))
        if not rows:
            continue
        notes = d / "notes.md"
        out.append(dict(agent=a, label=VOICE_SOURCES[a], parts=rows,
                        notes=notes.read_text(encoding="utf-8")[:4000] if notes.exists() else ""))
    return out


# ----------------------------------------------------------------- Clipchamp voices (voices_clipchamp/)
@app.get("/api/clipchamp")
def clipchamp_info():
    return clipchamp.voice_catalog()


_CLIPCHAMP_LOCK = threading.Lock()


def _clipchamp_job(work, key):
    # All projects share one editor, including its voice dropdown.
    with _CLIPCHAMP_LOCK:
        if any(j["kind"] == "clipchamp" and j["status"] == "running" for j in list(JOBS.values())):
            raise HTTPException(409, "Clipchamp đang bận. Chờ tác vụ hiện tại xong rồi thử lại.")
        return start_job("clipchamp", work, key=key, heavy=False)


@app.post("/api/clipchamp/refresh")
def clipchamp_refresh():
    def work(job, emit):
        emit("Đang lấy danh sách giọng từ Clipchamp…")
        job["result"] = clipchamp.sync_voices(emit, lambda: job["cancel"], keys())

    return _clipchamp_job(work, "clipchamp:refresh")


@app.post("/api/projects/{name}/clipchamp/voices")
def clipchamp_voices(name: str, opts: dict = Body(default={})):
    """Clipchamp reads every part (or opts.parts "3" / "2-5") -> voices_clipchamp/part N.m4a, shown in the comparison."""
    p = proj_dir(name)
    if not (p / "texts").exists() or not any((p / "texts").glob("*.md")):
        raise HTTPException(400, "chưa có kịch bản")
    voice = str(opts.get("voice") or clipchamp.DEFAULT_VOICE).strip()
    try:
        pace = float(opts.get("pace") if opts.get("pace") not in (None, "") else 1)
    except (ValueError, TypeError):
        raise HTTPException(400, "Tốc độ không hợp lệ")
    if not voice or not 0.5 <= pace <= 2:
        raise HTTPException(400, "pace 0.5-2")
    site = opts.get("polish") or None
    if site and site not in AI_SITES:
        raise HTTPException(400, "polish must be " + "/".join(AI_SITES))
    rng = None
    if str(opts.get("parts") or "").strip():
        m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", str(opts["parts"]))
        if not m:
            raise HTTPException(400, "parts: 3 hoặc 2-5")
        rng = (int(m.group(1)), int(m.group(2) or m.group(1)))
    nums = set(clipchamp.plain_texts(p))
    selected = sorted(n for n in nums if not rng or rng[0] <= n <= rng[1])
    if not selected:
        raise HTTPException(400, "Không tìm thấy part trong khoảng đã chọn.")
    count = len(selected)

    def work(job, emit):
        def part_done(n):
            job["progress"] = min(0.95, job["progress"] + 0.9 / max(1, count))
        done = clipchamp.run(p, voice, rng, pace, site, {**keys(), "_CANCEL": lambda: job["cancel"]},
                             bool(opts.get("force")), emit, lambda: job["cancel"], part_done)
        write_json(p / clipchamp.DIR / "settings.json", dict(voice=voice, pace=pace, polish=site))
        job["result"] = dict(updated=len(done), reused=count - len(done), files=done)
        emit(f"✓ Cập nhật {len(done)} part, giữ {count - len(done)} part. Nghe và chọn bản ở dưới.")

    return _clipchamp_job(work, f"clipchamp:{name}")


@app.post("/api/projects/{name}/clipchamp/samples")
def clipchamp_samples(name: str, body: dict = Body(default={})):
    """One text read by several Clipchamp voices -> voices_clipchamp/samples/; the job result lists their URLs."""
    p = proj_dir(name)
    voices = [str(v).strip() for v in body.get("voices") or [] if str(v).strip()][:8] or [clipchamp.DEFAULT_VOICE]
    text = str(body.get("text") or "").strip()[:1500]
    if not text:
        raise HTTPException(400, "cần đoạn chữ để đọc thử")
    try:
        pace = float(body.get("pace", 1))
    except (TypeError, ValueError):
        raise HTTPException(400, "Tốc độ không hợp lệ")
    if not 0.5 <= pace <= 2:
        raise HTTPException(400, "pace 0.5-2")

    def work(job, emit):
        emit(f"Clipchamp đọc thử {len(voices)} giọng…")
        names = clipchamp.samples(p, voices, text, emit, lambda: job["cancel"], keys(), pace)
        job["result"] = [dict(voice=v, url=f"/files/{name}/{clipchamp.DIR}/samples/{f}?v={int(time.time())}")
                         for v, f in zip(voices, names)]
        emit("✓ xong — nghe bên dưới")

    return _clipchamp_job(work, f"clipchamp:{name}")


@app.get("/api/projects/{name}/story_voice")
def story_voice(name: str, src: str = "voices", gap: float = 1.5):
    """The whole story as one audio track, voice only: every part's narration in order with `gap` seconds of
    silence between parts. No plan, pictures or video needed. src = voices (in use) or voices_<agent>.
    Cached in output/_story_<src>.m4a until a voice file or the gap changes."""
    p = proj_dir(name)
    if src != "voices" and src not in {agents.voice_dir(a) for a in VOICE_SOURCES}:
        raise HTTPException(400, "unknown voice folder")
    vdir = p / src
    nums = sorted({int(m.group(1)) for f in (vdir.iterdir() if vdir.is_dir() else [])
                   if f.suffix.lower() in vidgen.AUDIO_EXT for m in [re.search(r"part\s*0*(\d+)", f.stem, re.I)] if m})
    if src == clipchamp.DIR and any((p / "texts").glob("*.md")):
        plain = clipchamp.plain_texts(p)
        nums = [n for n in nums if n in plain]
        stale = [n for n in nums if clipchamp.is_outdated(p, n, plain)]
        if stale:
            raise HTTPException(409, f"Cần cập nhật giọng Clipchamp ở part {', '.join(map(str, stale))}.")
    files = [(n, vidgen.find_voice(vdir, n)) for n in nums]
    if not files:
        raise HTTPException(400, "chưa có giọng đọc nào — tạo giọng trước")
    gap = max(0.0, min(5.0, gap))
    titles = {}
    md = sorted((p / "texts").glob("*.md"))
    if md:
        try:
            titles = {x["num"]: x["title"] for x in vidgen.parse_script(md[0])}
        except Exception:
            pass
    out = p / "output" / f"_story_{src}.m4a"
    meta_f = out.with_suffix(".json")
    key = [gap] + [[f.name, f.stat().st_mtime, f.stat().st_size] for _, f in files]
    meta = read_json(meta_f, {})
    if not (out.exists() and meta.get("key") == key):
        out.parent.mkdir(exist_ok=True)
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        for _, f in files:
            cmd += ["-i", str(f)]
        # same format for every part, then gap seconds of silence after each one but the last
        chain = "".join(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=mono"
                        f"{f',apad=pad_dur={gap}' if i < len(files) - 1 else ''}[a{i}];" for i in range(len(files)))
        chain += "".join(f"[a{i}]" for i in range(len(files))) + f"concat=n={len(files)}:v=0:a=1[a]"
        r = vidgen.run(cmd + ["-filter_complex", chain, "-map", "[a]", "-c:a", "aac", "-b:a", "128k", str(out)])
        if r.returncode:
            raise HTTPException(500, r.stderr[-800:])
        t, chapters = 0.0, []
        for i, (n, f) in enumerate(files):
            d = vidgen.duration(f)
            chapters.append(dict(num=n, title=titles.get(n, ""), start=round(t, 2), secs=round(d, 1)))
            t += d + (gap if i < len(files) - 1 else 0)
        meta = dict(key=key, chapters=chapters, total=round(t, 1))
        write_json(meta_f, meta)
    return dict(url=f"/files/{name}/output/{out.name}?v={int(out.stat().st_mtime)}",
                chapters=meta["chapters"], total=meta["total"], gap=gap, src=src)


@app.post("/api/projects/{name}/voices/revert")
def revert_voices(name: str, body: dict = Body(default={})):
    """Undo a voice change: the newest backup in voices/_old comes back, the current voice goes to voices/_old
    (so pressing it again swaps back). Then the scenes are re-planned on that timing."""
    import shutil
    p = proj_dir(name)
    vdir, old = p / "voices", p / "voices" / "_old"
    want = [int(x) for x in body.get("parts") or []]
    if not want:
        raise HTTPException(400, "chọn part")
    stamp, done, missing = int(time.time()), [], []
    for n in want:
        backups = sorted((f for f in old.glob("*.m4a") if re.fullmatch(rf"\d+_part {n}\.m4a", f.name)),
                         key=lambda f: int(f.name.split("_")[0]), reverse=True) if old.is_dir() else []
        if not backups:
            missing.append(n)
            continue
        cur = vidgen.find_voice(vdir, n)
        import filecmp
        # newest backup that really differs from what's playing now (repeated "use new" clicks left copies)
        pick = next((b for b in backups if not (cur and filecmp.cmp(cur, b, shallow=False))), None)
        if not pick:
            missing.append(n)
            continue
        if cur:
            cur.replace(old / f"{stamp}_{cur.name}")
        shutil.move(str(pick), str(vdir / f"part {n}.m4a"))
        done.append(n)
    if not done:
        raise HTTPException(400, f"không có bản cũ nào trong voices/_old cho part {', '.join(map(str, missing))}")
    t = time.time()
    vidgen.cmd_plan(p, SimpleNamespace(**PLAN_DEFAULTS))
    return {"ok": True, "parts": done, "missing": missing, "secs": round(time.time() - t, 1)}


@app.post("/api/projects/{name}/agent_voices/{agent}/apply")
def apply_agent_voices(name: str, agent: str, body: dict = Body(default={})):
    """Use the agent's voices: current ones go to voices/_old, then the scenes are re-planned on the new timing."""
    if agent not in VOICE_SOURCES:
        raise HTTPException(400, "unknown agent")
    p = proj_dir(name)
    d = p / agents.voice_dir(agent)
    want = {int(x) for x in body.get("parts") or []}
    files = [(int(m.group(1)), f) for f in d.glob("part *.m4a") for m in [re.match(r"part (\d+)\.m4a$", f.name)] if m
             and (not want or int(m.group(1)) in want)]
    if agent == "clipchamp":
        if not any((p / "texts").glob("*.md")):
            raise HTTPException(400, "Chưa có kịch bản.")
        plain = clipchamp.plain_texts(p)
        files = [(n, f) for n, f in files if n in plain]
        stale = [n for n, _ in files if clipchamp.is_outdated(p, n, plain)]
        if stale:
            raise HTTPException(409, f"Bản Clipchamp đã cũ ở part {', '.join(map(str, stale))}. Cập nhật giọng trước khi dùng.")
    if not files:
        raise HTTPException(400, "agent chưa có giọng nào")
    import shutil
    vdir = p / "voices"
    (vdir / "_old").mkdir(parents=True, exist_ok=True)
    stamp = time.time_ns()
    import filecmp
    for n, f in files:
        cur = vidgen.find_voice(vdir, n)
        if cur and filecmp.cmp(cur, f, shallow=False):
            continue  # already this voice: don't stack another copy in _old
        if cur:
            cur.replace(vdir / "_old" / f"{stamp}_{cur.name}")
        shutil.copy2(f, vdir / f"part {n}.m4a")
    t = time.time()
    previous = read_json(p / "output" / "plan.json", {})
    vidgen.cmd_plan(p, SimpleNamespace(**{**PLAN_DEFAULTS, **previous.get("options", {})}))
    return {"ok": True, "parts": sorted(n for n, _ in files), "secs": round(time.time() - t, 1)}


@app.post("/api/projects/{name}/render")
def render(name: str, opts: dict = Body(default={})):
    p = proj_dir(name)
    args = SimpleNamespace(**{**RENDER_DEFAULTS, **{k: v for k, v in opts.items() if k in RENDER_DEFAULTS}})
    ms = args.music if isinstance(args.music, list) else [args.music]
    args.music = [str(music_file(m)) for m in ms if m][:20]
    yt = read_json(p / "youtube.json", {})  # remember the tracks -> their credits go into the description
    yt["music"] = [Path(m).name for m in args.music]
    if args.sound == "agent" and sound.built(p):  # the agent's music per chapter is what plays -> its credits
        yt["music"] = sound.track_names(p)
    write_json(p / "youtube.json", yt)
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "run plan first")
    total = len(plan["parts"]) if not args.parts else len(args.parts)

    def work(job, emit):
        def tracking(*a, **k):
            emit(*a, **k)
            if a and "done in" in str(a[0]):
                job["progress"] = min(0.98, job["progress"] + 1 / (total + 0.2))
        vidgen.log = tracking
        plan_current(p, plan)
        for w in long_holds(p, plan, args):
            emit("⚠ " + w)
        unk = unlicensed(p, plan)
        if unk:
            emit(f"⚠ {len(unk)} ảnh không rõ giấy phép (dán từ web): {', '.join(unk[:12])}{'…' if len(unk) > 12 else ''}"
                 " → kênh có kiếm tiền: nên thay bằng ảnh Wikimedia/Openverse hoặc ảnh tự chụp")
        vidgen.cmd_render(p, args)
        write_credits(p, plan)

    return start_job("render", work, key=f"render:{name}")


@app.get("/api/projects/{name}/anim")
def anim_status(name: str):
    """🎞 Animated version: styles, agents, and per part whether scenes / video exist."""
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", {})
    f = anim.final_video(p)
    return {"ok": anim.available(), "toondoc": str(anim.TD), "styles": anim.styles(), "parts": anim.status(p, plan),
            "style": read_json(anim.anim_dir(p) / "settings.json", {}).get("style", "toondoc"),
            "agents": anim_agent_choices(),
            "video": f"output/{f.name}" if f.exists() else "", "video_at": f.stat().st_mtime if f.exists() else 0,
            "parts_at": max([(anim.part_dir(p, pt["num"]) / "out.mp4").stat().st_mtime for pt in plan.get("parts", [])
                             if (anim.part_dir(p, pt["num"]) / "out.mp4").exists()] or [0])}


def anim_agent_choices():
    """Every agent can be pasted by hand; Codex / Claude Code can also run in the background."""
    out = {}
    for a, n in agents.AGENTS.items():
        if a in agents.HEADLESS:
            out[a] = f"{n} (chạy nền)"
        out[a + "_manual" if a in agents.HEADLESS else a] = f"{n} (dán lệnh tay)"
    return out


@app.post("/api/projects/{name}/anim/join")
def anim_join(name: str):
    """🎬 Only join: every part that has out.mp4, in order, into output/video_anim.mp4 (seconds, no re-render)."""
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "chưa có phân cảnh")
    done = [pt["num"] for pt in plan["parts"] if (anim.part_dir(p, pt["num"]) / "out.mp4").exists()]
    if not done:
        raise HTTPException(400, "chưa part nào có video — bấm 🎞 Dựng hoạt hình trước")
    logs = []
    try:
        anim.join(p.resolve(), done, logs.append)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, f"ghép lỗi: {e}")
    return {"ok": True, "parts": done, "missing": [pt["num"] for pt in plan["parts"] if pt["num"] not in done]}


@app.post("/api/projects/{name}/anim")
def anim_render(name: str, opts: dict = Body(default={})):
    """🎞 For each chosen part: prepare voice/timing -> agent writes scenes (if missing or redo) -> toondoc renders
    out.mp4 (if stale) -> join every rendered part into output/video_anim.mp4. The slideshow render is untouched."""
    p = proj_dir(name)
    if not anim.available():
        raise HTTPException(400, f"chưa cài skill toondoc ({anim.TD})")
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "chưa có giọng đọc / phân cảnh — tạo giọng đọc trước")
    style = opts.get("style") if opts.get("style") in anim.STYLES else "toondoc"
    k = keys()
    agent = opts.get("agent") or agents.default_agent(k, "edit")
    manual = agent.endswith("_manual") or agent not in agents.HEADLESS  # the user pastes the prompt into the agent
    agent = agent.removesuffix("_manual")
    if agent not in agents.AGENTS:
        agent = "claude" if agents.find_claude(k) else "codex"
    nums = [int(x) for x in (opts.get("parts") or [])] or [pt["num"] for pt in plan["parts"]]
    parts = [pt for pt in plan["parts"] if pt["num"] in nums]
    if not parts:
        raise HTTPException(400, "không có part nào như vậy")
    redo = bool(opts.get("redo"))
    write_json(anim.anim_dir(p) / "settings.json", {"style": style, "agent": agent + ("_manual" if manual and agent in agents.HEADLESS else "")})
    title = read_json(p / "youtube.json", {}).get("title") or p.name
    if manual:  # prepare + briefs, (open Antigravity), the user pastes one line into the agent; render later
        need = [pt for pt in parts if redo or not (anim.part_dir(p, pt["num"]) / "index.html").exists()]
        if need:
            anim.shared_files(p)
            briefs = []
            for pt in need:
                d = anim.prepare(p, pt)
                if redo:
                    (d / "index.html").unlink(missing_ok=True)
                (d / "ANIM_BRIEF.md").write_text(anim.brief(p, pt, style, title), encoding="utf-8")
                briefs.append(f"{d.name}/ANIM_BRIEF.md")
            folder = anim.anim_dir(p).resolve()
            ask = (f"The working folder is {folder.as_posix()} . Do these animation briefs one after another, each one "
                   f"completely (scenes + preview checks) before the next: " + ", ".join(f"{folder.as_posix()}/{b}" for b in briefs)
                   + ". Do not render the full videos. When all are done, reply with a short summary.")
            opened = ""
            if agent == "antigravity":
                try:
                    agents.open_antigravity(folder, k)
                    opened = "Antigravity"
                except Exception as e:  # noqa: BLE001
                    opened = f"(không mở được Antigravity: {e})"
            return {"prompt_only": True, "opened": opened, "ask": ask, "parts": [pt["num"] for pt in need],
                    "folder": str(folder), "agent": agent, "agent_name": agents.AGENTS[agent]}

    def work(job, emit):
        anim.shared_files(p)
        emit(f"Kiểu: {anim.STYLES[style][0]} · agent: {agents.AGENTS[agent]}{' (dán tay)' if manual else ''} · {len(parts)} part")
        failed = []
        for i, part in enumerate(parts):
            if job.get("cancel"):
                emit("■ đã dừng theo yêu cầu — ghép các part đã xong")
                break
            emit(f"━━ Part {part['num']}. {part['title']}")
            try:
                one_part(job, emit, part)
            except Exception as e:  # noqa: BLE001 — one bad part must not block the rest or the join
                if job.get("cancel"):
                    emit("■ đã dừng theo yêu cầu — ghép các part đã xong")
                    break
                failed.append(part["num"])
                emit(f"  ✖ part {part['num']} lỗi: {str(e)[-600:]} — bỏ qua, làm part tiếp")
            job["progress"] = (i + 1) / (len(parts) + 0.1)
        done = [pt["num"] for pt in plan["parts"] if (anim.part_dir(p, pt["num"]) / "out.mp4").exists()]
        if done:
            anim.join(p, done, emit)
        missing = [pt["num"] for pt in plan["parts"] if pt["num"] not in done]
        if missing:
            emit(f"⚠ chưa có hoạt hình cho part {', '.join(map(str, missing))} — video_anim.mp4 mới gồm {len(done)} part")
        if failed:
            raise RuntimeError(f"part {', '.join(map(str, failed))} lỗi (xem log ở trên); các part khác đã ghép")

    def one_part(job, emit, part):
            d = anim.prepare(p, part, emit)
            if manual and not (d / "index.html").exists():
                emit(f"  ⚠ chưa có cảnh ({agents.AGENTS[agent]} chưa viết xong) — bỏ qua part này")
                return
            if not manual and (redo or not (d / "index.html").exists()):
                b = d / "ANIM_BRIEF.md"
                b.write_text(anim.brief(p, part, style, title), encoding="utf-8")
                emit(f"  {agents.AGENTS[agent]} viết cảnh (thường 10–30 phút)…")
                agents.run_agent(agent, anim.anim_dir(p), anim.SKILLS, emit, job, k, task="anim",
                                 text=f"Read {b.resolve().as_posix()} and do exactly what it says.",
                                 want=f"{d.name}/index.html", reply=d / "agent_reply.md")
            if anim.fresh(d):
                emit("  video part này đã mới — bỏ qua dựng")
            else:
                emit("  toondoc dựng video…")
                anim.build(d, emit, job)

    return start_job("anim", work, key=f"anim:{name}")


def long_holds(p: Path, plan, args, hook_s=30, hook_max=6, max_s=10):
    """Pictures that stay on screen too long (viewers tune out): > hook_max s in the first hook_s s, > max_s s after."""
    out, t0 = [], 0.0
    for part in plan["parts"]:
        dur = part["duration"] + args.gap
        shots = vidgen.expand_shots(p, part["scenes"], dur, args.xfade)
        for i, sh in enumerate(shots):
            end = shots[i + 1]["start"] if i + 1 < len(shots) else dur
            a, n = t0 + sh["start"], end - sh["start"]
            if n > (hook_max if a < hook_s else max_s):
                out.append(f"{int(a // 60)}:{int(a % 60):02d} {sh['id']} đứng {n:.0f}s")
        t0 += dur
    if not out:
        return []
    return [f"{len(out)} ảnh đứng quá lâu (người xem dễ bỏ đi; nên 🧩 Chia ý lại hoặc thêm ảnh): "
            + ", ".join(out[:15]) + ("…" if len(out) > 15 else "")]


def render_args(ro: dict):
    """Gap / crossfade as last rendered (render.json keeps the form values as o_*)."""
    def num(key, d):
        try:
            return float(ro.get("o_" + key, d))
        except (TypeError, ValueError):
            return d
    return SimpleNamespace(gap=num("gap", RENDER_DEFAULTS["gap"]), xfade=num("xfade", RENDER_DEFAULTS["xfade"]))


def improve_sources(p: Path):
    """Rendered videos that can be handed to an agent to improve: the app's render and each agent's edit."""
    cands = ["output/video.mp4"] + [agents.outputs(a, t)["video"] for a in agents.AGENTS for t in ("edit", "improve")]
    return [c for c in cands if (p / c).exists()]


def timeline_rows(p: Path, plan, ro):
    """Every shot of output/video.mp4: start time, shot id, picture file, the start of its narration."""
    args, rows, t0 = render_args(ro), [], 0.0
    own = prompts_of(p).get("shot_text", {})  # the idea each extra picture shows (from 🧩 Chia ý)
    for part in (plan or {}).get("parts", []):
        dur = part["duration"] + args.gap
        last = None
        for sh in vidgen.expand_shots(p, part["scenes"], dur, args.xfade):
            a = t0 + sh["start"]
            im = vidgen.find_image(p / "pics", sh["id"])
            txt = own.get(sh["id"]) or (sh["text"] if sh["text"] != last else "")
            words = " ".join(txt.split()[:16]) or "″ (same narration)"
            last = sh["text"]
            rows.append(dict(time=f"{int(a // 60)}:{int(a % 60):02d}", shot=sh["id"],
                             file=f"pics/{im.name}" if im else "(none)", text=words.replace("|", "/")))
        t0 += dur
    return rows


def improve_checks(p: Path, plan, ro, source="output/video.mp4"):
    """Measurable problems the reviews taught us to look for, in English for the agent (and shown in the app)."""
    args, out = render_args(ro), []
    holds, t0 = [], 0.0
    for part in plan.get("parts", []):
        dur = part["duration"] + args.gap
        shots = vidgen.expand_shots(p, part["scenes"], dur, args.xfade)
        for i, sh in enumerate(shots):
            end = shots[i + 1]["start"] if i + 1 < len(shots) else dur
            a, n = t0 + sh["start"], end - sh["start"]
            if n > (6 if a < 30 else 10):
                holds.append(f"{int(a // 60)}:{int(a % 60):02d} ({sh['id']}, {n:.0f}s)")
        t0 += dur
    if holds:
        out.append(f"**Long stills** ({len(holds)}): a picture held >6s in the first 30s or >10s later loses viewers. "
                   "Split each with more pictures, a real clip, a label or a card: " + ", ".join(holds))
    first = [r for r in timeline_rows(p, plan, ro) if int(r["time"].split(":")[0]) == 0 and int(r["time"].split(":")[1]) < 30]
    if len(first) < 6:
        out.append(f"**Slow hook:** only {len(first)} pictures in the first 30s (aim for a new picture every 3–5s).")
    pr = prompts_of(p)
    n_lab, n_shots = len(pr.get("callouts", {})), sum(len(slots_of(pr, s["id"])) for pt in plan.get("parts", []) for s in pt["scenes"])
    if n_lab < max(3, n_shots // 12):
        out.append(f"**Few on-screen labels:** {n_lab} for {n_shots} shots. Add a label whenever the voice names a "
                   "place, variety, year, number or list item.")
    unk = unlicensed(p, plan)
    if unk:
        out.append(f"**Unknown licence** ({len(unk)} pictures, copyright risk on a monetized channel): replace with "
                   "Wikimedia/Openverse/Pexels pictures or a designed card: " + ", ".join(unk[:20]))
    c = credits_of(p)
    ai = [s for s, x in c.items() if x.get("license") == "AI generated"]
    if ai:
        out.append(f"**AI pictures** ({len(ai)}): check none shows a real person's face or a wrong country/period; "
                   "replace any that does with a real photo: " + ", ".join(sorted(ai)[:20]))
    texts = sorted((p / "texts").glob("*.md"))
    if texts:
        tail = texts[0].read_text(encoding="utf-8").strip()[-400:]
        if "thank" in tail.lower() and "watch" in tail.lower():
            out.append("**Passive ending:** the script ends with \"thanks for watching\" (needs the creator: script change).")
        elif "?" not in tail[-200:]:
            out.append("**Ending:** the video should end on a question to the viewer with a calm 10s end-screen tail.")
    try:
        d = vidgen.duration(p / source)
        want = sum(pt["duration"] for pt in plan["parts"]) + args.gap * len(plan["parts"])
        if d < want + 4:
            out.append(f"**No end-screen tail:** the video is {d:.0f}s; add a calm, moving, text-free 10s tail "
                       "after the last question for the YouTube end screen.")
    except Exception:  # noqa: BLE001
        pass
    return out


@app.get("/api/projects/{name}/improve")
def improve_info(name: str):
    """What the 🔧 improve box shows: videos to choose from, the remembered review, the automatic checks."""
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        return {"sources": [], "review": "", "checks": []}
    rv, dr = p / "output" / "review.md", p / "output" / "improve_direction.md"
    inp = read_json(p / "output" / "improve_input.json", {})
    return {"sources": improve_sources(p), "review": rv.read_text(encoding="utf-8") if rv.exists() else "",
            "notes": inp.get("notes", ""), "focus": inp.get("focus", ""), "site": inp.get("site", ""),
            "direction": dr.read_text(encoding="utf-8") if dr.exists() else "",
            "checks": improve_checks(p, plan, read_json(p / "render.json", {}))}


@app.post("/api/projects/{name}/improve/draft")
def improve_draft(name: str, body: dict = Body(default={})):
    """📝 The director: an AI reads the feedback, the creator's notes, the script and the timeline of the current cut
    and writes the brief for THIS video (goals, scene plan, must-do vs suggestions, checks). The creator can edit it
    before it goes to the agent."""
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "chưa có giọng đọc / plan")
    source = body.get("source") or "output/video.mp4"
    if source not in improve_sources(p):
        raise HTTPException(400, "chưa có video này — render trước")
    review, notes, focus = (str(body.get(x) or "").strip() for x in ("review", "notes", "focus"))
    if not (review or notes):
        raise HTTPException(400, "dán nhận xét hoặc ghi yêu cầu của anh trước")
    site = body.get("site") or "gemini"
    (p / "output" / "review.md").write_text(review, encoding="utf-8")
    write_json(p / "output" / "improve_input.json", dict(notes=notes, focus=focus, site=site, source=source))
    ro = read_json(p / "render.json", {})
    texts = sorted((p / "texts").glob("*.md"))
    script = texts[0].read_text(encoding="utf-8") if texts else ""

    def work(job, emit):
        emit("Gom kịch bản, mốc thời gian, nhận xét…")
        prompt = agents.director_prompt(p, review, notes, focus, improve_checks(p, plan, ro, source),
                                        timeline_rows(p, plan, ro), script)
        emit(f"Hỏi {site} soạn chỉ đạo dựng cho video này… ({len(prompt) // 1000}k ký tự)")
        k = {**keys(), "_CANCEL": lambda: job["cancel"]}
        text, found = agents.clean_direction(studio.ask(site, prompt, k, log=emit))
        if found < 4 or len(text) < 200:
            raise RuntimeError(f"AI trả lời không đúng dạng (chỉ thấy {found}/8 mục) — bấm soạn lại hoặc đổi AI: " + text[:300])
        (p / "output" / "improve_direction.md").write_text(text, encoding="utf-8")
        job["result"] = {"direction": text}
        emit(f"✓ Xong: {found}/8 mục. Xem / sửa trong ô bên dưới rồi gửi cho agent.")

    return start_job("director", work, key=f"director:{name}", heavy=False)


def unlicensed(p: Path, plan):
    """Slots whose picture has no known licence (pasted from the web): a copyright risk on a monetized channel.
    Designed cards and AI images are fine."""
    c, pr = credits_of(p), prompts_of(p)
    out = []
    for part in plan["parts"]:
        for slot in [sl for s in part["scenes"] for sl in slots_of(pr, s["id"])]:
            x = c.get(slot) or {}
            if not x.get("license") and not str(x.get("title", "")).startswith("designed card"):
                out.append(slot)
    return out


def write_credits(p: Path, plan):
    c = credits_of(p)
    pr = prompts_of(p)
    lines, seen = ["Image credits:"], set()
    for part in plan["parts"]:
        for slot in [sl for s in part["scenes"] for sl in slots_of(pr, s["id"])]:
            x = c.get(slot)
            if not x or x.get("source") in ("upload", None) or x.get("url") in seen:
                continue
            seen.add(x.get("url"))
            if x.get("license") == "AI generated":
                continue
            lines.append(f"- {x.get('title', '')[:80]} by {x.get('author') or 'unknown'} "
                         f"({x.get('license') or x.get('source')}) {x.get('page') or ''}".strip())
    (p / "output" / "credits.txt").write_text("\n".join(lines), encoding="utf-8")


# ----------------------------------------------------------------- YouTube title / description / chapters
def ts(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def chapters_of(p: Path, plan, titles: dict):
    """Chapter start = sum of the real rendered part lengths before it (falls back to plan duration + gap).
    With story chapters built (output/chapters.json), those are the YouTube chapters, title cards counted."""
    rows, measured = chapters.starts(p, plan, RENDER_DEFAULTS["gap"])
    if rows:
        return [{"num": c["parts"][0], "t": t, "time": ts(t), "auto": c["title"], "title": c["title"], "story": True}
                for c, t in rows], measured
    out, t, measured = [], 0.0, True
    for part in plan["parts"]:
        out.append({"num": part["num"], "t": t, "time": ts(t), "auto": part["title"],
                    "title": titles.get(str(part["num"])) or part["title"]})
        f = p / "output" / "parts" / f"part_{part['num']:02d}.mp4"
        if f.exists():
            t += vidgen.duration(f)
        else:
            measured = False
            t += part["duration"] + RENDER_DEFAULTS["gap"]
    return out, measured


def youtube_text(yt, chapters, credits):
    blocks = [yt.get("description", "").strip()]
    if chapters:
        blocks.append("Chapters:\n" + "\n".join(f"{c['time']} {c['title']}" for c in chapters))
    if yt.get("include_credits", True) and credits.strip():
        blocks.append(credits.strip())
    ym = yt.get("music") or []
    cred = read_json(MUSIC_DIR / "credits.json", {})  # keyed by file name
    mc = [cred[n] for n in dict.fromkeys(Path(x).name for x in (ym if isinstance(ym, list) else [ym])) if n in cred]
    if mc:  # CC BY music must be credited (always, even when image credits go to a pinned comment)
        blocks.append("Music:\n" + "\n\n".join(mc))
    if yt.get("hashtags", "").strip():
        blocks.append(yt["hashtags"].strip())
    return "\n\n".join(b for b in blocks if b)


def compact_credits(p: Path, plan):
    """Short attribution lines for the YouTube description (5000-char limit): author, licence, link."""
    c, pr = credits_of(p), prompts_of(p)
    lines, seen = [], set()
    for part in plan["parts"]:
        for slot in [sl for s in part["scenes"] for sl in slots_of(pr, s["id"])]:
            x = c.get(slot)
            if not x or x.get("source") in ("upload", None) or x.get("license") == "AI generated":
                continue
            link = x.get("page") or x.get("url") or ""
            if link in seen:
                continue
            seen.add(link)
            who = x.get("author") or ""
            if not who or "Wikimedia" in who or who == "unknown":
                who = re.sub(r"\.(jpe?g|png|tiff?|gif|webp)$", "", (x.get("title") or "")[:45], flags=re.I)
            lic = x.get("license") or x.get("source") or ""
            lic = "CC/PD" if lic.startswith("see page") else lic
            who = who if len(who) <= 50 else who[:47].rstrip(" ,;") + "…"
            lines.append(f"- {who} ({lic or 'see link'}) {link}")
    return ("Image credits:\n" + "\n".join(lines)) if lines else ""


@app.get("/api/projects/{name}/youtube")
def get_youtube(name: str):
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "run plan first")
    yt = {"title": name, "description": "", "hashtags": "", "tags": "", "include_credits": True, "chapters": {},
          "tag_keyword": "", "tag_must": "",
          **read_json(p / "youtube.json", {})}
    chapters, measured = chapters_of(p, plan, yt["chapters"])
    credits = compact_credits(p, plan)
    sfx = sound.credits_text(p) if read_json(p / "render.json", {}).get("o_sound", "agent") == "agent" else ""
    if sfx:  # downloaded sound effects (CC BY must be credited)
        credits = (credits.strip() + "\n\nSound effects:\n" + sfx).strip()
    return {**yt, "chapter_list": chapters, "measured": measured, "text": youtube_text(yt, chapters, credits)}


@app.put("/api/projects/{name}/youtube")
def put_youtube(name: str, body: dict = Body(...)):
    p = proj_dir(name)
    yt = read_json(p / "youtube.json", {})
    for k in ("title", "description", "hashtags", "tags", "include_credits", "chapters"):
        if k in body:
            yt[k] = body[k]
    write_json(p / "youtube.json", yt)
    return get_youtube(name)


TAGS_PROMPT = """You are a YouTube SEO expert for a history documentary channel about fruits and plants.
Video title: "{title}"
Main keyword typed by the creator: "{keyword}"
What the video covers (start of the narration): "{story}"

Use web search to research "{keyword}": its other common names (other languages, Latin name), what people search for
about it on YouTube and Google, and the topics of this story (people, places, eras, uses).
Then write:
- "hashtags": 3-5 hashtags. The FIRST is the fruit itself (e.g. #seabuckthorn), then #foodhistory, then the most
  searched related topics. {must}
- "tags": 15-25 YouTube tags, most important first: the exact keyword, "<keyword> history", other names, Latin name,
  the story's key people/places/events, uses, then broad tags (food history, history of food, food documentary).
  Lower-case except proper names. All tags together must stay under 480 characters.
Return ONLY one code block with a JSON array of one object, no other text:
```json
[{{"hashtags": "#a #b #c", "tags": "tag one, tag two, tag three"}}]
```"""


THUMB_SITES = {"web_gemini": "gemini", "web_chatgpt": "chatgpt", "web_grok": "grok", "gemini": None, "openai": None}
THUMB_PROMPT = """Create a YouTube thumbnail, 16:9 landscape (1280x720), for a history documentary channel.
Video: "{title}" (topic: {topic}).
Follow this exact layout:
1. BACKGROUND (whole frame): a photorealistic close-up of {topic} - several whole pieces plus some cut open to show
   the inside, with fresh leaves, filling the frame, rich natural colors, soft daylight, shallow depth of field.
2. LEFT THIRD: {figure}, painted in the traditional art style of that culture and era (e.g. a Chinese ink-and-wash
   painting for an ancient Chinese monk), shown from the waist up as a clean cut-out over the photo, facing the
   viewer or the text. The painted figure contrasts with the photo background.
3. RIGHT TWO-THIRDS: the title in classic elegant SERIF capitals (Trajan / Cinzel style), white letters with a thin
   dark outline and soft dark shadow, centered in 3 stacked lines:
   {text_rule}
   Keep the text away from the bottom-right corner (YouTube puts the video length there).
Spell every word exactly, no other text anywhere. No logos, no watermark, no borders.{extra}"""


def thumbs_of(name: str):
    d = proj_dir(name) / "output" / "thumbnails"
    fs = sorted(d.glob("*.jpg"), key=lambda f: f.stat().st_mtime, reverse=True) if d.exists() else []
    return [{"name": f.name, "url": f"/files/{name}/output/thumbnails/{f.name}?v={int(f.stat().st_mtime)}",
             "kb": round(f.stat().st_size / 1024)} for f in fs]


@app.post("/api/projects/{name}/youtube/tags")
def gen_tags(name: str, opts: dict = Body(default={})):
    """🏷 AI researches the fruit keyword (with web search) -> hashtags + YouTube tags, saved to youtube.json."""
    p = proj_dir(name)
    site = opts.get("site", "gemini")
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    keyword = (opts.get("keyword") or "").strip() or p.name
    must = (opts.get("must") or "").strip()
    yt = read_json(p / "youtube.json", {})
    yt.update(tag_keyword=keyword, tag_must=must)
    write_json(p / "youtube.json", yt)
    plan = read_json(p / "output" / "plan.json", {"parts": []})
    story = " ".join(s["text"] for pt in plan["parts"] for s in pt["scenes"])[:1500]
    prompt = TAGS_PROMPT.format(title=yt.get("title") or name, keyword=keyword, story=story,
                                must=f"Also include these hashtags at the end: {must}." if must else "")

    def work(job, emit):
        res = studio.parse_json_block(studio.ask(site, prompt, keys(), log=emit))
        if isinstance(res, list):
            res = res[0] if res else {}
        tags = [t.strip() for t in str(res.get("tags") or "").split(",") if t.strip()]
        while tags and len(", ".join(tags)) > 500:  # YouTube limit
            tags.pop()
        tags = list(dict.fromkeys(tags))
        tags_s = ", ".join(tags)
        hs = str(res.get("hashtags") or "").split()
        hs = [h if h.startswith("#") else f"#{h}" for h in hs]
        hs += [h for h in must.split() if h.lower() not in {x.lower() for x in hs}]
        title = read_json(p / "youtube.json", {}).get("title") or name
        _, fitted = studio.fit_title(title, " ".join(hs))
        if len(fitted.split()) < len(hs):
            emit(f"bớt hashtag cho vừa tiêu đề + hashtags ≤ 100 ký tự: {' '.join(hs[len(fitted.split()):])}")
        hs = fitted.split()
        if not tags_s:
            raise RuntimeError("AI không trả về tags")
        cur = read_json(p / "youtube.json", {})
        cur.update(hashtags=" ".join(hs), tags=tags_s)
        write_json(p / "youtube.json", cur)
        emit(f"✓ {len(hs)} hashtags, {len(tags)} tags ({len(tags_s)}/500 ký tự)")

    return start_job("tags", work, key=f"tags:{name}")


@app.get("/api/projects/{name}/thumbnails")
def get_thumbnails(name: str):
    yt = read_json(proj_dir(name) / "youtube.json", {})
    return {"items": thumbs_of(name), "text": yt.get("thumb_text", ""), "idea": yt.get("thumb_idea", "")}


@app.post("/api/projects/{name}/thumbnail")
def make_thumbnail(name: str, opts: dict = Body(default={})):
    """🖼 AI makes a YouTube thumbnail WITH the hook text drawn on it -> output/thumbnails/*.jpg (1280x720, < 2 MB)."""
    p = proj_dir(name)
    site = opts.get("site", "web_gemini")
    if site not in THUMB_SITES:
        raise HTTPException(400, "site must be " + "/".join(THUMB_SITES))
    text, idea = (opts.get("text") or "").strip(), (opts.get("idea") or "").strip()
    yt = read_json(p / "youtube.json", {})
    yt.update(thumb_text=text, thumb_idea=idea)
    write_json(p / "youtube.json", yt)
    lines = [x.strip() for x in re.split(r"\s*[|/\n]\s*", text) if x.strip()] if text else []
    if len(lines) == 1:  # "THE SWEET HISTORY OF MONK FRUIT" -> split at the last " of "
        m = re.match(r"(?i)(.+?)\s+(of)\s+(.+)$", lines[0])
        lines = [m.group(1), m.group(2).lower(), m.group(3)] if m else lines
    if lines:
        rule = "\n   ".join(f'line {i + 1}: "{ln}"' for i, ln in enumerate(lines))
        rule += ("\n   The LAST line is the biggest (about twice the size); a short middle word like \"of\" is small"
                 " italic script.")
    else:
        rule = (f'line 1: "THE <ONE ADJECTIVE> HISTORY" (pick an intriguing adjective for this story, e.g. SWEET, DARK,'
                f' STRANGE, SECRET)\n   line 2: "of" in small italic script\n   line 3: "{p.name.upper()}" - the'
                f' biggest line, about twice the size of line 1')
    prompt = THUMB_PROMPT.format(
        title=yt.get("title") or f"The History of {p.name}", topic=p.name, text_rule=rule,
        figure=idea or f"the most important historical person in the story of {p.name} (pick one that fits the video)",
        extra="")
    n = max(1, min(4, int(opts.get("n") or 1)))

    def work(job, emit):
        from io import BytesIO
        from PIL import Image, ImageOps
        import browser_ai
        out = p / "output" / "thumbnails"
        out.mkdir(parents=True, exist_ok=True)
        for i in range(n):
            if job["cancel"]:
                break
            emit(f"thumbnail {i + 1}/{n}: {site}…")
            try:
                if THUMB_SITES[site]:
                    web = THUMB_SITES[site]
                    data = browser_ai.generate(web, prompt, log=emit, raw=True, aspect="16:9",
                                               cancel=lambda: job["cancel"], **browser_ai.cfg(keys(), web))
                else:
                    data = sources.generate(site, prompt, {**keys(), "_ASPECT": "16:9"})
                img = ImageOps.fit(Image.open(BytesIO(data)).convert("RGB"), (1280, 720), Image.LANCZOS)
                f = out / f"thumb_{time.strftime('%Y%m%d_%H%M%S')}_{i + 1}.jpg"
                for q in (92, 85, 75):  # YouTube limit: 2 MB
                    img.save(f, "JPEG", quality=q, optimize=True)
                    if f.stat().st_size < 2_000_000:
                        break
                emit(f"✓ {f.name}")
            except Exception as e:  # noqa: BLE001
                emit(f"lỗi: {e}")
            job["progress"] = (i + 1) / n
        job["result"] = thumbs_of(name)

    return start_job("thumbnail", work, key=f"thumb:{name}")


@app.delete("/api/projects/{name}/thumbnails/{fname}")
def del_thumbnail(name: str, fname: str):
    f = proj_dir(name) / "output" / "thumbnails" / Path(fname).name
    if f.exists():
        f.unlink()
    return {"items": thumbs_of(name)}


# ----------------------------------------------------------------- 🖼 thumbnail designer (thumbs.py)
FONT_DIR = HERE / "static" / "fonts"


@app.get("/fonts/{fname}")
def get_font(fname: str):
    f = FONT_DIR / Path(fname).name
    if not f.is_file():
        raise HTTPException(404, "no such font")
    return FileResponse(f, headers={"Cache-Control": "max-age=86400"})


@app.get("/api/thumb_templates")
def get_thumb_templates():
    return {"items": thumbs.load_templates(), "fonts": thumbs.FONTS}


@app.post("/api/thumb_templates")
def save_thumb_template(t: dict = Body(...)):
    try:
        return {"items": thumbs.upsert_template(t)}
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.delete("/api/thumb_templates/{tid}")
def del_thumb_template(tid: str):
    return {"items": thumbs.delete_template(tid)}


def thumb_bgs(name: str):
    """Pictures usable as a thumbnail background: AI backgrounds / uploads / video frames (output/thumb_bg),
    then the project's own pictures."""
    p = proj_dir(name)
    url = lambda f: f"/files/{name}/{f.relative_to(p).as_posix()}?v={int(f.stat().st_mtime)}"
    d = p / "output" / "thumb_bg"
    own = sorted(d.glob("*.jpg"), key=lambda f: f.stat().st_mtime, reverse=True) if d.exists() else []
    group = lambda f: {"ai": "AI", "up": "tải lên", "frame": "khung hình video"}.get(f.name.split("_")[0], "khác")
    pics = sorted(f for f in (p / "pics").glob("*") if f.suffix.lower() in vidgen.IMG_EXT) if (p / "pics").exists() else []
    return [{"url": url(f), "name": f.name, "group": group(f)} for f in own] + \
           [{"url": url(f), "name": f.name, "group": "ảnh dự án"} for f in pics]


@app.get("/api/projects/{name}/thumb_bgs")
def get_thumb_bgs(name: str):
    p = proj_dir(name)
    yt = read_json(p / "youtube.json", {})
    design = read_json(p / "output" / "thumb_design.json", None)
    return {"items": thumb_bgs(name), "design": design, "title": yt.get("title") or f"The History of {p.name}"}


@app.post("/api/projects/{name}/thumb_bg/upload")
async def upload_thumb_bg(name: str, file: UploadFile = File(...)):
    from PIL import Image
    p = proj_dir(name)
    try:
        img = Image.open(io.BytesIO(await file.read()))
    except Exception:  # noqa: BLE001
        raise HTTPException(400, "không đọc được ảnh")
    f = thumbs.save_jpeg(img, p / "output" / "thumb_bg" / f"up_{time.strftime('%Y%m%d_%H%M%S')}.jpg")
    return {"items": thumb_bgs(name), "url": f"/files/{name}/output/thumb_bg/{f.name}?v={int(f.stat().st_mtime)}"}


@app.post("/api/projects/{name}/thumb_bg/frames")
def thumb_frames(name: str, opts: dict = Body(default={})):
    """Grab n evenly spaced frames from the rendered video as background candidates."""
    p = proj_dir(name)
    v = p / "output" / "video.mp4"
    if not v.exists():
        raise HTTPException(400, "chưa có output/video.mp4 — render trước")
    n = max(1, min(16, int(opts.get("n") or 8)))
    dur = vidgen.duration(v)
    d = p / "output" / "thumb_bg"
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("frame_*.jpg"):
        old.unlink()
    for i in range(n):
        t = dur * (i + 0.5) / n
        vidgen.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(v),
                    "-frames:v", "1", "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
                    "-q:v", "3", str(d / f"frame_{i + 1:02d}_{int(t)}s.jpg")])
    return {"items": thumb_bgs(name)}


@app.delete("/api/projects/{name}/thumb_bg/{fname}")
def del_thumb_bg(name: str, fname: str):
    f = proj_dir(name) / "output" / "thumb_bg" / Path(fname).name
    if f.exists():
        f.unlink()
    return {"items": thumb_bgs(name)}


def story_of(p: Path, n=2500):
    plan = read_json(p / "output" / "plan.json", {"parts": []})
    return " ".join(s["text"] for pt in plan["parts"] for s in pt["scenes"])[:n]


def _thumb_ask(name, opts, prompt_tpl, kind, label):
    p = proj_dir(name)
    site = opts.get("site", "chatgpt")
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    yt = read_json(p / "youtube.json", {})
    prompt = prompt_tpl.format(title=yt.get("title") or f"The History of {p.name}", topic=p.name, story=story_of(p))

    def work(job, emit):
        res = studio.parse_json_block(studio.ask(site, prompt, {**keys(), "_CANCEL": lambda: job["cancel"]}, log=emit))
        if not isinstance(res, list) or not res:
            raise RuntimeError("AI không trả về danh sách")
        job["result"] = res
        emit(f"✓ {len(res)} {label}")

    return start_job(kind, work, key=f"{kind}:{name}", heavy=False)


@app.post("/api/projects/{name}/thumb_hooks")
def thumb_hooks(name: str, opts: dict = Body(default={})):
    """💡 5 hooks of 2-3 words from the script (text only, no image)."""
    return _thumb_ask(name, opts, thumbs.HOOKS_PROMPT, "thumb_hooks", "hook")


@app.post("/api/projects/{name}/thumb_characters")
def thumb_characters(name: str, opts: dict = Body(default={})):
    """🧑 4-6 people from the script who could stand next to the fruit, surprising ones marked."""
    return _thumb_ask(name, opts, thumbs.CHARACTERS_PROMPT, "thumb_chars", "nhân vật")


def paint_thumb_bgs(p: Path, name: str, site: str, tpl: dict, character: str, n: int, job, emit):
    """AI paints n thumbnail backgrounds for a template (no text) -> output/thumb_bg/ai_*.jpg; returns their urls."""
    import browser_ai
    prompt = thumbs.bg_prompt(tpl, p.name, character)
    made = []
    for i in range(n):
        if job["cancel"]:
            break
        emit(f"nền {i + 1}/{n}: {site}…")
        try:
            if THUMB_SITES[site]:
                web = THUMB_SITES[site]
                data = browser_ai.generate(web, prompt, log=emit, raw=True, aspect="16:9",
                                           cancel=lambda: job["cancel"], **browser_ai.cfg(keys(), web))
            else:
                data = sources.generate(site, prompt, {**keys(), "_ASPECT": "16:9"})
            data = thumbs.clean_background(data, crop_watermark=site in ("web_gemini", "gemini"))
            f = p / "output" / "thumb_bg" / f"ai_{time.strftime('%Y%m%d_%H%M%S')}_{i + 1}.jpg"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
            made.append(f"/files/{name}/output/thumb_bg/{f.name}?v={int(f.stat().st_mtime)}")
            emit(f"✓ {f.name}")
        except Exception as e:  # noqa: BLE001
            emit(f"lỗi: {e}")
        job["progress"] = (i + 1) / n
    return made


@app.post("/api/projects/{name}/thumb_auto")
def thumb_auto(name: str, opts: dict = Body(default={})):
    """✨ The whole thumbnail in one click: the text AI (Gemini by default) reads the story and picks 5 hooks, the
    layout and a surprising character; then the image AI paints n backgrounds for that layout. The page then puts the
    best hook on every background with the real fonts and saves them (output/thumbnails)."""
    p = proj_dir(name)
    site, img_site = opts.get("site", "gemini"), opts.get("img_site", "web_gemini")
    if site not in AI_SITES or img_site not in THUMB_SITES:
        raise HTTPException(400, "AI không hợp lệ")
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "chưa có kịch bản / giọng đọc")
    yt = read_json(p / "youtube.json", {})
    tpls = thumbs.load_templates()
    listing = "\n".join(f"   - {t['id']}: {t['name']} (best for: {t.get('best', '')})"
                         f"{' [shows a person]' if t.get('character') not in (None, 'none') else ''}" for t in tpls)
    story = "\n".join(f"Part {pt['num']} ({pt['title']}): " + " ".join(s["text"] for s in pt["scenes"])[:420]
                       for pt in plan["parts"])
    prompt = thumbs.PLAN_PROMPT.format(title=yt.get("title") or f"The History of {p.name}", topic=p.name,
                                       templates=listing, story=story)
    n = max(1, min(4, int(opts.get("n") or 2)))

    def work(job, emit):
        emit(f"1/2 {site}: chọn hook, mẫu và nhân vật (đọc cả kịch bản)…")
        res = studio.parse_json_block(studio.ask(site, prompt, {**keys(), "_CANCEL": lambda: job["cancel"]}, log=emit))
        if not isinstance(res, dict) or not res.get("hooks"):
            raise RuntimeError("AI không trả về hook")
        tpl = next((t for t in tpls if t["id"] == res.get("template")), None) or tpls[0]
        hooks = [h for h in res["hooks"] if isinstance(h, dict) and h.get("hook")][:5]
        char = (res.get("character") or "").strip() if tpl.get("character") not in (None, "none") else ""
        emit(f"✓ hook: {hooks[0]['hook']} · mẫu: {tpl['name']}" + (f" · nhân vật: {char[:80]}" if char else ""))
        if res.get("why"):
            emit("  " + res["why"])
        emit(f"2/2 {img_site}: vẽ {n} nền…")
        made = paint_thumb_bgs(p, name, img_site, tpl, char, n, job, emit)
        if not made:
            raise RuntimeError("không vẽ được nền nào (xem log)")
        job["result"] = {"hooks": hooks, "hook": hooks[0]["hook"], "template": tpl["id"], "character": char,
                         "made": made, "items": thumb_bgs(name)}

    return start_job("thumbnail", work, key=f"thumbauto:{name}")


@app.post("/api/projects/{name}/thumb_bg/ai")
def thumb_bg_ai(name: str, opts: dict = Body(default={})):
    """🎨 AI paints n backgrounds that follow a template's layout (empty side for the text, no text at all)."""
    p = proj_dir(name)
    site = opts.get("site", "web_chatgpt")
    if site not in THUMB_SITES:
        raise HTTPException(400, "site must be " + "/".join(THUMB_SITES))
    tpl = next((t for t in thumbs.load_templates() if t["id"] == opts.get("template")), None) or opts.get("tpl")
    if not tpl:
        raise HTTPException(400, "chưa chọn mẫu")
    prompt = thumbs.bg_prompt(tpl, p.name, (opts.get("character") or "").strip())
    n = max(1, min(4, int(opts.get("n") or 2)))

    def work(job, emit):
        import browser_ai
        made = []
        for i in range(n):
            if job["cancel"]:
                break
            emit(f"nền {i + 1}/{n}: {site}…")
            try:
                if THUMB_SITES[site]:
                    web = THUMB_SITES[site]
                    data = browser_ai.generate(web, prompt, log=emit, raw=True, aspect="16:9",
                                               cancel=lambda: job["cancel"], **browser_ai.cfg(keys(), web))
                else:
                    data = sources.generate(site, prompt, {**keys(), "_ASPECT": "16:9"})
                data = thumbs.clean_background(data, crop_watermark=site in ("web_gemini", "gemini"))
                f = p / "output" / "thumb_bg" / f"ai_{time.strftime('%Y%m%d_%H%M%S')}_{i + 1}.jpg"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
                made.append(f"/files/{name}/output/thumb_bg/{f.name}?v={int(f.stat().st_mtime)}")
                emit(f"✓ {f.name}")
            except Exception as e:  # noqa: BLE001
                emit(f"lỗi: {e}")
            job["progress"] = (i + 1) / n
        job["result"] = {"made": made, "items": thumb_bgs(name)}

    return start_job("thumbnail", work, key=f"thumbbg:{name}")


@app.post("/api/projects/{name}/thumb_save")
async def thumb_save(name: str, file: UploadFile = File(...), design: str = Form("{}"), label: str = Form("")):
    """💾 Save exactly what the canvas shows: 1280x720 JPG < 2 MB in output/thumbnails, plus its design (JSON),
    which also becomes the editor's last design for this project."""
    from PIL import Image
    p = proj_dir(name)
    try:
        img = Image.open(io.BytesIO(await file.read()))
        d = json.loads(design or "{}")
    except Exception:  # noqa: BLE001
        raise HTTPException(400, "ảnh / thiết kế hỏng")
    tag = re.sub(r"[^a-z0-9\-]+", "-", label.lower()).strip("-")[:30]
    stem = f"thumb_{time.strftime('%Y%m%d_%H%M%S')}" + (f"_{tag}" if tag else "")
    f = thumbs.save_jpeg(img, p / "output" / "thumbnails" / f"{stem}.jpg")
    write_json(p / "output" / "thumbnails" / "designs" / f"{stem}.json", d)
    write_json(p / "output" / "thumb_design.json", d)
    return {"items": thumbs_of(name), "name": f.name, "kb": round(f.stat().st_size / 1024)}


@app.post("/api/projects/{name}/thumb_design")
def save_thumb_design(name: str, d: dict = Body(...)):
    """Editor state autosave (so a reload keeps the words, template and background)."""
    write_json(proj_dir(name) / "output" / "thumb_design.json", d)
    return {"ok": True}


@app.get("/api/projects/{name}/credits")
def get_credits(name: str):
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", None)
    if plan:
        write_credits(p, plan)
    f = p / "output" / "credits.txt"
    return {"text": f.read_text(encoding="utf-8") if f.exists() else ""}


# ----------------------------------------------------------------- ⓪ ideas / script / voices
AI_SITES = ("chatgpt", "gemini", "grok", "api_gemini", "api_openai")


@app.get("/api/ideas")
def get_ideas():
    k = keys()
    return {"ideas": read_json(studio.IDEAS_FILE, {}).get("ideas", []), "voices": studio.VOICES,
            "youtube_key": bool(k.get("YOUTUBE_API_KEY")), "done": done_all(),
            "angles": {a: v[0] for a, v in studio.ANGLES.items()},
            "api_keys": {s: bool(k.get(n)) for s, n in studio.API_SITES.items()}}


@app.post("/api/ideas")
def suggest_ideas(site: str = Body("gemini", embed=True), n: int = Body(12, embed=True),
                  fruit: str = Body("", embed=True), angle: str = Body("auto", embed=True)):
    """✨ n ideas: different fruits, or (fruit given) n different videos about that one fruit; in the chosen angle."""
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    fruit = (fruit or "").strip()
    def work(job, emit):
        subject = (studio.IDEAS_ONE_FRUIT.format(fruit=fruit, n=n) if fruit else
                   studio.IDEAS_ANY_FRUIT.format(n=n, done=", ".join(done_all()) or "none"))
        prompt = studio.IDEAS_PROMPT.format(n=n, angle=studio.angle(angle)[1], subject=subject)
        text = studio.ask(site, prompt, keys(), log=emit)
        ideas = studio.parse_json_block(text)
        for x in ideas:
            if x.get("angle") not in studio.ANGLES:
                x["angle"] = angle if angle in studio.ANGLES else "auto"
        write_json(studio.IDEAS_FILE, {"ideas": ideas, "site": site, "at": time.strftime("%Y-%m-%d %H:%M")})
        emit(f"{len(ideas)} gợi ý")

    return start_job("ideas", work, key="ideas")


@app.post("/api/ideas/youtube")
def ideas_youtube(topics: list = Body(..., embed=True)):
    key = keys().get("YOUTUBE_API_KEY")
    if not key:
        raise HTTPException(400, "cần YOUTUBE_API_KEY (tab ⚙)")
    data = read_json(studio.IDEAS_FILE, {"ideas": []})

    def work(job, emit):
        for i, t in enumerate(topics[:20]):
            emit(f"YouTube: {t}…")
            res = studio.youtube_check(t, key)
            for idea in data["ideas"]:
                if idea.get("fruit") == t:
                    idea["yt"] = res
            job["progress"] = (i + 1) / len(topics)
        write_json(studio.IDEAS_FILE, data)

    return start_job("youtube", work, key="youtube")


@app.post("/api/ideas/research")
def research_idea(opts: dict = Body(...)):
    """🔎 A fruit typed by the user: real YouTube competitors (Data API) + AI analysis (angle, titles, hashtags).
    Every title + hashtags stays within 100 characters. Saved at the top of the idea list."""
    fruit = (opts.get("fruit") or "").strip()
    if not fruit:
        raise HTTPException(400, "nhập tên quả")
    site = opts.get("site", "gemini")
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    key = keys().get("YOUTUBE_API_KEY")

    def work(job, emit):
        yt = None
        if key:
            emit(f"YouTube: tìm video đối thủ về {fruit}…")
            yt = studio.youtube_check(fruit, key)
            emit(f"{yt['verdict'][0]} {yt['verdict'][1]} ({yt['long_count']} video dài liên quan)")
        else:
            emit("⚠ chưa có YOUTUBE_API_KEY — AI tự tìm đối thủ bằng web search")
        comp = "\n".join(f"{v['views']:,} | {v['minutes']} | {v['date']} | {v['channel']} | {v['title']}"
                         for v in (yt or {}).get("competitors", [])) or "(no data - search YouTube yourself)"
        prompt = studio.RESEARCH_PROMPT.format(fruit=fruit, competitors=comp, tmax=80,
                                               angle=studio.angle(opts.get("angle"))[1])
        emit("AI phân tích đối thủ + đề xuất góc kể…")
        res = studio.parse_json_block(studio.ask(site, prompt, keys(), log=emit))
        r = res[0] if res else {}
        tag = "#" + re.sub(r"[^a-z0-9]", "", studio._plain(fruit).lower())
        hs = str(r.get("hashtags") or "").split() or [tag, "#foodhistory"]
        titles = []
        for t in r.get("titles") or []:
            t2, h2 = studio.fit_title(t, " ".join(hs))
            titles.append({"title": t2, "hashtags": h2, "len": len(f"{t2} {h2}".strip())})
        idea = {"fruit": r.get("fruit") or fruit, "title": titles[0]["title"] if titles else "",
                "hashtags": titles[0]["hashtags"] if titles else " ".join(hs), "titles": titles,
                "hook": r.get("hook", ""), "why_now": r.get("why_now", ""), "covered": r.get("covered", ""),
                "angle_note": r.get("angle", ""), "angle": opts.get("angle") if opts.get("angle") in studio.ANGLES else "auto",
                "yt": yt, "researched": True, "facts": editorial.facts(r.get("facts"))}
        emit(f"{len(idea['facts'])} dẫn chứng đề xuất. Mở nguồn và đối chiếu trước khi dùng.")
        data = read_json(studio.IDEAS_FILE, {"ideas": []})
        low = idea["fruit"].lower()
        data["ideas"] = [idea] + [x for x in data.get("ideas", []) if (x.get("fruit") or "").lower() not in (low, fruit.lower())]
        write_json(studio.IDEAS_FILE, data)
        job["result"] = idea
        emit("✓ xong — xem thẻ đầu tiên")

    return start_job("ideas", work, key=f"research:{fruit.lower()}")


SCRIPT_AGENTS = ("codex", "claude", "antigravity")


def dossier(p):
    return read_json(p / "documentary" / "research.json", {})


@app.put("/api/projects/{name}/research")
def save_research(name: str, body: dict = Body(...)):
    p = proj_dir(name)
    rows = body.get("facts", [])
    clean = editorial.facts(rows, reviewed=True)
    if not isinstance(rows, list) or len(clean) != len(rows):
        raise HTTPException(400, "Mỗi dẫn chứng cần nội dung và URL http(s) hợp lệ, không trùng nhau.")
    minutes = float(body.get("minutes") or 9)
    if not 2 <= minutes <= 30:
        raise HTTPException(400, "Độ dài cần từ 2 đến 30 phút.")
    doc = dict(facts=clean, minutes=minutes)
    write_json(p / "documentary" / "research.json", doc)
    return doc


def editorial_status(p, md):
    doc = dossier(p)
    text = md.read_text(encoding="utf-8")
    pts = vidgen.parse_script(md)
    ends = re.findall(r"^##\s*Part[^\n]*?\d+:\d+\s*[-–—]\s*(\d+):(\d+)", text, re.M | re.I)
    target = doc.get("minutes") or (round(int(ends[-1][0]) + int(ends[-1][1]) / 60, 1) if ends else 9)
    stats = studio.estimate(p, pts)
    title = read_json(p / "youtube.json", {}).get("title", p.name)
    key = editorial.digest([editorial.REVIEW, text, doc, title, stats])
    saved = read_json(p / "documentary" / "review.json", {})
    current = saved.get("key") == key
    return dict(key=key, title=title, stats=stats, target=target, reviewed=current,
                issues=editorial.local_review(pts, stats, target, doc),
                review=saved.get("rows", []) if current else [])


@app.post("/api/projects/{name}/script/review")
def review_script(name: str, opts: dict = Body(default={})):
    p = proj_dir(name)
    site = opts.get("site", "gemini")
    if site not in AI_SITES:
        raise HTTPException(400, "Chọn một AI chat để đánh giá.")
    md = next((p / "texts").glob("*.md"), None)
    if not md or lint_of(md) is None:
        raise HTTPException(400, "Cần kịch bản có tiêu đề ## Part 01.")

    def work(job, emit):
        report = editorial_status(p, md)
        if report["reviewed"] and not opts.get("force"):
            emit("Giữ đánh giá vì nội dung chưa đổi.")
        else:
            doc = dossier(p)
            prompt = editorial.review_prompt(md.read_text(encoding="utf-8"), doc, report["title"],
                                             report["stats"], report["target"])
            emit("Đang kiểm tra câu chuyện, bối cảnh lịch sử và đoạn kết…")
            answer = studio.ask(site, prompt, keys(), log=emit)
            if job["cancel"] or report["key"] != editorial_status(p, md)["key"]:
                raise RuntimeError("Dữ liệu đã thay đổi hoặc đã hủy. Không lưu đánh giá cũ.")
            rows = [] if re.fullmatch(r"\s*(?:```(?:json)?\s*)?\[\s*\]\s*(?:```)?\s*", answer) else studio.parse_json_block(answer)
            result = editorial.review_rows(rows, vidgen.parse_script(md), doc)
            write_json(p / "documentary" / "review.json", dict(key=report["key"], rows=result))
            emit(f"✓ Có {len(result)} góp ý. Kịch bản vẫn giữ nguyên.")
        job["result"] = editorial_status(p, md)

    return start_job("script", work, key=f"review:{name}")


def script_prompt(p: Path, opts: dict):
    """mode new: the channel's script rules (+ the creator's request); mode revise: current script + request."""
    topic, req = (opts.get("topic") or p.name).strip(), (opts.get("request") or "").strip()
    evidence = editorial.brief(dossier(p))
    if opts.get("mode") == "revise":
        f = p / "texts" / "script.md"
        if not f.exists():
            raise HTTPException(400, "chưa có kịch bản để sửa — bấm 📝 Tạo kịch bản mới")
        if not req:
            raise HTTPException(400, "viết yêu cầu sửa vào ô 'Yêu cầu của bạn'")
        return studio.REVISE_PROMPT.format(topic=topic, request=req, script=f.read_text(encoding="utf-8").strip()) + evidence
    minutes = float(opts.get("minutes") or 9)
    parts = int(opts.get("parts") or 10)
    cfg = studio.voice_cfg(p)
    budget = round(max(minutes * 0.8, minutes - parts * (cfg["pad_start"] + cfg["pad_end"] + 4 * cfg["pause_scale"]) / 60)
                   * 143 * cfg["speed"])
    ang = studio.angle(opts.get("angle"))
    prompt = studio.SCRIPT_PROMPT.format(topic=topic, title=opts.get("title") or topic.title(),
                                         angle=ang[1], coverage=ang[2],
                                         parts=parts, minutes=minutes, budget=budget,
                                         next_line="Only end on a question if it earns a genuine response.",
                                         used_openings=studio.used_openings(p.parent, skip=p.name))
    return prompt + evidence + (studio.REQUEST_BLOCK.format(request=req) if req else "")


@app.post("/api/projects/{name}/script/generate")
def gen_script(name: str, opts: dict = Body(...)):
    """📝 new script / ✍ revise by the creator's request, by a chat AI or an agent (Codex/Claude headless, Antigravity pasted)."""
    site = opts.get("site", "chatgpt")
    if site not in AI_SITES + SCRIPT_AGENTS:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES + SCRIPT_AGENTS))
    p = proj_dir(name.strip())
    topic = (opts.get("topic") or name).strip()
    prompt = script_prompt(p, opts)
    verb = "sửa" if opts.get("mode") == "revise" else "viết"
    if site in SCRIPT_AGENTS:
        ad = p / "agent_script"
        ad.mkdir(exist_ok=True)
        (ad / "script.md").unlink(missing_ok=True)
        full = prompt + studio.AGENT_SCRIPT_OUT
        (ad / "SCRIPT_PROMPT.md").write_text(full, encoding="utf-8")
        if site == "antigravity":
            try:
                agents.open_antigravity(p, keys())
                opened = "Antigravity"
            except Exception as e:
                opened = f"(không mở được Antigravity: {e})"
            return {"prompt_only": True, "opened": opened, "full": full,
                    "short": "Read agent_script/SCRIPT_PROMPT.md and follow it exactly. "
                             "Write the script to agent_script/script.md and change nothing else."}

    def work(job, emit):
        for sub in ("texts", "voices", "pics"):
            (p / sub).mkdir(parents=True, exist_ok=True)
        job["progress"] = 0.1
        if site in SCRIPT_AGENTS:
            emit(f"1/3 {agents.AGENTS[site]} {verb} kịch bản \"{topic}\" (prompt: agent_script/SCRIPT_PROMPT.md)…")
            agents.run_agent(site, p, HERE / "music", emit, job, keys(), task="script", text=full,
                             want="agent_script/script.md", reply=p / "agent_script" / f"reply_{site}.md")
            raw = (p / "agent_script" / "script.md").read_text(encoding="utf-8")
        else:
            emit(f"1/3 Đang nhờ AI ({site}) {verb} kịch bản \"{topic}\" — thường mất 1–3 phút…")
            raw = studio.ask(site, prompt, keys(), log=emit)
        install_script(p, raw, opts, job, emit)

    return start_job("script", work, key=f"script:{name}")


@app.post("/api/projects/{name}/script/import_agent")
def import_agent_script(name: str, opts: dict = Body(default={})):
    """📥 Take the script Antigravity wrote to agent_script/script.md."""
    p = proj_dir(name)
    f = p / "agent_script" / "script.md"
    if not f.exists():
        raise HTTPException(400, "chưa thấy agent_script/script.md — agent viết xong chưa?")

    def work(job, emit):
        install_script(p, f.read_text(encoding="utf-8"), opts, job, emit)

    return start_job("script", work, key=f"script:{name}")


def install_script(p: Path, raw: str, opts: dict, job, emit):
    """The AI's answer -> texts/script.md (old one -> .bak), format + read-aloud check, title/hashtags.
    The format is checked first, so a bad answer never replaces the current script."""
    text = studio.normalize_script(raw)
    job["progress"] = 0.8
    emit("2/3 AI đã trả lời, đang lưu và kiểm tra…")
    (p / "texts").mkdir(parents=True, exist_ok=True)
    tmp = p / "texts" / "_new_script.tmp"
    tmp.write_text(text, encoding="utf-8")
    try:
        ok = vidgen.parse_script(tmp)
    except Exception:
        ok = None
    finally:
        tmp.unlink(missing_ok=True)
    if not ok:
        bad = p / "agent_script" / "bad_answer.md"
        bad.parent.mkdir(exist_ok=True)
        bad.write_text(text, encoding="utf-8")
        raise RuntimeError("AI trả lời sai định dạng (không thấy '## Part'). Kịch bản cũ giữ nguyên; câu trả lời lưu ở agent_script/bad_answer.md.")
    had_old = any((p / "texts").glob("*.md"))
    for old in (p / "texts").glob("*.md"):
        old.replace(old.with_suffix(".md.bak"))
    f = p / "texts" / "script.md"
    f.write_text(text, encoding="utf-8")
    parts = vidgen.parse_script(f)
    stats = studio.estimate(p, parts)
    emit(f"3/3 ✓ {len(parts)} part, {stats['words']} từ (~{stats['minutes']} phút đọc) → texts/script.md")
    warn = studio.script_lint(f)
    job["result"] = {**stats, "lint": len(warn), "backup": had_old}
    emit("✓ Kiểm tra đọc to: ổn" if not warn else "⚠ Kiểm tra đọc to (bấm ✨ AI sửa chỗ bị cảnh báo, hoặc sửa tay):\n  " + "\n  ".join(warn))
    yt = read_json(p / "youtube.json", {})
    if opts.get("title") and not yt.get("title"):
        yt["title"] = opts["title"]
    if opts.get("hashtags") and not yt.get("hashtags"):
        yt["hashtags"] = opts["hashtags"]
    write_json(p / "youtube.json", yt)


@app.post("/api/projects/{name}/script/polish")
def polish_script(name: str, opts: dict = Body(default={})):
    """Read-aloud check, then AI rewrites only the flagged parts (facts and [pause 1s] picture cuts kept)."""
    site = opts.get("site", "gemini")
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    p = proj_dir(name)
    f = p / "texts" / "script.md"
    if not f.exists():
        raise HTTPException(400, "chưa có kịch bản")

    def work(job, emit):
        warn = studio.script_lint(f)
        nums = [int(x) for x in (opts.get("parts") or [])] or studio.lint_parts(warn)
        job["result"] = {"before": len(warn), "after": len(warn), "parts": [], "changes": [], "moved_cuts": []}
        if not nums:
            return emit("✓ Kiểm tra đọc to: ổn — không có gì cần sửa")
        job["progress"] = 0.1
        emit(f"1/3 Gửi {len(nums)} part bị cảnh báo cho AI ({site}): part {', '.join(map(str, nums))}…")
        text = f.read_text(encoding="utf-8")
        secs = studio.part_sections(text)
        prompt = studio.POLISH_PROMPT.format(
            topic=p.name, problems="\n".join(w for w in warn if studio.lint_parts([w]) and studio.lint_parts([w])[0] in nums) or "-",
            parts="\n\n".join(secs[n][2] + "\n\n" + secs[n][3].strip() for n in nums if n in secs))
        report = editorial_status(p, f)
        if opts.get("review_key") and report["key"] != opts["review_key"]:
            raise RuntimeError("Đánh giá đã cũ. Đánh giá lại trước khi sửa.")
        fixes = [x for x in report.get("review", []) if x["part"] in nums] if opts.get("review_key") else []
        if fixes:
            prompt += "\nEditorial notes for the selected parts. Preserve supported facts and do not invent new ones.\n"
            prompt += json.dumps(fixes, ensure_ascii=False) + editorial.brief(dossier(p))
        reply = studio.normalize_script(studio.ask(site, prompt, keys(), log=emit))
        job["progress"] = 0.8
        emit("2/3 AI đã trả lời, đang ghép vào kịch bản…")
        new = {pt: sec[3] for pt, sec in studio.part_sections(reply).items() if pt in nums and sec[3].strip()}
        if f.read_text(encoding="utf-8") != text:
            raise RuntimeError("Kịch bản vừa thay đổi. Đã giữ bản mới nhất.")
        if not new:
            raise RuntimeError("AI trả lời sai định dạng (không thấy '## Part'). Thử lại hoặc sửa tay.")
        f.replace(f.with_suffix(".md.bak"))
        f.write_text(studio.replace_part_bodies(text, new), encoding="utf-8")
        left = studio.script_lint(f)
        moved = [n for n in sorted(new) if len(studio.long_pauses(secs[n][3])) != len(studio.long_pauses(new[n]))]
        job["result"] = {"before": len(warn), "after": len(left), "parts": sorted(new), "moved_cuts": moved,
                         "changes": [{"num": n, "items": studio.part_changes(secs[n][3], new[n])} for n in sorted(new)]}
        emit(f"3/3 ✓ Đã viết lại part {', '.join(map(str, sorted(new)))} · cảnh báo {len(warn)} → {len(left)} "
             "(bản cũ: texts/script.md.bak)")
        if moved:
            emit(f"⚠ Part {', '.join(map(str, moved))}: số chỗ [pause 1s] (chỗ chuyển ảnh) đã đổi — xem lại")

    return start_job("script", work, key=f"script:{name}")


@app.get("/api/projects/{name}/script")
def get_script(name: str):
    p = proj_dir(name)
    md = next((p / "texts").glob("*.md"), None) if (p / "texts").exists() else None
    lint = lint_of(md)
    return {"name": md.name if md else None, "text": md.read_text(encoding="utf-8") if md else "", "lint": lint,
            "dossier": dossier(p), "editorial": editorial_status(p, md) if lint is not None else None}


def lint_of(md):
    """Read-aloud warnings for the script tab (None = no script or not in the Part format yet)."""
    try:
        return studio.script_lint(md) if md else None
    except Exception:  # noqa: BLE001
        return None


@app.post("/api/projects/{name}/prompts/generate")
def gen_prompts(name: str, opts: dict = Body(default={})):
    """AI researches every scene and writes a search query + context-rich image prompt(s)."""
    p = proj_dir(name)
    site = opts.get("site", "gemini")
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "run plan first")
    pr = prompts_of(p)
    only = None
    if opts.get("mode") == "missing":  # scenes that still have an empty image slot
        only = {s["id"] for part in plan["parts"] for s in part["scenes"]
                if any(not vidgen.find_image(p / "pics", sl) for sl in slots_of(pr, s["id"]))}
    yt = read_json(p / "youtube.json", {})
    title = yt.get("title") or f"The History of {p.name}"
    batches = studio.scene_batches(plan, pr, only)
    if not batches:
        raise HTTPException(400, "không có cảnh nào cần làm")

    def work(job, emit):
        bak = p / "prompts.json.bak"
        if (p / "prompts.json").exists():
            bak.write_text((p / "prompts.json").read_text(encoding="utf-8"), encoding="utf-8")
        done = 0
        for k, (lines, counts) in enumerate(batches):
            emit(f"Nhóm {k + 1}/{len(batches)}: {len(counts)} cảnh…")
            prompt = studio.SCENE_PROMPT.format(rules=studio.IMAGE_RULES, title=title, topic=p.name, style=pr["style"], scenes=lines,
                                                context=opts.get("context") or yt.get("description", "")[:600] or "-")
            rows = studio.parse_json_block(studio.ask(site, prompt, keys(), log=emit))
            d = prompts_of(p)  # re-read: the user may edit other scenes meanwhile
            for row in rows:
                sid = row.get("id")
                if sid not in counts:
                    continue
                if row.get("query"):
                    d["queries"][sid] = row["query"].strip()
                for j, txt in enumerate((row.get("prompts") or [])[:counts[sid]]):
                    d["scenes"][vidgen.shot_id(sid, j + 1)] = txt.strip()
                done += 1
            write_json(p / "prompts.json", d)
            job["progress"] = (k + 1) / len(batches)
        emit(f"✓ {done} cảnh có từ khoá + prompt mới (bản cũ: prompts.json.bak)")

    return start_job("prompts", work, key=f"prompts:{name}")


@app.get("/api/projects/{name}/scene/{sid}/suggest")
def get_suggest(name: str, sid: str):
    p = proj_dir(name)
    return read_json(p / "output" / "suggest" / f"{base_sid(sid)}.json", {"suggestions": []})


@app.post("/api/projects/{name}/scene/{sid}/suggest")
def suggest(name: str, sid: str, opts: dict = Body(default={})):
    """AI suggests N pictures for one scene (title/desc in Vietnamese, search query, AI prompt) + real photo candidates."""
    p = proj_dir(name)
    site = opts.get("site", "gemini")
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "run plan first")
    base = base_sid(sid)
    try:
        part, scene, prev, nxt = studio.scene_context(plan, base)
    except KeyError:
        raise HTTPException(404, "scene not found")
    yt = read_json(p / "youtube.json", {})
    prompt = studio.SUGGEST_PROMPT.format(rules=studio.IMAGE_RULES, title=yt.get("title") or f"The History of {p.name}", topic=p.name,
                                          part=part["num"], part_title=part["title"], text=scene["text"],
                                          prev=prev, next=nxt, n=max(2, min(8, int(opts.get("n") or 5))))
    k = keys()
    free = [s for s, v in sources.available(k).items() if v["kind"] == "search" and v["enabled"]
            and s in ("wikimedia", "openverse", "pexels", "pixabay", "unsplash", "flickr", "google")]

    def work(job, emit):
        rows = studio.parse_json_block(studio.ask(site, prompt, k, log=emit))
        emit(f"{len(rows)} gợi ý — đang tìm ảnh thật cho từng gợi ý…")
        from concurrent.futures import ThreadPoolExecutor

        def find(row):
            return studio.real_candidates(row, k, free, sources)

        with ThreadPoolExecutor(6) as ex:
            for row, cands in zip(rows, ex.map(find, rows)):
                row["cands"] = cands
        res = {"sid": base, "site": site, "at": time.strftime("%Y-%m-%d %H:%M"), "suggestions": rows}
        write_json(p / "output" / "suggest" / f"{base}.json", res)
        job["result"] = res
        emit("✓ xong")

    return start_job("suggest", work, key=f"suggest:{name}:{base}")


def free_sources(k):
    return [s for s, v in sources.available(k).items() if v["kind"] == "search" and v["enabled"]
            and s in ("wikimedia", "openverse", "pexels", "pixabay", "unsplash", "flickr", "google")]


def segment_key(p, part, scene):
    return editorial.digest([2, scene["id"], scene["text"], scene["start"], scene["end"],
                             vidgen.file_stamp(p / "voices" / part["voice"])])


def segment_file(p, base):
    return p / "output" / "segments" / f"{base}.json"


def layout_key(pr, base):
    """Record the generated layout so automatic replans can distinguish manual edits."""
    slots = slots_of(pr, base)
    return editorial.digest([pr.get("queries", {}).get(base), pr.get("shot_times", {}).get(base),
                             [[pr.get(field, {}).get(s) for s in slots] for field in
                              ("scenes", "framing", "callouts", "shot_text", "shot_query")]])


def segment_matches(saved, scene):
    rows = saved.get("segments", [])
    if not isinstance(rows, list) or not all(isinstance(r, dict) and isinstance(r.get("text"), str)
                                             and isinstance(r.get("prompt"), str) and r["prompt"].strip() for r in rows):
        return False
    text = " ".join(r["text"] for r in rows)
    return bool(rows) and text.split() == scene["text"].split() and all(
        row.get("slot") == vidgen.shot_id(scene["id"], i) for i, row in enumerate(rows, 1))


def plan_current(p, plan):
    script = p / "texts" / plan.get("script", "script.md")
    if plan.get("script_key") and (not script.is_file() or
            plan["script_key"] != vidgen.script_key(script)):
        raise ValueError("Kịch bản đã đổi. Kiểm tra giọng và phân cảnh lại.")
    for part in plan["parts"]:
        if "voice_stamp" in part and part["voice_stamp"] != vidgen.file_stamp(p / "voices" / part["voice"]):
            raise ValueError(f"Part {part['num']}: giọng đã đổi. Phân cảnh lại trước khi chia ý.")


@app.get("/api/projects/{name}/scene/{sid}/segment")
def get_segment(name: str, sid: str):
    p = proj_dir(name)
    plan = read_json(p / "output" / "plan.json", {"parts": []})
    base = base_sid(sid)
    try:
        plan_current(p, plan)
        part, scene, _, _ = studio.scene_context(plan, base)
    except (KeyError, ValueError):
        return {"segments": [], "stale": True}
    saved = read_json(segment_file(p, base), {})
    if (saved.get("key") == segment_key(p, part, scene) and segment_matches(saved, scene)
            and compatible_layout(prompts_of(p), base, saved["segments"])):
        return saved
    return {"segments": [], "stale": bool(saved), "protected": protected_scene(p, scene, prompts_of(p))}


def photo_candidates(rows, k):
    from concurrent.futures import ThreadPoolExecutor
    free = free_sources(k)
    todo = [r for r in rows if not r.get("cands")]
    with ThreadPoolExecutor(6) as ex:
        for r, c in zip(todo, ex.map(lambda r: studio.real_candidates(r, k, free, sources), todo)):
            r["cands"] = c


def save_segments(p, part, scene, rows, fr, site, *, timing_only=False):
    base = scene["id"]
    secs = scene["end"] - scene["start"]
    d = prompts_of(p)
    previous = read_json(segment_file(p, base), {})
    can_track = not timing_only or previous.get("layout") == layout_key(d, base)
    d.setdefault("shots", {})[base] = len(rows)
    d.setdefault("shot_times", {})[base] = fr
    for i, r in enumerate(rows):
        slot = vidgen.shot_id(base, i + 1)
        r.update(slot=slot, t0=round(scene["start"] + fr[i] * secs, 2),
                 t1=round(scene["start"] + (fr[i + 1] if i + 1 < len(fr) else 1) * secs, 2))
        if timing_only:
            continue
        query = (r.get("queries") or [None])[0] or r.get("short") or r.get("query") or ""
        d["scenes"][slot] = r["prompt"].strip()
        d.setdefault("shot_text", {})[slot] = r["text"].strip()
        d.setdefault("shot_query", {})[slot] = query.strip()
        if not i:
            d["queries"][base] = query.strip()
        lab = {"text": r["label"].strip()[:40], "sub": r["sub"].strip()[:60]}
        if lab["text"]:
            d.setdefault("callouts", {})[slot] = lab
        else:
            d.get("callouts", {}).pop(slot, None)
    res = {"sid": base, "site": site, "key": segment_key(p, part, scene),
           "at": time.strftime("%Y-%m-%d %H:%M"), "segments": rows}
    if can_track:
        res["layout"] = layout_key(d, base)
    res["fractions"] = fr
    write_json(p / "prompts.json", d)
    write_json(segment_file(p, base), res)
    return res


def segment_scene(p: Path, base: str, site: str, k: dict, emit, plan=None, archive=False):
    """Single scene retry uses the same validation, timing and storage as a full part."""
    plan = plan or read_json(p / "output" / "plan.json", None)
    plan_current(p, plan)
    part, scene, prev, nxt = studio.scene_context(plan, base)
    secs = scene["end"] - scene["start"]
    hook = part["num"] == 1 and scene["start"] < 30
    hi = max(1, min(6, round(secs / (4 if hook else 6))))
    yt = read_json(p / "youtube.json", {})
    prompt = studio.SEGMENT_PROMPT.format(rules=studio.IMAGE_RULES, title=yt.get("title") or f"The History of {p.name}", topic=p.name,
                                          part=part["num"], part_title=part["title"], text=scene["text"], secs=secs,
                                          prev=prev, next=nxt, lo=1, hi=hi,
                                          hook="; this is the HOOK of the video, so change every 3-5 seconds" if hook else "")
    rows = studio.parse_json_block(studio.ask(site, prompt, k, log=emit))
    rows, fr = storyboard_rows(p, part, scene, rows)
    photo_candidates(rows, k)
    plan_current(p, plan)
    if protected_scene(p, scene, prompts_of(p)):
        if not archive:
            raise ValueError("Cảnh đã chỉnh. Chọn phân tích lại để lưu bản cũ trước khi thay.")
        archive_storyboard(p, base, rows)
    return save_segments(p, part, scene, rows, fr, site)


FIND_PROMPT = """Search the web and show me real photos (not AI generated, do not draw anything) for this moment
of a documentary about {topic}.
{prev}The narrator says: "{line}"
Show 3 to 4 photos that show exactly what this line means: the specific thing, action, place, people and time it
talks about, so a viewer hearing it sees exactly that. If the line names a place, a person, an event or a use, show
that, not just the fruit on a table. Prefer large, sharp landscape photos. Do not ask questions."""


def _og_image(page_url: str):
    """The main image of a web page (og:image / twitter:image), for when the AI gives a page instead of an image link."""
    r = requests.get(page_url, headers=sources.UA, timeout=60)
    r.raise_for_status()
    for pat in (r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',
                r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)'):
        m = re.search(pat, r.text, re.I)
        if m:
            return requests.compat.urljoin(page_url, m.group(1).replace("&amp;", "&"))
    return None


def _fetch_candidate(c: dict):
    """Download one candidate: its image link, else the page's main image. Returns (bytes, w, h, url) or None."""
    for url in [c.get("image_url")] + (["og"] if c.get("page_url") else []):
        try:
            if url == "og":
                url = _og_image(c["page_url"])
            if not url or not url.startswith("http"):
                continue
            data = download(url)
            w, h = Image.open(io.BytesIO(data)).size
            return data, w, h, url
        except Exception:  # noqa: BLE001
            continue
    return None


def find_segments(p: Path, res: dict, site: str, k: dict, emit, overwrite=False, used=None):
    """For each idea of a segmented scene, ChatGPT (or another web AI) searches the web and shows photos; the app takes
    the photos shown in its answer: the first landscape >= 1280 px wide, else the biggest landscape (a bigger copy from
    the source page's main image when the shown one is a thumbnail). Licences are unknown: credited as such."""
    import browser_ai
    used = used if used is not None else set()
    n, prev = 0, ""
    for x in res.get("segments", []):
        line = (x.get("text") or "").strip()
        if k.get("_CANCEL") and k["_CANCEL"]():
            break
        if not line or (not overwrite and vidgen.find_image(p / "pics", x["slot"])):
            prev = line
            continue
        emit(f"{x['slot']}: {site} tìm ảnh cho \"{line[:70]}…\"")
        prompt = FIND_PROMPT.format(topic=p.name, line=line,
                                    prev=f'The narrator has just said: "{prev}"\n' if prev else "")
        prev = line
        try:
            shown = browser_ai.find_images(site, prompt, log=emit, cancel=k.get("_CANCEL"), **browser_ai.cfg(k, site))
        except Exception as e:  # noqa: BLE001
            emit(f"{x['slot']}: lỗi — {e}")
            continue
        shown = [im for im in shown if im["w"] >= im["h"] and (im.get("link") or im["src"]) not in used]
        for im in shown:  # thumbnail -> try the source page's main image for a bigger copy
            if im["w"] < 1280 and im.get("link", "").startswith("http"):
                try:
                    big = _fetch_candidate({"page_url": im["link"]})
                    if big and big[1] > im["w"] and big[1] >= big[2]:
                        im.update(data=big[0], w=big[1], h=big[2], src=big[3])
                except Exception:  # noqa: BLE001
                    pass
        pick = next((im for im in shown if im["w"] >= 1280), None) or max(shown, key=lambda im: im["w"] * im["h"], default=None)
        if not pick:
            emit(f"{x['slot']}: không có ảnh ngang dùng được — mở 🧩 để tìm tay hoặc ✨ AI tạo")
            continue
        used.add(pick.get("link") or pick["src"])
        save_image(p, x["slot"], pick["data"], {"source": "web (tìm bằng " + site + ")", "title": pick.get("alt", "")[:120],
                                                "page": pick.get("link") or "", "url": pick["src"] if pick["src"].startswith("http") else "",
                                                "license": "unknown (licence unknown - check before publishing)"})
        emit(f"{x['slot']}: ✓ {pick['w']}×{pick['h']} {(pick.get('link') or '')[:80]}")
        n += 1
    return n


def ai_fill_segments(p: Path, res: dict, source: str, k: dict, emit, overwrite=False):
    """Generate the picture of every idea of a segmented scene with an AI source, prompted with its narration line."""
    n = 0
    for x in res.get("segments", []):
        if k.get("_CANCEL") and k["_CANCEL"]():
            break
        if not overwrite and vidgen.find_image(p / "pics", x["slot"]):
            continue
        prompt = gen_prompt(prompts_of(p), x["slot"], p.name)
        emit(f"{x['slot']}: {source} vẽ \"{(x.get('text') or '')[:70]}…\"")
        try:
            data = sources.generate(source, prompt, {**k, "_ASPECT": "3:2"})  # 1920x1280 or closest
            save_image(p, x["slot"], data, {"source": source, "title": "AI generated", "license": "AI generated",
                                            "prompt": prompt})
            w, h = Image.open(io.BytesIO(data)).size
            emit(f"{x['slot']}: ✓ {w}×{h}" + ("" if w >= 1500 else " (nhỏ — nên vẽ lại)"))
            n += 1
        except Exception as e:  # noqa: BLE001
            emit(f"{x['slot']}: lỗi — {e}")
    return n


def autopick_segments(p: Path, res: dict, used: set, emit, overwrite=False):
    """Give every idea of a segmented scene the best real photo found for it (big landscape first, no repeats)."""
    n = 0
    for x in res.get("segments", []):
        if not overwrite and vidgen.find_image(p / "pics", x["slot"]):
            continue
        # cands are in relevance order (the AI's first search = what happens in the picture); take the first
        # reasonably sized one, so a big but off-topic photo of the subject does not win
        cands = [c for c in x.get("cands") or [] if c.get("url") not in used]
        cands.sort(key=lambda c: -(c.get("fit", 0) >= 0.5))
        for c in cands:
            try:
                save_image(p, x["slot"], download(c["url"]), {kk: c.get(kk) for kk in
                                                              ("source", "title", "author", "license", "page", "url")})
                used.add(c["url"])
                emit(f"{x['slot']}: ✓ [{c.get('source')}] {(c.get('title') or '')[:60]}")
                n += 1
                break
            except Exception as e:  # noqa: BLE001
                emit(f"{x['slot']}: bỏ qua 1 ảnh lỗi ({e})")
        else:
            emit(f"{x['slot']}: không có ảnh thật phù hợp — mở 🧩 để tìm thêm hoặc ✨ AI tạo")
    return n


@app.post("/api/projects/{name}/scene/{sid}/segment")
def segment(name: str, sid: str, opts: dict = Body(default={})):
    """🧩 AI splits the scene's narration into visual ideas -> one image slot per idea, timed to the narration;
    then each empty slot gets the best real photo found (auto_pick, on by default)."""
    p = proj_dir(name)
    site = opts.get("site", "gemini")
    if site not in AI_SITES:
        raise HTTPException(400, "site must be " + "/".join(AI_SITES))
    plan = read_json(p / "output" / "plan.json", None)
    if not plan:
        raise HTTPException(400, "run plan first")
    base = base_sid(sid)
    try:
        studio.scene_context(plan, base)
    except KeyError:
        raise HTTPException(404, "scene not found")

    def work(job, emit):
        res = segment_scene(p, base, site, keys(), emit, plan, archive=opts.get("archive", False))
        if opts.get("auto_pick", True):
            autopick_segments(p, res, {c.get("url") for c in credits_of(p).values()}, emit)
        job["result"] = res
        emit("✓ xong")

    return start_job("segment", work, key=f"segment:{name}:{base}")


def _norm_words(s):
    return re.sub(r"[^a-z0-9' ]", " ", s.lower().replace("’", "'")).split()


def storyboard_rows(p: Path, part, scene, rows, min_len=2.8):
    """AI segments of one scene -> (rows, start fractions). Checks the words match the narration, times each segment
    by its words (snapped to a pause in the voice) and glues segments shorter than min_len seconds onto a neighbour."""
    rows = [r for r in rows if isinstance(r, dict) and (r.get("text") or "").strip()]
    if not rows or not all(isinstance(r.get("prompt"), str) and r["prompt"].strip() for r in rows):
        raise ValueError("Thiếu lời hoặc mô tả ảnh")
    for r in rows:
        if not isinstance(r.get("queries"), list):
            r["queries"] = []
        r["queries"] = [q for q in r["queries"] if isinstance(q, str)]
        for field in ("label", "sub", "query", "short"):
            if not isinstance(r.get(field), str):
                r[field] = ""
    words = scene["text"].split()
    if " ".join(r["text"] for r in rows).split() != words:
        # the AI changed a few words ("it's" -> "it is"): find where each of its segments starts in the real
        # narration and cut the narration itself there
        import difflib
        nar = [" ".join(_norm_words(w)) for w in words]
        ai, seg_of = [], []
        for j, r in enumerate(rows):
            for w in _norm_words(r["text"]):
                ai.append(w)
                seg_of.append(j)
        sm = difflib.SequenceMatcher(None, ai, nar, autojunk=False)
        if sm.ratio() < 0.8:
            raise ValueError(f"chữ của các ý khác lời đọc quá nhiều ({sm.ratio():.0%} giống)")
        to_nar = {}
        for a, b, n in sm.get_matching_blocks():
            for x in range(n):
                to_nar[a + x] = b + x
        starts = [0]
        for j in range(1, len(rows)):
            first = [i for i, s in enumerate(seg_of) if s == j]
            hit = next((to_nar[i] - (i - first[0]) for i in first if i in to_nar), None)
            if hit is None or hit <= next(v for v in reversed(starts) if v is not None) or hit >= len(words):
                starts.append(None)  # segment not found: its words join the previous one
                continue
            starts.append(hit)
        cut = [(j, s) for j, s in enumerate(starts) if s is not None]
        rows = [{**rows[j], "text": " ".join(words[s:(cut[k + 1][1] if k + 1 < len(cut) else len(words))])}
                for k, (j, s) in enumerate(cut)]
    secs = max(scene["end"] - scene["start"], 0.1)
    while True:
        # segment start = word index in the narration (counted on the narration's own words)
        idx, i = [], 0
        for r in rows:
            idx.append(i)
            i += len(r["text"].split())
        fr = _word_fracs(p, part, scene, [round(x * len(words) / max(i, 1)) for x in idx], len(words))
        fr[0] = 0.0
        lens = [((fr[j + 1] if j + 1 < len(fr) else 1) - fr[j]) * secs for j in range(len(fr))]
        j = min(range(len(rows)), key=lambda k: lens[k])
        if len(rows) == 1 or lens[j] >= min_len:
            return rows, fr
        # too short: glue onto the shorter neighbour; the longer piece keeps its picture
        k = j - 1 if j == len(rows) - 1 or (j > 0 and lens[j - 1] <= lens[j + 1]) else j + 1
        a, b = sorted((j, k))
        keep = rows[a] if lens[a] >= lens[b] else rows[b]
        rows[a:b + 1] = [{**keep, "text": f'{rows[a]["text"]} {rows[b]["text"]}'}]


def archive_storyboard(p, base, rows):
    """Save editable metadata with archived media on an explicit reset."""
    backup = p / "pics" / "_old_script" / f"{base}-{time.time_ns()}"
    backup.mkdir(parents=True, exist_ok=True)
    for path in (p / "prompts.json", p / "pics" / "credits.json", p / "output" / "clip_motions.json",
                 segment_file(p, base)):
        if path.is_file():
            shutil.copy2(path, backup / path.name)
    d = prompts_of(p)
    pics, bak = p / "pics", backup
    old_n = d.get("shots", {}).get(base, 1)
    slots_old = [base] + [vidgen.shot_id(base, k) for k in range(2, max(old_n, len(rows)) + 1)]
    for s in slots_old:
        for k in ("shot_text", "shot_query", "callouts", "framing"):
            d.get(k, {}).pop(s, None)
        d["scenes"].pop(s, None)
        for f in list(pics.glob(s + ".*")):
            if f.suffix.lower() in vidgen.IMG_EXT + vidgen.CLIP_EXT:
                shutil.move(f, bak / f.name)
    write_json(p / "prompts.json", d)
    cr = credits_of(p)
    gone = [k for k in cr if k.split(".")[0] in slots_old]
    if gone:
        for k in gone:
            cr.pop(k)
        write_json(pics / "credits.json", cr)
    mf = p / "output" / "clip_motions.json"
    mot = read_json(mf, {})
    if any(s in mot for s in slots_old):
        write_json(mf, {k: v for k, v in mot.items() if k not in slots_old})


def plan_part(p, plan, part, pending, site, k, emit):
    """One model request for all new scenes in a part. Other scenes supply context only."""
    title = read_json(p / "youtube.json", {}).get("title") or f"The History of {p.name}"
    _, _, prev, _ = studio.scene_context(plan, part["scenes"][0]["id"])
    _, _, _, nxt = studio.scene_context(plan, part["scenes"][-1]["id"])
    lines = "\n".join(f'{s["id"]} | {s["end"] - s["start"]:.1f}s | {len(s["text"].split())} | {s["text"]}'
                      for s in part["scenes"])
    prompt = studio.STORYBOARD_PROMPT.format(title=title, topic=p.name, part=part["num"], part_title=part["title"],
                                              prev=prev, next=nxt, scenes=lines, rules=studio.IMAGE_RULES)
    if any(r.get("approved") for r in dossier(p).get("facts", [])):
        prompt += editorial.brief(dossier(p))
    prompt += "\nReturn only these scene IDs: " + ", ".join(pending)
    if part["num"] == 1:
        prompt += "\nFor the first thirty seconds aim for a new shot every 3-5 seconds."
    answer = studio.parse_json_block(studio.ask(site, prompt, k, log=emit))
    return {r["id"]: r.get("segments", []) for r in answer if isinstance(r, dict) and r.get("id") in pending}


def protected_scene(p, scene, pr):
    base = scene["id"]
    slots = slots_of(pr, base)
    if any(vidgen.find_image(p / "pics", s) or vidgen.find_clip(p / "pics", s) for s in slots):
        return True
    saved = read_json(segment_file(p, base), {})
    if saved.get("layout") == layout_key(pr, base):
        return False
    for slot in slots:
        if any(slot in pr.get(field, {}) for field in ("framing", "callouts", "shot_text", "shot_query")):
            return True
    default = " ".join(re.split(r"(?<=[.!?])\s", scene["text"])[:2])[:300]
    return bool(pr["scenes"].get(base, "") not in ("", default) or pr["queries"].get(base)
                or base in pr.get("shot_times", {}) or len(slots_of(pr, base)) > 1)


def compatible_layout(pr, base, rows):
    if len(slots_of(pr, base)) != len(rows):
        return False
    return all(pr.get("shot_text", {}).get(row["slot"], row["text"]).split() == row["text"].split()
               for row in rows)


def run_storyboard(p, plan, parts, opts, job, emit):
    site, fill = opts.get("site", "gemini"), opts.get("fill", "none")
    redo, archive = opts.get("redo", False), opts.get("archive", False)
    k = {**keys(), "_CANCEL": lambda: job["cancel"]}
    used = {c.get("url") for c in credits_of(p).values()}
    result = job["result"] = dict(ok=0, bad=0, reused=0, retimed=0, picked=0, calls=0, protected=[])
    plan_current(p, plan)
    for i, part in enumerate(parts):
        if job["cancel"]:
            return
        pending, ready = {}, {}
        pr = prompts_of(p)
        for s in part["scenes"]:
            base = s["id"]
            saved = read_json(segment_file(p, base), {})
            if not redo and segment_matches(saved, s) and compatible_layout(pr, base, saved["segments"]):
                if saved.get("key") == segment_key(p, part, s):
                    ready[base] = saved
                    result["reused"] += 1
                    continue
                # Same words, new timing or legacy file. Keep the original shot boundaries and artwork.
                if "fractions" in saved and saved["fractions"] != pr.get("shot_times", {}).get(base):
                    result["protected"].append(base)
                    emit(f"⚠ {base}: giữ mốc thời gian chỉnh tay.")
                    continue
                rows = saved["segments"]
                updated, fr = storyboard_rows(p, part, s, rows)
                if len(updated) == len(rows):
                    ready[base] = save_segments(p, part, s, updated, fr, site, timing_only=True)
                    result["retimed"] += 1
                    continue
            if not archive and protected_scene(p, s, pr):
                result["protected"].append(base)
                emit(f"⚠ {base}: giữ ảnh hoặc chỉnh sửa hiện có. Kiểm tra trước khi chia lại.")
                continue
            pending[base] = s

        if pending:
            emit(f"Part {part['num']}: chia {len(pending)} cảnh trong một yêu cầu.")
            result["calls"] += 1
            try:
                got = plan_part(p, plan, part, pending, site, k, emit)
            except Exception as exc:
                emit(f"⚠ Part {part['num']}: {exc}")
                got = {}
            plan_current(p, plan)
            for base, s in pending.items():
                if job["cancel"]:
                    return
                try:
                    rows, fr = storyboard_rows(p, part, s, got.get(base, []))
                    if not archive and protected_scene(p, s, prompts_of(p)):
                        result["protected"].append(base)
                        continue
                    if archive:
                        archive_storyboard(p, base, rows)
                    ready[base] = save_segments(p, part, s, rows, fr, site)
                except (ValueError, TypeError, KeyError, AttributeError) as e:
                    result["bad"] += 1
                    emit(f"{base}: {e}. Giữ bản trước, có thể thử lại riêng cảnh này.")

        for base, res in ready.items():
            if job["cancel"]:
                return
            result["ok"] += 1
            try:
                if fill == "photo":
                    missing = [r for r in res["segments"] if not vidgen.find_image(p / "pics", r["slot"])]
                    if missing:
                        photo_candidates(missing, k)
                        write_json(segment_file(p, base), res)
                    result["picked"] += autopick_segments(p, res, used, emit)
                elif fill.startswith("find_"):
                    result["picked"] += find_segments(p, res, fill[5:], k, emit, used=used)
                elif fill != "none":
                    result["picked"] += ai_fill_segments(p, res, fill, k, emit)
            except Exception as e:
                result["bad"] += 1
                emit(f"{base}: {e}")
        job["progress"] = (i + 1) / len(parts)
    emit(f"✓ {result['ok']} cảnh · {result['calls']} yêu cầu chia ý · giữ {result['reused']} · "
         f"căn lại {result['retimed']} · bảo vệ {len(result['protected'])} · lỗi {result['bad']}")


@app.post("/api/projects/{name}/storyboard")
def storyboard_part(name: str, opts: dict = Body(...)):
    num = int(opts.get("part") or 0)
    if not num:
        raise HTTPException(400, "Cần số part.")
    return segment_all(name, {**opts, "part": num, "fill": "none"})


@app.post("/api/projects/{name}/segment_all")
def segment_all(name: str, opts: dict = Body(default={})):
    p = proj_dir(name)
    site, fill = opts.get("site", "gemini"), opts.get("fill", "photo")
    if site not in AI_SITES:
        raise HTTPException(400, "unknown site")
    if fill not in ("none", "photo", "find_chatgpt", "find_gemini") and sources.SOURCES.get(fill, {}).get("kind") != "ai":
        raise HTTPException(400, "unknown AI source")
    plan = read_json(p / "output" / "plan.json", {})
    num = int(opts.get("part") or 0)
    parts = [pt for pt in plan.get("parts", []) if not num or pt["num"] == num]
    if not parts:
        raise HTTPException(400, "Cần phân cảnh trước.")
    options = dict(opts, fill=fill, archive=bool(num and opts.get("archive") and opts.get("redo")))

    def work(job, emit):
        run_storyboard(p, plan, parts, options, job, emit)

    return start_job("segment", work, key=f"storyboard:{name}:{num}")


@app.post("/api/projects/{name}/scene/{sid}/generate_all")
def generate_all(name: str, sid: str, opts: dict = Body(...)):
    """AI-generate the picture of every image slot of a scene (only the empty ones unless all=true)."""
    p = proj_dir(name)
    source = opts.get("source")
    if sources.SOURCES.get(source, {}).get("kind") != "ai":
        raise HTTPException(400, "unknown AI source")
    pr = prompts_of(p)
    base = base_sid(sid)
    aspect = opts.get("aspect") or pr.get("aspect") or "16:9"
    slots = [s for s in slots_of(pr, base) if opts.get("all") or not vidgen.find_image(p / "pics", s)]
    if not slots:
        raise HTTPException(400, "mọi ô ảnh đã có ảnh")

    def work(job, emit):
        for i, slot in enumerate(slots):
            if job["cancel"]:
                break
            prompt = gen_prompt(pr, slot, p.name)
            emit(f"{slot} ({i + 1}/{len(slots)}): {source}, khổ {aspect}")
            try:
                data = sources.generate(source, prompt, {**keys(), "_ASPECT": aspect, "_CANCEL": lambda: job["cancel"], "_PROJECT": p})
                save_image(p, slot, data, {"source": source, "title": "AI generated", "license": "AI generated",
                                           "prompt": prompt})
                emit(f"{slot}: ✓")
            except flow_images.FlowStop as e:
                emit(f"{slot}: ■ {e}")
                raise
            except Exception as e:  # noqa: BLE001
                emit(f"{slot}: lỗi — {e}")
            job["progress"] = (i + 1) / len(slots)

    return start_job("generate", work, key=f"gen:{name}:{sid}")


@app.put("/api/projects/{name}/aspect")
def put_aspect(name: str, aspect: str = Body(..., embed=True)):
    import browser_ai
    if aspect not in browser_ai.ASPECTS:
        raise HTTPException(400, "aspect: " + ", ".join(browser_ai.ASPECTS))
    p = proj_dir(name)
    d = prompts_of(p)
    d["aspect"] = aspect
    write_json(p / "prompts.json", d)
    return {"ok": True}


@app.get("/api/projects/{name}/voice")
def get_voice(name: str):
    p = proj_dir(name)
    md = next((p / "texts").glob("*.md"), None) if (p / "texts").exists() else None
    parts = vidgen.parse_script(md) if md else []
    first = studio.sample_text(parts[0]) if parts else ""
    return {"cfg": studio.voice_cfg(p), "voices": studio.VOICES, "defaults": studio.VOICE_DEFAULTS, "first": first,
            "clipchamp": read_json(p / clipchamp.DIR / "settings.json", {}),
            "clipchamp_sample": next(iter(clipchamp.plain_texts(p).values()), "")[:800] if parts else "",
            "parts": len(parts)}


@app.put("/api/projects/{name}/voice")
def put_voice(name: str, cfg: dict = Body(...)):
    p = proj_dir(name)
    try:
        c = studio.voice_cfg(p, cfg)
    except ValueError as e:
        raise HTTPException(400, str(e))
    studio.save_voice_cfg(p, c)
    return {"cfg": c}


@app.post("/api/projects/{name}/voices/generate")
def gen_voices(name: str, opts: dict = Body(default={})):
    p = proj_dir(name)
    try:
        cfg = studio.voice_cfg(p, opts)
    except ValueError as e:
        raise HTTPException(400, str(e))
    studio.save_voice_cfg(p, cfg)
    parts = [int(x) for x in (opts.get("parts") or [])] or None
    n = len(vidgen.parse_script(next((p / "texts").glob("*.md")))) if (p / "texts").exists() else 0
    if not n:
        raise HTTPException(400, "chưa có kịch bản")

    def work(job, emit):
        def tracking(*a, **k):
            emit(*a, **k)
            if a and "(done in)" in str(a[0]):
                job["progress"] = min(0.95, job["progress"] + 1 / (len(parts) if parts else n))
        mix = f" + {cfg['voice2']} {cfg['mix']:.0%}" if cfg["voice2"] and cfg["mix"] > 0 else ""
        delivery = "kể chuyện" if cfg["delivery"] == "story" else "nhịp đều"
        emit(f"Giọng {cfg['voice']}{mix}, {delivery}, tốc độ {cfg['speed']}, pause x{cfg['pause_scale']}")
        warn = studio.script_lint(next((p / "texts").glob("*.md")))
        if warn:
            emit(f"⚠ Có {len(warn)} gợi ý để lời đọc có nhịp hơn. Xem nút ✨ AI sửa chỗ bị cảnh báo ở tab Kịch bản.\n  " + "\n  ".join(warn))
        changed = studio.make_voices(p, cfg, parts, log=tracking, force=bool(opts.get("force")))
        previous = read_json(p / "output" / "plan.json", {})
        if not changed and previous.get("script_key"):
            try:
                plan_current(p, previous)
                if len(previous["parts"]) == n:
                    emit("✓ Giọng không đổi, giữ phân cảnh hiện tại.")
                    return
            except ValueError:
                pass
        emit("Phân cảnh lại theo giọng mới…")
        vidgen.cmd_plan(p, SimpleNamespace(**{**PLAN_DEFAULTS, **previous.get("options", {})}))
        emit("✓ xong — sang tab ② để lấy ảnh")

    return start_job("voices", work, key=f"voices:{name}")


@app.post("/api/tts/sample")
def tts_sample(body: dict = Body(...)):
    try:
        cfg = studio.voice_cfg(None, body.get("cfg") or {})
    except ValueError as e:
        raise HTTPException(400, str(e))
    text = str(body.get("text") or "").strip()[:studio.VOICE_SAMPLE_LIMIT].rstrip()
    text = text or "What does a ripe mango smell like? Sweet, with a hint of flowers."
    import hashlib
    key = hashlib.sha1(json.dumps([studio.VOICE_SAMPLE_VERSION, cfg, text], sort_keys=True).encode()).hexdigest()[:16]
    f = studio.HERE / "data" / "samples" / f"{key}.wav"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        studio.sample(cfg, text, f)
    return FileResponse(f, media_type="audio/wav")


@app.get("/")
def index():
    return FileResponse(HERE / "static" / "index.html")


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")  # thumbs.js, fonts


@app.get("/files/{name}/{path:path}")
def project_file(name: str, path: str):
    """Serve a file of a project, wherever the project lives (repo projects/ or the folder next to vidgen)."""
    p = proj_dir(name)
    f = (p / path).resolve()
    if p not in f.parents or not f.is_file():
        raise HTTPException(404, "not found")
    return FileResponse(f)

class _QuietAccess:
    """Hide the browser's once-a-second job polling and image/video loads from the console log."""
    NOISE = ("/api/jobs/", '"GET /files/', '"GET /api/status')

    def filter(self, record):
        msg = record.getMessage()
        return not (any(n in msg for n in self.NOISE) and '" 200' in msg or '" 304' in msg or '" 206' in msg)


if __name__ == "__main__":
    import logging
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    logging.getLogger("uvicorn.access").addFilter(_QuietAccess())
    print(time.strftime("[%H:%M:%S] ") + "vidgen GUI -> http://127.0.0.1:18765")
    # uvicorn's own lines (INFO: ... GET /api/...) get the clock too
    import copy
    from uvicorn.config import LOGGING_CONFIG
    log_cfg = copy.deepcopy(LOGGING_CONFIG)
    for fmt in log_cfg["formatters"].values():
        fmt["fmt"] = "[%(asctime)s] " + fmt["fmt"]
        fmt["datefmt"] = "%H:%M:%S"
    uvicorn.run(app, host="127.0.0.1", port=18765, log_config=log_cfg)

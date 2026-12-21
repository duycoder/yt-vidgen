"""Story chapters: group whole parts into chapters, each opened by a title card (the chapter's title on a blurred,
darkened picture from that chapter) and a short spoken intro in the video's own voice.

The content (titles, which parts, picture, intro line, font) is decided by an agent and written to
output/chapters.json (see CHAPTER_BRIEF.md). This module turns it into the assets:

    python chapters.py check <project>    validate output/chapters.json
    python chapters.py build <project>    cards (output/chapters/ch_NN.png), intro voices (ch_NN.m4a),
                                          YouTube timestamps (output/chapters_youtube.txt)

vidgen render then puts a card clip (card + intro voice, encoded like the parts) before each chapter's first part.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONT_DIR = Path("C:/Windows/Fonts")
FONTS = {  # name the agent may choose -> font file
    "Georgia Bold": "georgiab.ttf", "Georgia": "georgia.ttf", "Georgia Bold Italic": "georgiaz.ttf",
    "Times New Roman Bold": "timesbd.ttf", "Palatino Bold": "palab.ttf", "Book Antiqua Bold": "ANTQUAB.TTF",
    "Bookman Bold": "BOOKOSB.TTF", "Cambria Bold": "cambriab.ttf", "Constantia Bold": "constanb.ttf",
    "Garamond Semibold": "GaramondPremrPro-Smbd.otf", "Arial Bold": "arialbd.ttf",
}
STYLE = {"font": "Georgia Bold", "color": "#b9b9b9", "size": 110, "blur": 14, "darkness": 0.28}
HOLD = 1.0   # seconds of card after the intro voice ends
SILENT = 4.0  # length of a card without the spoken intro (picture + title effect only)
MAIN = 5.0    # the video's main title card (always silent)


def title_first(op):
    """Where the main title card goes: "start" (default) = the very first thing, before the hook part(s);
    "after" = after the hook, just before the first chapter."""
    return (op or {}).get("title_at", "start") != "after"
LEAD = 0.4   # seconds of card before the voice starts (the fade-in)
NUMBERED = re.compile(r"^\s*(chapter|part|act|section)\b|^\s*([0-9]+|[ivxlc]+)[.:)\-]\s", re.I)


def out_dir(p: Path):
    return p / "output" / "chapters"


def load(p: Path):
    f = p / "output" / "chapters.json"
    if not f.exists():
        return None
    return json.loads(f.read_text(encoding="utf-8"))


def _plan(p: Path):
    return json.loads((p / "output" / "plan.json").read_text(encoding="utf-8"))


def style_of(data, ch):
    s = {**STYLE, **(data.get("style") or {}), **{k: ch[k] for k in STYLE if k in ch}}
    s["size"], s["blur"], s["darkness"] = int(s["size"]), float(s["blur"]), float(s["darkness"])
    return s


def first_image(p: Path, num: int):
    for f in sorted((p / "pics").glob(f"p{num:02d}_s*.*")):
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            return f
    return None


def check(p: Path, data=None):
    """Problems with output/chapters.json, as readable sentences (empty list = fine)."""
    data = data if data is not None else load(p)
    if not data:
        return ["chưa có output/chapters.json"]
    nums = [pt["num"] for pt in _plan(p)["parts"]]
    chs = data.get("chapters") or []
    errs, seen = [], []
    if not chs:
        errs.append("chapters.json không có chapter nào")
    for i, ch in enumerate(chs, 1):
        title = (ch.get("title") or "").strip()
        if not title:
            errs.append(f"chapter {i}: thiếu title")
        elif NUMBERED.search(title):
            errs.append(f"chapter {i}: title không được đánh số ('{title}')")
        elif len(title) > 60:
            errs.append(f"chapter {i}: title quá dài ({len(title)} ký tự)")
        intro = (ch.get("intro") or "").strip()
        if not intro:
            errs.append(f"chapter {i}: thiếu intro (câu giới thiệu đọc thành tiếng)")
        elif NUMBERED.search(intro):
            errs.append(f"chapter {i}: intro không được mở đầu bằng số chapter")
        elif len(intro.split()) > 30:
            errs.append(f"chapter {i}: intro quá dài ({len(intro.split())} từ, tối đa 30)")
        parts = ch.get("parts") or []
        if not parts or any(not isinstance(n, int) for n in parts):
            errs.append(f"chapter {i}: parts phải là danh sách số part")
        seen += [n for n in parts if isinstance(n, int)]
        bg = ch.get("background")
        if bg and not (p / bg).is_file():
            errs.append(f"chapter {i}: không có ảnh {bg}")
        if ch.get("font") and ch["font"] not in FONTS:
            errs.append(f"chapter {i}: font '{ch['font']}' không có (chọn: {', '.join(FONTS)})")
    op = data.get("opening")
    lead = []
    if op:
        lead = op.get("parts") or []
        if not lead or lead != nums[:len(lead)]:
            errs.append(f"opening.parts phải là các part đầu tiên liên tiếp (vd [1]), đang là {lead}")
        if not (op.get("title") or "").strip():
            errs.append("opening: thiếu title (tên video trên màn giới thiệu chính)")
        if op.get("background") and not (p / op["background"]).is_file():
            errs.append(f"opening: không có ảnh {op['background']}")
        nums = nums[len(lead):]
    if (data.get("style") or {}).get("font") and data["style"]["font"] not in FONTS:
        errs.append(f"style.font '{data['style']['font']}' không có (chọn: {', '.join(FONTS)})")
    if seen and seen != nums:
        errs.append(f"các chapter phải chứa đủ mọi part{' sau phần mở đầu' if lead else ''}, theo thứ tự, mỗi part một lần: "
                    f"cần {nums}, đang là {seen}")
    return errs


def _color(c):
    from PIL import ImageColor
    return ImageColor.getrgb(c)


def _fit_title(draw, title, font_file, size, max_w):
    """Largest font (down to 70% of size) that fits on one line, else two balanced lines."""
    from PIL import ImageFont
    for s in range(size, int(size * 0.7) - 1, -4):
        f = ImageFont.truetype(font_file, s)
        if draw.textlength(title, font=f) <= max_w:
            return f, [title]
    words = title.split()
    best = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))), default=1)
    lines = [" ".join(words[:best]), " ".join(words[best:])] if len(words) > 1 else [title]
    for s in range(size, 40, -4):
        f = ImageFont.truetype(font_file, s)
        if max(draw.textlength(x, font=f) for x in lines) <= max_w:
            return f, lines
    return ImageFont.truetype(font_file, 40), lines


def layers(p: Path, ch, style, W=1920, H=1080):
    """(background, title) of a card: the chapter picture blurred + darkened, and the title on a transparent layer
    (kept apart so the render can move the picture and fade the title in on its own)."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
    bg = p / ch["background"] if ch.get("background") else first_image(p, ch["parts"][0])
    if bg and bg.is_file():
        img = ImageOps.fit(Image.open(bg).convert("RGB"), (W, H), Image.LANCZOS)
        img = img.filter(ImageFilter.GaussianBlur(style["blur"] * W / 1920))
        img = ImageEnhance.Brightness(img).enhance(style["darkness"])
    else:
        img = Image.new("RGB", (W, H), (10, 10, 10))
    title = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(title)
    font_file = str(FONT_DIR / FONTS[style["font"]])
    big = 1.3 if ch.get("main") else 1.0
    font, lines = _fit_title(d, ch["title"].strip(), font_file, round(style["size"] * big * H / 1080), W * 0.84)
    asc, desc = font.getmetrics()
    lh = round((asc + desc) * 1.1)
    sub = (ch.get("subtitle") or "").strip()
    sfont = _fit_title(d, sub, font_file, round(style["size"] * 0.5 * H / 1080), W * 0.8)[0] if sub else None
    sh = round(sum(sfont.getmetrics()) * 1.6) if sub else 0
    y = (H - lh * len(lines) - sh) / 2
    color = _color(style["color"])
    for line in lines:
        d.text((W / 2, y + lh / 2), line, font=font, fill=color + (255,), anchor="mm")
        y += lh
    if sub:
        d.text((W / 2, y + sh * 0.6), sub, font=sfont, fill=tuple(round(c * 0.85) for c in color) + (255,), anchor="mm")
    return img, title


def layer_files(p: Path, num: int):
    d = out_dir(p)
    return d / f"ch_{num:02d}_bg.jpg", d / f"ch_{num:02d}_title.png"


def card_png(p: Path, ch, style, dest: Path, num: int, W=1920, H=1080):
    """The still card (for checking / the app) plus its two layers for the animated card clip."""
    img, title = layers(p, ch, style, W, H)
    dest.parent.mkdir(parents=True, exist_ok=True)
    bg_f, title_f = layer_files(p, num)
    img.save(bg_f, quality=95)
    title.save(title_f)
    img = img.copy()
    img.paste(title, (0, 0), title)
    img.save(dest, quality=95)
    return dest


def intro_voice(p: Path, text: str, dest: Path):
    """The intro read by the project's own voice (voice.json), at the same loudness as the narration."""
    import studio
    import vidgen
    cfg = studio.voice_cfg(p)
    tokens = vidgen.script_tokens(text, keep_emphasis=True)
    wav, sr = studio.synth(studio.chunks_of({"tokens": tokens}), {**cfg, "pad_start": 0.1, "pad_end": 0.2})
    studio.write_m4a(wav, sr, dest, cfg["loudness"], constant_level=True)
    return dest


def _sig(*files, extra=""):
    h = hashlib.md5(extra.encode())
    for f in files:
        st = Path(f).stat()
        h.update(f"{Path(f).name}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()


def built(p: Path):
    """The built chapters (from output/chapters/built.json) if they still match chapters.json, else None."""
    f = out_dir(p) / "built.json"
    src = p / "output" / "chapters.json"
    if not (f.exists() and src.exists()):
        return None
    b = json.loads(f.read_text(encoding="utf-8"))
    if b.get("source") != _sig(src):
        return None
    if not all((p / c["card"]).is_file() and (p / c["voice"]).is_file() for c in b["chapters"]):
        return None
    return b


def card_secs(voice_secs):
    return round(LEAD + voice_secs + HOLD, 3)


def build(p: Path, emit=print):
    import vidgen
    data = load(p)
    errs = check(p, data)
    if errs:
        raise RuntimeError("chapters.json chưa đúng:\n- " + "\n- ".join(errs))
    d = out_dir(p)
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for i, ch in enumerate(data["chapters"], 1):
        style = style_of(data, ch)
        card = card_png(p, ch, style, d / f"ch_{i:02d}.png", i)
        voice = d / f"ch_{i:02d}.m4a"
        old = (built_raw(p) or {}).get("intros", {}).get(str(i))
        if not (voice.exists() and old == ch["intro"]):
            intro_voice(p, ch["intro"], voice)
        secs = vidgen.duration(voice)
        out.append({"num": i, "title": ch["title"].strip(), "intro": ch["intro"].strip(), "parts": ch["parts"],
                    "card": card.relative_to(p).as_posix(), "voice": voice.relative_to(p).as_posix(),
                    "voice_secs": round(secs, 3), "secs": card_secs(secs)})
        emit(f"  ✓ {ch['title']} (part {ch['parts'][0]}–{ch['parts'][-1]}, màn tiêu đề {card_secs(secs):.1f}s)")
    b = {"source": _sig(p / "output" / "chapters.json"), "chapters": out,
         "intros": {str(c["num"]): c["intro"] for c in out}}
    op = data.get("opening")
    if op:
        oc = {**op, "main": True}  # no background given -> the opening's first picture
        card = card_png(p, oc, style_of(data, {}), d / "ch_00.png", 0)
        b["opening"] = {"num": 0, "title": op["title"].strip(), "subtitle": (op.get("subtitle") or "").strip(),
                        "parts": op["parts"], "card": card.relative_to(p).as_posix(), "secs": MAIN,
                        "title_at": "start" if title_first(op) else "after"}
        emit(f"  ✓ mở đầu: màn tên video \"{op['title']}\" ({MAIN:.0f}s, không giọng) "
             f"{'trước' if title_first(op) else 'sau'} part {op['parts'][0]}–{op['parts'][-1]}")
    (d / "built.json").write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
    txt = youtube_lines(p)
    (p / "output" / "chapters_youtube.txt").write_text(txt + "\n", encoding="utf-8")
    emit("YouTube:\n" + txt)
    return b


def built_raw(p: Path):
    f = out_dir(p) / "built.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _ts(sec):
    sec = int(sec)
    return f"{sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def voice_on(p: Path):
    """The render option (render.json o_chapters): '1' card + spoken intro, 'silent' card only, '0' no cards."""
    try:
        o = json.loads((p / "render.json").read_text(encoding="utf-8")).get("o_chapters", "1")
    except (OSError, ValueError):
        o = "1"
    return {"0": None, "silent": False}.get(str(o), True)


def secs_of(c, voice=True):
    return c["secs"] if voice else SILENT


def starts(p: Path, plan=None, gap=0.5, voice="auto"):
    """[(chapter, start seconds in the final video)] counting the cards: rendered part lengths where they exist,
    else the plan's length + gap. voice: True/False card with/without the spoken intro, None no cards, "auto" the
    project's render option. Returns (rows, measured)."""
    import vidgen
    b = built(p)
    if voice == "auto":
        voice = voice_on(p)
    if not b or voice is None:
        return [], False
    plan = plan or _plan(p)
    first = {c["parts"][0]: c for c in b["chapters"]}
    rows, t, measured = [], 0.0, True
    op = b.get("opening")
    if op:
        rows.append(({"num": 0, "title": "Intro", "parts": op["parts"]}, 0.0))
        if title_first(op):
            t += MAIN
    for part in plan["parts"]:
        c = first.get(part["num"])
        if c:
            if op and c["num"] == 1 and not title_first(op):
                t += MAIN  # the main title card comes just before the first chapter's card
            rows.append((c, t))
            t += secs_of(c, voice)
        f = p / "output" / "parts" / f"part_{part['num']:02d}.mp4"
        if f.exists():
            t += vidgen.duration(f)
        else:
            measured = False
            t += part["duration"] + gap
    return rows, measured


def youtube_lines(p: Path):
    rows, _ = starts(p)
    return "\n".join(f"{_ts(t)} {c['title']}" for c, t in rows)


def card_clip(p: Path, num: int, args, tmp: Path, log=print, voice=True):
    """output/parts/chapter_NN.mp4: the card, encoded exactly like the parts (h264 yuv420p, same size/fps/crf,
    AAC 48 kHz mono) so the concat can copy streams. The picture fades up from black and slowly pushes in, the title
    fades in a moment later, both fade out at the end. voice: with the spoken intro (card lasts the intro + 1.4s),
    else a silent card of SILENT seconds. Cached by signature."""
    import vidgen
    b = built(p)
    c = b["opening"] if num == 0 else b["chapters"][num - 1]
    voice = voice and num != 0  # the main title card is always silent
    bg_f, title_f = layer_files(p, num)
    if not (bg_f.exists() and title_f.exists()):  # built before the layers existed
        data = load(p)
        ch = {**data["opening"], "main": True} if num == 0 else data["chapters"][num - 1]
        card_png(p, ch, style_of(data, ch), p / c["card"], num)
    W, H, FPS = args.width, args.height, args.fps
    f = tmp / f"chapter_{num:02d}.mp4"
    sig_file = f.with_suffix(".sig")
    files = [bg_f, title_f] + ([p / c["voice"]] if voice else [])
    sig = _sig(*files, extra=f"v3:{MAIN}:{W}x{H}@{FPS}:{args.preset}:{args.crf}:{LEAD}:{HOLD}:{SILENT}:{voice}")
    if f.exists() and sig_file.exists() and sig_file.read_text().strip() == sig and not getattr(args, "force", False):
        return f
    dur = MAIN if num == 0 else secs_of(c, voice)
    frames = round(dur * FPS)
    t_in = 0.5 if voice else 1.0 if num == 0 else 0.8
    chain = (f"[0:v]scale={W * 2}:{H * 2}:flags=lanczos,"
             f"zoompan=z='1+0.07*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={W}x{H}:fps={FPS},"
             f"format=yuv420p,setsar=1[bg];"
             f"[1:v]scale={W}:{H},format=rgba,fade=t=in:st={t_in}:d=1.0:alpha=1,"
             f"fade=t=out:st={dur - 0.9:.3f}:d=0.6:alpha=1[ti];"
             f"[bg][ti]overlay=0:0:shortest=1,fade=t=in:st=0:d=0.6,fade=t=out:st={dur - 0.5:.3f}:d=0.5,"
             f"format=yuv420p[v];")
    if voice:
        audio = ["-i", str(p / c["voice"])]
        chain += f"[2:a]aresample=48000,aformat=channel_layouts=mono,adelay={int(LEAD * 1000)},apad=whole_dur={dur:.3f}[a]"
    else:
        audio = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
        chain += f"[2:a]atrim=duration={dur:.3f}[a]"
    r = vidgen.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(bg_f),
                    "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(title_f), *audio,
                    "-filter_complex", chain, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}",
                    "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-r", str(FPS),
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ac", "1", str(f)])
    if r.returncode:
        raise RuntimeError(f"ffmpeg lỗi ở màn tiêu đề chapter {num}:\n{r.stderr[-2000:]}")
    sig_file.write_text(sig)
    log(f"  màn tiêu đề chapter {num}: {c['title']} ({dur:.1f}s{'' if voice else ', không giọng'})")
    return f


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3 or sys.argv[1] not in ("check", "build"):
        print(__doc__)
        sys.exit(2)
    sys.path.insert(0, str(HERE))
    p = Path(sys.argv[2]).resolve()
    if sys.argv[1] == "check":
        errs = check(p)
        print("OK" if not errs else "\n".join("✗ " + e for e in errs))
        sys.exit(1 if errs else 0)
    try:
        build(p)
    except RuntimeError as e:
        print("✗", e)
        sys.exit(1)
    print(f"✓ xong: {out_dir(p).as_posix()} (xem các ảnh ch_NN.png)")


if __name__ == "__main__":
    main()

"""Background music per story chapter + sound effects per scene.

What plays where is decided by an agent (SOUND_BRIEF.md) and written to output/sound.json. This module checks it,
previews it and mixes it into the final video (vidgen render, instead of the plain music playlist):

    python sound.py check   <project>          validate output/sound.json
    python sound.py build   <project>          validate + mark it ready for the render (output/sound/built.json)
    python sound.py preview <project> <part>   output/sound/preview_pNN.m4a: that part's voice + music + effects,
                                               and how loud the effects are next to the voice

output/sound.json:
{
  "music": [{"chapter": "opening", "track": "Ambient/Healing.mp3", "db": -18},
            {"chapter": 1, "track": "Classical/Satie - Gnossienne No 1.mp3"}],
  "cards": {"file": "sounds/soft_whoosh.wav", "db": -16},          # optional: a sound on every title card
  "sfx": [{"part": 2, "at": 3.2, "file": "sounds/sea_waves.wav", "kind": "ambient", "dur": 9, "db": -20},
          {"part": 2, "at": 14.6, "file": "sounds/knife_cut.wav", "kind": "spot", "db": -10}],
  "credits": ["\"Sea waves\" by X, CC0, https://..."]
}
Times are seconds inside the part's own narration (the scene times of output/plan.json). db is relative to the
narration's loudness (-20 = 20 dB quieter than the voice). Music is ducked under the voice; effects are not.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MUSIC_DIR = HERE / "music"
AUDIO_EXT = (".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac", ".opus")
LIMITS = {"ambient": (-32.0, -12.0), "spot": (-26.0, -4.0), "card": (-28.0, -8.0), "music": (-30.0, -10.0)}
DEFAULT_DB = {"ambient": -20.0, "spot": -12.0, "card": -16.0, "music": -18.0}
PER_PART = 6  # most effects one part may carry (the brief asks for about 3: medium density)


def out_dir(p: Path):
    return p / "output" / "sound"


def load(p: Path):
    f = p / "output" / "sound.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _plan(p: Path):
    return json.loads((p / "output" / "plan.json").read_text(encoding="utf-8"))


def music_tracks():
    """Every track of the shared music library, as 'Folder/Name.mp3'."""
    return sorted(f.relative_to(MUSIC_DIR).as_posix() for f in MUSIC_DIR.rglob("*")
                  if f.suffix.lower() in AUDIO_EXT and f.is_file())


def _chapters(p: Path):
    import chapters
    return chapters.built(p)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def check(p: Path, data=None):
    """Problems with output/sound.json, as readable sentences (empty list = fine)."""
    import vidgen
    try:
        data = data if data is not None else load(p)
    except ValueError as e:
        return [f"sound.json lỗi JSON: {e}"]
    if not data:
        return ["chưa có output/sound.json"]
    errs = []
    lengths = {pt["num"]: pt["duration"] for pt in _plan(p)["parts"]}
    b = _chapters(p)
    chap_nums = [c["num"] for c in b["chapters"]] if b else []
    lib = set(music_tracks())
    music = data.get("music") or []
    if not music:
        errs.append("music: chưa chọn bài nào")
    if music and not b:
        errs.append("chưa có chapter đã build (tab Render → 📚 Chapter) — nhạc đi theo chapter")
    seen = set()
    for m in music:
        ch = m.get("chapter")
        if ch != "opening" and ch not in chap_nums:
            errs.append(f"music: chapter {ch!r} không có (dùng \"opening\" hoặc số chapter {chap_nums})")
        if ch in seen:
            errs.append(f"music: chapter {ch!r} có 2 bài")
        seen.add(ch)
        if m.get("track") not in lib:
            errs.append(f"music: không có bài {m.get('track')!r} trong thư viện")
        if "db" in m and not (_num(m["db"]) and LIMITS["music"][0] <= m["db"] <= LIMITS["music"][1]):
            errs.append(f"music chapter {ch}: db phải từ {LIMITS['music'][0]:g} đến {LIMITS['music'][1]:g}")
    missing = [n for n in chap_nums if n not in seen]
    if music and b and missing:
        errs.append(f"music: chapter {missing} chưa có bài")
    per = {}
    for i, s in enumerate(data.get("sfx") or [], 1):
        tag = f"sfx {i} (part {s.get('part')}, {s.get('at')}s)"
        n = s.get("part")
        if n not in lengths:
            errs.append(f"{tag}: không có part này")
            continue
        per[n] = per.get(n, 0) + 1
        kind = s.get("kind")
        if kind not in ("ambient", "spot"):
            errs.append(f"{tag}: kind phải là ambient hoặc spot")
            continue
        f = p / str(s.get("file") or "")
        if not (s.get("file") and f.is_file() and f.suffix.lower() in AUDIO_EXT):
            errs.append(f"{tag}: không có file âm thanh {s.get('file')!r}")
            continue
        at = s.get("at")
        if not (_num(at) and 0 <= at < lengths[n]):
            errs.append(f"{tag}: at phải trong 0–{lengths[n]:.1f}s")
        if kind == "ambient":
            d = s.get("dur")
            if not (_num(d) and 2 <= d <= 40):
                errs.append(f"{tag}: ambient cần dur 2–40s")
            elif _num(at) and at + d > lengths[n] + 0.5:
                errs.append(f"{tag}: kéo dài quá hết part ({at}+{d} > {lengths[n]:.1f}s)")
        elif vidgen.duration(f) > 12 and not _num(s.get("dur")):
            errs.append(f"{tag}: file spot dài {vidgen.duration(f):.0f}s — cắt ngắn hoặc ghi dur")
        db = s.get("db", DEFAULT_DB[kind])
        lo, hi = LIMITS[kind]
        if not (_num(db) and lo <= db <= hi):
            errs.append(f"{tag}: db phải từ {lo:g} đến {hi:g} cho {kind}")
    for n, k in per.items():
        if k > PER_PART:
            errs.append(f"part {n}: {k} hiệu ứng — quá dày (tối đa {PER_PART})")
    c = data.get("cards")
    if c:
        if not (p / str(c.get("file") or "")).is_file():
            errs.append(f"cards: không có file {c.get('file')!r}")
        db = c.get("db", DEFAULT_DB["card"])
        if not (_num(db) and LIMITS["card"][0] <= db <= LIMITS["card"][1]):
            errs.append(f"cards: db phải từ {LIMITS['card'][0]:g} đến {LIMITS['card'][1]:g}")
    return errs


def _sig(f: Path):
    st = f.stat()
    return hashlib.md5(f"{st.st_size}:{st.st_mtime_ns}".encode()).hexdigest()


def built(p: Path):
    """The checked sound plan if output/sound/built.json still matches sound.json (and the chapters), else None."""
    f, src = out_dir(p) / "built.json", p / "output" / "sound.json"
    if not (f.exists() and src.exists()):
        return None
    b = json.loads(f.read_text(encoding="utf-8"))
    ch = _chapters(p)
    if b.get("source") != _sig(src) or b.get("chapters") != [c["parts"] for c in (ch or {}).get("chapters", [])]:
        return None
    return load(p)


def build(p: Path, emit=print):
    data = load(p)
    errs = check(p, data)
    if errs:
        raise RuntimeError("sound.json chưa đúng:\n- " + "\n- ".join(errs))
    d = out_dir(p)
    d.mkdir(parents=True, exist_ok=True)
    ch = _chapters(p)
    titles = {c["num"]: c["title"] for c in ch["chapters"]}
    for m in sorted(data["music"], key=lambda m: -1 if m["chapter"] == "opening" else m["chapter"]):
        name = "Mở đầu" if m["chapter"] == "opening" else titles[m["chapter"]]
        emit(f"  🎵 {name}: {m['track']}")
    per = {}
    for s in data.get("sfx") or []:
        per.setdefault(s["part"], []).append(s)
    for n in sorted(per):
        emit(f"  🔊 part {n}: " + ", ".join(f"{Path(s['file']).stem} @{s['at']:g}s" for s in per[n]))
    (d / "built.json").write_text(json.dumps({"source": _sig(p / "output" / "sound.json"),
                                              "chapters": [c["parts"] for c in ch["chapters"]]}), encoding="utf-8")
    emit(f"✓ {len(data['music'])} bài nhạc, {sum(len(v) for v in per.values())} hiệu ứng ở {len(per)} part")
    return data


def track_names(p: Path):
    data = built(p)
    return list(dict.fromkeys(Path(m["track"]).name for m in (data or {}).get("music", [])))


def credits_text(p: Path):
    data = built(p)
    return "\n".join(x.strip() for x in (data or {}).get("credits", []) if x.strip())


# ------------------------------------------------------------------------------------------------ mixing
def music_plan(p: Path, data, layout):
    """(tracks, starts, dbs): which track starts where. A chapter's music starts with its title card (or its first
    part when there are no cards); the opening's music at 0."""
    ch = _chapters(p)
    at = {}
    for x in layout:
        if x["kind"] == "card" and x["num"] > 0:
            at.setdefault(x["num"], x["t"])
        elif x["kind"] == "part":
            c = next((c for c in ch["chapters"] if c["parts"][0] == x["num"]), None)
            if c:
                at.setdefault(c["num"], x["t"])
    rows = []
    for m in data["music"]:
        t = 0.0 if m["chapter"] == "opening" else at.get(m["chapter"])
        if t is not None:
            rows.append((t, MUSIC_DIR / m["track"], float(m.get("db", DEFAULT_DB["music"]))))
    rows.sort(key=lambda r: r[0])
    if rows:
        rows[0] = (0.0,) + rows[0][1:]
    return [r[1] for r in rows], [r[0] for r in rows], [r[2] for r in rows]


def cues(p: Path, data, layout):
    """Every effect with its absolute time in the mixed timeline."""
    import vidgen
    start = {x["num"]: x["t"] for x in layout if x["kind"] == "part"}
    out = []
    for s in data.get("sfx") or []:
        if s["part"] not in start:
            continue
        f = p / s["file"]
        dur = float(s["dur"]) if _num(s.get("dur")) else min(vidgen.duration(f), 12.0)
        out.append({"file": f, "t": start[s["part"]] + float(s["at"]), "dur": dur, "kind": s["kind"],
                    "db": float(s.get("db", DEFAULT_DB[s["kind"]]))})
    c = data.get("cards")
    if c:
        f = p / c["file"]
        for x in layout:
            if x["kind"] == "card":
                out.append({"file": f, "t": x["t"] + 0.05, "dur": min(vidgen.duration(f), x["dur"]), "kind": "spot",
                            "db": float(c.get("db", DEFAULT_DB["card"]))})
    return out


def sfx_bed(cue_list, D, voice_db, out: Path):
    """All effects on one silent D-second track, each loudness-matched to the voice (db relative to it)."""
    import vidgen
    inputs, chains = [], []
    for k, c in enumerate(cue_list):
        g = max(-60.0, min(20.0, voice_db + c["db"] - vidgen.mean_db(c["file"])))
        fi = 1.0 if c["kind"] == "ambient" else 0.01
        fo = min(2.0 if c["kind"] == "ambient" else 0.3, c["dur"] / 3)
        inputs += (["-stream_loop", "-1"] if c["kind"] == "ambient" else []) + ["-i", str(c["file"])]
        ms = max(0, int(c["t"] * 1000))
        chains.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{c['dur']:.3f},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:st=0:d={fi},afade=t=out:st={max(0.0, c['dur'] - fo):.3f}:d={fo:.3f},"
                      f"volume={g:.2f}dB,adelay={ms}|{ms}[c{k}]")
    n = len(cue_list)
    chains.append("".join(f"[c{k}]" for k in range(n)) +
                  f"amix=inputs={n}:duration=longest:normalize=0,apad=whole_dur={D:.3f},atrim=0:{D:.3f}[fx]")
    r = vidgen.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(chains),
                    "-map", "[fx]", "-c:a", "flac", str(out)])
    if r.returncode:
        raise RuntimeError(f"ffmpeg (hiệu ứng âm thanh) lỗi:\n{r.stderr[-2000:]}")
    return out


def mix(p: Path, src: Path, layout, out_file: Path, video=True, log=print, data=None):
    """src (the joined voice-only video, or a part's voice) + music per chapter (ducked under the voice) + effects
    -> out_file. layout: [{"kind": "part"|"card", "num", "t", "dur"}] in timeline order."""
    import vidgen
    data = data or built(p)
    D = vidgen.duration(src)
    d = out_dir(p)
    d.mkdir(parents=True, exist_ok=True)
    tracks, starts, dbs = music_plan(p, data, layout)
    inputs, chain = ["-i", str(src)], ["[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[v][sc]"]
    mixed = ["[v]"]
    if tracks:
        bed = out_file.with_name(out_file.stem + "_music.flac")
        gains = [vidgen.music_gain(src, t, db) for t, db in zip(tracks, dbs)]
        order = vidgen.music_bed(tracks, gains, D, bed, starts if len(tracks) > 1 else None)
        inputs += ["-i", str(bed)]
        chain.append(f"[1:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:st=0:d=2,"
                     f"afade=t=out:st={max(0.0, D - 5):.3f}:d=5[m];"
                     "[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=80:release=900[md]")
        mixed.append("[md]")
        log("  nhạc theo chapter: " + " → ".join(x.stem for x in order))
    else:
        chain[0] = "[0:a]aresample=48000,aformat=channel_layouts=stereo[v]"
    cl = cues(p, data, layout)
    if cl:
        fx = sfx_bed(cl, D, vidgen.mean_db(src), out_file.with_name(out_file.stem + "_sfx.flac"))
        inputs += ["-i", str(fx)]
        chain.append(f"[{len(inputs) // 2 - 1}:a]anull[fx]")
        mixed.append("[fx]")
        log(f"  hiệu ứng âm thanh: {len(cl)}")
    chain.append("".join(mixed) + f"amix=inputs={len(mixed)}:duration=first:normalize=0,alimiter=limit=0.95:level=0[a]")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(chain)]
    cmd += (["-map", "0:v", "-c:v", "copy"] if video else []) + ["-map", "[a]", "-t", f"{D:.3f}", "-c:a", "aac",
                                                                 "-b:a", "192k", "-movflags", "+faststart", str(out_file)]
    r = vidgen.run(cmd)
    for f in (out_file.with_name(out_file.stem + "_music.flac"), out_file.with_name(out_file.stem + "_sfx.flac")):
        f.unlink(missing_ok=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg (trộn âm thanh) lỗi:\n{r.stderr[-2000:]}")
    return out_file


def lufs(path: Path) -> float:
    """Integrated loudness (EBU R128) of a file's sound."""
    import re
    import vidgen
    err = vidgen.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"]).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return float(m[-1]) if m else -70.0


def preview(p: Path, num: int, log=print):
    """One part's narration with its chapter's music and its effects (no title cards) -> m4a, plus loudness."""
    import vidgen
    if not built(p):
        raise RuntimeError("sound.json chưa build (python sound.py build)")
    part = next(x for x in _plan(p)["parts"] if x["num"] == num)
    voice = p / "voices" / part["voice"]
    ch = _chapters(p)
    c = next((c for c in ch["chapters"] if num in c["parts"]), None)
    layout = [{"kind": "part", "num": num, "t": 0.0, "dur": vidgen.duration(voice)}]
    data = dict(built(p))
    want = c["num"] if c else "opening"
    music = [m for m in data["music"] if m["chapter"] == want] or data["music"][:1]
    data["music"] = [{**m, "chapter": "opening"} for m in music]  # this chapter's track, from 0
    data["cards"] = None
    out = out_dir(p) / f"preview_p{num:02d}.m4a"
    out.parent.mkdir(parents=True, exist_ok=True)
    mix(p, voice, layout, out, video=False, log=log, data=data)
    v, m = lufs(voice), lufs(out)
    log(f"  giọng: {v:.1f} LUFS · bản trộn: {m:.1f} LUFS ({m - v:+.1f} dB) → {out.as_posix()}")
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(HERE))
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("check", "build", "preview") or (a[0] == "preview" and len(a) != 3):
        print(__doc__)
        sys.exit(2)
    p = Path(a[1]).resolve()
    try:
        if a[0] == "check":
            errs = check(p)
            print("OK" if not errs else "\n".join("✗ " + e for e in errs))
            sys.exit(1 if errs else 0)
        if a[0] == "build":
            build(p)
        else:
            preview(p, int(a[2]))
    except RuntimeError as e:
        print("✗", e)
        sys.exit(1)


if __name__ == "__main__":
    main()

"""
assemble_full.py - Single-generation seamless 1920x1080 @ 30fps master assembly for
Durian - Producer Cut (all 8 chapters -> Durian-Producer-Cut-Full.mp4).

Smoothing & Quality Engineering:
  1. Uses all 8 cleaned, buzz-free (pitch=0, no rubberband) narration tracks from voices/part 1..8.m4a.
  2. Smoothly normalizes Parts 1 & 2 from 24 fps -> 30 fps via frame-blended cadence
     (minterpolate=fps=30:mi_mode=blend: zero 3:2 freeze-judder, zero warping on text/AI clips).
  3. Fixes Part 3's hard frame-0 pop (luma=102.2) with a silky 0.45s fade-in from black.
  4. Inserts calibrated velvet-black chapter breathers (0.20s after cliffhanger Parts 1 & 5 which
     already carry ~1.6s natural silence; 0.30s on the other 5 chapter joins; 0.40s final black hold).
  5. Single-pass FFmpeg filter_complex concat (zero double-compression, exact sample/frame alignment,
     20ms click-free boundary audio micro-fades, stereo 48kHz AAC 192k, H.264 High@4.1 CRF 17).
  6. Generates YouTube chapter timestamps (chapters.txt), timeline.json, and consolidated credits_all.txt.
"""
from __future__ import annotations

import json
import os
import subprocess as sp
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJ = ROOT.parent.parent
FPS = 30
SR = 48000

CHAPTERS = [
    # (num, title, video_rel, voice_rel, src_fps, extra_fade_in_sec, gap_after_sec)
    (1, "The Cupboard",       "output/pilot/Durian-Part-01-Cupboard-v3.mp4",                  "voices/part 1.m4a", 24, 0.00, 0.20),
    (2, "The First Bite",     "output/part-02/Durian-Part-02-Smooth.mp4",                    "voices/part 2.m4a", 24, 0.00, 0.30),
    (3, "Two Smells",         "output/part-03/Durian-Part-03-Two-Smells.mp4",                "voices/part 3.m4a", 30, 0.45, 0.30),
    (4, "A Taste of Borneo",  "output/part-04/Durian-Part-04-A-Taste-of-Borneo-v2-clean.mp4","voices/part 4.m4a", 30, 0.00, 0.30),
    (5, "The Catch",          "output/part-05/Durian-Part-05-The-Catch-clean.mp4",           "voices/part 5.m4a", 30, 0.00, 0.20),
    (6, "Which One First?",   "output/part-06/Durian-Part-06-Which-One-First.mp4",           "voices/part 6.m4a", 30, 0.00, 0.30),
    (7, "The Second Bite",    "output/part-07/Durian-Part-07-The-Second-Bite.mp4",           "voices/part 7.m4a", 30, 0.00, 0.30),
    (8, "The Last Piece",     "output/part-08/Durian-Part-08-The-Last-Piece.mp4",            "voices/part 8.m4a", 30, 0.00, 0.40),
]


def probe_dur(p: Path) -> float:
    return float(sp.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)],
        text=True,
    ).strip())


def fmt_yt_ts(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 60}:{s % 60:02d}"


def build():
    inputs: list[str] = []
    f_lines: list[str] = []
    concat_in: list[str] = []
    timeline: list[dict] = []
    cur_sec = 0.0

    print("=== BUILDING SINGLE-GENERATION 8-PART TIMELINE ===", flush=True)
    for idx, (num, title, v_rel, a_rel, src_fps, fade_in, gap_after) in enumerate(CHAPTERS):
        vp = PROJ / v_rel
        ap = PROJ / a_rel
        assert vp.exists(), f"Missing video: {vp}"
        assert ap.exists(), f"Missing voice: {ap}"
        d_v = probe_dur(vp)
        d_a = probe_dur(ap)

        # Snap to exact integer 30fps frames so video and audio stay mathematically frame-locked
        ch_frames = round(d_a * FPS)
        ch_dur = ch_frames / FPS
        gap_frames = round(gap_after * FPS)
        gap_dur = gap_frames / FPS
        tot_dur = ch_dur + gap_dur

        v_in = idx * 2
        a_in = idx * 2 + 1
        inputs += ["-i", str(vp), "-i", str(ap)]

        timeline.append({
            "part": num,
            "title": title,
            "start_sec": round(cur_sec, 3),
            "yt_ts": fmt_yt_ts(cur_sec),
            "chapter_dur": round(ch_dur, 3),
            "gap_after": round(gap_dur, 3),
            "boundary_end_sec": round(cur_sec + ch_dur, 3),
            "boundary_black_mid": round(cur_sec + ch_dur + gap_dur * 0.5, 3),
        })
        print(f"  Part {num} [{fmt_yt_ts(cur_sec):>4s}] {title:18s} | {d_v:5.2f}s ({src_fps}fps->30fps) + {gap_dur:.2f}s black | fade_in={fade_in:.2f}s", flush=True)
        cur_sec += tot_dur

        vf = ["scale=1920:1080:flags=lanczos", "setsar=1"]
        if src_fps != FPS:
            vf.append(f"minterpolate=fps={FPS}:mi_mode=blend")
        else:
            vf.append(f"fps={FPS}")
        if fade_in > 0:
            vf.append(f"fade=t=in:st=0:d={fade_in:.3f}:color=black")
        vf += [
            f"trim=duration={ch_dur:.6f}",
            "setpts=PTS-STARTPTS",
        ]
        if gap_dur > 0:
            vf.append(f"tpad=stop_mode=add:stop_duration={gap_dur:.6f}:color=black")
        vf += [
            f"trim=duration={tot_dur:.6f}",
            "setpts=PTS-STARTPTS",
            "format=yuv420p",
        ]
        f_lines.append(f"[{v_in}:v:0]{','.join(vf)}[v{idx}];")

        af = [
            f"aresample={SR}",
            "aformat=sample_fmts=fltp:channel_layouts=stereo",
            "afade=t=in:st=0:d=0.020",
            f"afade=t=out:st={max(0.0, ch_dur - 0.030):.6f}:d=0.030",
            f"apad=whole_dur={tot_dur:.6f}",
            f"atrim=duration={tot_dur:.6f}",
            "asetpts=PTS-STARTPTS",
        ]
        f_lines.append(f"[{a_in}:a:0]{','.join(af)}[a{idx}];")
        concat_in.append(f"[v{idx}][a{idx}]")

    f_lines.append(f"{''.join(concat_in)}concat=n={len(CHAPTERS)}:v=1:a=1[vout][aout]")
    filtergraph = "\n".join(f_lines)

    out_mp4 = ROOT / "Durian-Producer-Cut-Full.mp4"
    work_mp4 = ROOT / "work_full.mp4"
    print(f"\n=== ENCODING MASTER ({cur_sec:.2f}s = {fmt_yt_ts(cur_sec)}, {round(cur_sec*FPS)} frames @ 30fps) ===", flush=True)

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        *inputs,
        "-filter_complex", filtergraph,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level:v", "4.1",
        "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
        "-movflags", "+faststart",
        str(work_mp4),
    ]
    res = sp.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Master encode failed:\n{res.stderr}")
    os.replace(work_mp4, out_mp4)
    (ROOT / "_filtergraph.txt").unlink(missing_ok=True)

    # Write YouTube chapter timestamps + JSON timeline + consolidated credits
    ch_lines = ["# YouTube Chapter Timestamps — Durian: Producer Cut", ""]
    for item in timeline:
        ch_lines.append(f"{item['yt_ts']} {item['title']}")
    (ROOT / "chapters.txt").write_text("\n".join(ch_lines) + "\n", encoding="utf-8")
    (ROOT / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")

    cred_lines = [
        "# Consolidated Visual Credits & Licenses — Durian: Producer Cut (Parts 4–8)",
        "# All external photographs verified commercial-safe (Public Domain / CC0 / CC BY / CC BY-SA).",
        "",
    ]
    for pnum, fname in [
        (4, "part-04/credits_v2.txt"),
        (5, "part-05/credits.txt"),
        (6, "part-06/credits.txt"),
        (7, "part-07/credits.txt"),
        (8, "part-08/credits.txt"),
    ]:
        cf = PROJ / "output" / fname
        if cf.exists():
            cred_lines.append(f"## Part {pnum:02d}")
            for line in cf.read_text(encoding="utf-8").splitlines():
                if line.strip() and not line.startswith("#"):
                    cred_lines.append(line)
            cred_lines.append("")
    (ROOT / "credits_all.txt").write_text("\n".join(cred_lines), encoding="utf-8")

    print(f"SUCCESS -> {out_mp4.resolve()} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)


if __name__ == "__main__":
    build()

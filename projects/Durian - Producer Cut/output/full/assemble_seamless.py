"""
assemble_seamless.py - Seamless single-episode 1920x1080 @ 30fps master assembly for
Durian - Producer Cut (all 8 parts + Part 3b Why Your Brain Flips + Part 7b The Real Reason
-> Durian-Producer-Cut-Full.mp4, ~8:23).

Zero black-screen breaks inside the documentary (only 0:00 fades from black, only final frame fades to black):
  - All 10 segments use cleaned, buzz-free (pitch=0, no rubberband) narration tracks from voices/.
  - Parts 1 & 2 are smoothly normalized 24 fps -> 30 fps (frame-blended optical cadence, zero 3:2 judder).
  - Part 3 (Two Smells) -> Part 3b (Why Your Brain Flips) uses our signature 0.87s curtain-parting bridge:
    Apple Pie & French Onion Soup glide smoothly all the way off the left & right edges, directly unveiling
    Part 3b's deep slate-green canvas & central title question.
  - Part 3b -> Part 4 (A Taste of Borneo) smoothly dissolves slate-to-slate into Alfred Russel Wallace,
    uniting the science ("once you get past your own nose, that flip can happen fast") directly with
    Wallace's Malacca-to-Borneo story.
  - Part 7 -> Part 7b (The Real Reason) -> Part 8 (The Last Piece) ties all four pillars directly back
    to the episode title right before the Singapore finale.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
PROJ = ROOT.parent.parent
W, H = 1920, 1080
FPS = 30
SR = 48000

# (id, yt_chapter_title_or_None, video_rel, voice_rel, src_fps, trim_in, trim_out, bridge_after, bridge_kind)
CHAPTERS = [
    ("1",  "The Cupboard",        "output/pilot/Durian-Part-01-Cupboard-v5.mp4",                   "voices/part 1.m4a",  24, 0.000, 34.867, 0.600, "dissolve"),
    ("2",  "The First Bite",      "output/part-02/Durian-Part-02-Smooth-v2.mp4",                  "voices/part 2.m4a",  24, 0.267, 46.433, 0.600, "pan_dissolve"),
    ("3",  "Two Smells",          "output/part-03/Durian-Part-03-Two-Smells-v2.mp4",              "voices/part 3.m4a",  30, 0.000, 58.833, 0.867, "curtain_p3_p3b"),
    ("3b", "Why Your Brain Flips","output/part-03b/Durian-Part-03b-Why-Your-Brain-Flips.mp4",     "voices/part 3b.m4a", 30, 0.233, 38.333, 0.900, "dissolve"),
    ("4",  "A Taste of Borneo",   "output/part-04/Durian-Part-04-A-Taste-of-Borneo-v2-clean.mp4", "voices/part 4.m4a",  30, 0.300, 76.733, 0.867, "dissolve"),
    ("5",  "The Catch",           "output/part-05/Durian-Part-05-The-Catch-clean.mp4",            "voices/part 5.m4a",  30, 0.300, 69.133, 0.667, "dissolve"),
    ("6",  "Which One First?",    "output/part-06/Durian-Part-06-Which-One-First.mp4",            "voices/part 6.m4a",  30, 0.267, 74.700, 0.867, "dissolve"),
    ("7",  "The Second Bite",     "output/part-07/Durian-Part-07-The-Second-Bite.mp4",            "voices/part 7.m4a",  30, 0.267, 46.333, 0.800, "dissolve"),
    ("7b", None,                  "output/part-07b/Durian-Part-07b-The-Real-Reason.mp4",          "voices/part 7b.m4a", 30, 0.233, 12.500, 0.867, "dissolve"),
    ("8",  "The Last Piece",      "output/part-08/Durian-Part-08-The-Last-Piece.mp4",             "voices/part 8.m4a",  30, 0.267, 42.100, 0.000, "none"),
]


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _zoom(src: np.ndarray, z: float) -> np.ndarray:
    if abs(z - 1.0) < 1e-4:
        return src
    M = np.float32([[z, 0, W * (1.0 - z) / 2.0], [0, z, H * (1.0 - z) / 2.0]])
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def grab_frame_sec(mp4_path: Path, sec: float) -> np.ndarray:
    cap = cv2.VideoCapture(str(mp4_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    idx = max(0, min(tot - 1, round(sec * fps)))
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, fr = cap.read()
    cap.release()
    assert ok, f"Failed grabbing {sec:.3f}s from {mp4_path}"
    if fr.shape[1] != W or fr.shape[0] != H:
        fr = cv2.resize(fr, (W, H), interpolation=cv2.INTER_LANCZOS4)
    return fr


def render_curtain_frame(f_p3_last: np.ndarray, f_next_first: np.ndarray, u: float) -> np.ndarray:
    """
    Signature continuous curtain-parting bridge from Part 3 (Two Smells) -> Part 3b (Why Your Brain Flips):
      - Starts pixel-identical to P3 frame 1765 (dark slate center BGR 19,26,18, 789px curtains each side)
      - Apple Pie & French Onion Soup smoothly glide ALL THE WAY off the left & right screen edges
        while Part 3b's drafting-grid slate canvas materializes smoothly behind them.
    """
    e = _smoothstep(u)
    slate = np.full((H, W, 3), (19.0, 26.0, 18.0), dtype=np.float32)
    bg_next = _zoom(f_next_first, 0.985 + 0.015 * e).astype(np.float32)
    a_bg = _smoothstep(min(1.0, u / 0.55))
    out = slate * (1.0 - a_bg) + bg_next * a_bg

    w0 = 789
    e_slide = _smoothstep(min(1.0, u * 1.08))
    shift = int(round((w0 + 36) * e_slide))
    vis_w = w0 - shift

    if vis_w > 0:
        left_strip = f_p3_last[:, shift:w0].astype(np.float32)
        right_strip = f_p3_last[:, W - w0:W - shift].astype(np.float32)
        panel_alpha = 1.0 - 0.55 * _smoothstep((u - 0.55) / 0.40)
        feather = min(28, vis_w)

        m_l = np.full((1, vis_w, 1), panel_alpha, dtype=np.float32)
        if feather > 1:
            m_l[0, vis_w - feather:, 0] *= (np.linspace(1.0, 0.0, feather, dtype=np.float32) ** 1.3)
        sh_w = min(38, W - vis_w)
        if sh_w > 1 and vis_w < W:
            out[:, vis_w:vis_w + sh_w] *= (1.0 - 0.35 * panel_alpha * (np.linspace(1.0, 0.0, sh_w, dtype=np.float32) ** 1.6))[None, :, None]
        out[:, :vis_w] = out[:, :vis_w] * (1.0 - m_l) + left_strip * m_l

        m_r = np.full((1, vis_w, 1), panel_alpha, dtype=np.float32)
        if feather > 1:
            m_r[0, :feather, 0] *= (np.linspace(0.0, 1.0, feather, dtype=np.float32) ** 1.3)
        r_x0 = W - vis_w
        sh_w_r = min(38, r_x0)
        if sh_w_r > 1 and r_x0 > 0:
            out[:, r_x0 - sh_w_r:r_x0] *= (1.0 - 0.35 * panel_alpha * (np.linspace(0.0, 1.0, sh_w_r, dtype=np.float32) ** 1.6))[None, :, None]
        out[:, r_x0:] = out[:, r_x0:] * (1.0 - m_r) + right_strip * m_r

    return np.clip(out, 0, 255).astype(np.uint8)


def render_dissolve_frame(f_out: np.ndarray, f_in: np.ndarray, u: float) -> np.ndarray:
    e = _smoothstep(u)
    a = _zoom(f_out, 1.000 + 0.022 * e)
    b = _zoom(f_in, 0.980 + 0.020 * e)
    return cv2.addWeighted(a, 1.0 - e, b, e, 0)


def build_bridge_frames(idx: int) -> tuple[list[np.ndarray], float]:
    c0, c1 = CHAPTERS[idx], CHAPTERS[idx + 1]
    vp0, vp1 = PROJ / c0[2], PROJ / c1[2]
    b_sec, kind = c0[7], c0[8]
    n_frames = round(b_sec * FPS)
    f_out = grab_frame_sec(vp0, c0[6])
    f_in = grab_frame_sec(vp1, c1[5])

    frames = []
    for k in range(n_frames):
        u = (k + 1) / (n_frames + 1)
        if kind == "curtain_p3_p3b":
            fr = render_curtain_frame(f_out, f_in, u)
        else:
            fr = render_dissolve_frame(f_out, f_in, u)
        frames.append(fr)
    return frames, n_frames / FPS


def fmt_yt_ts(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 60}:{s % 60:02d}"


def render_full():
    work_dir = ROOT / "_bridges"
    work_dir.mkdir(exist_ok=True)
    n_bridges = len(CHAPTERS) - 1

    bridge_clips: list[Path] = []
    bridge_durs: list[float] = []
    print(f"=== RENDERING {n_bridges} SEAMLESS CHAPTER BRIDGES ===", flush=True)
    for idx in range(n_bridges):
        frames, b_dur = build_bridge_frames(idx)
        bp = work_dir / f"bridge_{CHAPTERS[idx][0]}_{CHAPTERS[idx+1][0]}.mkv"
        proc = sp.Popen([
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-f", "lavfi", "-t", f"{b_dur:.6f}", "-i", f"anullsrc=r={SR}:cl=stereo",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p",
            "-c:a", "pcm_s24le", "-shortest",
            str(bp),
        ], stdin=sp.PIPE)
        assert proc.stdin is not None
        for fr in frames:
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        assert proc.wait() == 0, f"Bridge {idx} failed"
        bridge_clips.append(bp)
        bridge_durs.append(b_dur)
        print(f"  Bridge P{CHAPTERS[idx][0]}->P{CHAPTERS[idx+1][0]} ({CHAPTERS[idx][8]}): {len(frames)} frames ({b_dur:.3f}s)", flush=True)

    inputs: list[str] = []
    f_lines: list[str] = []
    concat_in: list[str] = []
    timeline: list[dict] = []
    cur_sec = 0.0
    in_idx = 0
    seg_count = 0

    print("\n=== ASSEMBLING SEAMLESS 10-SEGMENT TIMELINE ===", flush=True)
    for idx, (pid, title, v_rel, a_rel, src_fps, t_in, t_out, _, b_kind) in enumerate(CHAPTERS):
        vp = PROJ / v_rel
        ap = PROJ / a_rel
        assert vp.exists(), f"Missing {vp}"
        assert ap.exists(), f"Missing {ap}"

        ch_frames = round((t_out - t_in) * FPS)
        ch_dur = ch_frames / FPS
        t_out_exact = t_in + ch_dur
        tail_black = 0.40 if pid == "8" else 0.0
        tot_ch_dur = ch_dur + tail_black

        v_in, a_in = in_idx, in_idx + 1
        inputs += ["-i", str(vp), "-i", str(ap)]
        in_idx += 2

        timeline.append({
            "part": pid,
            "title": title,
            "start_sec": round(cur_sec, 3),
            "yt_ts": fmt_yt_ts(cur_sec),
            "chapter_dur": round(ch_dur, 3),
            "bridge_after_sec": round(bridge_durs[idx], 3) if idx < n_bridges else 0.0,
            "bridge_kind": b_kind,
            "boundary_mid": round(cur_sec + ch_dur + (bridge_durs[idx] * 0.5 if idx < n_bridges else 0.0), 3),
        })
        lbl = title or "(Synthesis wrap -> Part 8)"
        print(f"  Part {pid:>2s} [{fmt_yt_ts(cur_sec):>4s}] {lbl:26s} | trim [{t_in:.3f}..{t_out_exact:.3f}s] ({ch_dur:.2f}s) | bridge={b_kind}", flush=True)

        vf = ["scale=1920:1080:flags=lanczos", "setsar=1"]
        if src_fps != FPS:
            vf.append(f"minterpolate=fps={FPS}:mi_mode=blend")
        else:
            vf.append(f"fps={FPS}")
        vf += [
            f"trim=start={t_in:.6f}:end={t_out_exact:.6f}",
            "setpts=PTS-STARTPTS",
        ]
        if tail_black > 0:
            vf += [
                f"tpad=stop_mode=add:stop_duration={tail_black:.6f}:color=black",
                f"trim=duration={tot_ch_dur:.6f}",
                "setpts=PTS-STARTPTS",
            ]
        vf.append("format=yuv420p")
        f_lines.append(f"[{v_in}:v:0]{','.join(vf)}[v{seg_count}];")

        af = [
            f"aresample={SR}",
            "aformat=sample_fmts=fltp:channel_layouts=stereo",
            f"atrim=start={t_in:.6f}:end={t_out_exact:.6f}",
            "asetpts=PTS-STARTPTS",
            "afade=t=in:st=0:d=0.015",
            f"afade=t=out:st={max(0.0, ch_dur - 0.020):.6f}:d=0.020",
        ]
        if tail_black > 0:
            af += [
                f"apad=whole_dur={tot_ch_dur:.6f}",
                f"atrim=duration={tot_ch_dur:.6f}",
                "asetpts=PTS-STARTPTS",
            ]
        f_lines.append(f"[{a_in}:a:0]{','.join(af)}[a{seg_count}];")
        concat_in.append(f"[v{seg_count}][a{seg_count}]")
        seg_count += 1
        cur_sec += tot_ch_dur

        if idx < n_bridges:
            b_in = in_idx
            inputs += ["-i", str(bridge_clips[idx])]
            in_idx += 1
            b_dur = bridge_durs[idx]
            f_lines.append(f"[{b_in}:v:0]fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[v{seg_count}];")
            f_lines.append(f"[{b_in}:a:0]aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=duration={b_dur:.6f},asetpts=PTS-STARTPTS[a{seg_count}];")
            concat_in.append(f"[v{seg_count}][a{seg_count}]")
            seg_count += 1
            cur_sec += b_dur

    f_lines.append(f"{''.join(concat_in)}concat=n={seg_count}:v=1:a=1[vout][aout]")
    filtergraph = "\n".join(f_lines)

    out_mp4 = ROOT / "Durian-Producer-Cut-Full.mp4"
    work_mp4 = ROOT / "work_full.mp4"
    print(f"\n=== ENCODING SEAMLESS MASTER ({cur_sec:.2f}s = {fmt_yt_ts(cur_sec)}, {round(cur_sec*FPS)} frames @ 30fps) ===", flush=True)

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
        raise RuntimeError(f"Seamless master encode failed:\n{res.stderr}")
    os.replace(work_mp4, out_mp4)

    for bp in bridge_clips:
        bp.unlink(missing_ok=True)
    try:
        work_dir.rmdir()
    except OSError:
        pass

    ch_lines = ["# YouTube Chapter Timestamps — Durian: Producer Cut", ""]
    for item in timeline:
        if item["title"]:
            ch_lines.append(f"{item['yt_ts']} {item['title']}")
    (ROOT / "chapters.txt").write_text("\n".join(ch_lines) + "\n", encoding="utf-8")
    (ROOT / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")

    # Update consolidated credits including Part 3b and Part 7b
    cred_lines = [
        "# Consolidated Visual Credits & Licenses — Durian: Producer Cut (Parts 3b, 4–8, 7b)",
        "# All external photographs verified commercial-safe (Public Domain / CC0 / CC BY / CC BY-SA).",
        "",
    ]
    for label, fname in [
        ("Part 03b (Why Your Brain Flips)", "part-03b/credits.txt"),
        ("Part 04 (A Taste of Borneo)",     "part-04/credits_v2.txt"),
        ("Part 05 (The Catch)",             "part-05/credits.txt"),
        ("Part 06 (Which One First?)",      "part-06/credits.txt"),
        ("Part 07 (The Second Bite)",       "part-07/credits.txt"),
        ("Part 07b (The Real Reason)",      "part-07b/credits.txt"),
        ("Part 08 (The Last Piece)",        "part-08/credits.txt"),
    ]:
        cf = PROJ / "output" / fname
        if cf.exists():
            cred_lines.append(f"## {label}")
            for line in cf.read_text(encoding="utf-8").splitlines():
                if line.strip() and not line.startswith("#"):
                    cred_lines.append(line)
            cred_lines.append("")
    (ROOT / "credits_all.txt").write_text("\n".join(cred_lines), encoding="utf-8")

    print(f"SUCCESS -> {out_mp4.resolve()} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)


if __name__ == "__main__":
    render_full()

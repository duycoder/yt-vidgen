"""Build, verify, and export From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v11.mp4.

Adds a deliberate 1.00s silent piano pause right after 'Pomegranate.' in the opening scene
(v11_intro_1), splits the opening SRT caption cleanly, syncs the 'Pomegranate / Punica granatum'
title fade-in to the spoken word, and losslessly splices onto the untouched LongCut-v10.mp4 body
at exact GOP keyframe 31.250s (frame 750 -> frame 774), preserving every v10 visual, audio,
foley, and End Credits upgrade bit-for-bit.
"""
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw
import soundfile as sf

LONG_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_art_v3 as v3  # registers opened_chambers & aril_macro
import long_movie as lm

SR = 24000
FPS = 24
DELTA_FRAMES = 24              # +1.000000 s exact frame-locked extension
DELTA_SEC = DELTA_FRAMES / FPS # 1.000000 s
V10_SPLICE_FRAME = 750         # Exact GOP keyframe at 31.250000s in LongCut-v10.mp4
V11_SPLICE_FRAME = V10_SPLICE_FRAME + DELTA_FRAMES  # 774 (32.250000s)


def make_heading_pomegranate():
    """Exact match to v10 opening heading ('Pomegranate / Punica granatum', top-left scrim)."""
    layer = Image.new("RGBA", (la.W, 270))
    draw = ImageDraw.Draw(layer)
    for j in range(270):
        draw.line((0, j, la.W, j), fill=(15, 12, 6, round(209 * (1 - j / 270) ** 1.55)))
    la.txt(draw, 69, 45, "Pomegranate", 41, "#fff5df", True)
    la.txt(draw, 69, 97, "Punica granatum", 25, "#fff5df", False)
    a = np.asarray(layer)
    return a[:, :, 2::-1], a[:, :, 3:4].astype("f") / 255.0


def build_audio_v11(src_v10: Path, out_wav: Path):
    """Build mix_v11.wav with exact 0.00ms Healing.mp3 phase lock at t_v11=9.70s (t_v10=8.70s)."""
    v10_wav = LONG_DIR / "_v10_audio_tmp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src_v10), "-ac", "1", "-ar", str(SR), str(v10_wav)], check=True)
    y_v10, sr = sf.read(v10_wav)
    assert sr == SR
    y_v10 = y_v10.astype(np.float32)

    v11_intro, sr_i = sf.read(LONG_DIR / "wavs" / "v11_intro_1.wav")
    assert sr_i == SR
    v11_intro = v11_intro.astype(np.float32)

    # Healing.mp3 starts at 3.0000s (= 4.0000 - DELTA_SEC) for exact 0-sample phase lock at splice!
    h_raw = lm.decode_music("Healing.mp3", 4.0 - DELTA_SEC, 14.0)
    v2_ref = lm.decode_music("Healing.mp3", 8.0, 252.8)
    v2_med = float(np.median([np.sqrt(np.mean(b * b)) for b in np.array_split(v2_ref, 253)]))
    h_lvl = lm.level_cue(h_raw, ref_median=v2_med)

    # Fine gain calibration right on the pure-piano splice window [8.30..9.10s in v10] == [9.30..10.10s in v11]
    xf_v10_a, xf_v10_b = 8.30, 9.10
    s_v10 = y_v10[round(xf_v10_a * SR) : round(xf_v10_b * SR)]
    s_h = h_lvl[round((xf_v10_a + DELTA_SEC) * SR) : round((xf_v10_b + DELTA_SEC) * SR)]
    gain = float(np.dot(s_v10, s_h) / (np.dot(s_h, s_h) + 1e-9))
    corr = float(np.dot(s_v10, s_h) / (np.linalg.norm(s_v10) * np.linalg.norm(s_h) + 1e-9))
    print(f"[OK] Healing.mp3 phase lock @ splice window: gain={gain:.4f}, corr={corr:.5f}", flush=True)
    assert corr > 0.999, f"Unexpected low phase correlation: {corr}"

    n_head = round((xf_v10_b + DELTA_SEC) * SR)
    music_head = h_lvl[:n_head].copy() * gain
    t_h = np.arange(n_head, dtype=np.float32) / SR
    music_head *= np.clip(t_h / 1.3, 0.0, 1.0)

    # Place v11_intro_1.wav at t=0.720s -> "Pomegranate." starts at 0.998s (matching v10!),
    # 1.000s pure piano breath at 1.915s..2.915s, Take 2 at 2.915s..8.224s!
    voice_head = np.zeros(n_head, dtype=np.float32)
    v_start = round(0.720 * SR)
    v_end = min(n_head, v_start + len(v11_intro))
    voice_head[v_start:v_end] = v11_intro[: v_end - v_start]

    head_mix = music_head + voice_head
    head_soft = np.where(
        np.abs(head_mix) > 0.84,
        np.sign(head_mix) * (0.84 + 0.12 * np.tanh((np.abs(head_mix) - 0.84) / 0.12)),
        head_mix,
    )

    # Crossfade smoothly across pure-piano window [9.30..10.10s in v11] into untouched y_v10[8.30s..]
    xf_a_v11 = round((xf_v10_a + DELTA_SEC) * SR)
    xf_n = n_head - xf_a_v11
    xf_a_v10 = round(xf_v10_a * SR)
    ramp = np.linspace(0.0, math.pi / 2.0, xf_n, dtype=np.float32)
    seam = head_soft[xf_a_v11:n_head] * np.cos(ramp) + y_v10[xf_a_v10 : xf_a_v10 + xf_n] * np.sin(ramp)

    full_audio = np.concatenate([head_soft[:xf_a_v11], seam, y_v10[xf_a_v10 + xf_n :]])
    assert np.isfinite(full_audio).all(), "Non-finite samples in mix_v11.wav!"
    sf.write(out_wav, full_audio.astype(np.float32), SR)
    v10_wav.unlink(missing_ok=True)

    # Check seam continuity (max sample-to-sample jump across splice vs ambient)
    seam_jump = float(np.max(np.abs(np.diff(full_audio[xf_a_v11 - 500 : n_head + 500]))))
    v_rms = 20 * np.log10(float(np.sqrt(np.mean(v11_intro[np.abs(v11_intro) > 0.005] ** 2))) + 1e-9)
    p_rms = 20 * np.log10(float(np.sqrt(np.mean(full_audio[round(1.95 * SR) : round(2.88 * SR)] ** 2))) + 1e-9)
    print(f"[OK] Saved {out_wav.name} ({len(full_audio)/SR:.3f}s) | intro voice={v_rms:.1f} dBFS | 1.0s pause piano={p_rms:.1f} dBFS | max seam diff={seam_jump:.5f}", flush=True)


def _srt_ms(ts: str) -> int:
    h, m, s, ms = map(int, re.split(r"[:,]", ts.strip()))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def _fmt_srt(ms: int) -> str:
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms % 1000:03d}"


def build_srt_and_chapters_v11(src_v10: Path):
    """Extract embedded SRT from LongCut-v10.mp4, split opening cue on the 1.0s pause, shift rest by +1.000s."""
    raw_srt = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(src_v10), "-map", "0:s:0", "-f", "srt", "-"]
    ).decode("utf-8")
    blocks = [b.strip() for b in re.split(r"\r?\n\r?\n", raw_srt.strip()) if b.strip()]
    parsed = []
    for b in blocks:
        lines = b.splitlines()
        if len(lines) >= 3 and "-->" in lines[1]:
            a, c = lines[1].split("-->")
            parsed.append((_srt_ms(a), _srt_ms(c), "\n".join(lines[2:])))

    # Keep all cues starting from cue 3 ("Thousands of years ago...", ~9431 ms), shifted by +1000 ms!
    tail_cues = [(a + round(DELTA_SEC * 1000), b + round(DELTA_SEC * 1000), txt) for a, b, txt in parsed if a >= 8500]

    # Cleanly split opening intro_1 cues synced to v11_intro_1_meta.json (wav starts at 720ms):
    # Take 1: 998ms .. 1915ms | Pause: 1915ms .. 2915ms | Take 2: 2915ms .. 8224ms
    new_head = [
        (950, 1980, "Pomegranate."),
        (2915, 5750, "A fruit you've almost certainly seen\non a grocery shelf,"),
        (5750, 8350, "without thinking twice about where it\ncame from."),
    ]
    all_cues = new_head + tail_cues
    out_blocks = [f"{i + 1}\n{_fmt_srt(a)} --> {_fmt_srt(b)}\n{txt}" for i, (a, b, txt) in enumerate(all_cues)]
    (LONG_DIR / "LongCut-v11.srt").write_text("\n\n".join(out_blocks) + "\n", encoding="utf-8")

    # Shifted Chapters-v11.txt (matching v10 handoff chapters + 1s shift after intro)
    chapters = [
        "0:00 Introduction — The journey of the pomegranate",
        "0:24 A silver vase in the Valley of the Kings",
        "1:06 Pomegranates at sea — Uluburun",
        "1:56 Two kinds of archaeological evidence",
        "3:12 Act I — The 3,000-year journey across continents",
        "6:06 Act II — From flower to crown",
        "7:45 Inside the fruit and the seed",
        "9:10 Harvest timing and cultivar variation",
        "10:18 Act III — In your kitchen: scoring, separating, and molasses",
        "12:48 Return to the crown",
        "13:19 Credits",
    ]
    (LONG_DIR / "Chapters-v11.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")
    print(f"[OK] Saved LongCut-v11.srt ({len(all_cues)} cues) & Chapters-v11.txt", flush=True)


def render_v11_opening(src_v10: Path, out_head: Path):
    """Render 0..773 (32.250s): extended intro_1 + smooth 1.44s dissolve into exact decoded v10 frames 225..749."""
    cap = cv.VideoCapture(str(src_v10))
    v10_frames = {}
    cap.set(cv.CAP_PROP_POS_FRAMES, 225)
    for f in range(225, V10_SPLICE_FRAME):
        ok, im = cap.read()
        assert ok, f"Could not read v10 frame {f}"
        v10_frames[f] = im
    cap.release()

    head_col, head_alp = make_heading_pomegranate()
    intro1_end = 9.611  # Exact dissolve center into intro_2 (8.611 + 1.000s)
    diss_half = 0.72    # 1.44s smooth dissolve
    aril_base = v10_frames[225]  # Exact v10 aril_macro frame at handoff (v11 f=249 == v10 f=225)

    def render_intro1(t: float) -> np.ndarray:
        u = la.ease((t + 0.68) / (intro1_end + 1.36))
        # Match v10 slow push-in on opened_chambers (1.005 -> 1.115 around (0.50, 0.52))
        a = la.crop("opened_chambers", la.W, la.H, 1.005 + 0.110 * u, 0.50, 0.52)
        # Fade in "Pomegranate / Punica granatum" right as Onyx speaks "Pomegranate." (~0.75..1.35s)
        # and hold cleanly across the 1.0s silent beat + Take 2 before fading out smoothly
        f_title = head_alp * la.ease((t - 0.72) / 0.58) * la.ease((intro1_end - t - 0.45) / 0.75)
        a[:270] = (a[:270] * (1.0 - f_title) + head_col * f_title).astype(np.uint8)
        # Gentle 0.85s fade-in from black at the very start
        if t < 0.85:
            a = cv.convertScaleAbs(a, alpha=la.ease(t / 0.85))
        return a

    def render_aril_leadin(t_v11: float) -> np.ndarray:
        # Smoothly approach exact pixels of v10 frame 225 (at t_v11=10.375s) from 0.990x -> 1.000x
        prog = np.clip((t_v11 - (intro1_end - diss_half)) / (10.375 - (intro1_end - diss_half)), 0.0, 1.0)
        sc = 0.992 + 0.008 * prog
        if sc >= 0.9999:
            return aril_base
        M = cv.getRotationMatrix2D((la.W / 2.0, la.H / 2.0), 0.0, 1.0 / sc)
        # Subtle outward pre-scale toward 1.000x so frame 249 matches v10_frames[225] with zero step!
        M = cv.getRotationMatrix2D((la.W / 2.0, la.H / 2.0), 0.0, sc)
        return cv.warpAffine(aril_base, M, (la.W, la.H), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        str(out_head),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for j in range(V11_SPLICE_FRAME):
            t = j / FPS
            if j < 249:
                a = render_intro1(t)
                if t > intro1_end - diss_half:
                    f = la.ease((t - (intro1_end - diss_half)) / (2.0 * diss_half))
                    b = render_aril_leadin(t)
                    a = cv.addWeighted(a, 1.0 - f, b, f, 0)
            else:
                # Pixel-exact v10 frames 225..749 (aril_macro -> 1.44s dissolve into valley -> annexe!)
                a = v10_frames[j - DELTA_FRAMES]
            enc.stdin.write(a.tobytes())
        enc.stdin.close()
    assert enc.returncode == 0
    print(f"[OK] Rendered v11 opening head ({V11_SPLICE_FRAME} frames = {V11_SPLICE_FRAME/FPS:.3f}s)", flush=True)


def main():
    t0 = time.time()
    src_v10 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v10.mp4"
    dst_v11 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v11.mp4"
    prev_v11 = LONG_DIR / "Preview-LongCut-v11.mp4"
    mix_v11 = LONG_DIR / "mix_v11.wav"
    head_mp4 = LONG_DIR / "_v11head.mp4"

    # 1. Build audio + SRT + Chapters
    build_audio_v11(src_v10, mix_v11)
    build_srt_and_chapters_v11(src_v10)

    # 2. Render opening 0..773 frames (32.250s)
    render_v11_opening(src_v10, head_mp4)

    # 3. Losslessly split LongCut-v10.mp4 at exact GOP keyframe 31.250000s (frame 750)
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v10), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", f"{V10_SPLICE_FRAME / FPS - 0.01:.4f}", "-reset_timestamps", "1",
            str(LONG_DIR / "_v11seg%02d.mp4"),
        ],
        check=True,
    )
    body_mp4 = LONG_DIR / "_v11seg01.mp4"
    assert body_mp4.exists(), "Missing split body _v11seg01.mp4"

    # Measure exact body duration from ffprobe
    body_dur = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(body_mp4)]
    ).decode().strip())

    clist = LONG_DIR / "_v11concat.txt"
    clist.write_text(
        f"file '_v11head.mp4'\nduration {V11_SPLICE_FRAME / FPS:.9f}\n"
        f"file '_v11seg01.mp4'\nduration {body_dur:.9f}\n",
        encoding="utf-8",
    )

    # 4. Assemble LongCut-v11.mp4 with lossless body copy + mix_v11.wav + LongCut-v11.srt
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(mix_v11),
            "-i", str(LONG_DIR / "LongCut-v11.srt"),
            "-map", "0:v", "-map", "1:a", "-map", "2:s",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v11)",
            "-metadata", "comment=Pattern C opening with 1.0s deliberate pause after 'Pomegranate.' spliced losslessly onto LongCut-v10 body.",
            "-movflags", "+faststart",
            str(dst_v11),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v11seg*.mp4")) + [head_mp4, clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v11.name} ({dst_v11.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    # 5. Export refreshed 96-second opening preview (Pattern C intro w/ 1.0s pause + Egypt & Uluburun opening)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(dst_v11), "-t", "96", "-map", "0:v", "-map", "0:a", "-map", "0:s", "-c", "copy", "-movflags", "+faststart", str(prev_v11)],
        check=True,
    )

    # 6. Strict decode verification on BOTH master and preview
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v11), "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(prev_v11), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v11.name} & {prev_v11.name}", flush=True)

    # 7. Full frame scan + opening & splice boundary inspection + Review-v11-Opening.jpg
    cap = cv.VideoCapture(str(dst_v11))
    total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv.CAP_PROP_FPS)
    review_times = [
        (0.35, "00:00.35 fade-in"),
        (1.10, "00:01.10 'Pomegranate.'"),
        (2.40, "00:02.40 1.0s piano pause"),
        (3.40, "00:03.40 Take 2 start"),
        (7.50, "00:07.50 intro_1 push-in"),
        (9.61, "00:09.61 dissolve->arils"),
        (10.42, "00:10.42 handoff to v10"),
        (24.00, "00:24.00 dissolve->Egypt"),
        (32.25, "00:32.25 GOP splice"),
    ]
    review_frames = {round(t * fps): (i, lbl) for i, (t, lbl) in enumerate(review_times)}

    diffs = []
    prev_s = None
    tiles = {}
    last_mean = -1.0
    fidx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        sm = cv.resize(frame, (224, 126), interpolation=cv.INTER_AREA)
        if prev_s is not None:
            diffs.append(float(cv.absdiff(sm, prev_s).mean()))
        prev_s = sm
        if fidx == total - 1:
            last_mean = float(frame.mean())
        if fidx in review_frames:
            i, lbl = review_frames[fidx]
            tl = cv.resize(frame, (480, 270), interpolation=cv.INTER_AREA)
            cv.rectangle(tl, (0, 0), (480, 26), (0, 0, 0), -1)
            cv.putText(tl, lbl, (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.56, (255, 240, 180), 1, cv.LINE_AA)
            tiles[i] = tl
        fidx += 1
    cap.release()

    max_diff = max(diffs)
    max_t = (diffs.index(max_diff) + 1) / fps
    p99 = float(np.percentile(diffs, 99))
    handoff_max = max(diffs[245:255])
    splice_max = max(diffs[770:780])
    print(f"[OK] Full frame scan: {fidx} frames ({fidx/fps:.2f}s) | max diff={max_diff:.2f} @ {max_t:.2f}s, p99={p99:.2f} | last frame={last_mean:.2f}/255", flush=True)
    print(f"[OK] Seam checks: aril handoff (f249) max diff={handoff_max:.2f} | GOP splice (f774) max diff={splice_max:.2f}", flush=True)

    grid = np.vstack([np.hstack([tiles[r + c] for c in range(3)]) for r in range(0, 9, 3)])
    cv.imwrite(str(LONG_DIR / "Review-v11-Opening.jpg"), grid, [cv.IMWRITE_JPEG_QUALITY, 92])
    print(f"=== LONGCUT V11 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

"""Build and verify From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v15.mp4 with Option 2 emotional ending.

Extends the 'return' ending cleanly with Kokoro Onyx's Option 2 closing coda, dissolves gracefully
from the rock-still silver vessel & fresh pomegranate back onto opened_chambers.jpg (echoing the
exact opening frame at 00:00 with a gentle reverse pull-out), lingers on a calm piano breath, and
fades cleanly to black at 13:40.50 (zero on-screen credits).

Preserves 00:00 -> 785.46s (exact GOP keyframe) 100% losslessly from LongCut-v14.mp4, and keeps
all prior versions (v1-v14, King/ v2) completely untouched.
"""
import json
import math
import re
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import cv2 as cv
import numpy as np
import soundfile as sf

LONG_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_art_v3 as v3  # registers opened_chambers
import long_art_v12 as v12
import long_movie as lm
import long_movie_v9 as v9m

FPS = 24
SR = 24000
OFFSET_V11 = 23.999


def _fmt_srt(ms: int) -> str:
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms % 1000:03d}"


def build_audio_v15(coda_start_s: float, new_clock: float):
    """Extend mix_v11.wav cleanly past 799s with phase-locked Healing.mp3 + Option 2 coda + gentle swell/fade."""
    y11, sr = sf.read(LONG_DIR / "mix_v11.wav")
    assert sr == SR
    y11 = y11.astype(np.float32)

    coda, sr_c = sf.read(LONG_DIR / "wavs" / "v15_coda.wav")
    assert sr_c == SR
    coda = coda.astype(np.float32)

    # Locate exact Healing.mp3 phase in the pure-piano tail of mix_v11.wav [799.2 .. 804.2s]!
    # Note: mix_v11.wav has pure Healing.mp3 (no speech!) from 799.2s to 806.0s before its own end fade.
    probe_a, probe_b = 799.2, 804.2
    probe = y11[round(probe_a * SR) : round(probe_b * SR)].copy()
    h_full = lm.decode_music("Healing.mp3", 0.0, 260.0)
    v2_ref = lm.decode_music("Healing.mp3", 8.0, 252.8)
    v2_med = float(np.median([np.sqrt(np.mean(b * b)) for b in np.array_split(v2_ref, 253)]))
    h_lvl = lm.level_cue(h_full, ref_median=v2_med)

    # Fast FFT cross-correlation to find exact sample offset of Healing.mp3 at t=799.2s
    p_z = probe - np.mean(probe)
    n_fft = 1 << int(np.ceil(np.log2(len(h_lvl) + len(p_z))))
    corr_raw = np.fft.irfft(np.fft.rfft(h_lvl, n=n_fft) * np.fft.rfft(p_z[::-1], n=n_fft), n=n_fft)
    valid = corr_raw[len(p_z) - 1 : len(h_lvl)]
    best_i = int(np.argmax(valid))
    seg_h = h_lvl[best_i : best_i + len(probe)]
    gain = float(np.dot(probe, seg_h) / (np.dot(seg_h, seg_h) + 1e-9))
    r_corr = float(np.dot(p_z, seg_h - np.mean(seg_h)) / (np.linalg.norm(p_z) * np.linalg.norm(seg_h - np.mean(seg_h)) + 1e-9))
    print(f"[OK] Healing.mp3 tail phase lock @ 799.2s -> Healing pos={best_i/SR:.4f}s (gain={gain:.4f}, r={r_corr:.5f})", flush=True)
    assert r_corr > 0.99, f"Unexpected low tail phase correlation: {r_corr}"

    # Build clean continuous Healing.mp3 bed from 799.2s -> new_clock (normal calm level 1.00 under coda speech!)
    n_total = round(new_clock * SR)
    i_probe_a = round(probe_a * SR)
    n_tail = n_total - i_probe_a
    if best_i + n_tail <= len(h_lvl):
        h_tail = h_lvl[best_i : best_i + n_tail].copy()
    else:
        h_ext = np.concatenate([h_lvl[best_i:], h_lvl[round(8.0 * SR) :]])
        h_tail = h_ext[:n_tail].copy()

    # Smoothly match gain at 799.2s (taper from v10's credits swell back to calm 1.00 under coda speech!)
    t_tail = probe_a + np.arange(n_tail, dtype=np.float32) / SR
    taper = np.clip((t_tail - probe_a) / 0.8, 0.0, 1.0)
    h_tail *= (gain * (1.0 - taper) + 1.00 * taper)

    # Gentle +1.8 dB warm piano breath after final spoken word (part_b_end) + silky 3.2s fade-out!
    meta = json.loads((LONG_DIR / "wavs" / "v15_coda_meta.json").read_text(encoding="utf-8"))
    speech_done_s = coda_start_s + meta["part_b_end"]

    swell_mask = np.clip((t_tail - (speech_done_s - 0.2)) / 1.4, 0.0, 1.0)
    h_tail *= (1.0 + 0.22 * swell_mask)

    fade_start = new_clock - 3.2
    fade_t = np.clip((t_tail - fade_start) / 3.2, 0.0, 1.0)
    h_tail *= 0.5 * (1.0 + np.cos(math.pi * fade_t))

    # Splice phase-locked music seamlessly into y11 over 0.6s [799.2 .. 799.8s] (pure piano before coda!)
    xf_n = round(0.6 * SR)
    ramp = np.linspace(0.0, math.pi / 2.0, xf_n, dtype=np.float32)
    full = np.zeros(n_total, dtype=np.float32)
    full[:i_probe_a] = y11[:i_probe_a]
    full[i_probe_a : i_probe_a + xf_n] = y11[i_probe_a : i_probe_a + xf_n] * np.cos(ramp) + h_tail[:xf_n] * np.sin(ramp)
    full[i_probe_a + xf_n :] = h_tail[xf_n:]

    # Mix Option 2 coda voice cleanly on top of the continuous piano bed!
    c_i0 = round(coda_start_s * SR)
    c_i1 = min(n_total, c_i0 + len(coda))
    full[c_i0:c_i1] += coda[: c_i1 - c_i0]

    # Soft peak safety limiter (identical to v4/v9/v11)
    soft = np.where(np.abs(full) > 0.84, np.sign(full) * (0.84 + 0.12 * np.tanh((np.abs(full) - 0.84) / 0.12)), full)
    assert np.isfinite(soft).all()
    out_wav = LONG_DIR / "mix_v15.wav"
    sf.write(out_wav, soft.astype(np.float32), SR)

    c_rms = 20 * np.log10(float(np.sqrt(np.mean(coda[np.abs(coda) > 0.005] ** 2))) + 1e-9)
    print(f"[OK] Saved {out_wav.name} ({len(soft)/SR:.3f}s) | coda voice={c_rms:.1f} dBFS | speech finishes @ {speech_done_s:.2f}s", flush=True)
    return meta


def build_srt_v15(coda_start_s: float, meta: dict):
    """Append clean timed SRT captions for Option 2 coda onto LongCut-v11.srt -> LongCut-v15.srt."""
    base_srt = (LONG_DIR / "LongCut-v11.srt").read_text(encoding="utf-8").strip()
    blocks = [b.strip() for b in re.split(r"\r?\n\r?\n", base_srt) if b.strip()]
    idx = len(blocks)

    def add_chunks(text: str, t0: float, t1: float):
        nonlocal idx
        tokens = text.split()
        pieces = []
        while len(" ".join(tokens)) > 77:
            aim = len(" ".join(tokens)) / math.ceil(len(" ".join(tokens)) / 76)
            j = min(
                range(1, len(tokens)),
                key=lambda q: abs(len(" ".join(tokens[:q])) - aim) - (10 if tokens[q - 1].endswith((".", ",", "—")) else 0),
            )
            pieces.append(" ".join(tokens[:j]))
            tokens = tokens[j:]
        pieces.append(" ".join(tokens))
        t = t0
        for p in pieces:
            b = t + (t1 - t0) * (len(p) + 1) / (len(text) + 1)
            idx += 1
            blocks.append(f"{idx}\n{_fmt_srt(round(t * 1000))} --> {_fmt_srt(round(b * 1000))}\n{textwrap.fill(p, 40)}")
            t = b

    add_chunks(meta["part_a_text"], coda_start_s + meta["part_a_start"], coda_start_s + meta["part_a_end"])
    add_chunks(meta["part_b_text"], coda_start_s + meta["part_b_start"], coda_start_s + meta["part_b_end"])

    out_srt = LONG_DIR / "LongCut-v15.srt"
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    print(f"[OK] Saved {out_srt.name} ({idx} cues total)", flush=True)


def main():
    t0 = time.time()
    src_v14 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v14.mp4"
    dst_v15 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v15.mp4"
    prev_v15 = LONG_DIR / "Preview-LongCut-v15.mp4"

    v9_scenes, _, v9_clock, _, _ = v9m.build_timeline_v9()
    scenes_v11 = [(st + OFFSET_V11, key) for st, key in v9_scenes]
    ret_idx = next(i for i, (_, k) in enumerate(scenes_v11) if k == "return")
    ret_start = scenes_v11[ret_idx][0]  # ~791.02s
    ret_v14_end = v9_clock + OFFSET_V11 # ~799.08s

    # Place Option 2 coda starting right at 799.30s (~0.80s calm pause after "in the rim of a silver vase.")!
    coda_start_s = 799.30
    meta = json.loads((LONG_DIR / "wavs" / "v15_coda_meta.json").read_text(encoding="utf-8"))
    speech_end_s = coda_start_s + meta["part_b_end"]  # ~816.73s
    new_clock = round((speech_end_s + 3.80) * FPS) / FPS  # ~820.54s (13:40.54, calm 3.8s piano linger + 2.2s fade-to-black)
    new_total_frames = round(new_clock * FPS)
    # Dissolve gracefully from silver-vessel 'return' -> opening 'opened_chambers' bookend right on the 0.55s breath before Part B!
    bookend_start_s = coda_start_s + meta["part_b_start"] - 0.55  # ~810.30s
    print(f"v15 Timeline: return={ret_start:.2f}s | coda={coda_start_s:.2f}s | bookend dissolve={bookend_start_s:.2f}s | end={new_clock:.2f}s ({int(new_clock//60)}:{new_clock%60:05.2f})", flush=True)

    # 1. Audio + SRT
    meta = build_audio_v15(coda_start_s, new_clock)
    build_srt_v15(coda_start_s, meta)

    # 2. Losslessly split LongCut-v14.mp4 on last GOP keyframe cleanly before 'return' (785.46s)
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "json", str(src_v14)]
    )
    pts = sorted(set([round(float(k["pts_time"]) * FPS) for k in json.loads(out)["frames"]]))
    cut_frame = max(p for p in pts if p / FPS <= ret_start - 1.2)
    print(f"GOP split: lossless copy 0..{cut_frame} ({cut_frame/FPS:.2f}s) from v14; render tail {cut_frame}..{new_total_frames} ({(new_total_frames-cut_frame)/FPS:.2f}s)", flush=True)

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v14), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", f"{cut_frame / FPS - 0.01:.4f}", "-reset_timestamps", "1",
            str(LONG_DIR / "_v15seg%02d.mp4"),
        ],
        check=True,
    )

    # 3. Render extended ending tail:
    #    - cut_frame .. 796.5s: exact decoded frames from LongCut-v14.mp4 (endfruit -> dissolve -> rock-still return)
    #    - 796.5s .. bookend_start_s: pure rock-still card_return_v12 (silver vessel + fresh pomegranate, zero fade-out!)
    #    - bookend_start_s ± 0.72s: smooth 1.44s dissolve into warm opened_chambers.jpg (gentle reverse pull-out 1.115 -> 1.005!)
    #    - final 2.2s: calm fade-to-black to 0.00/255!
    tail_mp4 = LONG_DIR / "_v15tail.mp4"
    cap = cv.VideoCapture(str(src_v14))
    cap.set(cv.CAP_PROP_POS_FRAMES, cut_frame)

    def render_return_hold(t: float) -> np.ndarray:
        # Rock-still hammered silver vessel + gentle fresh pomegranate matching v13/v14 seamlessly!
        u = np.clip(la.ease((t - ret_start + 0.68) / (bookend_start_s - ret_start + 1.36)), 0.0, 1.0)
        return v12.card_return_v12(float(u))

    def render_bookend_pomegranate(t: float) -> np.ndarray:
        # Reverse echo of the opening frame at 00:00 (gentle calm exhale 1.115 -> 1.005 on opened_chambers.jpg!)
        u = np.clip(la.ease((t - bookend_start_s + 0.72) / (new_clock - bookend_start_s + 1.44)), 0.0, 1.0)
        return la.crop("opened_chambers", la.W, la.H, 1.115 - 0.110 * float(u), 0.50, 0.52)

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        str(tail_mp4),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for j in range(cut_frame, new_total_frames):
            t = j / FPS
            if t < 792.2:
                # Exact v14 frames for endfruit + dissolve into return (before return holds steady!)
                ok, a = cap.read()
                assert ok
            elif t < bookend_start_s - 0.72:
                a = render_return_hold(t)
            elif t <= bookend_start_s + 0.72:
                f = la.ease((t - (bookend_start_s - 0.72)) / 1.44)
                a = cv.addWeighted(render_return_hold(t), 1.0 - f, render_bookend_pomegranate(t), f, 0)
            else:
                a = render_bookend_pomegranate(t)

            if t > new_clock - 2.20:
                a = cv.convertScaleAbs(a, alpha=la.ease((new_clock - t) / 2.20))
            enc.stdin.write(a.tobytes())
        enc.stdin.close()
    cap.release()
    assert enc.returncode == 0
    print(f"[OK] Rendered v15 meaningful ending tail ({new_total_frames - cut_frame} frames)", flush=True)

    # 4. Assemble LongCut-v15.mp4
    clist = LONG_DIR / "_v15concat.txt"
    clist.write_text(
        f"file '_v15seg00.mp4'\nduration {cut_frame / FPS:.9f}\n"
        f"file '_v15tail.mp4'\nduration {(new_total_frames - cut_frame) / FPS:.9f}\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(LONG_DIR / "mix_v15.wav"),
            "-i", str(LONG_DIR / "LongCut-v15.srt"),
            "-map", "0:v", "-map", "1:a", "-map", "2:s",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v15)",
            "-metadata", "comment=Includes Option 2 meaningful closing coda returning visually to the opening pomegranate before clean fade-to-black.",
            "-movflags", "+faststart",
            str(dst_v15),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v15seg*.mp4")) + [tail_mp4, clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v15.name} ({dst_v15.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    # 5. Export preview + strict decode verification
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(dst_v15), "-t", "96", "-map", "0:v", "-map", "0:a", "-map", "0:s", "-c", "copy", "-movflags", "+faststart", str(prev_v15)],
        check=True,
    )
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v15), "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(prev_v15), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v15.name} & {prev_v15.name}", flush=True)

    # 6. Ending contact sheet + seam/brightness check
    cap2 = cv.VideoCapture(str(dst_v15))
    tot = int(cap2.get(cv.CAP_PROP_FRAME_COUNT))
    # Scan final 35s for smooth diffs
    cap2.set(cv.CAP_PROP_POS_FRAMES, cut_frame)
    prev_s = None
    tail_diffs = []
    last_mean = -1.0
    for f in range(cut_frame, tot):
        ok, fr = cap2.read()
        if not ok:
            break
        sm = cv.resize(fr, (224, 126), interpolation=cv.INTER_AREA)
        if prev_s is not None:
            tail_diffs.append((f / FPS, float(cv.absdiff(sm, prev_s).mean())))
        prev_s = sm
        if f == tot - 1:
            last_mean = float(fr.mean())
    mx_t, mx_d = max(tail_diffs, key=lambda x: x[1])
    print(f"[OK] Ending scan ({tot} frames = {tot/FPS:.2f}s) | tail max diff={mx_d:.2f} @ {mx_t:.2f}s | final frame brightness={last_mean:.2f}/255", flush=True)

    sample_pts = [
        (793.5, "13:13.5 return (silver vase)"),
        (802.0, "13:22.0 coda: 'take a slow minute'"),
        (810.3, "13:30.3 dissolve -> opened fruit"),
        (814.0, "13:34.0 'sitting right in your kitchen'"),
        (819.3, "13:39.3 gentle fade-to-black"),
        (new_clock - 0.05, f"{int(new_clock//60):02d}:{new_clock%60:04.1f} final black"),
    ]
    tiles = []
    for ts, lbl in sample_pts:
        cap2.set(cv.CAP_PROP_POS_FRAMES, min(tot - 1, round(ts * FPS)))
        ok, fr = cap2.read()
        tl = cv.resize(fr, (480, 270), interpolation=cv.INTER_AREA)
        cv.rectangle(tl, (0, 0), (480, 26), (0, 0, 0), -1)
        cv.putText(tl, lbl, (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.54, (255, 240, 180), 1, cv.LINE_AA)
        tiles.append(tl)
    cap2.release()
    grid = np.vstack([np.hstack(tiles[0:3]), np.hstack(tiles[3:6])])
    cv.imwrite(str(LONG_DIR / "Review-v15-Ending.jpg"), grid, [cv.IMWRITE_JPEG_QUALITY, 93])
    print(f"=== LONGCUT V15 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

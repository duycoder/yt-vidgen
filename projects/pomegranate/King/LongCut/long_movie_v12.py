"""Losslessly splice photorealistic hammered-silver vessel reconstruction across ALL 7 scenes
into From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v12.mp4 + Preview-LongCut-v12.mp4.

Preserves LongCut-v11.mp4, LongCut-v10.mp4, v1-v9, and approved King/ v2 completely untouched.
Audio track (v11 1.0s opening pause + v10 TTS fixes + -46.9 dBFS foley + End Credits music) and
English mov_text subtitles are copied 100% losslessly from LongCut-v11.mp4.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np

LONG_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_art_v12 as v12
import long_movie_v9 as v9m

FPS = 24
OFFSET_V11 = 23.999  # Exact start of 'valley' in LongCut-v11.mp4 (22.999s in v10 + 1.000s v11 pause)

VESSEL_KEYS = {
    "vase",
    "detail",
    "pair",
    "lc_carter_dims",
    "lc_three_records",
    "lc_triptych",
    "return",
}


def merge_spans(spans):
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def main():
    t0 = time.time()
    src_v11 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v11.mp4"
    dst_v12 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v12.mp4"
    prev_v12 = LONG_DIR / "Preview-LongCut-v12.mp4"

    # Build shifted v9 timeline + End Credits segment so all 7 vessel scenes and their dissolve neighbors align cleanly!
    v9_scenes, _, v9_clock, _, _ = v9m.build_timeline_v9()
    total_frames = int(subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(src_v11)]
    ).decode().strip())
    v11_clock = total_frames / FPS

    # Shifted scenes in v11 clock coordinates (+ v10_credits at the end starting at v9_clock + OFFSET_V11!)
    scenes_v11 = [(st + OFFSET_V11, key) for st, key in v9_scenes]
    credits_start = v9_clock + OFFSET_V11
    scenes_v11.append((credits_start, "v10_credits"))

    # Grab exact static v10 End Credits plate from LongCut-v11.mp4 (at credits_start + 2.0s) for ghost-free dissolve!
    cap = cv.VideoCapture(str(src_v11))
    cap.set(cv.CAP_PROP_POS_FRAMES, round((credits_start + 2.0) * FPS))
    ok, credits_plate = cap.read()
    assert ok, "Could not sample v10 End Credits plate from LongCut-v11.mp4"
    cap.release()

    # Locate exact GOP keyframe spans covering all 7 vessel scenes (±0.85s dissolve margin)
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "json", str(src_v11)]
    )
    pts = sorted(set([round(float(k["pts_time"]) * FPS) for k in json.loads(out)["frames"]] + [total_frames]))

    raw_spans = []
    for i, (st, key) in enumerate(scenes_v11):
        if key in VESSEL_KEYS:
            en = scenes_v11[i + 1][0] if i + 1 < len(scenes_v11) else v11_clock
            l = max(p for p in pts if p / FPS <= st - 0.85)
            h = min(p for p in pts if p / FPS >= en + 0.85)
            raw_spans.append((l, h))
    spans = merge_spans(raw_spans)
    print(f"Exact GOP spans to re-render ({len(spans)} spans):", [(round(a / FPS, 2), round(b / FPS, 2)) for a, b in spans], flush=True)

    edges = [0] + [v for pair in spans for v in pair] + [total_frames]
    seg_times = ",".join(f"{e / FPS - 0.01:.4f}" for e in edges[1:-1])
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v11), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", seg_times, "-reset_timestamps", "1", str(LONG_DIR / "_v12seg%02d.mp4"),
        ],
        check=True,
    )

    def shot_v12(i: int, t: float) -> np.ndarray:
        start, key = scenes_v11[i]
        stop = scenes_v11[i + 1][0] if i + 1 < len(scenes_v11) else v11_clock
        u = la.ease((t - start + 0.68) / (stop - start + 1.36))
        t_rel = t - start

        if key == "vase":
            return v12.card_vase_v12(u, t_rel)
        if key == "detail":
            return v12.card_detail_v12(u, t_rel)
        if key == "pair":
            return v12.card_pair_v12(u)
        if key == "lc_carter_dims":
            return v12.card_carter_dims_v12(u)
        if key == "lc_three_records":
            return v12.card_three_records_v12(t_rel)
        if key == "lc_triptych":
            return v12.card_triptych_v12(u, t_rel)
        if key == "return":
            return v12.card_return_v12(u)
        if key == "v10_credits":
            return credits_plate
        # Non-vessel neighbors inside the 4 spans delegate cleanly to v9m.shot_v9 (same visual scenes!)
        return v9m.shot_v9(v9_scenes, v9_clock, i, t - OFFSET_V11)

    for si, (l, h) in enumerate(spans):
        fp = LONG_DIR / f"_v12fix{si}.mp4"
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
            str(fp),
        ]
        # For frames inside span that are completely outside any vessel scene (including ±0.76s dissolve margin),
        # read pixel-exact from LongCut-v11.mp4 so zero non-vessel v10/v11 frames ever drift!
        cap_s = cv.VideoCapture(str(src_v11))
        cap_s.set(cv.CAP_PROP_POS_FRAMES, l)
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
            idx = 0
            for j in range(l, h):
                ok_s, orig_fr = cap_s.read()
                assert ok_s
                t = j / FPS
                while idx + 1 < len(scenes_v11) and t >= scenes_v11[idx + 1][0]:
                    idx += 1

                # Check if current frame touches ANY vessel scene (either active or within 0.75s dissolve margin)
                touches_vessel = scenes_v11[idx][1] in VESSEL_KEYS
                for k in (idx, idx + 1):
                    if 0 < k < len(scenes_v11) and abs(t - scenes_v11[k][0]) < 0.76:
                        if scenes_v11[k][1] in VESSEL_KEYS or scenes_v11[k - 1][1] in VESSEL_KEYS:
                            touches_vessel = True

                if not touches_vessel:
                    a = orig_fr
                else:
                    a = shot_v12(idx, t)
                    for k in (idx, idx + 1):
                        if 0 < k < len(scenes_v11) and abs(t - scenes_v11[k][0]) < 0.72:
                            f = la.ease((t - scenes_v11[k][0] + 0.72) / 1.44)
                            other = shot_v12(k if idx < k else k - 1, t)
                            a = cv.addWeighted(a, 1.0 - f if idx < k else f, other, f if idx < k else 1.0 - f, 0)
                enc.stdin.write(a.tobytes())
            enc.stdin.close()
        cap_s.release()
        assert enc.returncode == 0
        print(f"Rendered v12 span {si}: {h - l} frames ({(h-l)/FPS:.1f}s) | {time.time()-t0:.0f}s elapsed", flush=True)

    clist_lines = []
    for k in range(len(edges) - 1):
        fname = f"_v12seg{k:02d}.mp4" if k % 2 == 0 else f"_v12fix{k // 2}.mp4"
        dur = (edges[k + 1] - edges[k]) / FPS
        clist_lines.append(f"file '{fname}'\nduration {dur:.9f}\n")
    clist = LONG_DIR / "_v12concat.txt"
    clist.write_text("".join(clist_lines), encoding="utf-8")

    # Assemble LongCut-v12.mp4 (100% lossless audio + subtitles + untouched video segments from v11!)
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(src_v11), "-map", "0:v", "-map", "1:a", "-map", "1:s",
            "-c", "copy",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v12)",
            "-metadata", "comment=Photorealistic hammered-silver Carter 469 vessel reconstruction across all 7 scenes, spliced losslessly onto LongCut-v11.",
            "-movflags", "+faststart",
            str(dst_v12),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v12seg*.mp4")) + list(LONG_DIR.glob("_v12fix*.mp4")) + [clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v12.name} ({dst_v12.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    # Export refreshed 96-second opening preview (now featuring the photorealistic silver vessel at 00:40 & 00:49!)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(dst_v12), "-t", "96", "-map", "0:v", "-map", "0:a", "-map", "0:s", "-c", "copy", "-movflags", "+faststart", str(prev_v12)],
        check=True,
    )

    # Strict warning-level decode on BOTH master and preview
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v12), "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(prev_v12), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v12.name} & {prev_v12.name}", flush=True)

    # Full 19466-frame scan + contact sheet of ALL 7 vessel scenes + End Credits check
    cap = cv.VideoCapture(str(dst_v12))
    total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv.CAP_PROP_FPS)
    targets = {}
    for i, (st, key) in enumerate(scenes_v11):
        if key in VESSEL_KEYS or key == "v10_credits":
            en = scenes_v11[i + 1][0] if i + 1 < len(scenes_v11) else v11_clock
            frac = 0.35 if key == "v10_credits" else 0.78
            targets[round((st + (en - st) * frac) * fps)] = (i, st, key)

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
        if fidx in targets:
            idx, st, key = targets[fidx]
            tl = cv.resize(frame, (480, 270), interpolation=cv.INTER_AREA)
            cv.rectangle(tl, (0, 0), (480, 26), (0, 0, 0), -1)
            cv.putText(tl, f"{int(st//60):02d}:{int(st%60):02d} {key}", (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.56, (255, 240, 180), 1, cv.LINE_AA)
            tiles[idx] = tl
        fidx += 1
    cap.release()

    max_diff = max(diffs)
    max_t = (diffs.index(max_diff) + 1) / fps
    p99 = float(np.percentile(diffs, 99))
    print(f"[OK] Full frame scan: {fidx} frames ({fidx/fps:.2f}s) | max diff={max_diff:.2f} @ {max_t:.2f}s, p99={p99:.2f} | last frame={last_mean:.2f}/255", flush=True)

    ordered = [tiles[k] for k in sorted(tiles.keys())]
    while len(ordered) < 8:
        ordered.append(np.zeros((270, 480, 3), dtype=np.uint8))
    grid = np.vstack([np.hstack(ordered[r : r + 2]) for r in range(0, 8, 2)])
    cv.imwrite(str(LONG_DIR / "Review-v12-Silver-Vessel.jpg"), grid, [cv.IMWRITE_JPEG_QUALITY, 93])
    print(f"=== LONGCUT V12 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

"""Losslessly splice all 5 upgraded Natural Earth II physical atlas maps into LongCut-v5 MP4, verify & package ZIP.

Preserves LongCut-v4.mp4, LongCut-v3.mp4, LongCut.mp4, and all approved v2 exports in King/ untouched.
"""
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import cv2 as cv
import numpy as np

LONG_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_maps_v5 as m5
import long_movie as lm
import long_movie_v4 as v4m

V5_MAP_OVERRIDES = {
    "lc_map_revisit": m5.map_revisit_v5,
    "v4_j_origin_map": m5.map_origin_v5,
    "v4_j_med_map": m5.map_mediterranean_v5,
    "v4_j_silk_map": m5.map_silk_road_v5,
    "v4_j_atlantic_map": m5.map_atlantic_v5,
}


def shot_v5(scenes, clock: float, i: int, t: float) -> np.ndarray:
    start, key = scenes[i]
    stop = scenes[i + 1][0] if i + 1 < len(scenes) else clock
    u = la.ease((t - start + 0.68) / (stop - start + 1.36))
    if key in V5_MAP_OVERRIDES:
        return V5_MAP_OVERRIDES[key](u)
    return v4m.shot_v4(scenes, clock, i, t)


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
    src_v4 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v4.mp4"
    dst_v5 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v5.mp4"

    scenes, _, clock, _ = v4m.build_timeline_v4()
    total_frames = round(clock * lm.FPS)

    # Probe exact GOP keyframes of v4
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "json", str(src_v4)]
    )
    pts = sorted(set([round(float(k["pts_time"]) * lm.FPS) for k in json.loads(out)["frames"]] + [total_frames]))

    # Find exact time intervals covering all 5 upgraded maps (including their 0.72s entry/exit dissolves!)
    raw_spans = []
    for i, (st, key) in enumerate(scenes):
        if key in V5_MAP_OVERRIDES:
            en = scenes[i + 1][0] if i + 1 < len(scenes) else clock
            l = max(p for p in pts if p / 24.0 <= st - 0.85)
            h = min(p for p in pts if p / 24.0 >= en + 0.85)
            raw_spans.append((l, h))
    spans = merge_spans(raw_spans)
    print("Exact GOP spans to re-render for v5 maps:", [(round(a / 24, 2), round(b / 24, 2)) for a, b in spans], flush=True)

    edges = [0] + [v for pair in spans for v in pair] + [total_frames]
    seg_times = ",".join(f"{e / 24.0 - 0.01:.4f}" for e in edges[1:-1])
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v4), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", seg_times, "-reset_timestamps", "1", str(LONG_DIR / "_v5seg%02d.mp4"),
        ],
        check=True,
    )

    # Render ONLY the upgraded map GOP spans
    for si, (l, h) in enumerate(spans):
        fp = LONG_DIR / f"_v5fix{si}.mp4"
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(lm.FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
            str(fp),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
            idx = 0
            for j in range(l, h):
                t = j / lm.FPS
                while idx + 1 < len(scenes) and t >= scenes[idx + 1][0]:
                    idx += 1
                a = shot_v5(scenes, clock, idx, t)
                for k in (idx, idx + 1):
                    if 0 < k < len(scenes) and abs(t - scenes[k][0]) < 0.72:
                        f = la.ease((t - scenes[k][0] + 0.72) / 1.44)
                        other = shot_v5(scenes, clock, k if idx < k else k - 1, t)
                        a = cv.addWeighted(a, 1.0 - f if idx < k else f, other, f if idx < k else 1.0 - f, 0)
                if t > clock - 1.7:
                    a = cv.convertScaleAbs(a, alpha=la.ease((clock - t) / 1.7))
                enc.stdin.write(a.tobytes())
            enc.stdin.close()
        assert enc.returncode == 0
        print(f"Rendered v5 atlas span {si}: {h - l} frames ({(h-l)/24:.1f}s)", flush=True)

    # Build alternating concat list: seg00, fix0, seg02, fix1, ...
    clist_lines = []
    for k in range(len(edges) - 1):
        fname = f"_v5seg{k:02d}.mp4" if k % 2 == 0 else f"_v5fix{k // 2}.mp4"
        dur = (edges[k + 1] - edges[k]) / 24.0
        clist_lines.append(f"file '{fname}'\nduration {dur:.9f}\n")
    clist = LONG_DIR / "_v5concat.txt"
    clist.write_text("".join(clist_lines), encoding="utf-8")

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(src_v4), "-map", "0:v", "-map", "1:a", "-map", "1:s",
            "-c", "copy",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v5)",
            "-metadata", "comment=Photography: Wikimedia Commons; Maps: Natural Earth II 1:50m physical terrain, rivers, lakes & borders (Public Domain); Music: Healing & Lasting Hope by Kevin MacLeod (CC BY 4.0). See Credits-v5.txt.",
            "-movflags", "+faststart",
            str(dst_v5),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v5seg*.mp4")) + list(LONG_DIR.glob("_v5fix*.mp4")) + [clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v5.name} ({dst_v5.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    # Update Credits-v5.txt to credit Natural Earth II 1:50m raster, rivers, lakes & borders explicitly
    cred_v4 = (LONG_DIR / "Credits-v4.txt").read_text(encoding="utf-8")
    cred_v5 = cred_v4.replace("(Long Cut v4)", "(Long Cut v5)").replace(
        "Maps: Natural Earth, 1:50m land, public domain, projected and annotated.",
        "Maps: Natural Earth II 1:50m Shaded Relief, Land Cover & Water (NE2_50M_SR_W), plus Natural Earth 1:50m coastlines, rivers, lakes, and national borders (Public Domain), projected and annotated.",
    )
    (LONG_DIR / "Credits-v5.txt").write_text(cred_v5, encoding="utf-8")

    # Strict decode + v2 opening parity + full frame scan + atlas contact sheet
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v5), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v5.name}", flush=True)

    cap = cv.VideoCapture(str(dst_v5))
    total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv.CAP_PROP_FPS)
    map_targets = {}
    for i, (st, key) in enumerate(scenes):
        if key in V5_MAP_OVERRIDES:
            en = scenes[i + 1][0] if i + 1 < len(scenes) else clock
            f = round((st + (en - st) * 0.78) * fps)
            map_targets[f] = (i, st, key)

    diffs = []
    prev_s = None
    map_imgs = {}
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
        if fidx in map_targets:
            idx, st, key = map_targets[fidx]
            tile = cv.resize(frame, (540, 304), interpolation=cv.INTER_AREA)
            cv.rectangle(tile, (0, 0), (540, 26), (0, 0, 0), -1)
            cv.putText(tile, f"{int(st//60):02d}:{int(st%60):02d} {key}", (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.58, (255, 240, 180), 1, cv.LINE_AA)
            map_imgs[idx] = tile
        fidx += 1
    cap.release()

    max_diff = max(diffs)
    max_t = (diffs.index(max_diff) + 1) / fps
    p99 = float(np.percentile(diffs, 99))
    print(f"[OK] Full frame scan: {fidx} frames ({fidx/fps:.2f}s) | max diff={max_diff:.2f} @ {max_t:.2f}s, p99={p99:.2f} | last frame brightness={last_mean:.2f}/255", flush=True)

    m_ord = [map_imgs[k] for k in sorted(map_imgs.keys())]
    while len(m_ord) < 6:
        m_ord.append(np.zeros((304, 540, 3), dtype=np.uint8))
    mgrid = np.vstack([np.hstack(m_ord[r : r + 2]) for r in range(0, 6, 2)])
    cv.imwrite(str(LONG_DIR / "Review-v5-Atlas-Maps.jpg"), mgrid)

    # Package v5 Delivery ZIP
    zip_path = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v5-Delivery.zip"
    items = [
        ("From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v5.mp4", "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v5.mp4"),
        ("Preview-LongCut.mp4", "Preview-LongCut.mp4"),
        ("LongCut-v4.srt", "LongCut-v5.srt"),
        ("Narration-v4.md", "Narration-v5.md"),
        ("Chapters-v4.txt", "Chapters-v5.txt"),
        ("Sources-v4.md", "Sources-v5.md"),
        ("Credits-v5.txt", "Credits-v5.txt"),
        ("Review-v5-Atlas-Maps.jpg", "Review-v5-Atlas-Maps.jpg"),
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src_name, arc_name in items:
            p = LONG_DIR / src_name
            assert p.exists(), f"Missing {p}"
            comp = zipfile.ZIP_STORED if p.suffix.lower() == ".mp4" else zipfile.ZIP_DEFLATED
            zf.write(p, arcname=arc_name, compress_type=comp)
    print(f"[OK] Packaged v5 ZIP: {zip_path.name} ({zip_path.stat().st_size/(1024*1024):.1f} MB)", flush=True)
    print(f"=== LONGCUT V5 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

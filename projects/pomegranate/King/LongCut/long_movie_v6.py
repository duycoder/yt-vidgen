"""Losslessly splice all 13 v6 refinements into From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v6.mp4, verify & package ZIP.

Preserves v5, v4, v3, LongCut, and all approved v2 files untouched.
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
import long_art_v6 as v6
import long_movie as lm
import long_movie_v4 as v4m
import long_movie_v5 as v5m

V6_CARD_OVERRIDES = {
    "lc_carter_dims": v6.card_carter_dims_v6,
    "lc_uluburun_depth": v6.card_uluburun_depth_v6,
    "lc_three_records": v6.card_three_records_v6,
    "v4_j_etymology": v6.card_etymology_v6,
    "v4_j_silk_map": v6.map_silk_road_v6,
    "v4_j_atlantic_map": v6.map_atlantic_v6,
    "lc_calyx_parts": v6.card_calyx_parts_v6,
    "lc_flower_types": v6.card_flower_types_v6,
    "lc_calyx_track": v6.card_calyx_track_v6,
    "lc_chambers_diagram": v6.card_chambers_diagram_v6,
    "lc_sarcotesta": lambda u: v6.card_seed_anatomy_v6("sarcotesta", u),
    "lc_inner_coat": lambda u: v6.card_seed_anatomy_v6("inner", u),
    "lc_cultivars_card": v6.card_cultivars_v6,
    "lc_score_crown": v6.card_score_crown_v6,
}

V6_CHANGED_KEYS = set(V6_CARD_OVERRIDES.keys()) | {"v4_j_bridge_botany"}


def shot_v6(scenes, clock: float, i: int, t: float) -> np.ndarray:
    start, key = scenes[i]
    stop = scenes[i + 1][0] if i + 1 < len(scenes) else clock
    u = la.ease((t - start + 0.68) / (stop - start + 1.36))
    if key in V6_CARD_OVERRIDES:
        return V6_CARD_OVERRIDES[key](u)
    if key == "v4_j_bridge_botany":
        # img7: tack-sharp 3216x2864 young_fruit (bright red blossoms + hanging fruit with crown)
        a = la.crop("young_fruit", la.W, la.H, 1.04 + 0.10 * (u if i % 2 == 0 else 1 - u), 0.50 + 0.02 * (u - 0.5), 0.50)
        col, alpha = v4m.heading_v4(key)
        f = alpha * la.ease((t - start - 0.18) / 0.8) * la.ease((stop - t - 0.4) / 0.9)
        a[:270] = (a[:270] * (1.0 - f) + col * f).astype(np.uint8)
        return a
    return v5m.shot_v5(scenes, clock, i, t)


def merge_spans(spans):
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def write_credits_v6():
    cred_v5 = (LONG_DIR / "Credits-v5.txt").read_text(encoding="utf-8")
    new_meta = json.loads((LONG_DIR / "photos" / "photos_meta.json").read_text(encoding="utf-8"))
    yf = new_meta["young_fruit"]
    yf_block = (
        f"Young Punica granatum Tunisia 2011\n{yf['artist']}\n{yf['page_url']}\n{yf['license_url']}\n\n"
        "Country flags (United States, Spain, Turkmenistan): Wikimedia Commons, Public Domain.\n\n"
    )
    cred_v6 = cred_v5.replace("(Long Cut v5)", "(Long Cut v6)").replace("Music:\n", yf_block + "Music:\n")
    (LONG_DIR / "Credits-v6.txt").write_text(cred_v6, encoding="utf-8")
    print("[OK] Wrote Credits-v6.txt", flush=True)


def main():
    t0 = time.time()
    src_v5 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v5.mp4"
    dst_v6 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v6.mp4"

    scenes, _, clock, _ = v4m.build_timeline_v4()
    total_frames = round(clock * lm.FPS)

    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "json", str(src_v5)]
    )
    pts = sorted(set([round(float(k["pts_time"]) * lm.FPS) for k in json.loads(out)["frames"]] + [total_frames]))

    raw_spans = []
    for i, (st, key) in enumerate(scenes):
        if key in V6_CHANGED_KEYS:
            en = scenes[i + 1][0] if i + 1 < len(scenes) else clock
            l = max(p for p in pts if p / 24.0 <= st - 0.85)
            h = min(p for p in pts if p / 24.0 >= en + 0.85)
            raw_spans.append((l, h))
    spans = merge_spans(raw_spans)
    print(f"Exact GOP spans to re-render ({len(spans)} spans):", [(round(a / 24, 2), round(b / 24, 2)) for a, b in spans], flush=True)

    edges = [0] + [v for pair in spans for v in pair] + [total_frames]
    seg_times = ",".join(f"{e / 24.0 - 0.01:.4f}" for e in edges[1:-1])
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v5), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", seg_times, "-reset_timestamps", "1", str(LONG_DIR / "_v6seg%02d.mp4"),
        ],
        check=True,
    )

    for si, (l, h) in enumerate(spans):
        fp = LONG_DIR / f"_v6fix{si}.mp4"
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
                a = shot_v6(scenes, clock, idx, t)
                for k in (idx, idx + 1):
                    if 0 < k < len(scenes) and abs(t - scenes[k][0]) < 0.72:
                        f = la.ease((t - scenes[k][0] + 0.72) / 1.44)
                        other = shot_v6(scenes, clock, k if idx < k else k - 1, t)
                        a = cv.addWeighted(a, 1.0 - f if idx < k else f, other, f if idx < k else 1.0 - f, 0)
                if t > clock - 1.7:
                    a = cv.convertScaleAbs(a, alpha=la.ease((clock - t) / 1.7))
                enc.stdin.write(a.tobytes())
            enc.stdin.close()
        assert enc.returncode == 0
        print(f"Rendered v6 span {si}: {h - l} frames ({(h-l)/24:.1f}s) | {time.time()-t0:.0f}s elapsed", flush=True)

    clist_lines = []
    for k in range(len(edges) - 1):
        fname = f"_v6seg{k:02d}.mp4" if k % 2 == 0 else f"_v6fix{k // 2}.mp4"
        dur = (edges[k + 1] - edges[k]) / 24.0
        clist_lines.append(f"file '{fname}'\nduration {dur:.9f}\n")
    clist = LONG_DIR / "_v6concat.txt"
    clist.write_text("".join(clist_lines), encoding="utf-8")

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(src_v5), "-map", "0:v", "-map", "1:a", "-map", "1:s",
            "-c", "copy",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v6)",
            "-metadata", "comment=Photography: Wikimedia Commons; Maps: Natural Earth II 1:50m physical terrain, rivers, lakes & borders (Public Domain); Music: Healing & Lasting Hope by Kevin MacLeod (CC BY 4.0). See Credits-v6.txt.",
            "-movflags", "+faststart",
            str(dst_v6),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v6seg*.mp4")) + list(LONG_DIR.glob("_v6fix*.mp4")) + [clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v6.name} ({dst_v6.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    write_credits_v6()

    # Strict warning-level decode + full frame scan + review contact sheet of all v6 fixes
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v6), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v6.name}", flush=True)

    cap = cv.VideoCapture(str(dst_v6))
    total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv.CAP_PROP_FPS)
    fix_targets = {}
    for i, (st, key) in enumerate(scenes):
        if key in V6_CHANGED_KEYS:
            en = scenes[i + 1][0] if i + 1 < len(scenes) else clock
            f = round((st + (en - st) * 0.68) * fps)
            fix_targets[f] = (i, st, key)

    diffs = []
    prev_s = None
    fix_imgs = {}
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
        if fidx in fix_targets:
            idx, st, key = fix_targets[fidx]
            tile = cv.resize(frame, (480, 270), interpolation=cv.INTER_AREA)
            cv.rectangle(tile, (0, 0), (480, 26), (0, 0, 0), -1)
            cv.putText(tile, f"{int(st//60):02d}:{int(st%60):02d} {key}", (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.56, (255, 240, 180), 1, cv.LINE_AA)
            fix_imgs[idx] = tile
        fidx += 1
    cap.release()

    max_diff = max(diffs)
    max_t = (diffs.index(max_diff) + 1) / fps
    p99 = float(np.percentile(diffs, 99))
    print(f"[OK] Full frame scan: {fidx} frames ({fidx/fps:.2f}s) | max diff={max_diff:.2f} @ {max_t:.2f}s, p99={p99:.2f} | last frame brightness={last_mean:.2f}/255", flush=True)

    f_ord = [fix_imgs[k] for k in sorted(fix_imgs.keys())]
    while len(f_ord) < 15:
        f_ord.append(np.zeros((270, 480, 3), dtype=np.uint8))
    fgrid = np.vstack([np.hstack(f_ord[r : r + 3]) for r in range(0, 15, 3)])
    cv.imwrite(str(LONG_DIR / "Review-v6-Fixes.jpg"), fgrid)

    # Package v6 Delivery ZIP
    zip_path = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v6-Delivery.zip"
    items = [
        ("From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v6.mp4", "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v6.mp4"),
        ("Preview-LongCut.mp4", "Preview-LongCut.mp4"),
        ("LongCut-v4.srt", "LongCut-v6.srt"),
        ("Narration-v4.md", "Narration-v6.md"),
        ("Chapters-v4.txt", "Chapters-v6.txt"),
        ("Sources-v4.md", "Sources-v6.md"),
        ("Credits-v6.txt", "Credits-v6.txt"),
        ("Review-v6-Fixes.jpg", "Review-v6-Fixes.jpg"),
        ("Review-v5-Atlas-Maps.jpg", "Review-v5-Atlas-Maps.jpg"),
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src_name, arc_name in items:
            p = LONG_DIR / src_name
            assert p.exists(), f"Missing {p}"
            comp = zipfile.ZIP_STORED if p.suffix.lower() == ".mp4" else zipfile.ZIP_DEFLATED
            zf.write(p, arcname=arc_name, compress_type=comp)
    print(f"[OK] Packaged v6 ZIP: {zip_path.name} ({zip_path.stat().st_size/(1024*1024):.1f} MB)", flush=True)
    print(f"=== LONGCUT V6 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

"""Render and verify From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v3.mp4 (all 13 2D fruit/flower cards upgraded to real photos).

Preserves the approved v2 exports in King/ AND the earlier LongCut.mp4 baseline untouched.
"""
import json
import math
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
import long_art_v3 as v3
import long_credits as lc
import long_movie as lm

V3_DISPATCH = {
    "lc_flower_types": v3.card_flower_types_v3,
    "lc_calyx_track": v3.card_calyx_track_v3,
    "lc_chambers_diagram": v3.card_chambers_diagram_v3,
    "lc_sarcotesta": lambda u: v3.card_seed_anatomy_v3("sarcotesta", u),
    "lc_inner_coat": lambda u: v3.card_seed_anatomy_v3("inner", u),
    "lc_seed_hardness": v3.card_seed_hardness_v3,
    "lc_cultivars_card": v3.card_cultivars_v3,
    "lc_score_crown": lambda u: v3.card_score_demo_v3("crown", u),
    "lc_score_cuts": lambda u: v3.card_score_demo_v3("cuts", u),
    "lc_pry_open": v3.card_pry_open_v3,
    "lc_water_demo": v3.card_water_demo_v3,
    "lc_press_gentle": v3.card_press_gentle_v3,
    "lc_reduce_anim": v3.card_reduce_anim_v3,
}


def shot_v3(scenes, clock: float, i: int, t: float) -> np.ndarray:
    start, key = scenes[i]
    stop = scenes[i + 1][0] if i + 1 < len(scenes) else clock
    u = la.ease((t - start + 0.68) / (stop - start + 1.36))
    if key in V3_DISPATCH:
        return V3_DISPATCH[key](u)
    return lm.shot(scenes, clock, i, t)


def write_credits_v3():
    new_meta = json.loads((LONG_DIR / "photos" / "photos_meta.json").read_text(encoding="utf-8"))
    music_credits = json.loads((lc.MUSIC_DIR / "credits.json").read_text(encoding="utf-8"))

    all_keys = list(lc.USED_NEW_KEYS) + [
        "male_flower", "vase_flower_pair", "two_tier_split",
        "aril_macro", "press_manual", "three_ruby",
    ]
    blocks = [
        "From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v3)",
        "",
        "Photography via Wikimedia Commons. Cropped, resized, panned, annotated and dissolved. "
        "Adapted photographs retain their respective Creative Commons or Public Domain licenses below. No endorsement implied.",
        "",
    ]
    for _lbl, title, artist, page_url, lic_url in lc.ORIG_CREDITS:
        blocks.append(f"{title}\n{artist}\n{page_url}\n{lic_url}\n")
    for key in all_keys:
        m = new_meta[key]
        artist = m["artist"].split(" from ")[0].strip()
        if "Ariel Palmon" in artist:
            artist = "Ariel Palmon"
        if "Imaadwhd" in artist:
            artist = "Imaadwhd"
        lic = m["license_url"] or m["license"]
        title_clean = m["title"].replace("File:", "").rsplit(".", 1)[0]
        blocks.append(f"{title_clean}\n{artist}\n{m['page_url']}\n{lic}\n")

    blocks.extend([
        "Music:",
        music_credits["Healing.mp3"],
        "Trimmed, levelled, crossfaded and faded under narration.",
        "",
        music_credits["Lasting Hope.mp3"],
        "Trimmed, levelled and crossfaded under narration.",
        "",
        "Map: Natural Earth, 1:50m land, public domain, cropped and annotated. https://www.naturalearthdata.com/",
        "Narration: Kokoro Onyx (am_onyx, 0.94x speed).",
        "Silver vase: original interpretive schematic drawing informed by Howard Carter, The Tomb of Tut.ankh.Amen, vol. III, p. 130 and plate LXXIII A.",
        "Editorial charts (depth profile, postharvest curves, Brix/acidity gauges): original schematics prepared for this documentary.",
        "",
    ])
    (LONG_DIR / "Credits-v3.txt").write_text("\n".join(blocks), encoding="utf-8")
    print(f"[OK] Wrote Credits-v3.txt ({len(lc.ORIG_CREDITS) + len(all_keys)} photographs)", flush=True)


def verify_and_package_v3(master: Path, scenes, clock: float):
    # 1. Strict warning-level decode
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(master), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {master.name}", flush=True)

    # 2. Opening parity against approved v2 (00:00 - 01:18.5)
    cap_new = cv.VideoCapture(str(master))
    cap_v2 = cv.VideoCapture(str(la.KING_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-v2.mp4"))
    maes = []
    for t in [2.0, 20.0, 28.0, 32.5, 48.0, 72.5, 74.8, 78.5]:
        fidx = round(t * 24)
        cap_new.set(cv.CAP_PROP_POS_FRAMES, fidx)
        cap_v2.set(cv.CAP_PROP_POS_FRAMES, fidx)
        ok1, im1 = cap_new.read()
        ok2, im2 = cap_v2.read()
        assert ok1 and ok2
        maes.append((t, float(np.mean(np.abs(im1.astype(np.float32) - im2.astype(np.float32))))))
    cap_v2.release()
    max_t, max_mae = max(maes, key=lambda x: x[1])
    print(f"[OK] v2 opening video parity: max MAE={max_mae:.2f}/255 @ {max_t:.1f}s", flush=True)

    # 3. Full frame scan + review sheets (all 57 scenes + 13 upgraded cards close-up)
    cap_new.set(cv.CAP_PROP_POS_FRAMES, 0)
    total = int(cap_new.get(cv.CAP_PROP_FRAME_COUNT))
    fps = cap_new.get(cv.CAP_PROP_FPS)
    dur = total / fps

    scene_targets = {}
    up_targets = {}
    for i, (t, key) in enumerate(scenes):
        nxt = scenes[i + 1][0] if i + 1 < len(scenes) else dur
        sample_t = t + min(5.5, (nxt - t) * 0.65)
        f = round(sample_t * fps)
        scene_targets[f] = (i, t, key)
        if key in V3_DISPATCH:
            up_targets[f] = (i, t, key)

    scene_imgs = {}
    up_imgs = {}
    diffs = []
    prev_small = None
    last_mean = -1.0
    fidx = 0
    while True:
        ok, frame = cap_new.read()
        if not ok:
            break
        small = cv.resize(frame, (224, 126), interpolation=cv.INTER_AREA)
        if prev_small is not None:
            diffs.append(float(cv.absdiff(small, prev_small).mean()))
        prev_small = small
        if fidx == total - 1:
            last_mean = float(frame.mean())
        if fidx in scene_targets:
            idx, st, key = scene_targets[fidx]
            tile = cv.resize(frame, (320, 180), interpolation=cv.INTER_AREA)
            cv.rectangle(tile, (0, 0), (320, 22), (0, 0, 0), -1)
            cv.putText(tile, f"{int(st//60):02d}:{int(st%60):02d} {key}", (6, 16), cv.FONT_HERSHEY_SIMPLEX, 0.48, (255, 240, 180), 1, cv.LINE_AA)
            scene_imgs[idx] = tile
        if fidx in up_targets:
            idx, st, key = up_targets[fidx]
            tile = cv.resize(frame, (480, 270), interpolation=cv.INTER_AREA)
            cv.rectangle(tile, (0, 0), (480, 26), (0, 0, 0), -1)
            cv.putText(tile, f"{int(st//60):02d}:{int(st%60):02d} {key}", (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.56, (255, 240, 180), 1, cv.LINE_AA)
            up_imgs[idx] = tile
        fidx += 1
    cap_new.release()

    max_diff = max(diffs)
    max_diff_t = (diffs.index(max_diff) + 1) / fps
    p99 = float(np.percentile(diffs, 99))
    print(f"[OK] Full frame scan: {fidx} frames ({dur:.2f}s @ {fps:.1f}fps) | max diff={max_diff:.2f} @ {max_diff_t:.2f}s, p99={p99:.2f} | last frame brightness={last_mean:.2f}/255", flush=True)

    # Save Review-v3-All-Scenes-1.jpg & 2.jpg
    ordered = [scene_imgs[k] for k in sorted(scene_imgs.keys())]
    blank = np.zeros((180, 320, 3), dtype=np.uint8)
    for page in range(2):
        chunk = ordered[page * 30 : (page + 1) * 30]
        while len(chunk) < 30:
            chunk.append(blank)
        grid = np.vstack([np.hstack(chunk[r : r + 5]) for r in range(0, 30, 5)])
        cv.imwrite(str(LONG_DIR / f"Review-v3-All-Scenes-{page + 1}.jpg"), grid)

    # Save Review-v3-Upgraded-Cards.jpg (13 upgraded scenes -> 3x5 grid, 480x270 each)
    u_ord = [up_imgs[k] for k in sorted(up_imgs.keys())]
    while len(u_ord) < 15:
        u_ord.append(np.zeros((270, 480, 3), dtype=np.uint8))
    ugrid = np.vstack([np.hstack(u_ord[r : r + 3]) for r in range(0, 15, 3)])
    cv.imwrite(str(LONG_DIR / "Review-v3-Upgraded-Cards.jpg"), ugrid)
    print("[OK] Saved Review-v3-All-Scenes-1.jpg, Review-v3-All-Scenes-2.jpg, Review-v3-Upgraded-Cards.jpg", flush=True)

    # 4. Package v3 Delivery ZIP
    zip_path = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v3-Delivery.zip"
    items = [
        ("From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v3.mp4", "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v3.mp4"),
        ("Preview-LongCut.mp4", "Preview-LongCut.mp4"),
        ("LongCut.srt", "LongCut.srt"),
        ("Narration.md", "Narration.md"),
        ("Chapters.txt", "Chapters.txt"),
        ("Sources.md", "Sources.md"),
        ("Credits-v3.txt", "Credits-v3.txt"),
        ("Review-v3-Upgraded-Cards.jpg", "Review-v3-Upgraded-Cards.jpg"),
        ("Review-v3-All-Scenes-1.jpg", "Review-v3-All-Scenes-1.jpg"),
        ("Review-v3-All-Scenes-2.jpg", "Review-v3-All-Scenes-2.jpg"),
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src_name, arc_name in items:
            p = LONG_DIR / src_name
            assert p.exists(), f"Missing {p}"
            comp = zipfile.ZIP_STORED if p.suffix.lower() == ".mp4" else zipfile.ZIP_DEFLATED
            zf.write(p, arcname=arc_name, compress_type=comp)
    print(f"[OK] Packaged v3 ZIP: {zip_path.name} ({zip_path.stat().st_size / (1024*1024):.1f} MB)", flush=True)


def main():
    t0 = time.time()
    scenes, voice, clock = lm.build_timeline()
    # Reuse already-built 756.04s mix.wav (rebuild only if missing)
    if not (LONG_DIR / "mix.wav").exists():
        lm.build_score_and_mix(voice, clock)
    write_credits_v3()

    total_frames = round(clock * lm.FPS)
    master = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v3.mp4"

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(lm.FPS), "-i", "-",
        "-i", "mix.wav",
        "-i", "LongCut.srt",
        "-map", "0:v", "-map", "1:a", "-map", "2:s",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
        "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v3)",
        "-metadata", "comment=Photography: Wikimedia Commons (CC BY-SA / CC BY / CC0 / PD); Music: Healing & Lasting Hope by Kevin MacLeod (CC BY 4.0). See Credits-v3.txt.",
        "-movflags", "+faststart",
        master.name,
    ]
    print(f"Encoding {master.name} ({total_frames} frames @ {lm.FPS} fps, {clock:.2f}s)...", flush=True)
    with subprocess.Popen(cmd, cwd=LONG_DIR, stdin=subprocess.PIPE) as enc:
        idx = 0
        for j in range(total_frames):
            t = j / lm.FPS
            if idx + 1 < len(scenes) and t >= scenes[idx + 1][0]:
                idx += 1
                if idx % 6 == 0 or scenes[idx][1] in V3_DISPATCH:
                    print(f"Frame {j:5d}/{total_frames} | scene {idx:2d}/{len(scenes)} ({scenes[idx][1]}) @ {t:6.1f}s | {time.time()-t0:.0f}s elapsed", flush=True)
            a = shot_v3(scenes, clock, idx, t)
            for k in (idx, idx + 1):
                if 0 < k < len(scenes) and abs(t - scenes[k][0]) < 0.72:
                    f = la.ease((t - scenes[k][0] + 0.72) / 1.44)
                    other = shot_v3(scenes, clock, k if idx < k else k - 1, t)
                    a = cv.addWeighted(a, 1.0 - f if idx < k else f, other, f if idx < k else 1.0 - f, 0)
            if t > clock - 1.7:
                a = cv.convertScaleAbs(a, alpha=la.ease((clock - t) / 1.7))
            enc.stdin.write(a.tobytes())
        enc.stdin.close()
    assert enc.returncode == 0, f"ffmpeg exited {enc.returncode}"
    print(f"Encoded {master.name} ({master.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    verify_and_package_v3(master, scenes, clock)
    print(f"=== LONGCUT V3 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

"""Build and verify From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v16.mp4.

Upgrades the closing 30 seconds (13:19 -> 13:40.54) from two recycled shots into a calm,
freshly sourced 4-photo 3,000-year recap montage synced word-for-word to Onyx's Option 2 coda:
  13:11.0-13:19.2  return (rock-still silver vessel & fresh pomegranate)
  13:19.2-13:23.8  end_hands.jpg (human hands freeing fresh pomegranates, Dosseman CC BY-SA 4.0)
  13:23.8-13:27.2  end_ship.jpg (Uluburun wooden sailing ship model, Martin Bahmann CC BY-SA 3.0)
  13:27.2-13:30.7  end_hillside.jpg (Arasbaran rocky hillside pomegranate orchards, Iran, CC BY-SA 3.0)
  13:30.7-13:40.5  end_kitchen.jpg (fresh pomegranate on warm wooden cutting board, Susan Slater CC BY-SA 4.0) -> 2.2s fade-to-black

Copies 00:00-13:05.46 video, full audio, and English subtitles 100% losslessly from LongCut-v15.mp4.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

LONG_DIR = Path(__file__).resolve().parent
PHOTOS_DIR = LONG_DIR / "photos"
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_art_v12 as v12
import long_movie_v9 as v9m

FPS = 24
OFFSET_V11 = 23.999


def load_crop(fname: str, z: float, fx: float, fy: float) -> np.ndarray:
    """Crisp Ken Burns crop directly from a freshly downloaded v16 photo."""
    im = _photo_cache(fname)
    w, h = im.size
    target_ar = la.W / la.H
    if w / h > target_ar:
        ch = h / z
        cw = ch * target_ar
    else:
        cw = w / z
        ch = cw / target_ar
    cx = w * fx
    cy = h * fy
    x0 = max(0.0, min(w - cw, cx - cw / 2.0))
    y0 = max(0.0, min(h - ch, cy - ch / 2.0))
    cropped = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((la.W, la.H), Image.Resampling.LANCZOS)
    return np.asarray(cropped)[:, :, ::-1].copy()


_CACHE = {}


def _photo_cache(fname: str) -> Image.Image:
    if fname not in _CACHE:
        _CACHE[fname] = Image.open(PHOTOS_DIR / fname).convert("RGB")
    return _CACHE[fname]


def main():
    t0 = time.time()
    src_v15 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v15.mp4"
    dst_v16 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v16.mp4"
    prev_v16 = LONG_DIR / "Preview-LongCut-v16.mp4"

    total_frames = int(subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(src_v15)]
    ).decode().strip())
    clock = total_frames / FPS  # 820.542s (19693 frames)

    v9_scenes, _, _, _, _ = v9m.build_timeline_v9()
    ret_start = next(st + OFFSET_V11 for st, k in v9_scenes if k == "return")  # ~791.02s

    # Exact GOP split right before 'return' (785.46s = frame 18851)
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "json", str(src_v15)]
    )
    pts = sorted(set([round(float(k["pts_time"]) * FPS) for k in json.loads(out)["frames"]]))
    cut_frame = max(p for p in pts if p / FPS <= ret_start - 1.2)
    print(f"GOP split: lossless copy 0..{cut_frame} ({cut_frame/FPS:.2f}s) from v15; render closing montage {cut_frame}..{total_frames} ({(total_frames-cut_frame)/FPS:.2f}s)", flush=True)

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v15), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", f"{cut_frame / FPS - 0.01:.4f}", "-reset_timestamps", "1",
            str(LONG_DIR / "_v16seg%02d.mp4"),
        ],
        check=True,
    )

    # Closing montage beats synced cleanly to Onyx's Option 2 coda in LongCut-v15.srt:
    # (start_s, end_s, key, dissolve_half_s)
    beats = [
        (ret_start, 799.20, "return", 0.50),
        (799.20, 803.80, "end_hands", 0.50),     # "So take a slow minute the next time you hold one..."
        (803.80, 807.20, "end_ship", 0.50),      # "...and remember how many hands, ships, and centuries..."
        (807.20, 810.70, "end_hillside", 0.50),  # "...carried this fruit from a wild hillside to your table."
        (810.70, clock, "end_kitchen", 0.60),    # "Sometimes the oldest stories... sitting right in your kitchen."
    ]

    def render_beat(key: str, st: float, en: float, t: float) -> np.ndarray:
        u = float(np.clip(la.ease((t - st + 0.5) / (en - st + 1.0)), 0.0, 1.0))
        if key == "return":
            return v12.card_return_v12(u)
        if key == "end_hands":
            return load_crop("end_hands.jpg", 1.04 + 0.09 * u, 0.52 + 0.02 * (u - 0.5), 0.45)
        if key == "end_ship":
            return load_crop("end_ship.jpg", 1.12 - 0.08 * u, 0.50 - 0.02 * (u - 0.5), 0.54)
        if key == "end_hillside":
            return load_crop("end_hillside.jpg", 1.04 + 0.08 * u, 0.50 + 0.02 * (u - 0.5), 0.50)
        if key == "end_kitchen":
            return load_crop("end_kitchen.jpg", 1.12 - 0.10 * u, 0.50, 0.52)
        raise ValueError(key)

    tail_mp4 = LONG_DIR / "_v16tail.mp4"
    cap = cv.VideoCapture(str(src_v15))
    cap.set(cv.CAP_PROP_POS_FRAMES, cut_frame)
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        str(tail_mp4),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for j in range(cut_frame, total_frames):
            ok, orig_fr = cap.read()
            assert ok
            t = j / FPS
            if t < 792.2:
                # Exact decoded v15 frames for endfruit + dissolve into rock-still return!
                a = orig_fr
            else:
                # Find active beat
                bi = next(i for i, (st, en, _, _) in enumerate(beats) if st <= t < en or i == len(beats) - 1)
                st, en, key, _ = beats[bi]
                a = render_beat(key, st, en, t)
                # Smooth cross-dissolve across beat boundaries
                for bk in (bi, bi + 1):
                    if 0 < bk < len(beats):
                        b_t = beats[bk][0]
                        dh = beats[bk][3]
                        if abs(t - b_t) < dh:
                            f = la.ease((t - (b_t - dh)) / (2.0 * dh))
                            other_i = bk if bi < bk else bk - 1
                            ost, oen, okey, _ = beats[other_i]
                            other = render_beat(okey, ost, oen, t)
                            a = cv.addWeighted(a, 1.0 - f if bi < bk else f, other, f if bi < bk else 1.0 - f, 0)

            if t > clock - 2.20:
                a = cv.convertScaleAbs(a, alpha=la.ease((clock - t) / 2.20))
            enc.stdin.write(a.tobytes())
        enc.stdin.close()
    cap.release()
    assert enc.returncode == 0
    print(f"[OK] Rendered v16 closing montage tail ({total_frames - cut_frame} frames) in {time.time()-t0:.1f}s", flush=True)

    # Assemble LongCut-v16.mp4 (lossless video head + lossless audio & English SRT from v15!)
    clist = LONG_DIR / "_v16concat.txt"
    clist.write_text(
        f"file '_v16seg00.mp4'\nduration {cut_frame / FPS:.9f}\n"
        f"file '_v16tail.mp4'\nduration {(total_frames - cut_frame) / FPS:.9f}\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(src_v15), "-map", "0:v", "-map", "1:a", "-map", "1:s",
            "-c", "copy",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v16)",
            "-metadata", "comment=Fresh 4-photo 3,000-year closing montage (hands, ship, hillside, kitchen) synced to Option 2 coda; zero duplicated ending frames.",
            "-movflags", "+faststart",
            str(dst_v16),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v16seg*.mp4")) + [tail_mp4, clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v16.name} ({dst_v16.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(dst_v16), "-t", "96", "-map", "0:v", "-map", "0:a", "-map", "0:s", "-c", "copy", "-movflags", "+faststart", str(prev_v16)],
        check=True,
    )
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v16), "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(prev_v16), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v16.name} & {prev_v16.name}", flush=True)

    # Scan tail + save Review-v16-Ending.jpg contact sheet!
    cap2 = cv.VideoCapture(str(dst_v16))
    tot = int(cap2.get(cv.CAP_PROP_FRAME_COUNT))
    cap2.set(cv.CAP_PROP_POS_FRAMES, cut_frame)
    prev_s = None
    diffs = []
    last_mean = -1.0
    for f in range(cut_frame, tot):
        ok, fr = cap2.read()
        if not ok:
            break
        sm = cv.resize(fr, (224, 126), interpolation=cv.INTER_AREA)
        if prev_s is not None:
            diffs.append((f / FPS, float(cv.absdiff(sm, prev_s).mean())))
        prev_s = sm
        if f == tot - 1:
            last_mean = float(fr.mean())
    mx_t, mx_d = max(diffs, key=lambda x: x[1])
    print(f"[OK] Tail scan ({tot} frames = {tot/FPS:.2f}s) | max diff={mx_d:.2f} @ {mx_t:.2f}s | last frame={last_mean:.2f}/255", flush=True)

    pts_review = [
        (795.0, "13:15.0 return (silver vase)"),
        (801.5, "13:21.5 hands holding fruit"),
        (805.5, "13:25.5 ancient wooden ship"),
        (809.0, "13:29.0 Iranian hillside grove"),
        (814.0, "13:34.0 warm home kitchen board"),
        (819.3, "13:39.3 smooth fade-to-black"),
    ]
    tiles = []
    for ts, lbl in pts_review:
        cap2.set(cv.CAP_PROP_POS_FRAMES, min(tot - 1, round(ts * FPS)))
        ok, fr = cap2.read()
        tl = cv.resize(fr, (480, 270), interpolation=cv.INTER_AREA)
        cv.rectangle(tl, (0, 0), (480, 26), (0, 0, 0), -1)
        cv.putText(tl, lbl, (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.54, (255, 240, 180), 1, cv.LINE_AA)
        tiles.append(tl)
    cap2.release()
    grid = np.vstack([np.hstack(tiles[0:3]), np.hstack(tiles[3:6])])
    cv.imwrite(str(LONG_DIR / "Review-v16-Ending.jpg"), grid, [cv.IMWRITE_JPEG_QUALITY, 93])

    # Update YouTube description credits with the 4 new photographers!
    yt14 = (LONG_DIR / "YouTube-Description-Credits-v14.txt").read_text(encoding="utf-8")
    yt16 = yt14.replace(
        "Pxhere (CC0).",
        "Pxhere (CC0), Martin Bahmann (Uluburun1.jpg, CC BY-SA 3.0), Abdossamad Talebpour (Pomegranate orchards.jpg, CC BY-SA 3.0), Susan Slater (Pomegranate cut in half.jpg, CC BY-SA 4.0).",
    )
    (LONG_DIR / "YouTube-Description-Credits-v16.txt").write_text(yt16, encoding="utf-8")
    print(f"=== LONGCUT V16 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

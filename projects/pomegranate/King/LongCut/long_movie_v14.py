"""Export From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v14.mp4 (removes on-screen End Credits card).

Losslessly copies 00:00 -> last GOP keyframe before 'return' from LongCut-v13.mp4, renders a clean
1.7s fade-to-black on the final 'return' silver-vessel & fresh-pomegranate bookend (ending at
13:19.08), fades the audio out gently over the final 3.0s, updates Chapters-v14.txt, and writes a
ready-to-paste YouTube-Description-Credits-v14.txt.
"""
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np
import soundfile as sf

LONG_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_art_v12 as v12
import long_movie_v9 as v9m

FPS = 24
SR = 24000
OFFSET_V11 = 23.999


def main():
    t0 = time.time()
    src_v13 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v13.mp4"
    dst_v14 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v14.mp4"
    prev_v14 = LONG_DIR / "Preview-LongCut-v14.mp4"

    v9_scenes, _, v9_clock, _, _ = v9m.build_timeline_v9()
    scenes_v11 = [(st + OFFSET_V11, key) for st, key in v9_scenes]
    ret_idx = next(i for i, (_, k) in enumerate(scenes_v11) if k == "return")
    ret_start = scenes_v11[ret_idx][0]
    new_clock = v9_clock + OFFSET_V11  # Exact end of 'return' (~799.08s = 13:19.08)
    new_total_frames = round(new_clock * FPS)
    new_clock = new_total_frames / FPS
    print(f"New v14 end: {new_clock:.3f}s ({int(new_clock//60)}:{new_clock%60:05.2f}, {new_total_frames} frames); 'return' starts @ {ret_start:.2f}s", flush=True)

    # 1. Probe exact GOP keyframes of LongCut-v13.mp4 and pick last keyframe cleanly before 'return' dissolve
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "json", str(src_v13)]
    )
    pts = sorted(set([round(float(k["pts_time"]) * FPS) for k in json.loads(out)["frames"]]))
    cut_frame = max(p for p in pts if p / FPS <= ret_start - 1.2)
    print(f"GOP split: lossless copy 0..{cut_frame} ({cut_frame/FPS:.2f}s) from v13; render tail {cut_frame}..{new_total_frames} ({(new_total_frames-cut_frame)/FPS:.2f}s)", flush=True)

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v13), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", f"{cut_frame / FPS - 0.01:.4f}", "-reset_timestamps", "1",
            str(LONG_DIR / "_v14seg%02d.mp4"),
        ],
        check=True,
    )

    # 2. Render clean tail (cut_frame .. new_total_frames) with rock-still 'return' + smooth 1.7s fade-to-black!
    tail_mp4 = LONG_DIR / "_v14tail.mp4"
    cap = cv.VideoCapture(str(src_v13))
    cap.set(cv.CAP_PROP_POS_FRAMES, cut_frame)
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        str(tail_mp4),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for j in range(cut_frame, new_total_frames):
            ok, fr = cap.read()
            assert ok
            t = j / FPS
            # Up to 797.3s ('return' holds cleanly in v13; v13 starts dissolving into v10_credits at new_clock - 0.72s!)
            if t >= new_clock - 1.75:
                # Re-render pure rock-still card_return_v12 (zero bleed from v10_credits!) and fade smoothly to black over final 1.7s
                u = la.ease((t - ret_start + 0.68) / (new_clock - ret_start + 1.36))
                a = v12.card_return_v12(u)
                if t > new_clock - 1.70:
                    a = cv.convertScaleAbs(a, alpha=la.ease((new_clock - t) / 1.70))
            else:
                a = fr
            enc.stdin.write(a.tobytes())
        enc.stdin.close()
    cap.release()
    assert enc.returncode == 0
    print(f"[OK] Rendered clean v14 fade-to-black tail ({new_total_frames - cut_frame} frames)", flush=True)

    # 3. Trim mix_v11.wav cleanly to exact new_clock with gentle 3.0s cosine fade-out!
    y, sr = sf.read(LONG_DIR / "mix_v11.wav")
    assert sr == SR
    n_out = round(new_clock * SR)
    y_trim = y[:n_out].astype(np.float32).copy()
    fn = round(3.0 * SR)
    fade = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fn, dtype=np.float32)))
    y_trim[-fn:] *= fade
    assert np.isfinite(y_trim).all()
    mix_v14 = LONG_DIR / "mix_v14.wav"
    sf.write(mix_v14, y_trim, SR)
    print(f"[OK] Saved {mix_v14.name} ({len(y_trim)/SR:.3f}s, 3.0s smooth fade-out)", flush=True)

    # 4. Assemble LongCut-v14.mp4 with lossless body copy + mix_v14.wav + LongCut-v11.srt
    clist = LONG_DIR / "_v14concat.txt"
    clist.write_text(
        f"file '_v14seg00.mp4'\nduration {cut_frame / FPS:.9f}\n"
        f"file '_v14tail.mp4'\nduration {(new_total_frames - cut_frame) / FPS:.9f}\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(mix_v14),
            "-i", str(LONG_DIR / "LongCut-v11.srt"),
            "-map", "0:v", "-map", "1:a", "-map", "2:s",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v14)",
            "-metadata", "comment=Ends cleanly on fade-to-black after 'return' (no on-screen credits; credits for YouTube description in YouTube-Description-Credits-v14.txt).",
            "-movflags", "+faststart",
            str(dst_v14),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v14seg*.mp4")) + [tail_mp4, clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v14.name} ({dst_v14.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    # 5. Export matching 96s preview & strict decode check
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(dst_v14), "-t", "96", "-map", "0:v", "-map", "0:a", "-map", "0:s", "-c", "copy", "-movflags", "+faststart", str(prev_v14)],
        check=True,
    )
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v14), "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(prev_v14), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v14.name} & {prev_v14.name}", flush=True)

    # Check final 6 seconds frames & brightness
    cap2 = cv.VideoCapture(str(dst_v14))
    tot = int(cap2.get(cv.CAP_PROP_FRAME_COUNT))
    cap2.set(cv.CAP_PROP_POS_FRAMES, tot - 1)
    ok_last, last_fr = cap2.read()
    assert ok_last
    print(f"[OK] Final frame check: {tot} frames ({tot/FPS:.2f}s) | last frame brightness={last_fr.mean():.2f}/255", flush=True)
    cap2.release()

    # 6. Write Chapters-v14.txt & ready-to-paste YouTube-Description-Credits-v14.txt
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
    ]
    (LONG_DIR / "Chapters-v14.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")

    yt_desc = """From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate

CHAPTERS
""" + "\n".join(chapters) + """

---
MUSIC (CC BY 4.0)
“Healing” and “Lasting Hope” by Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0 License
http://creativecommons.org/licenses/by/4.0/

MAPS
Natural Earth II 1:50m Shaded Relief, Rivers, Lakes & Borders (Public Domain)
https://www.naturalearthdata.com/

PHOTOGRAPHY (Wikimedia Commons — CC / Public Domain)
Vyacheslav Argenberg, Yassmin Anwar, Dosseman, Ivar Leidus, Steffen Bauer SaatPilot, Zunkir, DGtal, Eitan f, Sakartvelo, Sarah Stierch (Delicata squash salad, CC BY 4.0), El Mono Español, Bijay chaurasia, Mirishkorlik, Mahdikarimi70, DOP Granada Mollar de Elche, Frank Schulenburg, John Hoey, H. Zell, Σ64, TAPAS KUMAR HALDER, stringparts, Wolfgang Sauber, T137, Habib M'henni, Pxhere (CC0).
Silver vessel: interpretive photorealistic reconstruction informed by Howard Carter, The Tomb of Tut.ankh.Amen, vol. III, p. 130 & plate LXXIII A.

NATURAL FOLEY (Wikimedia Commons — Public Domain)
Waves.ogg (Dsw4), Cutting beet greens.ogg (hugh), Peeling an orange.ogg (russiandoll), Bathtub water splashes.ogg (gradha), Boiling water being poured into a mug for tea.ogg (cori), Boiling lentils.ogg (hugh).

SOURCES
- Griffith Institute, University of Oxford — Tutankhamun Object 469 (JE 62192 / GEM 4939)
- Howard Carter, The Tomb of Tut.ankh.Amen, vol. III, p. 130 & plate LXXIII A
- Institute of Nautical Archaeology — Uluburun Excavation (dir. Cemal Pulak)
- UC Davis Postharvest / UC ANR Master Food Preserver Program
- UF/IFAS Extension (MG056) & University of Illinois Extension
"""
    (LONG_DIR / "YouTube-Description-Credits-v14.txt").write_text(yt_desc, encoding="utf-8")
    print(f"=== LONGCUT V14 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

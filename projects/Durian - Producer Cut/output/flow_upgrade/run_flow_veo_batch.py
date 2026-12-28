"""
run_flow_veo_batch.py - Generates smooth 8-second 16:9 Veo 3.1 Lite documentary clips on Google Flow
from our visually audited start frames, with human pacing (35-55s between jobs) and per-clip
6-frame motion inspection strips.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess as sp
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
FRAMES = ROOT / "frames"
CLIPS = ROOT / "clips"
CLIPS.mkdir(parents=True, exist_ok=True)
PROJ = ROOT.parent.parent
REPO = PROJ.parent.parent
sys.path.insert(0, str(REPO))
import flow_images as fi  # noqa: E402

MOTION_RULES = (
    "Slow, subtle, physically realistic documentary motion only. Keep the exact look, lighting, "
    "colours, textures, hands and objects of the starting frame; no morphing, no extra fingers, "
    "no text, no camera cuts, steady cinema lens."
)

JOBS = {
    1: [
        ("p1_same_shell",
         "Very slow, calm cinematic push-in toward the whole spiky durian resting steadily on the weathered wooden table as warm dappled tropical sunlight shifts gently across the spikes and distant green orchard leaves sway softly in the breeze."),
        ("p2_shell_split",
         "Slow, smooth, natural documentary motion as the two weathered bare hands gently pull the two halves of the ripe spiky durian slightly wider open along the natural seam on the wooden table, clearly revealing the creamy golden durian pods nestled inside their white padded chambers. Natural steady five-finger hand anatomy, steady overhead camera."),
        ("p3_french_onions",
         "Slow, gentle macro culinary motion as the deeply caramelized golden-brown sliced onions softly simmer and glisten in the dark cast-iron pot while delicate wisps of warm steam drift slowly upward in soft window light, steady tripod camera."),
    ],
    2: [
        ("p5_penang_net",
         "Very slow, smooth documentary push-in up the sunlit steep Penang durian orchard hillside as the taut dark green agricultural catch-nets stretched beneath the durian trees and surrounding tropical fronds sway gently in a light morning breeze, warm golden sunlight filtering through mist."),
        ("p6_tim_tap_shell",
         "Slow, subtle, physically natural documentary motion as the grower's upper bare hand gently taps the smooth wooden stick twice against the spiky green-gold durian shell while the lower bare hand cradles the fruit steadily, soft dappled orchard leaves swaying subtly in the blurred background."),
        ("p7_table_open_durian",
         "Very slow, calm cinematic push-in toward the freshly opened ripe durian resting undisturbed on the weathered teak orchard table as gentle afternoon breeze softly moves lush green leaves and warm dappled light in the blurred background."),
        ("p8_sg_night_stand",
         "Slow, gentle documentary camera drift along the glowing evening Singapore roadside durian stand as warm hanging incandescent bulbs shimmer softly over the piles of spiky durians and out-of-focus diners move naturally in the background twilight."),
        ("p8_last_piece_slide",
         "Very slow, smooth, intimate documentary motion as the bare hand gently slides the small white ceramic plate holding the single plump golden durian piece a few inches forward across the dark wooden table toward the viewer, then pauses softly while warm evening bokeh lights glow quietly in the background."),
    ],
}


def make_strip(mp4_path: Path, out_jpg: Path):
    cap = cv2.VideoCapture(str(mp4_path))
    tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    tw, th = 384, 216
    strip = np.zeros((th * 2, tw * 3, 3), dtype=np.uint8)
    for i in range(6):
        idx = min(tot - 1, round((i / 5.0) * (tot - 1)))
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        if not ok:
            continue
        rr, cc = divmod(i, 3)
        sm = cv2.resize(fr, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(sm, (4, 4), (160, 30), (10, 14, 18), -1)
        cv2.putText(sm, f"{idx/fps:4.2f}s ({idx})", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (95, 225, 255), 1, cv2.LINE_AA)
        strip[rr * th:(rr + 1) * th, cc * tw:(cc + 1) * tw] = sm
    cap.release()
    cv2.imwrite(str(out_jpg), strip, [cv2.IMWRITE_JPEG_QUALITY, 90])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, choices=[1, 2], required=True)
    ap.add_argument("--only", default="", help="Optional single clip name")
    args = ap.parse_args()

    settings = json.loads((REPO / "settings.json").read_text(encoding="utf-8"))
    keys = {k: v for k, v in settings.items() if "FLOW" in k.upper()}
    keys["FLOW_GAP"] = "35-55"
    keys["FLOW_VIDEO_MODEL"] = "Veo 3.1 - Lite"

    items = JOBS[args.batch]
    if args.only:
        items = [it for it in items if it[0] == args.only]

    for name, motion in items:
        dst = CLIPS / f"{name}.mp4"
        if dst.exists() and dst.stat().st_size > 100_000:
            print(f"[SKIP] {name}.mp4 already exists ({dst.stat().st_size/(1024*1024):.2f} MB)", flush=True)
            continue
        src_img = FRAMES / f"{name}.jpg"
        if not src_img.exists():
            print(f"[WAIT/MISSING] {src_img} not found — skipping for now.", flush=True)
            continue
        print(f"\n=== GENERATING VEO 3.1 CLIP: {name} ===", flush=True)
        prompt = f"{motion} {MOTION_RULES}"
        f = fi.run_flow(PROJ, prompt, [], keys, log=print, ratio="16:9", video_from=src_img)
        shutil.copy2(f, dst)
        fi._cleanup(f.parent)
        info = sp.check_output([
            "ffprobe", "-v", "error", "-show_entries", "stream=width,height,r_frame_rate,duration",
            "-of", "compact", str(dst),
        ], text=True).strip()
        print(f"  OK -> {dst.name} ({dst.stat().st_size/(1024*1024):.2f} MB) | {info}", flush=True)
        make_strip(dst, CLIPS / f"{name}_strip.jpg")

    print(f"\nBatch {args.batch} complete!", flush=True)


if __name__ == "__main__":
    main()

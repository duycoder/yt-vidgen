"""
build.py - Standalone, non-destructive post-production pipeline for projects/mango.

Reads projects/mango/ READ-ONLY and writes ALL intermediate assets and the final
upgraded video inside data/mango-upgrade/ (does NOT touch vidgen.py, app.py,
studio.py, static/index.html, projects/mango/, or data/mango-review/).

Upgrades applied from the YouTube Studio review:
  1. Hook (00:15-00:22): Sequential "New York", "London", "Singapore" pop-in text cards
     paired with a smooth zoom-in onto the Tommy Atkins grocery signage.
  2. Variety Grid (04:02-04:08): Clean English variety labels pinned over the 5-mango grid.
  3. Animated Trade Routes (04:41-05:06): 25s animated maritime atlas replacing the static
     B&W Philippines map, synced to India -> Southeast Asia -> Africa -> Brazil -> Philippines -> Americas,
     plus regional variety labels (Nam Dok Mai, Carabao, India) and fixing the accidental cake photo.
  4. Tommy Atkins Callouts (05:30-06:02): Documentary title card + animated checkmark checklist
     (✓ Tough skin, ✓ Handles shipping, ✓ Long shelf life, ✓ Bright red colour) synced to narration.
  5. Subtle Ambient Audio & Foley: Crisp knife slice at 00:01, ocean waves at 01:32 & 04:35,
     bustling market chatter at 06:39 & 07:14, plus ultra-subtle card/checkmark ticks,
     all loudness-matched and voice-ducked alongside the original background music playlist.
  6. Ending Bridge (07:48-08:03): Cuts passive "Thanks for watching.", keeps "Which mango did you
     grow up with? Tell me in the comments.", and bridges in the exact same Kokoro voice (bf_isabella)
     into a Watch Next: Persimmon end-screen card ready for YouTube Studio's clickable link.

Usage:
  python data/mango-upgrade/build.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANGO = ROOT / "projects" / "mango"
BUILD = HERE / "build"
PARTS_OUT = BUILD / "parts"
SFX_DIR = HERE / "sfx"
FINAL_OUT = HERE / "video-v2.mp4"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import vidgen
import overlays
import map_routes
import sfx_engine
import ending

W, H, FPS = 1920, 1080, 30
FONT = "C:/Windows/Fonts/georgia.ttf"
VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}


def is_video(p: Path) -> bool:
    return p.suffix.lower() in VIDEO_EXT


def shot_filter_media(idx: int, media_path: Path, effect: str, fr: dict, d: float, frames: int, zoom: float) -> tuple[list[str], str]:
    """
    Build FFmpeg input args + filter chain for one shot (supports BOTH still images and video clips,
    plus per-shot zoom override fr.get('zoom')).
    """
    if is_video(media_path):
        clip_dur = vidgen.duration(media_path)
        in_args = (["-stream_loop", "-1"] if clip_dur < d - 0.15 else []) + ["-i", str(media_path)]
        chain = (
            f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"fps={FPS},setsar=1,trim=duration={d:.3f},setpts=PTS-STARTPTS,format=yuv420p[v{idx}]"
        )
        return in_args, chain
    eff_zoom = float(fr.get("zoom") or zoom)
    return ["-i", str(media_path)], vidgen.shot_filter(idx, effect, fr, W, H, FPS, d, frames, eff_zoom)


def make_clean_carabao_crop(dest: Path) -> Path:
    """
    Replace the accidental Australian mango sponge cake photo in p07_s03_2 with a clean
    warm golden-yellow mango close-up cropped from the project's own p08_s03.jpg.
    """
    if dest.exists():
        return dest
    src = MANGO / "pics" / "p08_s03.jpg"
    im = Image.open(src).convert("RGB")
    iw, ih = im.size
    # Crop lower-center pile of bright golden mangoes (excludes background car & vendor)
    crop = im.crop((int(iw * 0.08), int(ih * 0.24), int(iw * 0.92), int(ih * 0.88)))
    out = ImageOps.fit(crop, (1920, 1080), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest, "JPEG", quality=93)
    return dest


def render_upgraded_part(
    part: dict,
    args: SimpleNamespace,
    effect_offset: int,
    out_mp4: Path,
    *,
    voice_override: Path | None = None,
    media_overrides: dict[str, Path] | None = None,
    framing_overrides: dict[str, dict] | None = None,
    part_overlays: list[tuple[float, float, dict]] | None = None,
    extra_tail_shot: dict | None = None,
    force_fade: bool = True,
) -> Path:
    """
    Render one upgraded part to out_mp4 matching the exact codec/stream parameters of
    projects/mango/output/parts/part_NN.mp4 so concat -c copy is seamless.
    """
    t0 = time.time()
    XF = args.xfade
    voice_path = voice_override or (MANGO / "voices" / part["voice"])
    dur = vidgen.duration(voice_path) + (0.0 if voice_override else args.gap)
    base_dur = part["duration"] + args.gap
    shots = vidgen.expand_shots(MANGO, part["scenes"], base_dur, XF)
    if extra_tail_shot:
        shots.append(extra_tail_shot)

    pr = vidgen.load_prompts(MANGO)
    framing = pr.get("framing", {})
    n = len(shots)
    effects, transitions = vidgen.pick_effects(args, part["num"], n, effect_offset)
    if force_fade:
        transitions = ["fade"] * max(n - 1, 0)

    starts = [sh["start"] for sh in shots]
    ends = starts[1:] + [dur]

    inputs: list[str] = []
    chains: list[str] = []
    pics = MANGO / "pics"

    for j, sh in enumerate(shots):
        sid = sh["id"]
        media = (media_overrides or {}).get(sid) or vidgen.find_image(pics, sid)
        if not media:
            raise FileNotFoundError(f"Missing media for {sid}")
        d = ends[j] - starts[j] + (XF if j < n - 1 else 0.0)
        frames = max(2, round(d * FPS))
        fr = dict(framing.get(sid) or ({"fit": "cover"} if is_video(media) else vidgen.default_framing(media, W, H)))
        if framing_overrides and sid in framing_overrides:
            fr.update(framing_overrides[sid])
        effect = fr.get("effect") or effects[j]
        in_a, ch = shot_filter_media(j, media, effect, fr, d, frames, args.zoom)
        inputs += in_a
        chains.append(ch)

    # Crossfade video chain
    last = "v0"
    for j in range(1, n):
        out_lbl = f"x{j}"
        chains.append(f"[{last}][v{j}]xfade=transition={transitions[j - 1]}:duration={XF:.3f}:offset={starts[j]:.3f}[{out_lbl}]")
        last = out_lbl

    # Composite rich documentary RGBA overlays (cards, checklists, grid pins, labels)
    ov_specs = overlays.build_overlays(part_overlays or [], BUILD, f"p{part['num']:02d}", W, H, FONT)
    voice_idx = n
    if ov_specs:
        ov_inputs, ov_chains, last = overlays.overlay_ffmpeg_parts(ov_specs, last, n + 1, FPS)
        chains += ov_chains
    else:
        ov_inputs = []

    # Part fade-in / fade-out (gentle 0.5s in, 0.6s out; Part 10 gets graceful 1.2s out)
    fade_out_d = 1.2 if part["num"] == 10 else 0.6
    chains.append(f"[{last}]fade=t=in:st=0:d=0.5,fade=t=out:st={dur - fade_out_d:.3f}:d={fade_out_d:.2f},format=yuv420p[vout]")
    chains.append(f"[{voice_idx}:a]aresample=48000,aformat=channel_layouts=mono,apad=whole_dur={dur:.3f},"
                  f"afade=t=out:st={dur - 0.4:.3f}:d=0.4[aout]")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs, "-i", str(voice_path), *ov_inputs,
        "-filter_complex", ";".join(chains),
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-r", str(FPS), "-video_track_timescale", "15360", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ac", "1", "-ar", "48000", "-b:a", "192k",
        str(out_mp4),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on part {part['num']}:\n{r.stderr[-3000:]}")
    print(f"  Part {part['num']:02d} upgraded -> {out_mp4.name} ({dur:.2f}s in {time.time() - t0:.1f}s)")
    return out_mp4


def main():
    t_all = time.time()
    BUILD.mkdir(parents=True, exist_ok=True)
    PARTS_OUT.mkdir(parents=True, exist_ok=True)

    plan = vidgen.load_plan(MANGO)
    ro = json.loads((MANGO / "render.json").read_text(encoding="utf-8"))
    args = SimpleNamespace(
        width=W, height=H, fps=FPS,
        xfade=float(ro.get("o_xfade", 0.9)),
        transition="fade",
        effects=ro.get("o_effects", "random"),
        seed=int(ro.get("o_seed", 1)),
        zoom=float(ro.get("o_zoom", 1.15)),
        gap=float(ro.get("o_gap", 0.5)),
        titles=False, font=FONT,
    )

    print("1) Preparing assets (SFX pack, animated trade route map, Watch Next card, Part 10 bridge)...")
    sfx = sfx_engine.ensure_sfx_pack(SFX_DIR)
    route_mp4 = BUILD / "mango_routes.mp4"
    if not route_mp4.exists():
        map_routes.render_route_video(map_routes.MANGO_ROUTE_SPEC(25.0), route_mp4, W, H, FPS)
    carabao_jpg = make_clean_carabao_crop(BUILD / "carabao_mango.jpg")
    end_card_jpg = BUILD / "watch_next_persimmon.jpg"
    ending.build_watch_next_card(end_card_jpg, W, H)
    part10_v2_m4a = BUILD / "part_10_v2.m4a"
    _, bridge_start, p10_total = ending.build_part10_voice(part10_v2_m4a)
    print(f"   Part 10 bridge starts at {bridge_start:.2f}s, total Part 10 = {p10_total:.2f}s")

    # Part-specific upgrades matching every item of the YouTube review
    upgrades = {
        # PART 1: Hook city pop-in cards ("New York", "London", "Singapore") + zoom onto Tommy Atkins signage
        1: dict(
            framing_overrides={
                "p01_s02": {"fit": "cover", "fx": 0.41, "fy": 0.80, "effect": "zoom_in", "zoom": 1.34},
            },
            part_overlays=[
                (14.90, 22.40, {
                    "kind": "cards", "pos": "top", "layout": "row", "keep": True,
                    "items": [
                        {"text": "New York", "at": 3.75},    # local 18.65s
                        {"text": "London", "at": 4.50},      # local 19.40s
                        {"text": "Singapore", "at": 5.18},   # local 20.08s
                    ],
                }),
            ],
        ),
        # PART 3: Portuguese ship etymology subtle badge (paired with ocean waves SFX)
        3: dict(
            part_overlays=[
                (4.10, 8.20, {
                    "kind": "label", "text": "PORTUGUESE TRADERS",
                    "sub": "16th-century maritime trade · Southern India",
                    "pos": "bl", "compact": True, "at": 0.45,
                }),
            ],
        ),
        # PART 6: Labeled 5-mango variety grid at 04:00 (p06_s02_2: local 15.30 - 21.60s)
        6: dict(
            framing_overrides={
                # Gentle top-anchored static frame crops off the tiny bottom-right blog watermark cleanly
                "p06_s02_2": {"fit": "cover", "fx": 0.50, "fy": 0.36, "effect": "static"},
            },
            part_overlays=[
                (15.30, 21.60, {
                    "kind": "pins",
                    "items": [
                        {"text": "Jin Huang",    "sub": "Honey-sweet",   "x": 0.10, "y": 0.475, "at": 0.40},
                        {"text": "Yu Wen",       "sub": "Mild & juicy",  "x": 0.30, "y": 0.475, "at": 1.00},
                        {"text": "Irwin",        "sub": "Floral & rich", "x": 0.50, "y": 0.475, "at": 1.60},
                        {"text": "Black Gold",   "sub": "Citrus notes",  "x": 0.70, "y": 0.475, "at": 2.20},
                        {"text": "Green Native", "sub": "Tangy & piney", "x": 0.90, "y": 0.475, "at": 2.80},
                    ],
                }),
            ],
        ),
        # PART 7: 25s Animated Global Trade Route Map + regional variety labels + fix Carabao image
        7: dict(
            media_overrides={
                "p07_s02": route_mp4,
                "p07_s03_2": carabao_jpg,
            },
            framing_overrides={
                "p07_s03_2": {"fit": "cover", "fx": 0.5, "fy": 0.5, "effect": "zoom_in"},
            },
            part_overlays=[
                (0.0, 3.5, {
                    "kind": "label", "text": "ACROSS THE INDIAN OCEAN",
                    "sub": "Traders, travellers & sailors", "pos": "bl", "compact": True, "at": 0.5,
                }),
                (31.30, 35.40, {
                    "kind": "label", "text": "NAM DOK MAI", "sub": "Thailand",
                    "pos": "bl", "compact": True, "at": 0.45,
                }),
                (35.40, 38.40, {
                    "kind": "label", "text": "CARABAO MANGO", "sub": "The Philippines",
                    "pos": "bl", "compact": True, "at": 0.35,
                }),
                (38.40, 44.50, {
                    "kind": "label", "text": "TRADITIONAL VARIETIES", "sub": "India",
                    "pos": "bl", "compact": True, "at": 0.50,
                }),
            ],
        ),
        # PART 8: Tommy Atkins title card + animated checkmark checklist + contrast card
        8: dict(
            part_overlays=[
                (4.70, 10.60, {
                    "kind": "label", "text": "TOMMY ATKINS",
                    "sub": "The world's most widely traded commercial mango",
                    "pos": "bottom", "at": 0.60,
                }),
                # Spans p08_s02 (10.6-18.5s) into start of p08_s02_2 (18.5-22.1s) so every checkmark reads comfortably!
                (10.60, 22.15, {
                    "kind": "checklist", "title": "TOMMY ATKINS", "sub": "Built for global shipping",
                    "pos": "right", "width": 0.35, "at": 0.90,
                    "items": [
                        {"text": "Tough skin",       "icon": "check", "at": 3.50},  # local 14.10s
                        {"text": "Handles shipping", "icon": "check", "at": 5.30},  # local 15.90s
                        {"text": "Long shelf life",  "icon": "check", "at": 6.60},  # local 17.20s
                        {"text": "Bright red skin",  "icon": "check", "at": 8.60},  # local 19.20s
                    ],
                }),
                (27.80, 36.40, {
                    "kind": "label", "text": "HUNDREDS OF VARIETIES",
                    "sub": "Sweeter · More aromatic · Less fibre",
                    "pos": "bottom", "at": 0.95,
                }),
            ],
        ),
        # PART 10: Comment question prompt + seamless Persimmon Watch Next voice bridge & end screen
        10: dict(
            voice_override=part10_v2_m4a,
            media_overrides={"p10_endcard": end_card_jpg},
            framing_overrides={"p10_endcard": {"fit": "cover", "fx": 0.5, "fy": 0.5, "effect": "static"}},
            extra_tail_shot={"id": "p10_endcard", "text": "Watch Next: Persimmon", "start": bridge_start - 0.35},
            part_overlays=[
                (52.00, bridge_start - 0.35, {
                    "kind": "label", "text": "Which mango did you grow up with?",
                    "sub": "Tell us in the comments", "pos": "bottom", "compact": True, "at": 0.55,
                }),
            ],
        ),
    }

    print("2) Rendering upgraded parts (reusing untouched parts 2, 4, 5, 9 cleanly)...")
    part_files: list[Path] = []
    part_starts: dict[int, float] = {}
    offset = 0
    cursor = 0.0
    for part in plan["parts"]:
        num = part["num"]
        dst = PARTS_OUT / f"part_{num:02d}.mp4"
        part_starts[num] = cursor
        if num in upgrades:
            render_upgraded_part(part, args, offset, dst, **upgrades[num])
        else:
            src = MANGO / "output" / "parts" / f"part_{num:02d}.mp4"
            shutil.copyfile(src, dst)
            print(f"  Part {num:02d} reused -> {dst.name} ({vidgen.duration(dst):.2f}s)")
        cursor += vidgen.duration(dst)
        part_files.append(dst)
        offset += len(part["scenes"])

    print("3) Concatenating parts...")
    lst = PARTS_OUT / "concat.txt"
    lst.write_text("".join(f"file '{f.name}'\n" for f in part_files), encoding="utf-8")
    voice_only = BUILD / "_voice_only_v2.mp4"
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(voice_only)],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"concat failed:\n{r.stderr[-2000:]}")

    print("4) Mixing background music playlist + calibrated ambient & foley SFX...")
    # Load the exact same background music playlist from projects/mango/render.json
    music_rel = json.loads(ro.get("o_music_list", "[]"))
    music_tracks = [ROOT / "music" / m for m in music_rel if (ROOT / "music" / m).is_file()]
    music_db = float(ro.get("o_music_db", -18.0))

    p1, p3, p7, p8, p9, p10 = (part_starts[k] for k in (1, 3, 7, 8, 9, 10))
    sfx_cues = [
        # Opening sensory knife slice ("You cut into a perfectly ripe mango. The knife slips through golden flesh...")
        {"path": sfx["knife_slice"], "at": p1 + 0.85, "dur": 1.4, "db": -14.0, "fade_in": 0.02, "fade_out": 0.25, "duck": False},
        {"path": sfx["knife_slice"], "at": p1 + 2.85, "dur": 1.1, "db": -18.0, "fade_in": 0.04, "fade_out": 0.25, "duck": False},
        # Hook city card micro-pops ("New York", "London", "Singapore")
        {"path": sfx["card_tick"],   "at": p1 + 18.65, "dur": None, "db": -22.0, "fade_in": 0.005, "fade_out": 0.04, "duck": False},
        {"path": sfx["card_tick_2"], "at": p1 + 19.40, "dur": None, "db": -22.0, "fade_in": 0.005, "fade_out": 0.04, "duck": False},
        {"path": sfx["card_tick_3"], "at": p1 + 20.08, "dur": None, "db": -22.0, "fade_in": 0.005, "fade_out": 0.04, "duck": False},
        # Ocean waves when Portuguese ship appears (01:32)
        {"path": sfx["ocean_waves"], "at": p3 + 3.50, "dur": 9.8, "db": -19.5, "fade_in": 1.0, "fade_out": 1.6, "duck": True},
        # Ocean waves on Indian Ocean maritime voyages (04:35)
        {"path": sfx["ocean_waves"], "at": p7 + 0.20, "dur": 9.0, "db": -20.5, "fade_in": 1.0, "fade_out": 1.8, "duck": True},
        # Subtle breeze whooshes as major animated trade route waves launch
        {"path": sfx["route_whoosh"], "at": p7 + 7.10,  "dur": None, "db": -23.0, "fade_in": 0.1, "fade_out": 0.2, "duck": False},
        {"path": sfx["route_whoosh"], "at": p7 + 13.30, "dur": None, "db": -23.0, "fade_in": 0.1, "fade_out": 0.2, "duck": False},
        {"path": sfx["route_whoosh"], "at": p7 + 22.50, "dur": None, "db": -23.0, "fade_in": 0.1, "fade_out": 0.2, "duck": False},
        # Tommy Atkins checkmark chimes ("Tough skin", "Handles shipping", "Long shelf life")
        {"path": sfx["check_1"], "at": p8 + 14.10, "dur": None, "db": -22.0, "fade_in": 0.005, "fade_out": 0.05, "duck": False},
        {"path": sfx["check_2"], "at": p8 + 15.90, "dur": None, "db": -22.0, "fade_in": 0.005, "fade_out": 0.05, "duck": False},
        {"path": sfx["check_3"], "at": p8 + 17.20, "dur": None, "db": -22.0, "fade_in": 0.005, "fade_out": 0.05, "duck": False},
        # Bustling fruit market chatter at 06:39 ("supermarkets, Asian grocery stores, and farmers' markets")
        {"path": sfx["market_chatter"], "at": p9 + 25.50, "dur": 10.5, "db": -20.5, "fade_in": 1.0, "fade_out": 1.6, "duck": True},
        # Brief warm market ambience in Part 10 ("a market in Vietnam might sell fragrant local varieties")
        {"path": sfx["market_chatter"], "at": p10 + 18.00, "dur": 8.2, "db": -22.5, "fade_in": 1.0, "fade_out": 1.5, "duck": True},
    ]

    sfx_engine.mix_sfx_and_music(voice_only, music_tracks, sfx_cues, FINAL_OUT, music_db=music_db, work_dir=BUILD)
    voice_only.unlink(missing_ok=True)

    # Save timing manifest for verification
    manifest = {
        "output": str(FINAL_OUT),
        "duration": round(vidgen.duration(FINAL_OUT), 2),
        "part_starts": {str(k): round(v, 2) for k, v in part_starts.items()},
        "bridge_global_sec": round(p10 + bridge_start, 2),
        "endcard_global_sec": round(p10 + bridge_start - 0.35, 2),
    }
    (BUILD / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDONE -> {FINAL_OUT} ({manifest['duration']:.1f}s, built in {time.time() - t_all:.1f}s)")
    print(f"End-screen clickable link ready from {int(manifest['endcard_global_sec']//60)}:{manifest['endcard_global_sec']%60:05.2f} to end!")


if __name__ == "__main__":
    main()

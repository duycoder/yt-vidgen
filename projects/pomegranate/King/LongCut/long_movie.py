"""Assemble audio mix, subtitles, cues, credits, full ~12:52 documentary MP4, and 75s preview for King/LongCut.

Does NOT write files on import. Run directly from repo root:
    python projects/pomegranate/King/LongCut/long_movie.py
"""
from functools import lru_cache
import json
import math
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw
import soundfile as sf

LONG_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_credits as lc

WAVS_DIR = LONG_DIR / "wavs"
MUSIC_DIR = la.KING_DIR.parents[2] / "music" / "Ambient"

SR = 24000
FPS = 24
CREDITS_DUR = 0.0  # End cleanly on return fade-to-black; full credits remain in Credits.txt

LONG_PADS = {
    "whole", "pair", "lc_map_revisit", "lc_compare_stages",
    "lc_cultivars_card", "lc_water_demo", "lc_molasses_spoon",
    "lc_fesenjan_dish", "lc_triptych",
}

# Top-vignette titles on photographic shots (exact v2 titles for opening + clean titles for new chapters)
TITLES = {
    "valley": ["Valley of the Kings", "Luxor, Egypt"],
    "annexe": ["Tutankhamun’s burial chamber", "The vase was found in the adjoining annexe."],
    "whole": ["From a King’s Tomb to Your Kitchen", "The Journey of the Pomegranate"],
    "boat": ["Uluburun shipwreck", "Museum reconstruction, Bodrum"],
    "lc_carter_limits": ["Tutankhamun’s tomb", "Excavation catalogue vs. interpretation"],
    "lc_copper_ingots": ["Copper oxhide ingot", "Uluburun shipwreck  •  Bodrum Museum"],
    "lc_glass_ingots": ["Raw glass ingots", "Cobalt-blue and turquoise  •  Bodrum Museum"],
    "lc_botany_intro": ["The pomegranate tree", "Punica granatum"],
    "lc_buds": ["Spring flower buds", "Before the petals unfold"],
    "lc_petal_drop": ["After pollination", "Petals drop while the calyx stays"],
    "lc_fruit_set": ["Early fruit set", "The swelling ovary turns olive-green"],
    "lc_overlap_bloom": ["Flowers and young fruit", "Different specimens illustrate the stages"],
    "lc_inside_intro": ["Inside the fruit", "A leathery-skinned berry"],
    "lc_chambers_photo": ["Internal chambers", "Divided by pale papery septa"],
    "lc_macro_beads": ["Many-seeded", "Punica granatum"],
    "lc_orchard_rows": ["Harvest timing", "Deciding readiness while fruit is on the tree"],
    "lc_maturity_field": ["Assessing maturity", "Autumn pomegranate orchard"],
    "lc_cracked_fruit": ["Splitting on the branch", "When rapid swelling outpaces the mature rind"],
    "lc_mollar_photo": ["Mollar de Elche", "Traditional Spanish cultivar  •  DOP"],
    "lc_kitchen_map": ["In the kitchen", "Using the fruit’s natural layout"],
    "lc_pith_problem": ["Separating the seeds", "Removing bitter white pith"],
    "lc_salad_use": ["At the table", "Fresh seeds over savory dishes"],
    "lc_juice_glass": ["Fresh pomegranate juice", "Pressed gently and strained"],
    "lc_molasses_spoon": ["Pomegranate molasses", "Thickened by gentle evaporation"],
    "lc_fesenjan_dish": ["Slow-simmered dishes", "Fesenjān with pomegranate and walnuts"],
}

# Mapping from scene key -> photo key for pure photographic shots
SCENE_PHOTO = {
    "valley": "valley",
    "annexe": "annexe",
    "whole": "whole",
    "boat": "boat",
    "hold": "hold",
    "lc_carter_limits": "annexe",
    "lc_copper_ingots": "uluburun_ingot",
    "lc_glass_ingots": "uluburun_glass",
    "lc_botany_intro": "orchard",
    "lc_buds": "flower_buds",
    "lc_petal_drop": "flower_forming",
    "lc_fruit_set": "fruit_setting",
    "lc_overlap_bloom": "young_fruit",
    "lc_inside_intro": "inside",
    "lc_chambers_photo": "opened_chambers",
    "lc_macro_beads": "macro",
    "lc_orchard_rows": "orchard_rows",
    "lc_maturity_field": "orchard_autumn",
    "lc_cracked_fruit": "branch",
    "lc_mollar_photo": "mollar_elche",
    "lc_kitchen_map": "half_cut",
    "lc_pith_problem": "arils_bowl",
    "lc_salad_use": "plate",
    "lc_juice_glass": "juice_backlit",
    "lc_molasses_spoon": "spoon",
    "lc_fesenjan_dish": "fesenjan",
    "endfruit": "endfruit",
}

# Framing & gentle focus coordinates (x, y, base_zoom) — exact v2 coordinates preserved for opening & ending
FOCUS = {
    "annexe": (0.68, 0.38, 1.22),
    "boat": (0.46, 0.43, 1.02),
    "hold": (0.48, 0.81, 1.56),
    "whole": (0.725, 0.358, 1.26),
    "lc_carter_limits": (0.36, 0.44, 1.18),
    "lc_copper_ingots": (0.50, 0.50, 1.04),
    "lc_glass_ingots": (0.50, 0.44, 1.05),
    "lc_botany_intro": (0.48, 0.46, 1.02),
    "lc_buds": (0.56, 0.46, 1.08),
    "lc_petal_drop": (0.48, 0.46, 1.04),
    "lc_fruit_set": (0.48, 0.48, 1.05),
    "lc_overlap_bloom": (0.52, 0.50, 1.04),
    "lc_inside_intro": (0.26, 0.58, 1.68),
    "lc_chambers_photo": (0.50, 0.50, 1.05),
    "lc_macro_beads": (0.62, 0.41, 1.31),
    "lc_orchard_rows": (0.50, 0.54, 1.04),
    "lc_maturity_field": (0.50, 0.52, 1.04),
    "lc_cracked_fruit": (0.45, 0.54, 1.11),
    "lc_mollar_photo": (0.50, 0.58, 1.06),
    "lc_kitchen_map": (0.48, 0.48, 1.06),
    "lc_pith_problem": (0.50, 0.50, 1.04),
    "lc_salad_use": (0.50, 0.52, 1.04),
    "lc_juice_glass": (0.50, 0.50, 1.04),
    "lc_molasses_spoon": (0.53, 0.66, 1.05),
    "lc_fesenjan_dish": (0.50, 0.54, 1.04),
    "endfruit": (0.410, 0.53, 1.45),
}


def stamp(t: float) -> str:
    ms = round(t * 1000)
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms % 1000:03d}"


def build_timeline():
    lines = [
        l.split("|", 1)
        for l in (LONG_DIR / "english.txt").read_text(encoding="utf-8").strip().splitlines()
        if l.strip()
    ]
    audio = []
    caps = []
    scenes = []
    clock = 0.0

    for key, s in lines:
        v, sr = sf.read(WAVS_DIR / f"{key}.wav")
        assert sr == SR, f"Unexpected sr {sr} for {key}"
        v = v.astype(np.float32)
        v *= 0.089 / np.sqrt(np.mean(v * v))
        pad = 0.93 if key in LONG_PADS else 0.47
        start = clock + 0.82
        stop = start + len(v) / SR
        scenes.append((clock, key))
        padded = np.pad(v, (round(0.82 * SR), round(pad * SR)))
        audio.append(padded)
        clock += len(padded) / SR

        tokens = s.split()
        pieces = []
        while len(" ".join(tokens)) > 77:
            aim = len(" ".join(tokens)) / math.ceil(len(" ".join(tokens)) / 76)
            j = min(
                range(1, len(tokens)),
                key=lambda q: abs(len(" ".join(tokens[:q])) - aim)
                - (10 if tokens[q - 1].endswith((".", ",")) else 0),
            )
            pieces.append(" ".join(tokens[:j]))
            tokens = tokens[j:]
        pieces.append(" ".join(tokens))
        t = start
        for piece in pieces:
            b = t + (stop - start) * (len(piece) + 1) / (len(s) + 1)
            caps.append(f"{len(caps) + 1}\n{stamp(t)} --> {stamp(b)}\n" + textwrap.fill(piece, 40))
            t = b

    (LONG_DIR / "LongCut.srt").write_text("\n\n".join(caps) + "\n", encoding="utf-8")
    (LONG_DIR / "cues.json").write_text(json.dumps(scenes, indent=1), encoding="utf-8")
    voice_full = np.concatenate(audio)
    return scenes, voice_full, clock


def decode_music(filename: str, ss: float, dur: float) -> np.ndarray:
    path = MUSIC_DIR / filename
    raw = subprocess.check_output(
        [
            "ffmpeg", "-v", "error", "-ss", str(ss), "-i", str(path),
            "-t", str(dur + 0.5), "-ar", str(SR), "-ac", "1", "-f", "f32le", "-",
        ]
    )
    return np.frombuffer(raw, dtype="<f4").copy()


def level_cue(x: np.ndarray, ref_median: float = None) -> np.ndarray:
    """Smoothly level background music to ~0.021 RMS (~12.5 dB below 0.089 speech)."""
    sec = max(1, round(len(x) / SR))
    gains = np.array([np.sqrt(np.mean(b * b)) for b in np.array_split(x, sec)], dtype=np.float64)
    med = ref_median if ref_median is not None else float(np.median(gains))
    level = 0.021 / np.maximum(gains, 0.35 * med)
    if len(level) >= 5:
        level = np.convolve(np.pad(level, 2, mode="edge"), [0.1, 0.2, 0.4, 0.2, 0.1], mode="valid")
    t = np.arange(len(x), dtype=np.float64) / SR
    env = np.interp(t, np.arange(len(level)) + 0.5, level)
    return (x * env).astype(np.float32)


def build_score_and_mix(voice: np.ndarray, clock: float) -> float:
    total_dur = clock + CREDITS_DUR
    total_samples = round(total_dur * SR)

    # Pad voice track cleanly with silence across the 16s end credits
    if len(voice) < total_samples:
        v_pad = np.pad(voice, (0, total_samples - len(voice)))
    else:
        v_pad = voice[:total_samples]

    # Segment 1: Approved Healing.mp3 starting at -ss 8 (0s -> 485s = 8:05)
    # Use the exact v2 253s reference median so 00:00-01:21 matches Preview-v2 & v2 identically!
    seg1_dur = 485.0
    xfade = 6.0
    h1_raw = decode_music("Healing.mp3", 8.0, seg1_dur + xfade)
    v2_ref = h1_raw[: round(252.8 * SR)]
    v2_gains = np.array([np.sqrt(np.mean(b * b)) for b in np.array_split(v2_ref, 253)], dtype=np.float64)
    v2_median = float(np.median(v2_gains))
    h1 = level_cue(h1_raw, ref_median=v2_median)

    # Segment 2: Lasting Hope.mp3 (485s -> 615s = 130s; calm warm ambient, zero drone)
    seg2_dur = 130.0
    lh_raw = decode_music("Lasting Hope.mp3", 4.0, seg2_dur + xfade)
    lh = level_cue(lh_raw)

    # Segment 3: Reprise Healing.mp3 (-ss 8) from 615s through the end of credits
    seg3_dur = max(60.0, total_dur - (seg1_dur + seg2_dur) + 12.0)
    h2_raw = decode_music("Healing.mp3", 8.0, seg3_dur)
    h2 = level_cue(h2_raw, ref_median=v2_median)

    # Assemble seamless equal-power crossfaded bed
    music = np.zeros(total_samples, dtype=np.float32)
    n1 = min(total_samples, round((seg1_dur + xfade) * SR), len(h1))
    music[:n1] = h1[:n1]

    # Crossfade 1 -> 2 at seg1_dur
    c1_start = round(seg1_dur * SR)
    xf_n = round(xfade * SR)
    ramp = np.linspace(0.0, math.pi / 2.0, xf_n, dtype=np.float32)
    fade_out = np.cos(ramp)
    fade_in = np.sin(ramp)

    n2_avail = min(len(lh), total_samples - c1_start)
    if n2_avail > xf_n:
        music[c1_start : c1_start + xf_n] = music[c1_start : c1_start + xf_n] * fade_out + lh[:xf_n] * fade_in
        end2 = min(total_samples, c1_start + round((seg2_dur + xfade) * SR), c1_start + len(lh))
        music[c1_start + xf_n : end2] = lh[xf_n : end2 - c1_start]

    # Crossfade 2 -> 3 at seg1_dur + seg2_dur
    c2_start = round((seg1_dur + seg2_dur) * SR)
    if c2_start < total_samples:
        n3_avail = min(len(h2), total_samples - c2_start)
        xf2 = min(xf_n, n3_avail)
        r2 = np.linspace(0.0, math.pi / 2.0, xf2, dtype=np.float32)
        music[c2_start : c2_start + xf2] = music[c2_start : c2_start + xf2] * np.cos(r2) + h2[:xf2] * np.sin(r2)
        if n3_avail > xf2:
            music[c2_start + xf2 : c2_start + n3_avail] = h2[xf2:n3_avail]

    # Smooth opening fade-in (1.3s matching v2!) and closing fade-out (3.0s into final black)
    t = np.arange(total_samples, dtype=np.float32) / SR
    music *= np.clip(t / 1.3, 0.0, 1.0) * np.clip((total_dur - t) / 3.0, 0.0, 1.0)

    mix = music + v_pad
    soft = np.where(np.abs(mix) > 0.84, np.sign(mix) * (0.84 + 0.12 * np.tanh((np.abs(mix) - 0.84) / 0.12)), mix)
    sf.write(LONG_DIR / "mix.wav", soft.astype(np.float32), SR)

    # Log audio balance telemetry
    def rms_db(arr):
        val = float(np.sqrt(np.mean(arr * arr)))
        return 20.0 * math.log10(max(val, 1e-9))

    print(
        f"Audio mix saved ({total_dur:.2f}s). "
        f"Voice RMS={rms_db(voice):.1f} dBFS | "
        f"Music(start)={rms_db(music[SR*10:SR*70]):.1f} dBFS | "
        f"Music(mid)={rms_db(music[SR*320:SR*380]):.1f} dBFS | "
        f"Music(seg2)={rms_db(music[SR*510:SR*570]):.1f} dBFS | "
        f"Music(end)={rms_db(music[SR*660:SR*720]):.1f} dBFS",
        flush=True,
    )
    return total_dur


@lru_cache(32)
def heading(key: str):
    layer = Image.new("RGBA", (la.W, 270))
    draw = ImageDraw.Draw(layer)
    for j in range(270):
        draw.line((0, j, la.W, j), fill=(15, 12, 6, round(209 * (1 - j / 270) ** 1.55)))
    for i, s in enumerate(TITLES[key]):
        la.txt(draw, 69, 45 + i * 52, s, 41 if i == 0 else 25, "#fff5df", i == 0)
    a = np.asarray(layer)
    return a[:, :, 2::-1], a[:, :, 3:4].astype("f") / 255.0


def render_v2_card_pair(key: str, u: float) -> np.ndarray:
    """Exact approved v2 cargo and pair cards."""
    im, g = la.base(
        *{
            "cargo": ("ULUBURUN    /    PLANT REMAINS", "Food aboard the ship"),
            "pair": ("EASTERN MEDITERRANEAN", "Two kinds of evidence"),
        }[key]
    )
    if key == "cargo":
        for j, word in enumerate(["Almonds", "Figs", "Pomegranate seeds"]):
            la.txt(g, 80, 244 + 92 * j, word, 32, la.INK if j != 2 else la.RED)
            g.line((81, 300 + 92 * j, 81 + 366 * la.ease(3 * u - j * 0.58), 300 + 92 * j), fill=la.GOLD, width=2)
        im.paste(la.crop_pil("macro", 600, 438, 1 + 0.15 * u, 0.52, 0.5), (596, 184))
        la.txt(g, 595, 644, "Modern pomegranate seeds", 21, la.INK, False)
    else:
        la.vessel(im, 349, 393, 1.02)
        im.paste(la.crop_pil("macro", 550, 413, 1.14 + 0.14 * u, 0.43, 0.5), (661, 188))
        for n0, name in enumerate(["Silver vessel  /  Egypt", "Pomegranate seeds today"]):
            la.txt(g, 335 + n0 * 596, 634, name, 26, la.INK, True, "ma")
    return la.wrap(im)


def shot(scenes, clock: float, i: int, t: float) -> np.ndarray:
    start, key = scenes[i]
    stop = scenes[i + 1][0] if i + 1 < len(scenes) else clock
    u = la.ease((t - start + 0.68) / (stop - start + 1.36))

    # Pure photographic scenes with continuous slow Ken Burns move + optional clean top title
    if key in SCENE_PHOTO:
        pkey = SCENE_PHOTO[key]
        x, y, z = FOCUS.get(key, (0.5, 0.52, 1.02))
        a = la.crop(pkey, la.W, la.H, z + 0.115 * (u if i % 2 == 0 else 1 - u), x + 0.025 * (u - 0.5), y)
        if key in TITLES:
            col, alpha = heading(key)
            f = alpha * la.ease((t - start - 0.18) / 0.8) * la.ease((stop - t - 0.4) / 0.9)
            a[:270] = (a[:270] * (1.0 - f) + col * f).astype(np.uint8)
        return a

    # Approved v2 bespoke cards & map
    if key in ("vase", "detail", "return"):
        return la.card(key, u)
    if key == "map":
        return la.mapshot(u)
    if key in ("cargo", "pair"):
        return render_v2_card_pair(key, u)

    # New LongCut bespoke cards & 2D scientific animations
    dispatch = {
        "lc_carter_dims": la.card_carter_dims,
        "lc_uluburun_depth": la.card_uluburun_depth,
        "lc_hold_detail": la.card_hold_labelled,
        "lc_three_records": la.card_three_records,
        "lc_archbotany": la.card_archbotany,
        "lc_map_revisit": la.map_revisit,
        "lc_calyx_parts": la.card_calyx_parts,
        "lc_flower_types": la.card_flower_types,
        "lc_calyx_track": la.card_calyx_track,
        "lc_compare_stages": la.card_compare_stages,
        "lc_chambers_diagram": la.card_chambers_diagram,
        "lc_sarcotesta": lambda z: la.card_seed_anatomy("sarcotesta", z),
        "lc_inner_coat": lambda z: la.card_seed_anatomy("inner", z),
        "lc_seed_hardness": la.card_seed_hardness,
        "lc_nonclimacteric": la.card_nonclimacteric,
        "lc_brix_acidity": la.card_brix_acidity,
        "lc_cultivars_card": la.card_cultivars,
        "lc_score_crown": lambda z: la.card_score_demo("crown", z),
        "lc_score_cuts": lambda z: la.card_score_demo("cuts", z),
        "lc_pry_open": la.card_pry_open,
        "lc_water_demo": la.card_water_demo,
        "lc_press_gentle": la.card_press_gentle,
        "lc_reduce_anim": la.card_reduce_anim,
        "lc_triptych": la.card_triptych,
    }
    if key in dispatch:
        return dispatch[key](u)
    raise ValueError(f"Unhandled scene key: {key}")


def generate_frames(scenes, clock: float, total_dur: float):
    body_frames = round(clock * FPS)
    total_frames = round(total_dur * FPS)
    cred1 = cv.imread(str(LONG_DIR / "credits_1.png")) if CREDITS_DUR > 0 else None
    cred2 = cv.imread(str(LONG_DIR / "credits_2.png")) if CREDITS_DUR > 0 else None

    idx = 0
    t0 = time.time()
    for j in range(total_frames):
        t = j / FPS
        if j < body_frames:
            if idx + 1 < len(scenes) and t >= scenes[idx + 1][0]:
                idx += 1
                if idx % 5 == 0 or idx < 11:
                    elapsed = time.time() - t0
                    print(f"Frame {j:5d}/{total_frames} | scene {idx:2d}/{len(scenes)} ({scenes[idx][1]}) @ {t:6.1f}s | {elapsed:.0f}s elapsed", flush=True)
            a = shot(scenes, clock, idx, t)
            # Approved 1.44s centered smooth dissolves
            for k in (idx, idx + 1):
                if 0 < k < len(scenes) and abs(t - scenes[k][0]) < 0.72:
                    f = la.ease((t - scenes[k][0] + 0.72) / 1.44)
                    other = shot(scenes, clock, k if idx < k else k - 1, t)
                    a = cv.addWeighted(a, 1.0 - f if idx < k else f, other, f if idx < k else 1.0 - f, 0)
            # Gentle 1.7s fade to black before credits
            if t > clock - 1.7:
                a = cv.convertScaleAbs(a, alpha=la.ease((clock - t) / 1.7))
            yield a
        else:
            # 16s two-card credits: 0..8s card 1 (0.7s fade in), 7.5..8.5s cross-dissolve, 8..16s card 2 (1.2s fade out)
            ct = (j - body_frames) / FPS
            if ct < 7.5:
                a = cred1 if ct >= 0.7 else cv.convertScaleAbs(cred1, alpha=la.ease(ct / 0.7))
            elif ct < 8.5:
                f = la.ease((ct - 7.5) / 1.0)
                a = cv.addWeighted(cred1, 1.0 - f, cred2, f, 0)
            else:
                rem = CREDITS_DUR - ct
                a = cred2 if rem >= 1.2 else cv.convertScaleAbs(cred2, alpha=la.ease(rem / 1.2))
            yield a


def main():
    t_start = time.time()
    scenes, voice, clock = build_timeline()
    print(f"Timeline locked: {len(scenes)} scenes, film body {clock:.2f}s ({int(clock//60)}:{clock%60:05.2f})", flush=True)

    # Verify exact 00:00-01:20.85 boundary against v2
    assert scenes[8][1] == "cargo" and abs(scenes[8][0] - 71.938667) < 0.02, f"Opening drift at cargo: {scenes[8]}"
    assert scenes[9][1] == "pair" and abs(scenes[9][0] - 80.853292) < 0.02, f"Opening drift at pair: {scenes[9]}"
    print("Verified exact v2 opening lock through cargo (00:00.00 - 01:20.85)!", flush=True)

    total_dur = build_score_and_mix(voice, clock)
    lc.build_all()

    master_name = "From-a-Kings-Tomb-to-Your-Kitchen-LongCut.mp4"
    preview_name = "Preview-LongCut.mp4"

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
        "-i", "mix.wav",
        "-i", "LongCut.srt",
        "-map", "0:v", "-map", "1:a", "-map", "2:s",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
        "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut)",
        "-metadata", "comment=Photography: Wikimedia Commons (CC BY-SA / CC BY / PD); Music: Healing & Lasting Hope by Kevin MacLeod (CC BY 4.0). See Credits.txt.",
        "-movflags", "+faststart",
        master_name,
    ]
    print(f"Encoding {master_name} ({round(total_dur * FPS)} frames @ {FPS} fps)...", flush=True)
    with subprocess.Popen(cmd, cwd=LONG_DIR, stdin=subprocess.PIPE) as enc:
        for frame in generate_frames(scenes, clock, total_dur):
            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
    assert enc.returncode == 0, f"ffmpeg failed with code {enc.returncode}"

    # Export 75-second preview cleanly from finished master
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", master_name, "-t", "75",
            "-map", "0:v", "-map", "0:a", "-map", "0:s",
            "-c", "copy", "-movflags", "+faststart",
            preview_name,
        ],
        cwd=LONG_DIR,
        check=True,
    )
    print(f"DONE! Rendered {master_name} and {preview_name} in {time.time() - t_start:.1f}s", flush=True)


if __name__ == "__main__":
    main()

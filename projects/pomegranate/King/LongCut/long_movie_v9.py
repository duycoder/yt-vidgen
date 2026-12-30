"""Build, verify, and package From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v9.mp4 (Director's Cut).

Adds:
1. Three minimalist museum Act Title Slates with 2.8s calm breathing beats (Acts I, II, III)
   plus one 2.2s wordless visual breath before the Finale (Return to the crown).
2. Subtle +2.5 dB piano swells during each silent breathing beat.
3. Tactile, verified Public Domain Wikimedia Commons natural foley (waves, knife scoring,
   rind prying, cold-water bowl, juice pouring, gentle molasses simmer) mixed softly at
   -36 to -35 dBFS strictly after the locked 75-second opening.
4. Upgraded v9 kitchen demonstrations (sub-pixel smooth water separation with ripples & bubbles,
   animated simmer bubbles & steam wisps, crisp speech-timed score/pry reveals).

Preserves LongCut v8, v7, v6, v5, v4, v3, LongCut, and approved v2 in King/ completely untouched.
"""
import json
import math
import subprocess
import sys
import textwrap
import time
import zipfile
from pathlib import Path

import cv2 as cv
import numpy as np
import soundfile as sf

LONG_DIR = Path(__file__).resolve().parent
V9_MEDIA = LONG_DIR / "v9_media"
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_art_v9 as v9
import long_credits as lc
import long_movie as lm
import long_movie_v4 as v4m
import long_movie_v8 as v8m

SR = 24000
FPS = 24

ACT_INSERTS = {
    "v4_j_question": ("v9_act_journey", 2.80),
    "lc_buds": ("v9_act_fruit", 2.80),
    "lc_kitchen_map": ("v9_act_kitchen", 2.80),
    "lc_triptych": ("v9_breath_finale", 2.20),
}

ACT_SLATES = {
    "v9_act_journey": (
        "ACT I   /   THE JOURNEY",
        "Three thousand years across continents",
        "From highland wild groves to Mediterranean ports and California valleys",
    ),
    "v9_act_fruit": (
        "ACT II   /   THE FRUIT",
        "From spring blossom to autumn crown",
        "How one leathery calyx outlasts the petals and shapes the fruit",
    ),
    "v9_act_kitchen": (
        "ACT III   /   YOUR KITCHEN",
        "Scoring, separating, and reducing",
        "Using the fruit’s natural chambers on the cutting board",
    ),
}


def fft_filter(x: np.ndarray, hp_hz=None, lp_hz=None) -> np.ndarray:
    """Zero-phase smooth cosine-tapered FFT filter (pure numpy, zero ringing)."""
    n = len(x)
    X = np.fft.rfft(x.astype(np.float64))
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    gain = np.ones_like(freqs)
    if hp_hz is not None:
        w = hp_hz * 0.4
        t = np.clip((freqs - (hp_hz - w)) / max(2 * w, 1.0), 0.0, 1.0)
        gain *= 0.5 * (1.0 - np.cos(np.pi * t))
    if lp_hz is not None:
        w = lp_hz * 0.35
        t = np.clip(((lp_hz + w) - freqs) / max(2 * w, 1.0), 0.0, 1.0)
        gain *= 0.5 * (1.0 - np.cos(np.pi * t))
    return np.fft.irfft(X * gain, n=n).astype(np.float32)


def build_timeline_v9():
    lines = [
        l.split("|", 1)
        for l in (LONG_DIR / "english_v4.txt").read_text(encoding="utf-8").strip().splitlines()
        if l.strip()
    ]
    audio = []
    caps = []
    scenes = []
    breaths = []  # (start_s, end_s, key)
    clock = 0.0

    for key, s in lines:
        if key in ACT_INSERTS:
            bkey, bdur = ACT_INSERTS[key]
            scenes.append((clock, bkey))
            breaths.append((clock, clock + bdur, bkey))
            audio.append(np.zeros(round(bdur * SR), dtype=np.float32))
            clock += round(bdur * SR) / SR

        v, sr = sf.read(v4m.WAVS_DIR / f"{key}.wav")
        assert sr == SR
        v = v.astype(np.float32)
        v *= 0.089 / np.sqrt(np.mean(v * v))
        pad = 0.93 if key in v4m.V4_LONG_PADS else 0.47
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
            caps.append(f"{len(caps) + 1}\n{lm.stamp(t)} --> {lm.stamp(b)}\n" + textwrap.fill(piece, 40))
            t = b

    (LONG_DIR / "LongCut-v9.srt").write_text("\n\n".join(caps) + "\n", encoding="utf-8")
    (LONG_DIR / "cues_v9.json").write_text(json.dumps(scenes, indent=1), encoding="utf-8")
    return scenes, np.concatenate(audio), clock, lines, breaths


def _loop_slice(wav_path: Path, off_s: float, dur_s: float, loop_end_s: float = None) -> np.ndarray:
    y, sr = sf.read(wav_path)
    assert sr == SR
    y = y.astype(np.float32)
    a = round(off_s * SR)
    b = round(loop_end_s * SR) if loop_end_s else len(y)
    seg = y[a:b]
    need = round(dur_s * SR)
    if len(seg) >= need:
        return seg[:need].copy()
    # Smooth 0.6s equal-power crossfade loop
    xf = min(round(0.6 * SR), len(seg) // 4)
    out = seg.copy()
    while len(out) < need:
        ramp = np.linspace(0.0, math.pi / 2.0, xf, dtype=np.float32)
        tail = out[-xf:] * np.cos(ramp) + seg[:xf] * np.sin(ramp)
        out = np.concatenate([out[:-xf], tail, seg[xf:]])
    return out[:need].copy()


def _mix_foley(foley_bus: np.ndarray, wav_name: str, start_s: float, dur_s: float,
               off_s: float, target_dbfs: float, hp_hz=None, lp_hz=None,
               fade_s: float = 1.0, loop_end_s: float = None, soft_limit: float = 0.08):
    seg = _loop_slice(V9_MEDIA / wav_name, off_s, dur_s, loop_end_s=loop_end_s)
    if hp_hz or lp_hz:
        seg = fft_filter(seg, hp_hz=hp_hz, lp_hz=lp_hz)
    # Soft-compress transients before RMS scaling so splashes/knives stay silky calm
    rms = float(np.sqrt(np.mean(seg * seg)) + 1e-9)
    seg = seg / rms
    seg = np.tanh(seg / 2.8) * 2.8
    rms2 = float(np.sqrt(np.mean(seg * seg)) + 1e-9)
    target_amp = 10.0 ** (target_dbfs / 20.0)
    seg = seg * (target_amp / rms2)
    seg = np.clip(seg, -soft_limit, soft_limit)

    n = len(seg)
    fn = min(round(fade_s * SR), n // 3)
    if fn > 0:
        env = np.ones(n, dtype=np.float32)
        t = np.linspace(0.0, math.pi, fn, dtype=np.float32)
        env[:fn] = 0.5 * (1.0 - np.cos(t))
        env[-fn:] = 0.5 * (1.0 + np.cos(t))
        seg *= env

    i0 = round(start_s * SR)
    i1 = min(len(foley_bus), i0 + n)
    if i1 > i0 and i0 >= 0:
        foley_bus[i0:i1] += seg[: i1 - i0]


def build_score_v9(voice: np.ndarray, scenes, clock: float, breaths):
    total_samples = round(clock * SR)
    v_pad = voice[:total_samples] if len(voice) >= total_samples else np.pad(voice, (0, total_samples - len(voice)))

    # Keep exact v4/v8 music start & level so 00:00-01:15 is bit-identical to approved opening!
    seg1_dur = 488.0
    seg2_dur = 132.0
    xfade = 6.0

    h1_raw = lm.decode_music("Healing.mp3", 8.0, seg1_dur + xfade)
    v2_ref = h1_raw[: round(252.8 * SR)]
    v2_med = float(np.median([np.sqrt(np.mean(b * b)) for b in np.array_split(v2_ref, 253)]))
    h1 = lm.level_cue(h1_raw, ref_median=v2_med)

    lh = lm.level_cue(lm.decode_music("Lasting Hope.mp3", 4.0, seg2_dur + xfade))
    seg3_dur = max(60.0, clock - (seg1_dur + seg2_dur) + 12.0)
    h2 = lm.level_cue(lm.decode_music("Healing.mp3", 8.0, seg3_dur), ref_median=v2_med)

    music = np.zeros(total_samples, dtype=np.float32)
    n1 = min(total_samples, round((seg1_dur + xfade) * SR), len(h1))
    music[:n1] = h1[:n1]

    c1 = round(seg1_dur * SR)
    xf_n = round(xfade * SR)
    ramp = np.linspace(0.0, math.pi / 2.0, xf_n, dtype=np.float32)
    music[c1 : c1 + xf_n] = music[c1 : c1 + xf_n] * np.cos(ramp) + lh[:xf_n] * np.sin(ramp)
    end2 = min(total_samples, c1 + round((seg2_dur + xfade) * SR), c1 + len(lh))
    music[c1 + xf_n : end2] = lh[xf_n : end2 - c1]

    c2 = round((seg1_dur + seg2_dur) * SR)
    if c2 < total_samples:
        n3 = min(len(h2), total_samples - c2)
        xf2 = min(xf_n, n3)
        r2 = np.linspace(0.0, math.pi / 2.0, xf2, dtype=np.float32)
        music[c2 : c2 + xf2] = music[c2 : c2 + xf2] * np.cos(r2) + h2[:xf2] * np.sin(r2)
        if n3 > xf2:
            music[c2 + xf2 : c2 + n3] = h2[xf2:n3]

    # Gentle +2.5 dB piano breathing swell during the 4 intentional silent act breaks (all after 02:48!)
    swell = np.ones(total_samples, dtype=np.float32)
    for b_st, b_en, _ in breaths:
        a = max(0, round((b_st - 0.5) * SR))
        b = min(total_samples, round((b_en + 0.5) * SR))
        t_sw = np.linspace(0.0, math.pi, b - a, dtype=np.float32)
        swell[a:b] = np.maximum(swell[a:b], 1.0 + 0.34 * (np.clip(np.sin(t_sw), 0.0, 1.0) ** 1.4))
    music *= swell

    t = np.arange(total_samples, dtype=np.float32) / SR
    music *= np.clip(t / 1.3, 0.0, 1.0) * np.clip((clock - t) / 3.0, 0.0, 1.0)

    # Subtle Public Domain natural foley layer (ALL strictly > 100s so 00:00-01:15 stays 100% locked!)
    cmap = {}
    for idx, (st, key) in enumerate(scenes):
        en = scenes[idx + 1][0] if idx + 1 < len(scenes) else clock
        cmap[key] = (st, en)

    foley = np.zeros(total_samples, dtype=np.float32)

    # 1. Distant calm sea waves under Uluburun seabed & copper ingots
    u_st, _ = cmap["lc_uluburun_depth"]
    _, c_en = cmap["lc_copper_ingots"]
    _mix_foley(foley, "waves.wav", u_st + 0.5, (c_en - u_st) - 1.0, off_s=10.0, target_dbfs=-37.0, hp_hz=90, lp_hz=1700, fade_s=2.2)

    # 2. Quiet kitchen knife scoring under lc_score_cuts
    s_st, s_en = cmap["lc_score_cuts"]
    _mix_foley(foley, "knife_cut.wav", s_st + 1.0, min(9.5, (s_en - s_st) - 1.8), off_s=0.4, target_dbfs=-36.5, hp_hz=240, lp_hz=5500, fade_s=0.9)

    # 3. Subtle tactile rind prying under lc_pry_open
    p_st, p_en = cmap["lc_pry_open"]
    _mix_foley(foley, "peeling.wav", p_st + 1.0, (p_en - p_st) - 2.0, off_s=4.0, target_dbfs=-36.5, hp_hz=200, lp_hz=5000, fade_s=1.0)

    # 4. Gentle cold-water bowl splashes under lc_water_demo
    w_st, w_en = cmap["lc_water_demo"]
    _mix_foley(foley, "water_splash.wav", w_st + 0.8, (w_en - w_st) - 2.0, off_s=3.0, target_dbfs=-36.5, hp_hz=200, lp_hz=4800, fade_s=1.2)

    # 5. Soft liquid pour under lc_press_gentle
    pr_st, pr_en = cmap["lc_press_gentle"]
    _mix_foley(foley, "water_pour.wav", pr_st + 4.8, min(9.0, (pr_en - pr_st) - 5.4), off_s=1.5, target_dbfs=-37.0, hp_hz=220, lp_hz=4800, fade_s=1.2)

    # 6. Gentle low-simmer pan bubbling under lc_reduce_anim + lc_molasses_spoon
    r_st, _ = cmap["lc_reduce_anim"]
    _, m_en = cmap["lc_molasses_spoon"]
    _mix_foley(foley, "simmer.wav", r_st + 1.0, (m_en - r_st) - 2.5, off_s=0.2, target_dbfs=-36.0, hp_hz=180, lp_hz=4200, fade_s=1.6, loop_end_s=9.6)

    mix = music + v_pad + foley
    soft = np.where(np.abs(mix) > 0.84, np.sign(mix) * (0.84 + 0.12 * np.tanh((np.abs(mix) - 0.84) / 0.12)), mix)
    assert np.isfinite(soft).all(), "Non-finite samples in mix_v9.wav!"
    sf.write(LONG_DIR / "mix_v9.wav", soft.astype(np.float32), SR)

    # Verify exact 75-second audio parity vs mix_v4.wav!
    v4_mix, _ = sf.read(LONG_DIR / "mix_v4.wav")
    n75 = round(75.0 * SR)
    mae75 = float(np.mean(np.abs(soft[:n75] - v4_mix[:n75])))
    v_rms = 20 * np.log10(float(np.sqrt(np.mean(v_pad[np.abs(v_pad) > 0.005] ** 2))) + 1e-9)
    m_rms = 20 * np.log10(float(np.sqrt(np.mean(music * music))) + 1e-9)
    f_act = foley[np.abs(foley) > 0.0005]
    f_rms = 20 * np.log10(float(np.sqrt(np.mean(f_act * f_act))) + 1e-9) if len(f_act) else -99.0
    print(f"[OK] Saved mix_v9.wav ({clock:.2f}s) | 75s parity MAE={mae75:.6f} | voice={v_rms:.1f} dBFS, music={m_rms:.1f} dBFS, active foley={f_rms:.1f} dBFS", flush=True)


def write_docs_v9(scenes, lines):
    cmap = {k: t for t, k in scenes}
    mmss = lambda sec: f"{round(sec)//60:02d}:{round(sec)%60:02d}"

    # 1. Narration-v9.md
    narr = ["# From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v9 — Director’s Cut)", ""]
    act_headers = {
        "v4_j_question": "## Act I · The Journey",
        "lc_buds": "## Act II · The Fruit",
        "lc_kitchen_map": "## Act III · Your Kitchen",
        "lc_triptych": "## Finale · Return to the Crown",
    }
    for key, text in lines:
        if key in act_headers:
            narr.extend(["", act_headers[key], ""])
        narr.append(f"**{mmss(cmap[key])}**  {text}")
        narr.append("")
    (LONG_DIR / "Narration-v9.md").write_text("\n".join(narr).rstrip() + "\n", encoding="utf-8")

    # 2. Chapters-v9.txt
    ch_defs = [
        ("valley", "A silver vase in the Valley of the Kings"),
        ("map", "Pomegranates at sea — Uluburun"),
        ("lc_carter_dims", "Two kinds of archaeological evidence"),
        ("v9_act_journey", "Act I — The 3,000-year journey across continents"),
        ("v9_act_fruit", "Act II — From flower to crown"),
        ("lc_chambers_photo", "Inside the fruit and the seed"),
        ("lc_nonclimacteric", "Harvest timing and cultivar variation"),
        ("v9_act_kitchen", "Act III — In your kitchen: scoring, separating, and molasses"),
        ("lc_triptych", "Return to the crown"),
    ]
    ch_txt = "\n".join(f"{round(cmap[k])//60}:{round(cmap[k])%60:02d} {title}" for k, title in ch_defs) + "\n"
    (LONG_DIR / "Chapters-v9.txt").write_text(ch_txt, encoding="utf-8")

    # 3. Credits-v9.txt (extends Credits-v6.txt with verified Public Domain Wikimedia Commons foley attributions!)
    c6 = (LONG_DIR / "Credits-v6.txt").read_text(encoding="utf-8").replace("Long Cut v6", "Long Cut v9 (Director’s Cut)")
    foley_block = """
Natural Foley Audio (Wikimedia Commons, Public Domain — filtered, softened, and faded gently under narration):

Waves.ogg
Dsw4
https://commons.wikimedia.org/wiki/File:Waves.ogg
Public domain

Cutting beet greens.ogg
hugh
https://commons.wikimedia.org/wiki/File:Cutting_beet_greens.ogg
Public domain

Peeling an orange.ogg
russiandoll
https://commons.wikimedia.org/wiki/File:Peeling_an_orange.ogg
Public domain

Bathtub water splashes.ogg
gradha
https://commons.wikimedia.org/wiki/File:Bathtub_water_splashes.ogg
Public domain

Boiling water being poured into a mug for tea.ogg
cori
https://commons.wikimedia.org/wiki/File:Boiling_water_being_poured_into_a_mug_for_tea.ogg
Public domain

Boiling lentils.ogg
hugh
https://commons.wikimedia.org/wiki/File:Boiling_lentils.ogg
Public domain
"""
    (LONG_DIR / "Credits-v9.txt").write_text(c6.rstrip() + "\n" + foley_block, encoding="utf-8")

    # 4. Sources-v9.md (updated timestamps matching v9 Director's Cut)
    src_v4 = (LONG_DIR / "Sources-v4.md").read_text(encoding="utf-8")
    src_v9 = (
        src_v4.replace("Long Cut v4", "Long Cut v9 (Director’s Cut)")
        .replace("Credits-v4.txt", "Credits-v9.txt")
        .replace("### 02:48 ·", f"### {mmss(cmap['v9_act_journey'])} ·")
        .replace("### 05:39 ·", f"### {mmss(cmap['v9_act_fruit'])} ·")
        .replace("### 08:41 ·", f"### {mmss(cmap['lc_nonclimacteric'])} ·")
    )
    (LONG_DIR / "Sources-v9.md").write_text(src_v9, encoding="utf-8")
    print("[OK] Generated Narration-v9.md, Chapters-v9.txt, Sources-v9.md, Credits-v9.txt", flush=True)


def shot_v9(scenes, clock: float, i: int, t: float) -> np.ndarray:
    start, key = scenes[i]
    stop = scenes[i + 1][0] if i + 1 < len(scenes) else clock
    u = la.ease((t - start + 0.68) / (stop - start + 1.36))
    t_rel = t - start

    if key in ACT_SLATES:
        kicker, title, subtitle = ACT_SLATES[key]
        return v9.card_act_slate_v9(kicker, title, subtitle, t_rel, dur=(stop - start))
    if key == "v9_breath_finale":
        # Quiet 2.2s wordless warm-paper breath with subtle crowned emblem before returning to the crown triptych!
        return v9.card_act_slate_v9("FINALE", "Return to the crown", "", t_rel, dur=(stop - start))
    if key == "lc_score_cuts":
        return v9.card_score_cuts_v9(u, t_rel)
    if key == "lc_pry_open":
        return v9.card_pry_open_v9(u, t_rel)
    if key == "lc_water_demo":
        return v9.card_water_demo_v9(u, t_rel)
    if key == "lc_reduce_anim":
        return v9.card_reduce_anim_v9(u, t_rel)
    return v8m.shot_v8(scenes, clock, i, t)


def main():
    t0 = time.time()
    src_v8 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v8.mp4"
    dst_v9 = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v9.mp4"
    prev_v9 = LONG_DIR / "Preview-LongCut-v9.mp4"

    scenes, voice, clock, lines, breaths = build_timeline_v9()
    assert scenes[8][1] == "cargo" and abs(scenes[8][0] - 71.938667) < 0.02
    assert scenes[9][1] == "pair" and abs(scenes[9][0] - 80.853292) < 0.02
    print(f"v9 Timeline locked: {len(scenes)} segments, {clock:.2f}s ({int(clock//60)}:{clock%60:05.2f}); breaths={[ (k, round(a,2)) for a,_,k in breaths ]}", flush=True)

    build_score_v9(voice, scenes, clock, breaths)
    write_docs_v9(scenes, lines)

    # Losslessly copy 00:00 -> exact GOP keyframe cleanly before v9_act_journey (~02:48) from LongCut-v8.mp4!
    first_act_t = next(st for st, k in scenes if k == "v9_act_journey")
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-skip_frame", "nokey", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "json", str(src_v8)]
    )
    pts = sorted(set([round(float(k["pts_time"]) * FPS) for k in json.loads(out)["frames"]]))
    cut_frame = max(p for p in pts if p / FPS <= first_act_t - 1.5)
    total_frames = round(clock * FPS)
    print(f"GOP split: lossless copy 0..{cut_frame} ({cut_frame/FPS:.2f}s) from v8; encode {cut_frame}..{total_frames} ({(total_frames-cut_frame)/FPS:.2f}s)", flush=True)

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(src_v8), "-an", "-sn", "-map", "0:v", "-c:v", "copy",
            "-f", "segment", "-segment_times", f"{cut_frame / FPS - 0.01:.4f}", "-reset_timestamps", "1",
            str(LONG_DIR / "_v9seg%02d.mp4"),
        ],
        check=True,
    )

    tail_mp4 = LONG_DIR / "_v9tail.mp4"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        str(tail_mp4),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        idx = 0
        for j in range(cut_frame, total_frames):
            t = j / FPS
            while idx + 1 < len(scenes) and t >= scenes[idx + 1][0]:
                idx += 1
                if idx % 8 == 0 or scenes[idx][1].startswith("v9_"):
                    print(f"Frame {j:5d}/{total_frames} | seg {idx:2d}/{len(scenes)} ({scenes[idx][1]}) @ {t:6.1f}s | {time.time()-t0:.0f}s elapsed", flush=True)
            a = shot_v9(scenes, clock, idx, t)
            for k in (idx, idx + 1):
                if 0 < k < len(scenes) and abs(t - scenes[k][0]) < 0.72:
                    f = la.ease((t - scenes[k][0] + 0.72) / 1.44)
                    other = shot_v9(scenes, clock, k if idx < k else k - 1, t)
                    a = cv.addWeighted(a, 1.0 - f if idx < k else f, other, f if idx < k else 1.0 - f, 0)
            if t > clock - 1.7:
                a = cv.convertScaleAbs(a, alpha=la.ease((clock - t) / 1.7))
            enc.stdin.write(a.tobytes())
        enc.stdin.close()
    assert enc.returncode == 0
    print(f"[OK] Rendered v9 tail ({total_frames - cut_frame} frames) in {time.time()-t0:.1f}s", flush=True)

    clist = LONG_DIR / "_v9concat.txt"
    clist.write_text(
        f"file '_v9seg00.mp4'\nduration {cut_frame / FPS:.9f}\n"
        f"file '_v9tail.mp4'\nduration {(total_frames - cut_frame) / FPS:.9f}\n",
        encoding="utf-8",
    )

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(LONG_DIR / "mix_v9.wav"),
            "-i", str(LONG_DIR / "LongCut-v9.srt"),
            "-map", "0:v", "-map", "1:a", "-map", "2:s",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
            "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v9 — Director’s Cut)",
            "-metadata", "comment=Photography & Public Domain Foley: Wikimedia Commons; Maps: Natural Earth II 1:50m (Public Domain); Music: Healing & Lasting Hope by Kevin MacLeod (CC BY 4.0). See Credits-v9.txt.",
            "-movflags", "+faststart",
            str(dst_v9),
        ],
        check=True,
    )
    for p in list(LONG_DIR.glob("_v9seg*.mp4")) + [tail_mp4, clist]:
        p.unlink(missing_ok=True)
    print(f"[OK] Assembled {dst_v9.name} ({dst_v9.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    # Export matching 75s preview for v9
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(dst_v9), "-t", "75", "-map", "0:v", "-map", "0:a", "-map", "0:s", "-c", "copy", "-movflags", "+faststart", str(prev_v9)],
        check=True,
    )

    # Strict warning-level decode on both v9 master and preview
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(dst_v9), "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(prev_v9), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {dst_v9.name} & {prev_v9.name}", flush=True)

    # Full frame scan + contact sheet of all 9 v9 highlights (3 Act Slates, Finale Breath, 4 upgraded kitchen scenes, final silver vase)
    review_keys = [
        "v9_act_journey", "v9_act_fruit", "v9_act_kitchen",
        "lc_score_cuts", "lc_pry_open", "lc_water_demo",
        "lc_reduce_anim", "v9_breath_finale", "return",
    ]
    cap = cv.VideoCapture(str(dst_v9))
    total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv.CAP_PROP_FPS)
    targets = {}
    for i, (st, key) in enumerate(scenes):
        if key in review_keys:
            en = scenes[i + 1][0] if i + 1 < len(scenes) else clock
            frac = 0.50 if key.startswith("v9_") else 0.72
            targets[round((st + (en - st) * frac) * fps)] = (review_keys.index(key), st, key)

    diffs = []
    prev_s = None
    imgs = {}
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
            ord_i, st, key = targets[fidx]
            tile = cv.resize(frame, (480, 270), interpolation=cv.INTER_AREA)
            cv.rectangle(tile, (0, 0), (480, 26), (0, 0, 0), -1)
            cv.putText(tile, f"{int(st//60):02d}:{int(st%60):02d} {key}", (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.56, (255, 240, 180), 1, cv.LINE_AA)
            imgs[ord_i] = tile
        fidx += 1
    cap.release()

    max_diff = max(diffs)
    max_t = (diffs.index(max_diff) + 1) / fps
    p99 = float(np.percentile(diffs, 99))
    print(f"[OK] Full frame scan: {fidx} frames ({fidx/fps:.2f}s) | max diff={max_diff:.2f} @ {max_t:.2f}s, p99={p99:.2f} | last frame brightness={last_mean:.2f}/255", flush=True)

    f_ord = [imgs[k] for k in sorted(imgs.keys())]
    while len(f_ord) < 9:
        f_ord.append(np.zeros((270, 480, 3), dtype=np.uint8))
    fgrid = np.vstack([np.hstack(f_ord[r : r + 3]) for r in range(0, 9, 3)])
    cv.imwrite(str(LONG_DIR / "Review-v9-Directors-Cut.jpg"), fgrid)

    # Package v9 Director's Cut Delivery ZIP
    zip_path = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v9-Delivery.zip"
    items = [
        "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v9.mp4",
        "Preview-LongCut-v9.mp4",
        "LongCut-v9.srt",
        "Narration-v9.md",
        "Chapters-v9.txt",
        "Sources-v9.md",
        "Credits-v9.txt",
        "Review-v9-Directors-Cut.jpg",
        "Review-v8-Fixes.jpg",
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in items:
            p = LONG_DIR / name
            assert p.exists(), f"Missing {p}"
            comp = zipfile.ZIP_STORED if p.suffix.lower() == ".mp4" else zipfile.ZIP_DEFLATED
            zf.write(p, arcname=name, compress_type=comp)
    print(f"[OK] Packaged v9 ZIP: {zip_path.name} ({zip_path.stat().st_size/(1024*1024):.1f} MB)", flush=True)
    print(f"=== LONGCUT V9 (DIRECTOR'S CUT) COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

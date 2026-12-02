"""
sfx_engine.py - Procedural subtle documentary foley, ambient audio beds, and
loudness-matched voice-ducked audio mixing.

Creates a reusable stereo 48kHz SFX library inside data/mango-upgrade/sfx/:
  - knife_slice.wav     (crisp knife slicing juicy ripe mango + soft board tap)
  - ocean_waves.wav     (rolling stereo ocean surf + gentle sea breeze)
  - market_chatter.wav  (warm distant bustling fruit market ambience)
  - card_tick.wav       (subtle warm tactile pop for on-screen text cards)
  - check_chime.wav     (gentle harmonic chime for checklist checkmarks)
  - route_whoosh.wav    (soft parchment/breeze swell for animated map arcs)
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000


def _fft_bandpass(x: np.ndarray, lo_hz: float, hi_hz: float, sr: int = SR) -> np.ndarray:
    """Zero-phase smooth cosine-tapered FFT bandpass filter (no scipy required)."""
    n = len(x)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    spec = np.fft.rfft(x)
    mask = np.ones_like(freqs)
    if lo_hz > 0:
        w = max(20.0, lo_hz * 0.35)
        mask *= np.clip((freqs - (lo_hz - w)) / (2.0 * w), 0.0, 1.0)
    if hi_hz < sr / 2:
        w = max(40.0, hi_hz * 0.25)
        mask *= np.clip(((hi_hz + w) - freqs) / (2.0 * w), 0.0, 1.0)
    mask = 0.5 - 0.5 * np.cos(np.pi * mask)
    return np.fft.irfft(spec * mask, n=n).astype(np.float32)


def _colored_noise(n: int, beta: float, rng: np.random.Generator) -> np.ndarray:
    """1/f^beta noise (beta=1 pink, beta=2 brown) normalized to unit std."""
    white = rng.standard_normal(n).astype(np.float32)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    freqs[0] = 1.0
    spec = np.fft.rfft(white) / (freqs ** (beta / 2.0))
    spec[0] = 0.0
    out = np.fft.irfft(spec, n=n).astype(np.float32)
    out /= (np.std(out) + 1e-8)
    return out


def _normalize(stereo: np.ndarray, peak: float = 0.85) -> np.ndarray:
    mx = float(np.max(np.abs(stereo))) + 1e-8
    return (stereo * (peak / mx)).astype(np.float32)


def synth_knife_slice(dest: Path) -> Path:
    """Crisp kitchen knife slicing through ripe juicy mango flesh onto a wooden board (1.4s stereo)."""
    rng = np.random.default_rng(101)
    dur = 1.4
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)

    # 1) Initial crisp skin entry (0.04 - 0.14s)
    env_entry = np.exp(-((t - 0.07) / 0.025) ** 2) * (t >= 0.03)
    entry = _fft_bandpass(rng.standard_normal(n).astype(np.float32), 2200, 7500) * env_entry * 0.45

    # 2) Juicy flesh slice glide (0.08 - 0.52s): wet mid-high friction + tiny liquid micro-bursts
    env_slice = np.clip((t - 0.06) / 0.05, 0, 1) * np.exp(-np.maximum(0.0, t - 0.14) / 0.14)
    wet_lo = _fft_bandpass(_colored_noise(n, 0.8, rng), 700, 2400)
    wet_hi = _fft_bandpass(rng.standard_normal(n).astype(np.float32), 2800, 6200)
    # Subtle micro-squelch amplitude modulation
    mod = 0.65 + 0.35 * np.sin(2 * np.pi * 24.0 * t + 0.6 * np.sin(2 * np.pi * 6.0 * t))
    flesh = (wet_lo * 0.55 + wet_hi * 0.35) * env_slice * mod

    # 3) Very delicate steel blade shimmer
    shimmer = np.sin(2 * np.pi * (4100 - 900 * t) * t) * env_slice * 0.025

    # 4) Soft wooden cutting board touch at end of slice (0.44s)
    dt_tap = np.maximum(0.0, t - 0.44)
    tap_on = (t >= 0.44).astype(np.float32)
    wood = (
        np.sin(2 * np.pi * 165.0 * dt_tap) * np.exp(-dt_tap / 0.032) * 0.45
        + np.sin(2 * np.pi * 345.0 * dt_tap) * np.exp(-dt_tap / 0.018) * 0.25
        + _fft_bandpass(rng.standard_normal(n).astype(np.float32), 300, 1400) * np.exp(-dt_tap / 0.014) * 0.35
    ) * tap_on

    mono = entry + flesh + shimmer + wood
    # Gentle stereo width (knife slightly off-center + room decorrelation)
    diff = _fft_bandpass(rng.standard_normal(n).astype(np.float32), 1200, 5000) * env_slice * 0.12
    st = np.stack([mono + diff, mono - diff * 0.8], axis=1)
    # Soft fade out
    fade = np.clip((dur - t) / 0.25, 0, 1)[:, None]
    sf.write(dest, _normalize(st * fade, 0.82), SR)
    return dest


def synth_ocean_waves(dest: Path, dur: float = 14.0) -> Path:
    """Natural rolling ocean waves & sailing breeze (stereo 48kHz, warm & soothing)."""
    rng = np.random.default_rng(202)
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)

    out = np.zeros((n, 2), dtype=np.float32)
    for ch, phase in ((0, 0.0), (1, 0.85)):
        # Deep rolling water bed (brown noise 65-320 Hz)
        deep = _fft_bandpass(_colored_noise(n, 2.0, rng), 55, 320)
        # Surf foam hiss (pink noise 380-2800 Hz)
        surf = _fft_bandpass(_colored_noise(n, 1.0, rng), 380, 2800)
        # Airy sea breeze (900-4200 Hz, very soft)
        breeze = _fft_bandpass(_colored_noise(n, 1.2, rng), 900, 4200)

        # Overlapping slow wave swells (periods ~4.6s and ~7.3s)
        w1 = 0.5 + 0.5 * np.sin(2 * np.pi * (t / 4.6) + phase)
        w2 = 0.5 + 0.5 * np.sin(2 * np.pi * (t / 7.3) + phase * 1.4 + 1.1)
        swell = (0.35 + 0.65 * (0.6 * (w1 ** 1.7) + 0.4 * (w2 ** 1.5)))
        foam = (0.12 + 0.88 * (w1 ** 2.8)) * (0.55 + 0.45 * w2)
        wind = 0.55 + 0.45 * np.sin(2 * np.pi * (t / 9.5) + phase * 0.5)

        out[:, ch] = deep * swell * 0.68 + surf * foam * 0.42 + breeze * wind * 0.09

    # Smooth edge fades
    fade = np.minimum(np.clip(t / 0.8, 0, 1), np.clip((dur - t) / 0.8, 0, 1))[:, None]
    sf.write(dest, _normalize(out * fade, 0.78), SR)
    return dest


def synth_market_chatter(dest: Path, dur: float = 14.0) -> Path:
    """Warm, distant bustling open-air fruit market murmur (multiband formant babble, never harsh)."""
    rng = np.random.default_rng(303)
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)

    out = np.zeros((n, 2), dtype=np.float32)
    # 1) Warm outdoor air & distant street floor
    floor_l = _fft_bandpass(_colored_noise(n, 1.5, rng), 90, 900) * 0.14
    floor_r = _fft_bandpass(_colored_noise(n, 1.5, rng), 90, 900) * 0.14
    out[:, 0] += floor_l
    out[:, 1] += floor_r

    # 2) 18 simulated distant conversational voices across the stereo field
    # Each voice is a syllable-modulated combination of realistic vocal formants (F1/F2/F3)
    for v in range(18):
        pan = float(rng.uniform(0.12, 0.88))
        # Fundamental pitch & formants (mix of male/female ranges)
        f0 = float(rng.uniform(115.0, 245.0))
        f1 = float(rng.uniform(340.0, 720.0))
        f2 = float(rng.uniform(1050.0, 2150.0))
        # Syllable cadence (2.4 - 4.8 Hz) + conversational phrase bursts (0.25 - 0.55 Hz)
        syl_rate = float(rng.uniform(2.4, 4.8))
        phr_rate = float(rng.uniform(0.22, 0.55))
        p1, p2 = float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28))
        env_phr = np.clip(np.sin(2 * np.pi * phr_rate * t + p1) * 1.4 + 0.15, 0.0, 1.0) ** 1.4
        env_syl = (0.35 + 0.65 * np.clip(np.sin(2 * np.pi * syl_rate * t + p2), 0.0, 1.0))
        env = env_phr * env_syl

        # Vocal glottal + formant-filtered texture
        buzz = _fft_bandpass(_colored_noise(n, 0.6, rng), f1 * 0.72, f1 * 1.32) * 0.65
        buzz += _fft_bandpass(_colored_noise(n, 0.4, rng), f2 * 0.78, f2 * 1.24) * 0.35
        # Subtle tonal hum at f0 (muffled by distance)
        fm = f0 * (1.0 + 0.06 * np.sin(2 * np.pi * (syl_rate * 0.45) * t + p2))
        hum = np.sin(2 * np.pi * np.cumsum(fm) / SR).astype(np.float32) * 0.14
        voice = (buzz + hum) * env * float(rng.uniform(0.06, 0.14))
        out[:, 0] += voice * math.cos(pan * math.pi / 2)
        out[:, 1] += voice * math.sin(pan * math.pi / 2)

    # 3) Subtle occasional market rustle / basket / scale clink textures (very light)
    for k in range(10):
        pos = int(rng.uniform(0.6, dur - 1.0) * SR)
        ln = int(0.18 * SR)
        tt = np.linspace(0, 0.18, ln, dtype=np.float32)
        rustle = _fft_bandpass(rng.standard_normal(ln).astype(np.float32), 1400, 3600) * np.exp(-tt / 0.045) * 0.06
        p = float(rng.uniform(0.15, 0.85))
        out[pos:pos + ln, 0] += rustle * (1 - p)
        out[pos:pos + ln, 1] += rustle * p

    # Warm open-air rolloff above 2.6 kHz so narrator voice stays crystal clear on top
    out[:, 0] = _fft_bandpass(out[:, 0], 85, 2600)
    out[:, 1] = _fft_bandpass(out[:, 1], 85, 2600)
    fade = np.minimum(np.clip(t / 0.8, 0, 1), np.clip((dur - t) / 0.8, 0, 1))[:, None]
    sf.write(dest, _normalize(out * fade, 0.72), SR)
    return dest


def synth_card_tick(dest: Path, freq: float = 520.0) -> Path:
    """Ultra-clean warm wooden/editorial pop for text card appearances (0.22s stereo)."""
    dur = 0.22
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    # Soft damped marimba-like pop with slight upward warmth
    f_inst = freq * (1.0 + 0.18 * np.exp(-t / 0.012))
    ph = 2 * np.pi * np.cumsum(f_inst) / SR
    body = np.sin(ph) * np.exp(-t / 0.028) + 0.28 * np.sin(ph * 2.0) * np.exp(-t / 0.012)
    env = np.clip(t / 0.003, 0, 1)
    sig = (body * env).astype(np.float32)
    st = np.stack([sig, sig], axis=1)
    sf.write(dest, _normalize(st, 0.65), SR)
    return dest


def synth_check_chime(dest: Path, pitch_mult: float = 1.0) -> Path:
    """Warm, subtle documentary checkmark chime (0.32s stereo)."""
    dur = 0.32
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    f1 = 587.33 * pitch_mult  # D5
    f2 = 880.00 * pitch_mult  # A5 (perfect fifth, subtle)
    sig = (
        np.sin(2 * np.pi * f1 * t) * np.exp(-t / 0.065) * 0.75
        + np.sin(2 * np.pi * f2 * t) * np.exp(-t / 0.045) * 0.30
    )
    env = np.clip(t / 0.004, 0, 1) * np.clip((dur - t) / 0.04, 0, 1)
    s = (sig * env).astype(np.float32)
    sf.write(dest, _normalize(np.stack([s, s], axis=1), 0.65), SR)
    return dest


def synth_route_whoosh(dest: Path) -> Path:
    """Soft parchment / sea-air sweep for animated map route transitions (0.9s stereo)."""
    rng = np.random.default_rng(404)
    dur = 0.95
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * t / dur) ** 2.2
    w_l = _fft_bandpass(_colored_noise(n, 1.3, rng), 240, 1600) * env
    w_r = _fft_bandpass(_colored_noise(n, 1.3, rng), 260, 1700) * env
    # Slight stereo left->right sweep
    pan = np.linspace(0.35, 0.65, n, dtype=np.float32)
    st = np.stack([w_l * (1 - pan) * 1.4, w_r * pan * 1.4], axis=1)
    sf.write(dest, _normalize(st, 0.60), SR)
    return dest


def ensure_sfx_pack(sfx_dir: Path) -> dict[str, Path]:
    """Generate the built-in documentary SFX pack if missing and return {name: Path}."""
    sfx_dir.mkdir(parents=True, exist_ok=True)
    builders = {
        "knife_slice": lambda p: synth_knife_slice(p),
        "ocean_waves": lambda p: synth_ocean_waves(p, 14.0),
        "market_chatter": lambda p: synth_market_chatter(p, 14.0),
        "card_tick": lambda p: synth_card_tick(p, 520.0),
        "card_tick_2": lambda p: synth_card_tick(p, 560.0),
        "card_tick_3": lambda p: synth_card_tick(p, 600.0),
        "check_1": lambda p: synth_check_chime(p, 1.00),
        "check_2": lambda p: synth_check_chime(p, 1.08),
        "check_3": lambda p: synth_check_chime(p, 1.18),
        "route_whoosh": lambda p: synth_route_whoosh(p),
    }
    out = {}
    for name, fn in builders.items():
        p = sfx_dir / f"{name}.wav"
        if not p.exists():
            fn(p)
        out[name] = p
    return out


def mix_sfx_and_music(voice_video: Path, music_tracks: list[Path], sfx_cues: list[dict],
                      out_video: Path, music_db: float = -18.0, work_dir: Path | None = None):
    """
    Mix narration + loudness-matched background music bed + timed SFX/ambient cues into out_video.
    - Video stream is copied untouched (-c:v copy).
    - Voice track drives sidechain ducking on BOTH music AND ambient SFX beds (cues with duck=True),
      while crisp foley/UI cues (duck=False) play cleanly at their calibrated dB below voice.

    Each cue in sfx_cues:
      {"path": Path, "at": float_sec, "dur": float_sec_or_None, "db": float_below_voice,
       "fade_in": float, "fade_out": float, "duck": bool}
    """
    import sys
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import vidgen

    work_dir = work_dir or out_video.parent
    work_dir.mkdir(parents=True, exist_ok=True)
    D = vidgen.duration(voice_video)
    voice_db = vidgen.mean_db(voice_video)

    # 1) Build continuous crossfaded music bed matching original mango render
    music_bed_path = work_dir / "_music_bed.flac"
    gains = [vidgen.music_gain(voice_video, t, music_db) for t in music_tracks]
    vidgen.music_bed(music_tracks, gains, D, music_bed_path)

    # 2) Build two synchronized stereo SFX beds (ambient_ducked & foley_direct) in float32 numpy -> flac!
    # Doing sample-accurate placement in numpy avoids giant 40-input ffmpeg filter graphs and is instantaneous!
    total_n = int(math.ceil((D + 0.5) * SR))
    bed_amb = np.zeros((total_n, 2), dtype=np.float32)
    bed_fol = np.zeros((total_n, 2), dtype=np.float32)

    for cue in sfx_cues:
        p = Path(cue["path"])
        if not p.exists():
            continue
        data, sr_in = sf.read(p, dtype="float32", always_2d=True)
        if sr_in != SR:
            # Resample via linear interp if needed
            new_len = int(round(len(data) * SR / sr_in))
            idx = np.linspace(0, len(data) - 1, new_len)
            data = np.column_stack([np.interp(idx, np.arange(len(data)), data[:, c]) for c in range(data.shape[1])]).astype(np.float32)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        elif data.shape[1] > 2:
            data = data[:, :2]

        # Match cue RMS loudness to (voice_db + cue["db"]) so levels are predictable regardless of raw file gain
        rms = float(np.sqrt(np.mean(data ** 2) + 1e-12))
        cue_mean_db = 20.0 * math.log10(rms)
        target_db = voice_db + float(cue.get("db", -20.0))
        gain_lin = 10.0 ** ((target_db - cue_mean_db) / 20.0)
        clip = data * gain_lin

        # Optional loop/trim to requested duration
        want_dur = cue.get("dur")
        if want_dur is not None:
            want_n = max(1, int(round(float(want_dur) * SR)))
            if len(clip) < want_n:
                reps = int(math.ceil(want_n / len(clip)))
                clip = np.tile(clip, (reps, 1))[:want_n]
            else:
                clip = clip[:want_n]

        # Smooth fade-in and fade-out
        fi = min(int(round(float(cue.get("fade_in", 0.25)) * SR)), len(clip) // 2)
        fo = min(int(round(float(cue.get("fade_out", 0.35)) * SR)), len(clip) // 2)
        if fi > 1:
            clip[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        if fo > 1:
            clip[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

        start_i = max(0, int(round(float(cue["at"]) * SR)))
        end_i = min(total_n, start_i + len(clip))
        if end_i <= start_i:
            continue
        target_bed = bed_amb if cue.get("duck", False) else bed_fol
        target_bed[start_i:end_i] += clip[:end_i - start_i]

    amb_path = work_dir / "_sfx_amb.flac"
    fol_path = work_dir / "_sfx_fol.flac"
    sf.write(amb_path, np.clip(bed_amb, -0.95, 0.95), SR, format="FLAC")
    sf.write(fol_path, np.clip(bed_fol, -0.95, 0.95), SR, format="FLAC")

    # 3) Final FFmpeg mix: voice drives sidechain ducking on music + ambient bed; foley mixes cleanly on top
    fo_t = max(0.0, D - 5.0)
    chain = (
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:st=0:d=3,afade=t=out:st={fo_t:.3f}:d=5[m];"
        f"[2:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=out:st={max(0.0, D-2.0):.3f}:d=2[amb];"
        f"[3:a]aresample=48000,aformat=channel_layouts=stereo[fol];"
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=3[v][sc1][sc2];"
        f"[m][sc1]sidechaincompress=threshold=0.03:ratio=6:attack=80:release=900[md];"
        f"[amb][sc2]sidechaincompress=threshold=0.03:ratio=3:attack=100:release=700[ambd];"
        f"[v][md][ambd][fol]amix=inputs=4:duration=first:normalize=0,alimiter=limit=0.96[a]"
    )
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(voice_video), "-i", str(music_bed_path), "-i", str(amb_path), "-i", str(fol_path),
         "-filter_complex", chain, "-map", "0:v", "-map", "[a]", "-t", f"{D:.3f}",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_video)],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg final audio mix failed:\n{r.stderr[-2000:]}")
    for tmpf in (music_bed_path, amb_path, fol_path):
        tmpf.unlink(missing_ok=True)
    return out_video

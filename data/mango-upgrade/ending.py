"""
ending.py - Replaces the passive "Thanks for watching." sign-off in mango Part 10
with a direct spoken bridge into "The Strange History of the Persimmon: Fruit of the Gods"
(synthesized in the exact same Kokoro voice: bf_isabella, en-gb, -18 LUFS), plus a
broadcast-grade Watch Next end-screen frame sized for YouTube Studio's clickable end card.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
MANGO = ROOT / "projects" / "mango"
PERSIMMON = ROOT / "projects" / "persimmon"

# Exact silence after "Tell me in the comments." (before "Thanks for watching." at 56.45s)
TRIM_END_SEC = 56.05
BRIDGE_TEXT = (
    "And if you'd like another fruit with a surprising global journey, "
    "watch the strange history of the persimmon next."
)
END_TAIL_HOLD_SEC = 5.5  # Clean end-screen hold after speech ends for YouTube Studio link


def _font(size: int, variant: str = "regular"):
    base = Path("C:/Windows/Fonts/georgia.ttf")
    tag = {"bold": "b", "italic": "i", "regular": ""}.get(variant, "")
    cand = base.with_name(base.stem + tag + base.suffix) if tag else base
    for p in (cand, base, Path("C:/Windows/Fonts/arial.ttf")):
        if p.exists():
            try:
                return ImageFont.truetype(str(p), max(10, int(size)))
            except OSError:
                pass
    return ImageFont.load_default()


def build_part10_voice(out_m4a: Path) -> tuple[Path, float, float]:
    """
    Create upgraded Part 10 narration:
      [0 .. 56.05s of original part 10.m4a] (ends on "Tell me in the comments.")
      + [0.22s breath]
      + [Kokoro bf_isabella bridge to Persimmon, loudness-matched to part 10]
      + [END_TAIL_HOLD_SEC calm tail for Watch Next end screen]
    Returns (out_m4a, bridge_start_sec, total_dur_sec).
    """
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import studio
    import vidgen

    out_m4a.parent.mkdir(parents=True, exist_ok=True)
    orig_v = MANGO / "voices" / "part 10.m4a"
    cfg = studio.voice_cfg(MANGO)

    # 1) Decode trimmed original Part 10 at 48kHz mono float32
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(orig_v),
         "-t", f"{TRIM_END_SEC:.3f}", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
        capture_output=True, check=True,
    )
    orig_wav = np.frombuffer(r.stdout, dtype=np.float32).copy()
    # Gentle 25ms fade at trim edge to prevent any click
    f_edge = int(48000 * 0.025)
    orig_wav[-f_edge:] *= np.linspace(1.0, 0.0, f_edge, dtype=np.float32)

    # 2) Synthesize bridge in exact same Kokoro voice (bf_isabella, en-gb)
    bridge_raw = out_m4a.with_name("_bridge_raw.m4a")
    wav_24, sr_24 = studio.synth([(BRIDGE_TEXT, 0.2)], {**cfg, "pad_start": 0.08, "pad_end": 0.15})
    studio.write_m4a(wav_24, sr_24, bridge_raw, loudness=cfg["loudness"])

    # Match mean loudness precisely against original part 10 voice
    orig_db = vidgen.mean_db(orig_v)
    br_db = vidgen.mean_db(bridge_raw)
    gain_db = max(-6.0, min(6.0, orig_db - br_db))
    r2 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(bridge_raw),
         "-af", f"volume={gain_db:.2f}dB", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
        capture_output=True, check=True,
    )
    br_wav = np.frombuffer(r2.stdout, dtype=np.float32).copy()
    bridge_raw.unlink(missing_ok=True)

    # 3) Join: original (trimmed) + 0.20s natural breath + bridge + hold tail
    gap_n = int(48000 * 0.20)
    tail_n = int(48000 * END_TAIL_HOLD_SEC)
    bridge_start = (len(orig_wav) + gap_n) / 48000.0
    combined = np.concatenate([
        orig_wav,
        np.zeros(gap_n, dtype=np.float32),
        br_wav,
        np.zeros(tail_n, dtype=np.float32),
    ])
    total_dur = len(combined) / 48000.0

    tmp_wav = out_m4a.with_name("_part10_v2.wav")
    sf.write(tmp_wav, combined, 48000)
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_wav),
         "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(out_m4a)],
        check=True,
    )
    tmp_wav.unlink(missing_ok=True)
    return out_m4a, round(bridge_start, 3), round(total_dur, 3)


def build_watch_next_card(out_jpg: Path, W: int = 1920, H: int = 1080) -> Path:
    """
    Create a crisp editorial Watch Next end-screen card matching persimmon/pics/p10_s03_2.jpg:
    - Warm blurred dark mango backdrop
    - Left column: THE BOI FRUIT · WATCH NEXT -> "The Strange History of the Persimmon" + comment prompt
    - Right column (x=54%..93%, y=23%..64%): gold-framed 16:9 Persimmon preview ready for YouTube Studio end-screen link
    """
    sc = H / 1080.0
    bg_src = MANGO / "pics" / "p10_s03_4.jpg"
    pers_src = PERSIMMON / "pics" / "p01_s01.jpg"

    bg = ImageOps.fit(Image.open(bg_src).convert("RGB"), (W, H), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=round(26 * sc)))
    # Dark warm editorial vignette wash
    wash = Image.new("RGBA", (W, H), (16, 13, 10, 178))
    canvas = bg.convert("RGBA")
    canvas.alpha_composite(wash)
    d = ImageDraw.Draw(canvas)

    # Subtle decorative top & bottom hairlines
    m_x = round(104 * sc)
    d.line([(m_x, round(92 * sc)), (W - m_x, round(92 * sc))], fill=(224, 168, 90, 60), width=2)
    d.line([(m_x, H - round(92 * sc)), (W - m_x, H - round(92 * sc))], fill=(224, 168, 90, 60), width=2)

    # Left column typography
    lx = m_x
    f_eyebrow = _font(round(27 * sc), "bold")
    f_h1 = _font(round(68 * sc), "bold")
    f_sub = _font(round(34 * sc), "italic")
    f_prompt_lbl = _font(round(22 * sc), "bold")
    f_prompt = _font(round(30 * sc), "italic")

    # Eyebrow with accent pill
    ey = round(235 * sc)
    d.rounded_rectangle([lx, ey, lx + round(6 * sc), ey + round(32 * sc)], radius=3, fill=(232, 178, 92, 255))
    d.text((lx + round(20 * sc), ey + round(1 * sc)), "THE BOI FRUIT  ·  WATCH NEXT", font=f_eyebrow, fill=(232, 178, 92, 255))

    # Main headline
    hy = round(305 * sc)
    d.text((lx, hy), "The Strange History", font=f_h1, fill=(252, 248, 240, 255))
    d.text((lx, hy + round(84 * sc)), "of the Persimmon", font=f_h1, fill=(252, 248, 240, 255))

    # Subtitle
    sy = hy + round(192 * sc)
    d.text((lx, sy), "Fruit of the Gods — another surprising", font=f_sub, fill=(224, 212, 190, 240))
    d.text((lx, sy + round(46 * sc)), "global journey across continents.", font=f_sub, fill=(224, 212, 190, 240))

    # Comment question callout box at lower-left
    by = round(730 * sc)
    bw, bh = round(760 * sc), round(128 * sc)
    d.rounded_rectangle([lx, by, lx + bw, by + bh], radius=round(14 * sc),
                        fill=(26, 22, 18, 210), outline=(224, 168, 90, 120), width=2)
    d.text((lx + round(28 * sc), by + round(22 * sc)), "TELL US IN THE COMMENTS", font=f_prompt_lbl, fill=(232, 178, 92, 235))
    d.text((lx + round(28 * sc), by + round(62 * sc)), "“Which mango did you grow up with?”", font=f_prompt, fill=(252, 248, 240, 250))

    # Right column: 16:9 YouTube End Screen frame (x=54%..93%, y=23%..64%)
    fw = round(744 * sc)
    fh = round(fw * 9 / 16)
    fx = W - m_x - fw
    fy = round(252 * sc)
    rad = round(18 * sc)

    # Drop shadow behind video card
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([fx - 4, fy + round(10 * sc), fx + fw + 4, fy + fh + round(14 * sc)],
                         radius=rad, fill=(0, 0, 0, 165))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=round(18 * sc)))
    canvas.alpha_composite(sh)

    # Rounded persimmon preview image
    thumb = ImageOps.fit(Image.open(pers_src).convert("RGB"), (fw, fh), Image.LANCZOS).convert("RGBA")
    # Subtle dark gradient at bottom of thumbnail for readability
    grad = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for row in range(int(fh * 0.58), fh):
        u = max(0.0, (row - fh * 0.58) / max(1.0, fh * 0.42))
        al = int(170 * (u ** 1.4))
        gd.line([(0, row), (fw, row)], fill=(12, 10, 8, al))
    thumb.alpha_composite(grad)

    # Crisp vector play triangle + label inside bottom of thumbnail preview (never rely on font glyphs!)
    ft_lbl = _font(round(25 * sc), "bold")
    td = ImageDraw.Draw(thumb)
    px0, py0 = round(26 * sc), fh - round(49 * sc)
    tri_h = round(20 * sc)
    td.polygon([(px0, py0 + round(3 * sc)), (px0, py0 + round(3 * sc) + tri_h),
                (px0 + round(17 * sc), py0 + round(3 * sc) + tri_h // 2)],
               fill=(232, 178, 92, 255))
    td.text((px0 + round(28 * sc), py0), "WATCH NEXT  ·  FRUIT OF THE GODS",
            font=ft_lbl, fill=(252, 248, 240, 248))

    mask = Image.new("L", (fw, fh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, fw, fh], radius=rad, fill=255)
    canvas.paste(thumb, (fx, fy), mask)

    # Gold border around video card
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([fx, fy, fx + fw, fy + fh], radius=rad, outline=(232, 178, 92, 230), width=max(2, round(4 * sc)))

    # Subtle caption below right frame
    f_cap = _font(round(23 * sc), "italic")
    cap = "Click to watch on The Boi Fruit"
    cb = d.textbbox((0, 0), cap, font=f_cap)
    d.text((fx + (fw - (cb[2] - cb[0])) // 2, fy + fh + round(22 * sc)), cap, font=f_cap, fill=(224, 212, 190, 210))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_jpg, "JPEG", quality=94)
    return out_jpg


if __name__ == "__main__":
    bdir = Path(__file__).resolve().parent / "build"
    card = build_watch_next_card(bdir / "watch_next_persimmon.jpg")
    print("Watch Next card ->", card)
    v, bstart, tdur = build_part10_voice(bdir / "part_10_v2.m4a")
    print(f"Part 10 v2 voice -> {v} (bridge starts at {bstart:.2f}s, total {tdur:.2f}s)")

"""Voice performance sheets: per-sentence speed and pauses for the Kokoro voice, so an agent can direct the delivery.

  python voice_tool.py init   <project> <sheet.json>             a starting sheet from the script (one line per sentence)
  python voice_tool.py render <project> <sheet.json> [--parts 1,3] check the words and write part N.m4a next to the sheet

Sheet: {"parts": {"1": [{"text": "You cut into a mango. The knife slips through.", "speed": 1.0, "pause": 0.3}, ...]}}
- text: one THOUGHT BLOCK (1-3 sentences read in one breath; the voice keeps its intonation flowing inside a block and
  restarts it at each new line, so one-sentence lines sound robotic). The script's words in order; only punctuation may
  change (commas, "...", "—", "?", "!").
- speed: 0.85-1.15 (1.0 = the project's normal speed setting).
- pause: silence after the line, in seconds (0-2.5).
- pitch (optional): semitones up or down for this line, -2..+2 (0 = unchanged). Up = lighter, curious, excited;
  down = heavier, serious, ominous. Kokoro has no emotion control; this (with speed, pauses and punctuation) is how the
  delivery gets highs and lows. Done with ffmpeg rubberband, keeping the length and the voice's timbre (formants).
- voice (optional): another Kokoro voice for a real quote or an old text read aloud (e.g. "bm_fable"). Rarely.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import studio  # noqa: E402
import vidgen  # noqa: E402


def _script(proj: Path):
    md = next((proj / "texts").glob("*.md"), None)
    if not md:
        raise SystemExit("no script in texts/")
    return {p["num"]: p for p in vidgen.parse_script(md)}


def _words(text):
    return [w for w in re.sub(r"[^\w'’]+", " ", text.lower().replace("’", "'")).split() if w]


def init(proj: Path, out: Path):
    cfg = studio.voice_cfg(proj)
    sheet = {"parts": {}}
    for num, part in _script(proj).items():
        lines = []
        for text, pause in studio.chunks_of(part):
            sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s]
            blocks, cur = [], []
            for s in sents:  # thought blocks: up to 3 sentences / ~45 words
                if cur and (len(cur) == 3 or len(" ".join(cur + [s]).split()) > 45):
                    blocks.append(" ".join(cur))
                    cur = []
                cur.append(s)
            blocks += [" ".join(cur)] if cur else []
            for i, b in enumerate(blocks):
                after = pause * cfg["pause_scale"] if i == len(blocks) - 1 else cfg["sentence_pause"] + 0.1
                lines.append({"text": b, "speed": 1.0, "pause": round(after, 2)})
        sheet["parts"][str(num)] = lines
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sheet, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out} ({sum(len(v) for v in sheet['parts'].values())} lines)")


def check(part, lines):
    """Words must match the script exactly (punctuation free); returns a problem or None."""
    want, got = _words(" ".join(w for k, w in part["tokens"] if k == "w")), _words(" ".join(x["text"] for x in lines))
    for i, (a, b) in enumerate(zip(want, got)):
        if a != b:
            return f"word {i + 1}: script has {' '.join(want[max(0, i - 3):i + 3])!r}, sheet has {' '.join(got[max(0, i - 3):i + 3])!r}"
    if len(want) != len(got):
        return f"script has {len(want)} words, sheet has {len(got)}"
    for x in lines:
        if not 0.8 <= float(x.get("speed", 1)) <= 1.2:
            return f"speed {x['speed']} out of range 0.8-1.2: {x['text'][:40]!r}"
        if not 0 <= float(x.get("pause", 0)) <= 3:
            return f"pause {x['pause']} out of range 0-3s: {x['text'][:40]!r}"
        if not -2 <= float(x.get("pitch", 0)) <= 2:
            return f"pitch {x['pitch']} out of range -2..+2 semitones: {x['text'][:40]!r}"
        if x.get("voice") and x["voice"] not in studio.VOICES:
            return f"unknown voice {x['voice']!r}: {x['text'][:40]!r}"
    return None


def pitch_shift(audio, sr, semis):
    """Shift one line's pitch by `semis` semitones, same length, formants kept (no chipmunk); 0 -> unchanged."""
    import numpy as np
    if not semis:
        return audio
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0",
                        "-af", f"rubberband=pitch={2 ** (semis / 12):.6f}:formant=preserved:pitchq=quality",
                        "-f", "f32le", "-ar", str(sr), "-ac", "1", "pipe:1"],
                       input=audio.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg pitch shift failed: {r.stderr.decode(errors='replace')[-500:]}")
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def synth_lines(lines, cfg):
    import numpy as np
    k = studio.kokoro()
    lang = cfg["lang"] if cfg["lang"] != "auto" else ("en-gb" if cfg["voice"].startswith("b") else "en-us")
    style = cfg["voice"]
    if cfg.get("voice2") and cfg["mix"] > 0:
        a, b = k.get_voice_style(cfg["voice"]), k.get_voice_style(cfg["voice2"])
        style = (a * (1 - cfg["mix"]) + b * cfg["mix"]).astype(np.float32)
    sr = 24000
    pieces = [np.zeros(int(sr * cfg["pad_start"]), dtype=np.float32)]
    for x in lines:
        v = x.get("voice")
        lang_x = lang if not v else ("en-gb" if v.startswith("b") else "en-us")
        audio, sr = k.create(studio.apply_lexicon(x["text"], cfg["lexicon"]), voice=v or style, lang=lang_x,
                             speed=cfg["speed"] * float(x.get("speed", 1)), sentence_pause=cfg["sentence_pause"],
                             clause_pause=cfg["clause_pause"])
        loud = np.flatnonzero(np.abs(audio) > 0.01)  # each call has its own lead/tail silence: keep 40 ms
        if loud.size:
            audio = audio[max(0, loud[0] - int(sr * 0.04)):loud[-1] + int(sr * 0.04)]
        audio = pitch_shift(audio, sr, float(x.get("pitch", 0)))
        pieces += [audio, np.zeros(int(sr * float(x.get("pause", 0))), dtype=np.float32)]
    pieces.append(np.zeros(int(sr * cfg["pad_end"]), dtype=np.float32))
    return np.concatenate(pieces), sr


def render(proj: Path, sheet_path: Path, parts=None):
    cfg = studio.voice_cfg(proj)
    sheet = json.loads(sheet_path.read_text(encoding="utf-8"))["parts"]
    script = _script(proj)
    bad = [f"part {n}: {p}" for n, lines in sheet.items() if (not parts or int(n) in parts)
           for p in [check(script[int(n)], lines) if int(n) in script else "not in the script"] if p]
    if bad:
        raise SystemExit("sheet doesn't match the script, nothing rendered:\n  " + "\n  ".join(bad))
    studio.kokoro(print)
    for n, lines in sorted(sheet.items(), key=lambda x: int(x[0])):
        if parts and int(n) not in parts:
            continue
        wav, sr = synth_lines(lines, cfg)
        dest = sheet_path.parent / f"part {int(n)}.m4a"
        studio.write_m4a(wav, sr, dest, cfg["loudness"])
        print(f"part {n}: {len(wav) / sr:.1f}s -> {dest}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["init", "render"])
    ap.add_argument("project")
    ap.add_argument("sheet")
    ap.add_argument("--parts", default="")
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    sheet = Path(a.sheet) if Path(a.sheet).is_absolute() else proj / a.sheet
    if a.cmd == "init":
        init(proj, sheet)
    else:
        render(proj, sheet, [int(x) for x in a.parts.split(",") if x.strip()] or None)

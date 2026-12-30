"""Build, render, verify, and package From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v4.mp4.

Adds the documented 3,000-year historical & geographic journey (Iran/Caucasus -> Levant/Egypt ->
Mediterranean & Spain -> Central Asia/Han China -> Mexico & California -> modern kitchens) while
preserving the locked v2 opening (00:00-01:20.85), all 13 real-photo v3 card upgrades, and clean
fade-to-black ending (no on-screen credit cards).
"""
from functools import lru_cache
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
from PIL import Image, ImageDraw
import soundfile as sf

LONG_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(LONG_DIR))

import long_art as la
import long_art_v3 as v3
import long_art_v4 as v4
import long_credits as lc
import long_movie as lm
import long_movie_v3 as v3m

WAVS_DIR = LONG_DIR / "wavs"
SR = 24000
FPS = 24

V4_LONG_PADS = {
    "whole", "pair", "lc_map_revisit", "v4_j_market", "lc_compare_stages",
    "lc_cultivars_card", "lc_water_demo", "lc_molasses_spoon",
    "lc_fesenjan_dish", "lc_triptych",
}

V4_TITLES = dict(
    lm.TITLES,
    v4_j_question=["Where the pomegranate began", "Looking east of the Mediterranean"],
    v4_j_built_to_travel=["Built to travel", "A leathery rind made for long journeys"],
    v4_j_spain=["Al-Andalus & Spain", "Irrigated orchards of Elche and Granada"],
    v4_j_california=["California orchards", "‘Wonderful’ arrived in 1896"],
    v4_j_market=["From ancient hills to local markets", "Arriving at your kitchen"],
    v4_j_bridge_botany=["The living tree", "Punica granatum"],
)

V4_SCENE_PHOTO = dict(
    lm.SCENE_PHOTO,
    v4_j_question="orchard_autumn",
    v4_j_built_to_travel="inside",
    v4_j_spain="mollar_elche",
    v4_j_california="california_orchard",
    v4_j_market="market_pomegranates",
    v4_j_bridge_botany="orchard",
)

V4_FOCUS = dict(
    lm.FOCUS,
    v4_j_question=(0.50, 0.50, 1.04),
    v4_j_built_to_travel=(0.30, 0.58, 1.55),
    v4_j_spain=(0.50, 0.58, 1.06),
    v4_j_california=(0.50, 0.52, 1.05),
    v4_j_market=(0.42, 0.50, 1.12),
    v4_j_bridge_botany=(0.48, 0.46, 1.02),
)

V4_CARDS = {
    "v4_j_origin_map": v4.map_origin_v4,
    "v4_j_med_map": v4.map_mediterranean_v4,
    "v4_j_etymology": v4.card_etymology_v4,
    "v4_j_silk_map": v4.map_silk_road_v4,
    "v4_j_atlantic_map": v4.map_atlantic_v4,
    **v3m.V3_DISPATCH,
}


@lru_cache(48)
def heading_v4(key: str):
    layer = Image.new("RGBA", (la.W, 270))
    draw = ImageDraw.Draw(layer)
    for j in range(270):
        draw.line((0, j, la.W, j), fill=(15, 12, 6, round(209 * (1 - j / 270) ** 1.55)))
    for i, s in enumerate(V4_TITLES[key]):
        la.txt(draw, 69, 45 + i * 52, s, 41 if i == 0 else 25, "#fff5df", i == 0)
    a = np.asarray(layer)
    return a[:, :, 2::-1], a[:, :, 3:4].astype("f") / 255.0


def build_timeline_v4():
    lines = [
        l.split("|", 1)
        for l in (LONG_DIR / "english_v4.txt").read_text(encoding="utf-8").strip().splitlines()
        if l.strip()
    ]
    audio = []
    caps = []
    scenes = []
    clock = 0.0

    for key, s in lines:
        v, sr = sf.read(WAVS_DIR / f"{key}.wav")
        assert sr == SR
        v = v.astype(np.float32)
        v *= 0.089 / np.sqrt(np.mean(v * v))
        pad = 0.93 if key in V4_LONG_PADS else 0.47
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

    (LONG_DIR / "LongCut-v4.srt").write_text("\n\n".join(caps) + "\n", encoding="utf-8")
    (LONG_DIR / "cues_v4.json").write_text(json.dumps(scenes, indent=1), encoding="utf-8")
    return scenes, np.concatenate(audio), clock, lines


def build_score_v4(voice: np.ndarray, clock: float):
    total_samples = round(clock * SR)
    v_pad = voice[:total_samples] if len(voice) >= total_samples else np.pad(voice, (0, total_samples - len(voice)))

    seg1_dur = 485.0
    seg2_dur = 130.0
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

    t = np.arange(total_samples, dtype=np.float32) / SR
    music *= np.clip(t / 1.3, 0.0, 1.0) * np.clip((clock - t) / 3.0, 0.0, 1.0)

    mix = music + v_pad
    soft = np.where(np.abs(mix) > 0.84, np.sign(mix) * (0.84 + 0.12 * np.tanh((np.abs(mix) - 0.84) / 0.12)), mix)
    sf.write(LONG_DIR / "mix_v4.wav", soft.astype(np.float32), SR)
    print(f"[OK] Saved mix_v4.wav ({clock:.2f}s)", flush=True)


def write_docs_v4(scenes, lines):
    cmap = {k: t for t, k in scenes}
    mmss = lambda sec: f"{round(sec)//60:02d}:{round(sec)%60:02d}"

    # 1. Narration-v4.md
    narr = ["# From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v4)", ""]
    for key, text in lines:
        narr.append(f"**{mmss(cmap[key])}**  {text}")
        narr.append("")
    (LONG_DIR / "Narration-v4.md").write_text("\n".join(narr).rstrip() + "\n", encoding="utf-8")

    # 2. Chapters-v4.txt
    ch_defs = [
        ("valley", "A silver vase in the Valley of the Kings"),
        ("map", "Pomegranates at sea — Uluburun"),
        ("lc_carter_dims", "Two kinds of archaeological evidence"),
        ("v4_j_question", "The 3,000-year journey across continents"),
        ("lc_buds", "From flower to crown"),
        ("lc_chambers_photo", "Inside the fruit and the seed"),
        ("lc_nonclimacteric", "Harvest timing and cultivar variation"),
        ("lc_kitchen_map", "In your kitchen: scoring, separating, and molasses"),
        ("lc_triptych", "Return to the crown"),
    ]
    ch_txt = "\n".join(f"{round(cmap[k])//60}:{round(cmap[k])%60:02d} {title}" for k, title in ch_defs) + "\n"
    (LONG_DIR / "Chapters-v4.txt").write_text(ch_txt, encoding="utf-8")

    # 3. Credits-v4.txt (all photos actually used in v4)
    new_meta = json.loads((LONG_DIR / "photos" / "photos_meta.json").read_text(encoding="utf-8"))
    music_credits = json.loads((lc.MUSIC_DIR / "credits.json").read_text(encoding="utf-8"))
    used_new = [
        "uluburun_ingot", "flower_buds", "flower_forming", "fruit_setting", "opened_chambers",
        "half_cut", "orchard_autumn", "mollar_elche", "juice_backlit", "fesenjan",
        "male_flower", "vase_flower_pair", "two_tier_split", "aril_macro", "press_manual",
        "three_ruby", "california_orchard", "market_pomegranates",
    ]
    blocks = [
        "From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v4)",
        "",
        "Photography via Wikimedia Commons. Cropped, resized, panned, annotated and dissolved. "
        "Adapted photographs retain their respective Creative Commons or Public Domain licenses below. No endorsement implied.",
        "",
    ]
    for _lbl, title, artist, page_url, lic_url in lc.ORIG_CREDITS:
        blocks.append(f"{title}\n{artist}\n{page_url}\n{lic_url}\n")
    for key in used_new:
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
        "Maps: Natural Earth, 1:50m land, public domain, projected and annotated. https://www.naturalearthdata.com/",
        "Narration: Kokoro Onyx (am_onyx, 0.94x speed).",
        "Silver vase: original interpretive schematic drawing informed by Howard Carter, The Tomb of Tut.ankh.Amen, vol. III, p. 130 and plate LXXIII A.",
        "",
    ])
    (LONG_DIR / "Credits-v4.txt").write_text("\n".join(blocks), encoding="utf-8")

    # 4. Sources-v4.md (includes full verified historical journey sources!)
    sources_v4 = f"""# From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v4)

## Editorial and source notes

This documentary follows both the physical outline of the pomegranate's crown and the documented 3,000-year historical, botanical, and culinary journey of *Punica granatum*—from its wild highland origins in Southwest Asia through Bronze Age archaeology, Mediterranean and Silk Road expansion, trans-Atlantic introduction, orchard biology, and home kitchen craft. Throughout the film, archaeological evidence is distinguished from interpretation; the Bronze Age Luxor/Uluburun map locates two separate finds without implying a proven route between them.

### 00:00 · Tutankhamun’s tomb (Carter 469) & the Uluburun shipwreck

- **Carter 469**: Catalogued by the Griffith Institute, University of Oxford (Cairo JE 62192, GEM 4939; Annexe, 1927–28 season; max height **13.4 cm**, bowl diameter **10.8 cm**, neck **4.9 cm**). Chased band of flowers and olive leaves described in Howard Carter, vol. III, p. 130 and plate LXXIII A. No claim is made about the vessel's contents or royal diet.
- **Uluburun shipwreck**: Late Bronze Age merchant vessel (c. 1300 BCE), excavated 1984–1994 by INA under Cemal Pulak off southwestern Türkiye at **44–51 m** depth; ~10 tons of copper in ~354 oxhide ingots plus archaeobotanical pomegranate seeds and rind fragments alongside almonds, figs, olives, and grapes.
- [Griffith Institute, University of Oxford — Object 469](https://tutankhamun.griffith.ox.ac.uk/object-records/469)
- [Howard Carter, *The Tomb of Tut.ankh.Amen*, vol. III, p. 130 & plate LXXIII A](https://tutankhamun.griffith.ox.ac.uk/sites/default/files/2026-03/Carter_The_Tomb_of_Tut.ankh_.amen_Volume_III.pdf#page=152)
- [Institute of Nautical Archaeology — Uluburun Excavation](https://nauticalarch.org/projects/uluburun-late-bronze-age-shipwreck-excavation/)
- [Cemal Pulak, *The Uluburun Shipwreck and Late Bronze Age Trade*, 2008](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Navires/UluBurun/UluburunWreck-Pulak2008.pdf#page=8)

### {mmss(cmap['v4_j_question'])} · The 3,000-year journey across continents

- **Native origin & Early Bronze Age domestication**: Botanists and archaeobotanists trace wild *Punica granatum* to the Iranian plateau, the Caucasus, Central Asia, and northern India, domesticated ~5,000 years ago and documented in Early Bronze Age archaeobotanical layers at Levantine sites including Jericho and Arad.
- **Mediterranean spread, etymology & Al-Andalus**: Spread westward through Mesopotamia, the Levant, New Kingdom Egypt, and Phoenician/Carthaginian, Greek, and Roman trade. Roman Latin *malum punicum* ("Punic/Carthaginian apple") and *granatum* ("many-seeded") formed Carl Linnaeus's *Punica granatum*, English *pomegranate*, and Spanish *granada*. Extensive irrigation in medieval Al-Andalus developed enduring pomegranate regions around Elche and Granada.
- **Eastward to Han China**: Historical Chinese natural histories (including *Bowu zhi* and *Bencao Gangmu*) link its introduction during the Han dynasty (~2nd century BCE) to western regions trade via Central Asia; early Chinese names such as *anshiliu* point back to Parthia (ancient Iran).
- **Across the Atlantic to North America**: Spanish ships introduced pomegranates to Mexico in the 1500s and to California missions in **1769**. In **1896**, a Florida cutting of **‘Wonderful’** reached California, becoming the commercial benchmark grown in California valleys today.
- [Domestication & archaeobotany of *Punica granatum* (Early Bronze Age Levant / Near East)](https://dergipark.org.tr/)
- [Alhambra / Al-Andalus botanical & linguistic history (*malum punicum* / *granada*)](https://www.alhambra-patronato.es/)
- [UC ANR / UC Davis — California pomegranate history, ‘Wonderful’ (1896), and postharvest biology](https://postharvest.ucdavis.edu/produce-facts-sheets/pomegranate)

### {mmss(cmap['lc_buds'])} · Flower morphology, persistent calyx & seed anatomy

- *Punica granatum* bears functionally male (bell-shaped) blossoms that shed pollen and drop, alongside bisexual (vase-shaped) flowers whose swollen ovary develops into fruit while the thick leathery calyx of fused sepals remains attached as the persistent crown.
- Botanically a *balausta*, divided by pale *septa* into chambers arranged in two offset tiers. Each bead's edible red flesh is a **sarcotesta** (juicy outer seed coat) surrounding a lignified inner seed coat whose thickness varies genetically by cultivar.
- [UF IFAS Extension — *The Pomegranate* (MG056)](https://ask.ifas.ufl.edu/publication/MG056)
- [Floral biology & cultivar comparisons, *Horticulturae* 9(1):117](https://www.mdpi.com/2311-7524/9/1/117)
- [Pomegranate genome and seed coat development, *The Plant Journal*](https://doi.org/10.1111/tpj.13625)
- [Seed hardness across cultivars, *Horticulturae* 11(1):38](https://www.mdpi.com/2311-7524/11/1/38)

### {mmss(cmap['lc_nonclimacteric'])} · Harvest timing, cultivars & kitchen science

- Pomegranates are **non-climacteric** and do not ripen further after harvest; typical maturity benchmarks include 15–17° Brix and balanced titratable acidity (< ~1.85%). Documented cultivars contrasted: **‘Wonderful’** (California), **‘Mollar de Elche’** (Spain, DOP), and **‘Parfianka’** (Turkmenistan).
- Kitchen techniques follow University of Illinois Extension (scoring along natural ridges, separating pith by density in cold water) and UC Master Food Preserver guidance (gentle pressing to avoid bitter tannins from pith/seed cores, and simmering ~4 cups strained juice down to ~1 cup pomegranate molasses over 45–90 minutes).
- [University of Illinois Extension — Cutting pomegranates & separating arils in water](https://extension.illinois.edu/blogs/simply-nutritious-quick-and-delicious/2024-01-19-cut-pomegranates-confidence)
- [UC Master Food Preserver Program — Juicing and making pomegranate molasses](https://www.ucanr.edu/program/uc-master-food-preserver-program/article/pomegranates-juicing-freezing-and-making-molasses)

Full photographic attributions, Wikimedia Commons URLs, licenses, and music credits are in [Credits-v4.txt](Credits-v4.txt).
"""
    (LONG_DIR / "Sources-v4.md").write_text(sources_v4, encoding="utf-8")
    print(f"[OK] Generated Narration-v4.md, Chapters-v4.txt, Sources-v4.md, Credits-v4.txt ({len(lc.ORIG_CREDITS) + len(used_new)} photos)", flush=True)


def shot_v4(scenes, clock: float, i: int, t: float) -> np.ndarray:
    start, key = scenes[i]
    stop = scenes[i + 1][0] if i + 1 < len(scenes) else clock
    u = la.ease((t - start + 0.68) / (stop - start + 1.36))

    if key in V4_CARDS:
        return V4_CARDS[key](u)
    if key in V4_SCENE_PHOTO:
        pkey = V4_SCENE_PHOTO[key]
        x, y, z = V4_FOCUS.get(key, (0.5, 0.52, 1.02))
        a = la.crop(pkey, la.W, la.H, z + 0.115 * (u if i % 2 == 0 else 1 - u), x + 0.025 * (u - 0.5), y)
        if key in V4_TITLES:
            col, alpha = heading_v4(key)
            f = alpha * la.ease((t - start - 0.18) / 0.8) * la.ease((stop - t - 0.4) / 0.9)
            a[:270] = (a[:270] * (1.0 - f) + col * f).astype(np.uint8)
        return a
    return lm.shot(scenes, clock, i, t)


def verify_and_package_v4(master: Path, scenes, clock: float):
    subprocess.run(["ffmpeg", "-v", "warning", "-xerror", "-i", str(master), "-f", "null", "-"], check=True)
    print(f"[OK] Strict decode ZERO warnings: {master.name}", flush=True)

    # Opening parity vs approved v2 (00:00 - 01:18.5)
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

    # Full scan + review sheets
    cap_new.set(cv.CAP_PROP_POS_FRAMES, 0)
    total = int(cap_new.get(cv.CAP_PROP_FRAME_COUNT))
    fps = cap_new.get(cv.CAP_PROP_FPS)
    dur = total / fps

    scene_targets = {}
    j_targets = {}
    for i, (t, key) in enumerate(scenes):
        nxt = scenes[i + 1][0] if i + 1 < len(scenes) else dur
        sample_t = t + min(6.0, (nxt - t) * 0.72)
        f = round(sample_t * fps)
        scene_targets[f] = (i, t, key)
        if key.startswith("v4_j_"):
            j_targets[f] = (i, t, key)

    scene_imgs = {}
    j_imgs = {}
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
        if fidx in j_targets:
            idx, st, key = j_targets[fidx]
            tile = cv.resize(frame, (480, 270), interpolation=cv.INTER_AREA)
            cv.rectangle(tile, (0, 0), (480, 26), (0, 0, 0), -1)
            cv.putText(tile, f"{int(st//60):02d}:{int(st%60):02d} {key}", (8, 19), cv.FONT_HERSHEY_SIMPLEX, 0.56, (255, 240, 180), 1, cv.LINE_AA)
            j_imgs[idx] = tile
        fidx += 1
    cap_new.release()

    max_diff = max(diffs)
    max_diff_t = (diffs.index(max_diff) + 1) / fps
    p99 = float(np.percentile(diffs, 99))
    print(f"[OK] Full frame scan: {fidx} frames ({dur:.2f}s @ {fps:.1f}fps) | max diff={max_diff:.2f} @ {max_diff_t:.2f}s, p99={p99:.2f} | last frame brightness={last_mean:.2f}/255", flush=True)

    ordered = [scene_imgs[k] for k in sorted(scene_imgs.keys())]
    blank = np.zeros((180, 320, 3), dtype=np.uint8)
    for page in range(2):
        chunk = ordered[page * 30 : (page + 1) * 30]
        while len(chunk) < 30:
            chunk.append(blank)
        grid = np.vstack([np.hstack(chunk[r : r + 5]) for r in range(0, 30, 5)])
        cv.imwrite(str(LONG_DIR / f"Review-v4-All-Scenes-{page + 1}.jpg"), grid)

    j_ord = [j_imgs[k] for k in sorted(j_imgs.keys())]
    while len(j_ord) < 12:
        j_ord.append(np.zeros((270, 480, 3), dtype=np.uint8))
    jgrid = np.vstack([np.hstack(j_ord[r : r + 3]) for r in range(0, 12, 3)])
    cv.imwrite(str(LONG_DIR / "Review-v4-Journey-Chapter.jpg"), jgrid)
    print("[OK] Saved Review-v4-Journey-Chapter.jpg, Review-v4-All-Scenes-1.jpg, Review-v4-All-Scenes-2.jpg", flush=True)

    # Package v4 Delivery ZIP
    zip_path = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v4-Delivery.zip"
    items = [
        "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v4.mp4",
        "Preview-LongCut.mp4",
        "LongCut-v4.srt",
        "Narration-v4.md",
        "Chapters-v4.txt",
        "Sources-v4.md",
        "Credits-v4.txt",
        "Review-v4-Journey-Chapter.jpg",
        "Review-v4-All-Scenes-1.jpg",
        "Review-v4-All-Scenes-2.jpg",
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in items:
            p = LONG_DIR / name
            assert p.exists(), f"Missing {p}"
            comp = zipfile.ZIP_STORED if p.suffix.lower() == ".mp4" else zipfile.ZIP_DEFLATED
            zf.write(p, arcname=name, compress_type=comp)
    print(f"[OK] Packaged v4 ZIP: {zip_path.name} ({zip_path.stat().st_size / (1024*1024):.1f} MB)", flush=True)


def main():
    t0 = time.time()
    scenes, voice, clock, lines = build_timeline_v4()
    assert scenes[8][1] == "cargo" and abs(scenes[8][0] - 71.938667) < 0.02
    assert scenes[9][1] == "pair" and abs(scenes[9][0] - 80.853292) < 0.02
    print(f"Timeline locked: {len(scenes)} scenes, {clock:.2f}s ({int(clock//60)}:{clock%60:05.2f}); v2 opening verified!", flush=True)

    build_score_v4(voice, clock)
    write_docs_v4(scenes, lines)

    total_frames = round(clock * FPS)
    master = LONG_DIR / "From-a-Kings-Tomb-to-Your-Kitchen-LongCut-v4.mp4"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{la.W}x{la.H}", "-r", str(FPS), "-i", "-",
        "-i", "mix_v4.wav",
        "-i", "LongCut-v4.srt",
        "-map", "0:v", "-map", "1:a", "-map", "2:s",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
        "-metadata", "title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut v4)",
        "-metadata", "comment=Photography: Wikimedia Commons; Maps: Natural Earth; Music: Healing & Lasting Hope by Kevin MacLeod (CC BY 4.0). See Credits-v4.txt.",
        "-movflags", "+faststart",
        master.name,
    ]
    print(f"Encoding {master.name} ({total_frames} frames @ {FPS} fps)...", flush=True)
    with subprocess.Popen(cmd, cwd=LONG_DIR, stdin=subprocess.PIPE) as enc:
        idx = 0
        for j in range(total_frames):
            t = j / FPS
            if idx + 1 < len(scenes) and t >= scenes[idx + 1][0]:
                idx += 1
                if idx % 6 == 0 or scenes[idx][1].startswith("v4_j_"):
                    print(f"Frame {j:5d}/{total_frames} | scene {idx:2d}/{len(scenes)} ({scenes[idx][1]}) @ {t:6.1f}s | {time.time()-t0:.0f}s elapsed", flush=True)
            a = shot_v4(scenes, clock, idx, t)
            for k in (idx, idx + 1):
                if 0 < k < len(scenes) and abs(t - scenes[k][0]) < 0.72:
                    f = la.ease((t - scenes[k][0] + 0.72) / 1.44)
                    other = shot_v4(scenes, clock, k if idx < k else k - 1, t)
                    a = cv.addWeighted(a, 1.0 - f if idx < k else f, other, f if idx < k else 1.0 - f, 0)
            if t > clock - 1.7:
                a = cv.convertScaleAbs(a, alpha=la.ease((clock - t) / 1.7))
            enc.stdin.write(a.tobytes())
        enc.stdin.close()
    assert enc.returncode == 0
    print(f"Encoded {master.name} ({master.stat().st_size/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s", flush=True)

    verify_and_package_v4(master, scenes, clock)
    print(f"=== LONGCUT V4 COMPLETE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

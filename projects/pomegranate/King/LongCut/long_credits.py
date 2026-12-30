"""Generate Credits.txt, Chapters.txt, Narration.md, Sources.md, and 2 clean end-credit cards for LongCut."""
import json
from pathlib import Path

from PIL import ImageDraw

import long_art as la

LONG_DIR = la.LONG_DIR
KING_DIR = la.KING_DIR
MUSIC_DIR = KING_DIR.parents[2] / "music"

# Original 12 Wikimedia Commons photos used from King/ (exact attribution preserved)
ORIG_CREDITS = [
    ("Valley of the Kings", "Thebes, Luxor, Egypt, Panoramic view of the Valley of the Kings", "Vyacheslav Argenberg",
     "https://commons.wikimedia.org/wiki/File:Thebes,_Luxor,_Egypt,_Panoramic_view_of_the_Valley_of_the_Kings.jpg",
     "https://creativecommons.org/licenses/by/4.0/"),
    ("Burial chamber", "The Tomb of Tutankhamun - Valley of the Kings", "Yassmin Anwar",
     "https://commons.wikimedia.org/wiki/File:The_Tomb_of_Tutankhamun_-_Valley_of_the_Kings.jpg",
     "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("Ship reconstruction", "Bodrum Museum Uluburun shipwreck reconstruction in 2015 3709", "Dosseman",
     "https://commons.wikimedia.org/wiki/File:Bodrum_Museum_Uluburun_shipwreck_reconstruction_in_2015_3709.jpg",
     "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("Whole & cut fruit", "Pomegranate fruit - whole and piece with arils", "Ivar Leidus",
     "https://commons.wikimedia.org/wiki/File:Pomegranate_fruit_-_whole_and_piece_with_arils.jpg",
     "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("Pomegranate tree", "Pomegranate tree with Fruits", "Auli Raha",
     "https://commons.wikimedia.org/wiki/File:Pomegranate_tree_with_Fruits.jpg",
     "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("Pomegranate flower", "Punica granatum (pomegranate), close-up of orange-red flowers and buds (SaatPilot)", "Steffen Bauer SaatPilot",
     "https://commons.wikimedia.org/wiki/File:Punica_granatum_(pomegranate),_close-up_of_orange-red_flowers_and_buds_(SaatPilot).jpg",
     "https://creativecommons.org/licenses/by/4.0/"),
    ("Cracked fruit on tree", "Cracked pomegranate on a tree", "DGtal",
     "https://commons.wikimedia.org/wiki/File:Cracked_pomegranate_on_a_tree.jpg",
     "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("Pomegranate crown", "Pomegranate crown", "Eitan f",
     "https://commons.wikimedia.org/wiki/File:Pomegranate_crown.jpg",
     "Public domain (released by photographer)"),
    ("Pomegranate seeds", "Pomegranate seeds", "Sakartvelo",
     "https://commons.wikimedia.org/wiki/File:Pomegranate_seeds.png",
     "https://creativecommons.org/licenses/by-sa/3.0/"),
    ("Salad with pomegranate", "Salad with pomegranate sour", "E4024",
     "https://commons.wikimedia.org/wiki/File:Salad_with_pomegranate_sour.jpg",
     "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("Pomegranate molasses", "Pomegranate molasses in a chinese spoon", "El Mono Español",
     "https://commons.wikimedia.org/wiki/File:Pomegranate_molasses_in_a_chinese_spoon.jpg",
     "https://creativecommons.org/licenses/by-sa/4.0/"),
]

# Short, clean subject labels for credits cards (zero truncation, generous column spacing)
SHORT_LABELS = {
    "uluburun_ingot": "Copper oxhide ingot",
    "uluburun_glass": "Uluburun glass ingots",
    "uluburun_hold_close": "Uluburun hold detail",
    "uluburun_jars": "Uluburun storage jars",
    "flower_buds": "Flower buds",
    "flower_forming": "Flower setting fruit",
    "fruit_setting": "Early fruit set",
    "young_fruit": "Young fruit & flowers",
    "opened_chambers": "Opened fruit chambers",
    "half_cut": "Halved pomegranate",
    "orchard_rows": "Orchard rows",
    "orchard_autumn": "Autumn orchard",
    "mollar_elche": "Mollar de Elche",
    "arils_bowl": "Bowl of seeds",
    "juice_backlit": "Fresh juice",
    "fesenjan": "Fesenjan stew",
}

# Keys of new photos actually used in LongCut
USED_NEW_KEYS = list(SHORT_LABELS.keys())


def fmt_mmss(sec: float) -> str:
    s = round(sec)
    return f"{s // 60:02d}:{s % 60:02d}"


def build_all():
    cues = json.loads((LONG_DIR / "cues.json").read_text(encoding="utf-8"))
    cue_map = {k: t for t, k in cues}
    lines = [
        l.split("|", 1)
        for l in (LONG_DIR / "english.txt").read_text(encoding="utf-8").strip().splitlines()
        if l.strip()
    ]

    # 1. Narration.md
    narr_rows = ["# From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut)", ""]
    for key, text in lines:
        t = cue_map[key]
        narr_rows.append(f"**{fmt_mmss(t)}**  {text}")
        narr_rows.append("")
    (LONG_DIR / "Narration.md").write_text("\n".join(narr_rows).rstrip() + "\n", encoding="utf-8")

    # 2. Chapters.txt
    chapter_defs = [
        ("valley", "A silver vase in the Valley of the Kings"),
        ("map", "Pomegranates at sea — Uluburun"),
        ("lc_carter_dims", "Two kinds of archaeological evidence"),
        ("lc_botany_intro", "From flower to crown"),
        ("lc_inside_intro", "Inside the fruit and the seed"),
        ("lc_orchard_rows", "Harvest timing and cultivar variation"),
        ("lc_kitchen_map", "In the kitchen: scoring, separating, and molasses"),
        ("lc_triptych", "Return to the crown"),
    ]
    ch_lines = []
    for key, title in chapter_defs:
        s = round(cue_map[key])
        ch_lines.append(f"{s // 60}:{s % 60:02d} {title}")
    (LONG_DIR / "Chapters.txt").write_text("\n".join(ch_lines) + "\n", encoding="utf-8")

    # 3. Credits.txt (complete Wikimedia Commons + music + map + narration attribution)
    new_meta = json.loads((LONG_DIR / "photos" / "photos_meta.json").read_text(encoding="utf-8"))
    music_credits = json.loads((MUSIC_DIR / "credits.json").read_text(encoding="utf-8"))

    all_photo_entries = []
    for label, title, artist, page_url, lic_url in ORIG_CREDITS:
        all_photo_entries.append((label, title, artist, page_url, lic_url))
    for key in USED_NEW_KEYS:
        m = new_meta[key]
        artist = m["artist"].split(" from ")[0].strip()
        if "Ariel Palmon" in artist:
            artist = "Ariel Palmon"
        if "Imaadwhd" in artist:
            artist = "Imaadwhd"
        lic = m["license_url"] or m["license"]
        title_clean = m["title"].replace("File:", "").rsplit(".", 1)[0]
        all_photo_entries.append((SHORT_LABELS[key], title_clean, artist, m["page_url"], lic))

    credit_blocks = [
        "From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut)",
        "",
        "Photography via Wikimedia Commons. Cropped, resized, panned, annotated and dissolved. "
        "Adapted photographs retain their respective Creative Commons or Public Domain licenses below. No endorsement implied.",
        "",
    ]
    for _label, title, artist, page_url, lic_url in all_photo_entries:
        credit_blocks.append(f"{title}\n{artist}\n{page_url}\n{lic_url}\n")

    credit_blocks.extend([
        "Music:",
        music_credits["Healing.mp3"],
        "Trimmed, levelled, crossfaded and faded under narration.",
        "",
        music_credits["Lasting Hope.mp3"],
        "Trimmed, levelled and crossfaded under narration.",
        "",
        "Map: Natural Earth, 1:50m land, public domain, cropped and annotated. https://www.naturalearthdata.com/",
        "Narration: Kokoro Onyx (am_onyx, 0.94x speed).",
        "Silver vase: original interpretive schematic drawing informed by Howard Carter, The Tomb of Tut.ankh.Amen, vol. III, p. 130 and plate LXXIII A.",
        "2D scientific, botanical, archaeological, and kitchen diagrams: original schematics prepared for this documentary.",
        "",
    ])
    (LONG_DIR / "Credits.txt").write_text("\n".join(credit_blocks), encoding="utf-8")

    # 4. Sources.md (verified primary sources & editorial caveats)
    t_arch = fmt_mmss(cue_map["lc_carter_dims"])
    t_bot = fmt_mmss(cue_map["lc_botany_intro"])
    t_seed = fmt_mmss(cue_map["lc_inside_intro"])
    t_harv = fmt_mmss(cue_map["lc_orchard_rows"])
    t_kit = fmt_mmss(cue_map["lc_kitchen_map"])
    t_ret = fmt_mmss(cue_map["lc_triptych"])

    sources_md = f"""# From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate (Long Cut)

## Editorial and source notes

This documentary follows one physical outline—the pointed crown—from a Late Bronze Age silver vessel in Egypt and preserved archaeobotanical remains from a shipwreck off southern Türkiye to the living flower, seed anatomy, harvest science, and kitchen preparation of *Punica granatum*. Throughout the film, archaeological evidence is kept distinct from interpretation. The maps locate two separate discovery sites from roughly the same era and do not imply a proven trade route between them.

### 00:00 · Tutankhamun’s tomb and Object 469

The Griffith Institute (University of Oxford) catalogues the silver pomegranate vessel as **Carter 469** (Cairo JE 62192, GEM 4939), recovered from the Annexe during the 1927–28 season. Recorded dimensions are maximum height **13.4 cm**, maximum bowl diameter **10.8 cm**, and neck diameter **4.9 cm**. Howard Carter’s volume III description notes chased floral and olive-leaf bands around the shoulder. The photograph of painted walls shows the burial chamber rather than the Annexe; the silver vessel is an original interpretive drawing after Carter plate LXXIII A. No claim is made regarding the vessel’s original contents or the king’s diet.

- [Griffith Institute, University of Oxford — Tutankhamun: Anatomy of an Excavation, Object 469](https://tutankhamun.griffith.ox.ac.uk/object-records/469)
- [Howard Carter, *The Tomb of Tut.ankh.Amen*, vol. III, p. 130 and plate LXXIII A](https://tutankhamun.griffith.ox.ac.uk/sites/default/files/2026-03/Carter_The_Tomb_of_Tut.ankh_.amen_Volume_III.pdf#page=152)

### {t_arch} · The Uluburun shipwreck and three kinds of evidence

Excavated between 1984 and 1994 by the Institute of Nautical Archaeology under Cemal Pulak off Uluburun near Kaş (southwestern Türkiye), the Late Bronze Age merchant vessel (c. 1300 BCE) lay on a steep rocky slope with its main artifact concentration between **44 and 51 meters** depth. Its heavy cargo included roughly 10 tons of copper in ~354 oxhide ingots, tin ingots, cobalt-blue and turquoise glass ingots, and Canaanite storage jars. Archaeobotanical study (Cheryl Ward / Haldane) identified thousands of pomegranate seeds and rind fragments alongside figs, almonds, olives, grapes, and spices. The Bodrum Museum photographs show a museum reconstruction of hull stowage alongside original recovered ingots; the close-up seed photographs are modern specimens.

- [Institute of Nautical Archaeology — Uluburun Late Bronze Age Shipwreck Excavation](https://nauticalarch.org/projects/uluburun-late-bronze-age-shipwreck-excavation/)
- [Cemal Pulak, *The Uluburun Shipwreck and Late Bronze Age Trade*, 2008](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Navires/UluBurun/UluburunWreck-Pulak2008.pdf#page=8)

### {t_bot} · Flower morphology and the persistent calyx

*Punica granatum* is andromonoecious, bearing both functionally male (narrow, bell-shaped, short-styled) flowers that shed pollen and drop, and bisexual/hermaphrodite (fuller, vase-shaped, swollen-ovary) flowers capable of setting fruit. After pollination, the crinkled petals fall away while the thick, leathery calyx of fused sepals (typically 5–8 pointed lobes) remains attached at the apex of the developing fruit, forming its persistent crown. Different specimens illustrate the developmental stages.

- [University of Florida IFAS Extension — *The Pomegranate* (MG056)](https://ask.ifas.ufl.edu/publication/MG056)
- [Flower morphology and floral biology across pomegranate cultivars, *Horticulturae* 9(1):117](https://www.mdpi.com/2311-7524/9/1/117)

### {t_seed} · Internal fruit architecture and seed anatomy

Botanically, the pomegranate is a leathery-skinned berry (*balausta*) divided by pale papery membranes (*septa*) into chambers arranged in two offset tiers. Each edible ruby bead is a seed encased in a **sarcotesta**—the fleshy, translucent outer layer of the seed coat filled with sweet-tart juice and anthocyanin pigments (commonly referred to as an aril in culinary usage). Beneath it lies a firmer lignified inner seed coat surrounding the embryo; variations in inner-coat lignification across cultivars explain differences between soft-seeded and hard-seeded varieties.

- [Pomegranate genome and seed coat development, *The Plant Journal* (2017)](https://doi.org/10.1111/tpj.13625)
- [Seed hardness and seed-coat development across cultivars, *Horticulturae* 11(1):38](https://www.mdpi.com/2311-7524/11/1/38)

### {t_harv} · Non-climacteric harvest timing and cultivar variation

Pomegranates are **non-climacteric** fruits: they produce minimal ethylene and do not continue ripening or gaining sweetness after harvest. Growers evaluate readiness on the tree using cultivar skin color, slight flattening of the fruit’s sides, soluble solids (commonly **15–17° Brix** depending on cultivar), and titratable acidity (often dropping below **~1.85%** for standard varieties). Sudden swings from dry late-summer soil to heavy rain or irrigation can cause internal swelling to split the mature rind on the branch. Documented cultivars contrasted in the film include California’s tart-sweet, deep-crimson **‘Wonderful’**, Spain’s pale-skinned, sweet, soft-seeded **‘Mollar de Elche’** (DOP), and Turkmenistan’s balanced **‘Parfianka’**.

- [UC Davis Postharvest Technology Center — Pomegranate Produce Facts](https://postharvest.ucdavis.edu/produce-facts-sheets/pomegranate)
- [Cultivar comparisons (*Wonderful*, *Mollar de Elche*, *Parfianka*), *Horticulturae* / UC Agriculture](https://www.mdpi.com/2311-7524/9/1/117)

### {t_kit} · Kitchen preparation, juicing, and pomegranate molasses

Outer ridges on the rind correspond to internal pale septa; shallow scoring along those ridges opens the fruit cleanly without bursting the seeds. In cold water, air-trapping spongy pith floats while dense juice-filled seeds sink. Gentle pressing avoids crushing the pale pith and woody inner seed coats, which contain astringent tannins. Gently simmering strained juice in a wide pan evaporates water and concentrates natural sugars and citric acid; standard cooperative extension guidance notes roughly **4 cups of juice reducing to ~1 cup** of glossy pomegranate molasses over 45–90 minutes (some recipes add sugar and lemon juice, while traditional unsweetened reductions remain sharply tart).

- [University of Illinois Extension — Cutting and separating pomegranate arils in water](https://extension.illinois.edu/blogs/simply-nutritious-quick-and-delicious/2024-01-19-cut-pomegranates-confidence)
- [UC Master Food Preserver Program — Pomegranates: Juicing, Freezing, and Making Molasses](https://www.ucanr.edu/program/uc-master-food-preserver-program/article/pomegranates-juicing-freezing-and-making-molasses)

### {t_ret} · Return to the crown

The closing comparison links the persistent botanical calyx on the flower and fresh fruit with the hammered silver rim of Carter 469 as a visual observation, making no unverified claims about ancient beliefs or royal meals.

Full photographic attributions, Wikimedia Commons URLs, licenses, modifications, and music credits are listed in [Credits.txt](Credits.txt).
"""
    (LONG_DIR / "Sources.md").write_text(sources_md, encoding="utf-8")

    # 5. Two spacious, cleanly formatted End Credits PNG cards (8s each = 16s total)
    # Card 1: Photography Part 1 (first 16 photographs in 2 clean columns of 8)
    im1, g1 = la.base("FILM CREDITS   /   PHOTOGRAPHY (1 OF 2)", "The Journey of the Pomegranate")
    part1 = all_photo_entries[:16]
    for j, (label, _title, artist, _url, _lic) in enumerate(part1):
        col = j // 8
        row = j % 8
        x = 72 + col * 590
        y = 186 + row * 50
        la.txt(g1, x, y, label, 18, la.RED, False)
        la.txt(g1, x + 240, y, artist[:28], 18, la.INK, False)
    g1.line((72, 600, 1208, 600), fill=la.GOLD, width=2)
    la.txt(g1, 72, 622, "Photography via Wikimedia Commons   •   Full source links & CC / PD licenses in Credits.txt", 20, la.INK_MUTED, False)
    im1.save(LONG_DIR / "credits_1.png")

    # Card 2: Photography Part 2 (remaining 11 photographs) + Music, Map, Narration & Art
    im2, g2 = la.base("FILM CREDITS   /   PHOTOGRAPHY & PRODUCTION (2 OF 2)", "The Journey of the Pomegranate")
    part2 = all_photo_entries[16:]
    for j, (label, _title, artist, _url, _lic) in enumerate(part2):
        col = j // 6
        row = j % 6
        x = 72 + col * 590
        y = 184 + row * 46
        la.txt(g2, x, y, label, 18, la.RED, False)
        la.txt(g2, x + 240, y, artist[:28], 18, la.INK, False)

    g2.line((72, 474, 1208, 474), fill=la.GOLD, width=2)
    la.txt(g2, 72, 496, "Music:  “Healing” & “Lasting Hope” by Kevin MacLeod (incompetech.com)  —  CC BY 4.0", 20, la.INK, False)
    la.txt(g2, 72, 532, "Map:  Natural Earth 1:50m land (Public Domain)    •    Narration:  Kokoro Onyx (0.94×)", 20, la.INK, False)
    la.txt(g2, 72, 568, "Silver vase:  Original interpretive drawing after Howard Carter, vol. III, plate LXXIII A", 20, la.INK, False)
    la.txt(g2, 72, 606, "Research notes in Sources.md    •    Complete photo & music licenses in Credits.txt", 19, la.INK_MUTED, False)
    im2.save(LONG_DIR / "credits_2.png")

    print(f"Generated Credits.txt ({len(all_photo_entries)} photos), Chapters.txt, Narration.md, Sources.md, credits_1.png, credits_2.png")


if __name__ == "__main__":
    build_all()

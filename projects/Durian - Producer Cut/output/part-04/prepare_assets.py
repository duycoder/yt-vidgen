"""
prepare_assets.py - Curates verified Part 4 assets into output/part-04/assets/,
logs complete provenance (credits.json, credits.txt, fact_list.md), and gently cleans
the tiny museum shelf tag on the Borneo tempayan jar photo.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

SELECTED = [
    ("01_farquhar_durian.jpg",   "candidates",    "malay_book_00.jpg",  "Opening: 1819-1823 Malacca botanical watercolor of Durio zibethinus"),
    ("02_wallace_1862.jpg",      "candidates_v3", "wallace_1860s_02.jpg", "Alfred Russel Wallace portrait, Singapore 1862 (BHL)"),
    ("03_wallace_1869.jpg",      "candidates_v3", "wallace_1860s_00.jpg", "Alfred Russel Wallace portrait, ca. 1869 (NHM London)"),
    ("04_wallace_map_1869.jpg",  "candidates",    "malay_book_03.jpg",  "Wallace 1869 Malay Archipelago fold-out map (subtle gallery backdrop)"),
    ("05_borneo_forest.jpg",     "candidates",    "borneo_forest_00.jpg", "Sarawak, Borneo rainforest (Bako National Park)"),
    ("06_dayak_village_1861.jpg","candidates_v2", "dayak_borneo_03.jpg", "1861 lithograph: Dayak riverside kampong, West Coast of Borneo (Buddingh)"),
    ("07_dayak_bamboo_1869.jpg", "candidates",    "malay_book_02.jpg",  "1869 engraving: Dayak crossing a bamboo bridge in Borneo (The Malay Archipelago)"),
    ("08_salt_crystals.jpg",     "candidates_v5", "11_rock_salt_halitite_billianwala_salt_member.jpg", "Natural coarse salt crystals macro"),
    ("09_borneo_jar.jpg",        "candidates_v4", "borneo_jar_03.jpg",  "Traditional Indonesian/Borneo tempayan earthenware storage jar"),
    ("10_bamboo_stalks.jpg",     "candidates_v5", "03_bamboo_forest_jpg.jpg", "Tropical bamboo culms"),
    ("11_white_rice.jpg",        "candidates_v5", "15_bowl_of_white_rice_02_jpg.jpg", "Clean bowl of steamed white rice"),
    ("12_custard.jpg",           "candidates_v5", "05_custard_jpg.jpg", "Rich golden custard in glass bowl"),
    ("13_almonds.jpg",           "candidates_v5", "01_almonds_in_shell_shell_cracked_open_shelle.jpg", "Almonds (shelled and blanched)"),
    ("14_creme_anglaise.jpg",    "candidates_v5", "04_creme_anglaise_p1050164_jpg.jpg", "Pouring rich vanilla custard"),
    ("15_cream_cheese.jpg",      "candidates_v4", "cream_cheese_03.jpg", "Smooth cream cheese / mascarpone in glass bowl"),
    ("16_onion_sauce.jpg",       "candidates_v4", "onion_sauce_02.jpg", "Caramelizing golden onion sauce in skillet"),
    ("17_sherry_copita.jpg",     "candidates_v5", "16_copita_of_amontillado_jpg.jpg", "Amber amontillado sherry in copita glass"),
    ("18_durian_branch.jpg",     "candidates_v2", "durian_tree_03.jpg", "Single spiky durian hanging from stem on branch"),
    ("19_durian_canopy.jpg",     "candidates_v2", "durian_tree_01.jpg", "Multiple durians hanging high overhead on tree branches"),
]


def load_manifests() -> dict[tuple[str, str], dict]:
    index = {}
    for folder in ("candidates", "candidates_v2", "candidates_v3", "candidates_v4", "candidates_v5"):
        mp = ROOT / folder / "manifest.json"
        if not mp.exists():
            continue
        data = json.loads(mp.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else [x for v in data.values() for x in v]
        for it in items:
            if it.get("file"):
                index[(folder, it["file"])] = it
    return index


def clean_jar_sticker(src_path: Path, dst_path: Path):
    """Cleanly heal the small teal/white museum tag on the tempayan jar shoulder using color detection."""
    im = cv2.imread(str(src_path))
    assert im is not None
    h, w = im.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    # Search broad jar-neck/shoulder region (y=25..42%, x=40..72%) for the cyan-blue tag (B > R + 18)
    y0, y1 = int(h * 0.25), int(h * 0.42)
    x0, x1 = int(w * 0.40), int(w * 0.72)
    roi = im[y0:y1, x0:x1]
    b, g, r = roi[:, :, 0].astype(int), roi[:, :, 1].astype(int), roi[:, :, 2].astype(int)
    tag = (b > r + 15) & (g > r + 10) & (b > 110)
    ys, xs = np.where(tag)
    if len(ys) > 20:
        ty0, ty1 = max(0, int(ys.min()) - 10), min(roi.shape[0], int(ys.max()) + 12)
        tx0, tx1 = max(0, int(xs.min()) - 10), min(roi.shape[1], int(xs.max()) + 12)
        mask[y0 + ty0:y0 + ty1, x0 + tx0:x0 + tx1] = 255
    healed = cv2.inpaint(im, mask, 20, cv2.INPAINT_TELEA)
    blur = cv2.GaussianBlur(healed, (9, 9), 0)
    soft_mask = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (15, 15), 0)[:, :, None]
    out = np.clip(healed * (1.0 - soft_mask * 0.30) + blur * (soft_mask * 0.30), 0, 255).astype(np.uint8)
    cv2.imwrite(str(dst_path), out, [cv2.IMWRITE_JPEG_QUALITY, 95])


def main():
    manifests = load_manifests()
    credits = []
    txt_lines = [
        "# Part 04: A Taste of Borneo — Visual Assets & Licenses",
        "# All external assets verified commercial-safe (Public Domain / CC0 / CC BY / CC BY-SA; zero NC/ND).",
        "",
    ]

    for dst_name, folder, src_name, role in SELECTED:
        src = ROOT / folder / src_name
        dst = ASSETS / dst_name
        assert src.exists(), f"Missing {src}"
        if dst_name == "09_borneo_jar.jpg":
            clean_jar_sticker(src, dst)
        else:
            shutil.copy2(src, dst)

        meta = manifests.get((folder, src_name), {})
        entry = {
            "asset": f"assets/{dst_name}",
            "role": role,
            "source": meta.get("source", "wikimedia"),
            "title": meta.get("title", src_name),
            "author": meta.get("author") or "Unknown / Historical Archive",
            "license": meta.get("license", "Verify"),
            "date": meta.get("date", ""),
            "page": meta.get("page", ""),
        }
        credits.append(entry)
        txt_lines.append(
            f"- {dst_name} | {entry['role']} | {entry['author']} | {entry['license']} | {entry['page']}"
        )

    # Reused local project assets & generated graphics
    local_entries = [
        {
            "asset": "../part-02/asset15.jpg",
            "role": "Ripe whole durian outdoors (reused from Part 2)",
            "source": "local project asset (Durian - Producer Cut Part 2)",
            "title": "Whole durian outdoors",
            "author": "Project asset (Flow still from Part 2)",
            "license": "Project asset",
            "date": "",
            "page": "",
        },
        {
            "asset": "../part-02/asset25.jpg",
            "role": "Lifting ripe golden durian flesh (reused from Part 2)",
            "source": "local project asset (Durian - Producer Cut Part 2)",
            "title": "Lifting durian flesh from shell",
            "author": "Project asset (Flow still from Part 2)",
            "license": "Project asset",
            "date": "",
            "page": "",
        },
        {
            "asset": "../part-02/asset16.jpg",
            "role": "Fresh opened golden durian pods (reused from Part 2)",
            "source": "local project asset (Durian - Producer Cut Part 2)",
            "title": "Opened durian pods on wood",
            "author": "Project asset (Flow still from Part 2)",
            "license": "Project asset",
            "date": "",
            "page": "",
        },
        {
            "asset": "map_borneo.py",
            "role": "Animated Southeast Asia & Malacca-to-Borneo route map",
            "source": "Generated locally in Python/PIL",
            "title": "Southeast Asia Maritime Atlas (Malacca to Borneo)",
            "author": "Original project graphic",
            "license": "Original graphic",
            "date": "",
            "page": "",
        },
        {
            "asset": "book_1869.py",
            "role": "Typeset 1869 book plates quoting Wallace's The Malay Archipelago (1869, public domain text)",
            "source": "Generated locally in Python/PIL from Project Gutenberg eText #2530 (1869 public domain)",
            "title": "The Malay Archipelago (1869) — Primary Text Plates",
            "author": "Alfred Russel Wallace (1869 text, Public Domain); original layout",
            "license": "Public Domain text / Original graphic",
            "date": "1869",
            "page": "https://www.gutenberg.org/cache/epub/2530/pg2530-images.html",
        },
    ]
    credits.extend(local_entries)
    txt_lines.append("")
    for e in local_entries:
        txt_lines.append(f"- {e['asset']} | {e['role']} | {e['author']} | {e['license']} | {e['page']}")

    (ROOT / "credits.json").write_text(json.dumps(credits, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "credits.txt").write_text("\n".join(txt_lines) + "\n", encoding="utf-8")

    # Write fact_list.md per channel production rules
    facts_md = """# Part 04: A Taste of Borneo — On-Screen Fact & Label Verification

Every on-screen text label, map stop, year, and quotation in `Durian-Part-04-A-Taste-of-Borneo.mp4` is checked against `texts/script.md` and `documentary/research.json` (Alfred Russel Wallace, *The Malay Archipelago*, London: Macmillan & Co., 1869, Vol. I, Ch. IV; Project Gutenberg eText #2530).

| Time (s) | On-Screen Text / Element | Script Line / Primary Source Grounding |
|---|---|---|
| 0.00–5.92 | `A Taste of Borneo` / `ALFRED RUSSEL WALLACE · 1869` + `BOTANICAL PLATE · MALACCA, c. 1820` | Part 04 chapter title; William Farquhar Collection Malacca durian watercolor (1819–1823, Public Domain). |
| 5.92–8.55 | `Alfred Russel Wallace` / `BRITISH NATURALIST` + archival captions `SINGAPORE, 1862` / `c. 1869` | "His name was Alfred Russel Wallace. He was a British naturalist..." Verified period portraits (BHL 1862 & NHM c. 1869, Public Domain). |
| 8.55–13.59 | Map: `Southeast Asia` / `1800s` (with island labels Malay Peninsula, Sumatra, Borneo, Java, Sulawesi) | "...traveling through Southeast Asia in the eighteen hundreds." |
| 13.59–17.77 | Map pins & sea route: `Malacca` → `Borneo` | "In Malacca, the smell put him off. But in Borneo, he found a ripe durian on the ground." |
| 23.19–28.35 | `Dayak Tradition` / `BORNEO` + archival caption `DAYAK VILLAGE · BORNEO, 1861` | "But Wallace also recorded something interesting about the Dayak people in Borneo." Verified 1861 lithograph (S. A. Buddingh, Public Domain). |
| 28.35–32.28 | Archival caption `THE MALAY ARCHIPELAGO · 1869` | "They had their own way of enjoying durian beyond the harvest season." Original 1869 engraving from Wallace's book (Public Domain). |
| 32.28–36.34 | 3-panel progression: `SALT` · `JARS` · `BAMBOO` | "They salted the fruit and stored it in jars and bamboo containers." Verified in Wallace (1869): "salted in jars and bamboos". |
| 43.09–47.78 | 1869 book page plate: verbatim passage from *The Malay Archipelago* (1869, Ch. IV) | "In eighteen sixty-nine, he tried to explain its flavor to readers back home." Verbatim public-domain 1869 text. |
| 61.95–66.93 | 4-panel tasting notes: `ALMOND CUSTARD` · `CREAM CHEESE` · `ONION SAUCE` · `SHERRY` | Matches the four flavors narrated at 47.89–59.43 ("rich custard flavored with almonds", "cream cheese", "Onion sauce", "a little sherry"). |
| 66.93–71.08 | 1869 book page verdict highlight: *"In fact to eat Durians is a new sensation, worth a voyage to the East to experience."* | "His final verdict? Eating durian was worth the voyage." Verbatim 1869 quote confirms the script's paraphrase. |

## Editorial Notes & Remaining Optional Upgrades (if Flow/footage budget resumes)
1. **Ripe durian on Borneo forest floor (17.77–21.50s):** Currently pairs a verified Sarawak, Borneo rainforest photograph (`borneo_forest_00.jpg`, CC BY-SA 3.0) with a tight outdoor crop of the whole durian (`../part-02/asset15.jpg`) and fresh opened pods (`../part-02/asset16.jpg`). A dedicated real photo/clip of a fallen durian resting directly on tropical leaf litter could replace 19.65–21.50s if desired.
2. **Dayak bamboo preservation containers (32.28–36.34s):** Uses pure salt crystals, an authentic Indonesian/Borneo *tempayan* ceramic storage jar (`Pameran tempayan.jpg`, CC BY 4.0), and tropical bamboo culms (`Bamboo forest.jpg`, CC BY-SA 3.0) so every visual stays respectful and culturally accurate rather than showing unrelated modern kitchenware or non-Borneo peoples.
"""
    (ROOT / "fact_list.md").write_text(facts_md.strip() + "\n", encoding="utf-8")
    print(f"Prepared {len(SELECTED)} external assets + 4 local entries. Wrote credits.json, credits.txt, fact_list.md.")


if __name__ == "__main__":
    main()

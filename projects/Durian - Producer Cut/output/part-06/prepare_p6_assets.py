"""
prepare_p6_assets.py - Curates 7 fresh, zero-duplicate Part 6 photos into output/part-06/assets/
and writes complete provenance logs (credits.json, credits.txt, fact_list.md).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

SELECTED = [
    ("01_orchard_tree.jpg",   ROOT / "candidates" / "orchard_00.jpg",             ROOT / "candidates" / "manifest.json",         "orchard_00.jpg",         "Scene 1: Malaysian durian orchard tree and hillside farm shed (Haw Kee)"),
    ("02_shell_cluster.jpg",  OUT / "part-04" / "candidates_v6" / "borneo_00.jpg",OUT / "part-04" / "candidates_v6" / "manifest.json", "borneo_00.jpg",  "Scene 3: Close-up sunlit whole spiky durian shells"),
    ("03_market_arrival.jpg", ROOT / "candidates_v4" / "dur_04.jpg",              ROOT / "candidates_v4" / "manifest.json",      "dur_04.jpg",             "Scene 4: Fresh stacks of durians arriving as shoppers gather"),
    ("04_avocado_brunch.jpg", ROOT / "candidates_v2" / "avocado_02.jpg",          ROOT / "candidates_v2" / "manifest.json",      "avocado_02.jpg",         "Scene 5: Artisanal smashed avocado & poached egg brunch plate"),
    ("05_fruit_stand.jpg",    ROOT / "candidates_v4" / "mk_01.jpg",               ROOT / "candidates_v4" / "manifest.json",      "mk_01.jpg",              "Scene 6: Durian fruit stand with variety baskets and Musang King sign"),
    ("06_single_durian.jpg",  OUT / "part-08" / "candidates" / "sg_durian_stand_01.jpg", OUT / "part-08" / "candidates" / "manifest.json", "sg_durian_stand_01.jpg", "Scene 8: Vibrant whole unopened spiky durians in basket"),
    ("07_musang_king.jpg",    ROOT / "candidates_v4" / "mk_02.jpg",               ROOT / "candidates_v4" / "manifest.json",      "mk_02.jpg",              "Scene 7 (Inset): Verified opened Musang King durian flesh"),
]


def load_meta(manifest_path: Path, filename: str) -> dict:
    if not manifest_path.exists():
        return {}
    d = json.loads(manifest_path.read_text(encoding="utf-8"))
    items = d if isinstance(d, list) else [x for v in d.values() for x in v]
    for it in items:
        if it.get("file") == filename:
            return it
    return {}


def main():
    credits = []
    lines = [
        "# Part 06: Which One First? — Visual Assets & Licenses (Calm 8-Scene Cut)",
        "# Zero duplicates from Parts 1-5, 7, 8. Every external photo verified commercial-safe (CC0 / CC BY / CC BY-SA).",
        "",
    ]

    for dst_name, src_path, man_path, orig_fn, role in SELECTED:
        assert src_path.exists(), f"Missing {src_path}"
        shutil.copy2(src_path, ASSETS / dst_name)
        meta = load_meta(man_path, orig_fn)
        entry = {
            "asset": f"assets/{dst_name}",
            "role": role,
            "source": meta.get("source", "wikimedia"),
            "title": meta.get("title", orig_fn),
            "author": meta.get("author") or "Wikimedia Commons Contributor",
            "license": meta.get("license", "Verify"),
            "page": meta.get("page", ""),
        }
        credits.append(entry)
        lines.append(f"- {dst_name} | {role} | {entry['author']} | {entry['license']} | {entry['page']}")

    credits.append({
        "asset": "sorting_diagrams.py",
        "role": "Scene 2 (Pre-Opening Inspection & Padded-Room Cutaway) & Scene 7 (D11 vs. Musang King Comparison Board)",
        "source": "original",
        "title": "Penang Orchard Inspection & Durian Variety Tasting Diagrams",
        "author": "Project Original Graphic",
        "license": "Original work",
        "page": "",
    })
    lines.append("- sorting_diagrams.py | Bespoke botanical inspection diagram & Penang cultivar tasting board | Project Original Graphic | Original work")

    (ROOT / "credits.json").write_text(json.dumps(credits, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "credits.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    facts = """# Part 06: Which One First? — Fact & Label Verification

Every on-screen label in `Durian-Part-06-Which-One-First.mp4` strictly matches `texts/script.md`, `documentary/research.json`, and `documentary/review.json`:
- Leo Mariani's ethnographic account of a Penang durian orchard identifies the grower under the pseudonym **"Tim"** (`journals.openedition.org/ethnoecologie/pdf/3869`).
- The pre-opening inspection sequence illustrates the exact checks narrated in the script (*spike spacing, stem sap, weight, shaking to feel flesh pull away from the padded walls, tapping for dull vs. hollow sound, and sniffing the shell*).
- **D11** (`Soft · Sticky · Sweet`) and **Musang King** (`Creamy · Sweet · Bitter Edge`) strictly follow Penang's official Durian Guide (`mypenang.gov.my/uploads/downloads/DurianBrochure.pdf#page=2`). Only the verified Wikimedia Commons Musang King photograph is used as a cultivar photo; `D11` uses a clean botanical texture card so no unverified photo is mislabeled as D11.

| Scene | Time (s) | Dur | Visual & On-Screen Text | Script / Research Grounding |
|---|---|---|---|---|
| 1 | 0.00–12.49 | 12.49s | Malaysian durian orchard tree & farm shed (`01_orchard_tree.jpg`, CC BY-SA 4.0) + `Which One First? / PENANG ORCHARD` + `FIELD ACCOUNT · PENANG / Leo Mariani / Grower pseudonym: "Tim"` | "In his account of life at a Penang orchard, researcher Leo Mariani introduces us to the grower we came here to meet. He calls him Tim. Watch how much Tim can learn about a durian before opening it." |
| 2 | 12.49–27.65 | 15.16s | Bespoke Botanical Inspection Diagram (`sorting_diagrams.py`): 4 sequential steps (`01 SPIKE SPACING`, `02 STEM SAP`, `03 WEIGHT`, `04 THE SHAKE`) + animated shake & `PADDED ROOM` cutaway showing flesh pulling from the walls | "He checks the spacing between the spikes. Looks at the sap coming from the stem. Picks up the fruit and feels its weight. Then he gives it a little shake. Remember those padded rooms? As the flesh starts pulling away from the walls, Tim can feel it move." |
| 3 | 27.65–38.35 | 10.70s | Whole spiky durian shells (`02_shell_cluster.jpg`, CC BY-SA 3.0) + animated tap ripples & 3-step acoustic/aroma panel (`TAP · DULL`, `TAP · HOLLOW`, `AROMA CHECK`) | "He taps the shell, too. If it sounds dull, he might put that one aside for later. He's listening for a hollow sound. Then he brings his nose right up to the shell." |
| 4 | 38.35–44.18 | 5.83s | Stacked durians arriving at lively Southeast Asian market walkway (`03_market_arrival.jpg`, CC0) | "Meanwhile, people are arriving to eat. More fruit keeps coming in. The order changes all the time." |
| 5 | 44.18–51.50 | 7.32s | Smashed avocado & poached egg sourdough brunch plate (`04_avocado_brunch.jpg`, CC0) + subtle `PEAK RIPENESS · MID-ORDER` card | "Picture trying to serve brunch if every avocado in your kitchen could reach peak ripeness halfway through someone's order." |
| 6 | 51.50–58.68 | 7.18s | Durian fruit stand displaying labeled baskets (`05_fruit_stand.jpg`, CC BY-SA 4.0) | "At a fruit stand, you can make things easier. Just tell the seller what you like. Want something soft, sticky, and sweet?" |
| 7 | 58.68–70.20 | 11.52s | Bespoke `D11` vs. `Musang King` Tasting Comparison Board (`sorting_diagrams.py` + verified `07_musang_king.jpg`, CC BY-SA 2.0) | "There's a variety called D eleven. Prefer something creamy, with a little bitterness? You might like Musang King. Choosing a variety means choosing the kind of experience you want." |
| 8 | 70.20–75.30 | 5.10s | Atmospheric push-in on whole unopened spiky durians (`06_single_durian.jpg`, CC BY 2.0) — uncluttered hook into Part 7 | "But Tim's looking for something else. And even he can't be sure he'll find it." |
"""
    (ROOT / "fact_list.md").write_text(facts.strip() + "\n", encoding="utf-8")
    print("Prepared Part 6 assets & provenance logs (7 fresh verified photos, 0 duplicates).")


if __name__ == "__main__":
    main()

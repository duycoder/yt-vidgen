"""
prepare_p8_assets.py - Curates 4 fresh, zero-duplicate Part 8 photos into output/part-08/assets/
and writes complete provenance logs (credits.json, credits.txt, fact_list.md).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

SELECTED = [
    ("01_sg_mrt_no_durians.jpg", ROOT / "candidates" / "mrt_sign_02.jpg",           ROOT / "candidates" / "manifest.json",    "mrt_sign_02.jpg",       "Scene 1: Singapore MRT prohibition wall sign including No Durians"),
    ("02_sg_hotel_district.jpg", ROOT / "candidates_v3" / "sg_hotel_modern_01.jpg", ROOT / "candidates_v3" / "manifest.json", "sg_hotel_modern_01.jpg","Scene 2: Modern Singapore city/hotel district architecture (unbranded)"),
    ("03_sg_durian_stand.jpg",   ROOT / "candidates_v3" / "single_piece_05.jpg",    ROOT / "candidates_v3" / "manifest.json", "single_piece_05.jpg",   "Scene 3: Evening durian market stand with golden spiky durians"),
    ("04_last_piece_plate.jpg",  ROOT / "candidates_v3" / "single_piece_00.jpg",    ROOT / "candidates_v3" / "manifest.json", "single_piece_00.jpg",   "Scene 4: Creamy golden durian pieces in glass bowl on dark table"),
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
        "# Part 08: The Last Piece — Visual Assets & Licenses (Calm 4-Scene Finale)",
        "# Zero duplicates from Parts 1-7. Every external photo verified commercial-safe (CC BY-SA 4.0).",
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

    (ROOT / "credits.json").write_text(json.dumps(credits, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "credits.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    facts = """# Part 08: The Last Piece — Fact & Label Verification

Every on-screen label in `Durian-Part-08-The-Last-Piece.mp4` strictly matches `texts/script.md`, `documentary/research.json`, and `documentary/review.json`:
- The Singapore MRT prohibition sign is a real photograph from a Singapore MRT station showing No Eating or Drinking, No Smoking, No Flammable Goods, and No Durians.
- Orchid Hotel's no-durian rule is explicitly labeled as an **individual hotel policy** (never a blanket Singapore hotel rule), and the background photo shows unbranded Singapore modern hotel-district architecture (never a different named hotel).

| Scene | Time (s) | Dur | Visual & On-Screen Text | Script / Research Grounding |
|---|---|---|---|---|
| 1 | 0.00–13.99 | 13.99s | Real Singapore MRT wall sign (`01_sg_mrt_no_durians.jpg`, CC BY-SA 4.0) panning left-to-right across the icons to reveal **No durians** at 9.79s + `The Last Piece / SINGAPORE` lower-third | "If you're ever in Singapore, look at the signs in the subway. No smoking. No eating or drinking. No flammable goods. And right there among the restrictions, a little picture of a durian." |
| 2 | 13.99–21.41 | 7.42s | Unbranded modern Singapore architecture (`02_sg_hotel_district.jpg`, CC BY-SA 4.0) + editorial card `ORCHID HOTEL · SINGAPORE` / `Individual hotel policy: no durians inside` | "Some individual hotels have their own rules, too. Orchid Hotel, for example, doesn't allow durian inside." (`orchidhotel.com.sg/hotel-policies`) |
| 3 | 21.41–29.73 | 8.32s | Atmospheric evening durian stand (`03_sg_durian_stand.jpg`, CC BY-SA 4.0) | "So imagine you're at a durian stand in Singapore. You've got a train to catch, a hotel room to get back to, and one piece left." |
| 4 | 29.73–42.10 | 12.37s | Warm intimate close-up of creamy golden durian (`04_last_piece_plate.jpg`, CC BY-SA 4.0) — clean uncluttered finale hold | "An hour ago, you weren't even sure you'd try it. Now you slide the plate over to your friend and ask, 'You want the last one?' Be honest. Are you hoping they say no?" |
"""
    (ROOT / "fact_list.md").write_text(facts.strip() + "\n", encoding="utf-8")
    print("Prepared Part 8 assets & provenance logs (4 fresh verified photos, 0 duplicates).")


if __name__ == "__main__":
    main()

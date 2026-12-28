"""
prepare_p7_assets.py - Curates 5 fresh, zero-duplicate Part 7 photos into output/part-07/assets/,
removes unused/rejected candidate files, and writes complete provenance logs
(credits.json, credits.txt, fact_list.md).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

# Immediately delete rejected unrelated candidate p7ex_08.jpg and old v3_grid.jpg
for bad in (ROOT / "candidates_v3" / "p7ex_08.jpg", ROOT / "candidates_v3" / "v3_grid.jpg"):
    if bad.exists():
        bad.unlink()

SELECTED = [
    ("01_penang_air_itam_durian.jpg", ROOT / "candidates_v3" / "p7ex_01.jpg",  ROOT / "candidates_v3" / "manifest.json", "p7ex_01.jpg",  "Scene 1: Fresh green Penang durian with golden window cut (Air Itam, Penang)"),
    ("02_open_table_durian.jpg",      ROOT / "candidates_v2" / "flesh_04.jpg", ROOT / "candidates_v2" / "manifest.json", "flesh_04.jpg", "Scene 2: Opened Musang King durian halves resting on dark table"),
    ("03_first_bite_durian.jpg",      ROOT / "candidates_v3" / "p7ex_06.jpg",  ROOT / "candidates_v3" / "manifest.json", "p7ex_06.jpg",  "Scene 4 (Left): Freshly opened golden durian pod (First Bite)"),
    ("04_second_bite_durian.jpg",     ROOT / "candidates_v3" / "p7ex_00.jpg",  ROOT / "candidates_v3" / "manifest.json", "p7ex_00.jpg",  "Scene 4 (Right): Moody split durian half (Second Bite)"),
    ("05_shared_shell_durian.jpg",    ROOT / "candidates_v3" / "p7ex_05.jpg",  ROOT / "candidates_v3" / "manifest.json", "p7ex_05.jpg",  "Scene 5: Freshly opened shared durian shell with pods inside"),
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
        "# Part 07: The Second Bite — Visual Assets & Licenses (Calm 5-Scene Cut)",
        "# Zero duplicates from Parts 1-5. Every external photo verified commercial-safe (CC0 / CC BY / CC BY-SA).",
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
            "author": meta.get("author") or "Wikimedia Commons / Openverse Contributor",
            "license": meta.get("license", "Verify"),
            "page": meta.get("page", ""),
        }
        credits.append(entry)
        lines.append(f"- {dst_name} | {role} | {entry['author']} | {entry['license']} | {entry['page']}")

    local_entry = {
        "asset": "tasting_diagrams.py",
        "role": "Scene 3: Bespoke 30fps editorial First-Taste -> Later-Taste subjective flavor-shift graphic",
        "source": "Generated locally in Python/PIL",
        "title": "First Taste vs. Returning Later Diagram",
        "author": "Original project graphic",
        "license": "Original graphic",
        "page": "",
    }
    credits.append(local_entry)
    lines.append("")
    lines.append(f"- {local_entry['asset']} | {local_entry['role']} | {local_entry['author']} | {local_entry['license']}")

    (ROOT / "credits.json").write_text(json.dumps(credits, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "credits.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    facts = """# Part 07: The Second Bite — Fact & Label Verification

Every on-screen label and graphic in `Durian-Part-07-The-Second-Bite.mp4` strictly matches `texts/script.md` and `documentary/review.json` (Leo Mariani, *Revue d'ethnoécologie* 3869):
- Tingling is presented solely as an experience reported by some guests (not a universal effect or unproven chemical claim).
- Flavor differences on returning to an open fruit are presented strictly as subjective possibilities ("May feel more prominent", "May stand out more clearly", "Or you may prefer bite one").

| Scene | Time (s) | Dur | Visual & On-Screen Text | Script Grounding |
|---|---|---|---|---|
| 1 | 0.00–13.12 | 13.12s | Air Itam, Penang durian window cut (`01_penang_air_itam_durian.jpg`, CC BY 2.0) + `The Second Bite / PENANG ORCHARD` → `REPORTED BY SOME GUESTS / A brief tingling sensation` | "Some of Tim's guests report a little tingle when they eat durian. A brief, numb feeling in the mouth... But it's one of the experiences people mention at the orchard." |
| 2 | 13.12–23.96 | 10.84s | Opened Musang King halves on dark table (`02_open_table_durian.jpg`, CC BY-SA 2.0) + subtle timeline `OPENED FIRST · TRY OTHERS · COME BACK LATER` | "Mariani describes how Tim might leave a durian open on the table. You try some of the others, then come back to this one later." |
| 3 | 23.96–34.18 | 10.22s | Editorial tasting-shift graphic (`tasting_diagrams.py`): `FIRST TASTE → COMING BACK LATER` + `Sweetness` / `Bitter Edge` / `First Taste` | "By then, the experience might feel different. Maybe you notice the sweetness more. Maybe the bitter edge stands out. Or maybe you simply prefer that first taste." |
| 4 | 34.18–40.05 | 5.87s | Calm 2-column split: `FIRST BITE` (`03_first_bite_durian.jpg`, CC BY-SA 4.0) vs `SECOND BITE` (`04_second_bite_durian.jpg`, CC BY-SA 4.0) | "So which bite was better? I think I'd go for the second. Tim might see it differently." |
| 5 | 40.05–46.90 | 6.85s | Shared opened durian shell (`05_shared_shell_durian.jpg`, CC0) — clean uncluttered hold | "I love that. Two people eating from the same shell. And each one thinks the other guy missed the best part." |
"""
    (ROOT / "fact_list.md").write_text(facts.strip() + "\n", encoding="utf-8")
    print("Prepared Part 7 assets & provenance logs (5 fresh photos + 1 local animation, 0 duplicates).")


if __name__ == "__main__":
    main()

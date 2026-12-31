"""Second pass: fetch remaining Wikimedia Commons categories for King/LongCut photography."""
import json, re, time
from pathlib import Path
import requests

OUT = Path(__file__).parent / "King" / "LongCut" / "media"
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "VidgenPomegranateDoc/1.0 (https://commons.wikimedia.org/; educational documentary)"}

ALLOWED_LICENSES = (
    "cc0", "public domain", "pd", "cc by 4.0", "cc by-sa 4.0",
    "cc by 3.0", "cc by-sa 3.0", "cc by 2.0", "cc by-sa 2.0",
    "cc-by-sa-4.0", "cc-by-4.0", "cc-by-sa-3.0", "cc-by-3.0",
)

def clean_html(s):
    return " ".join(re.sub(r"<[^>]+>", " ", s or "").split())

def license_ok(short):
    low = (short or "").lower()
    return ("nc" not in low and "nd" not in low) and any(t in low for t in ALLOWED_LICENSES)

def parse_pages(pages, min_w=1200):
    out = []
    for p in pages.values():
        infos = p.get("imageinfo") or []
        if not infos: continue
        ii = infos[0]
        if ii.get("mime") not in ("image/jpeg", "image/png"): continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < min_w or h < 800: continue
        meta = ii.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        lic_url = clean_html(meta.get("LicenseUrl", {}).get("value", ""))
        artist = clean_html(meta.get("Artist", {}).get("value", ""))
        desc = clean_html(meta.get("ImageDescription", {}).get("value", ""))
        if not license_ok(lic): continue
        title = p.get("title", "")
        low = (title + " " + desc).lower()
        if any(b in low for b in ("ai-generated", "midjourney", "watercolor", "painting", "engraving", "illustration", "stamp", "logo", "diagram", "svg", "drawing", "map")):
            continue
        out.append({
            "title": title, "width": w, "height": h, "aspect": round(w/h, 2),
            "url": ii["url"], "descriptionurl": ii.get("descriptionurl", ""),
            "license": lic, "license_url": lic_url, "artist": artist[:120], "description": desc[:220],
        })
    out.sort(key=lambda x: (1 if 1.15 <= x["aspect"] <= 1.85 else 0, min(x["width"], 4500)), reverse=True)
    return out

def from_cat(cat, limit=40):
    r = requests.get(API, params={
        "action": "query", "generator": "categorymembers",
        "gcmtitle": f"Category:{cat}", "gcmtype": "file", "gcmlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "format": "json",
    }, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return parse_pages(r.json().get("query", {}).get("pages", {}))

def from_search(q, limit=25):
    r = requests.get(API, params={
        "action": "query", "generator": "search", "gsrsearch": q,
        "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "format": "json",
    }, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return parse_pages(r.json().get("query", {}).get("pages", {}))

QUERIES = {
    "uluburun_ingot": ("search", "Uluburun copper ingot"),
    "kas_coast": ("cat", "Kaş"),
    "unripe_cat": ("cat", "Punica granatum (unripe fruit)"),
    "fruit_cat": ("cat", "Punica granatum (fruit)"),
    "cut_cat": ("cat", "Cut pomegranates"),
    "seeds_cat": ("cat", "Pomegranate seeds"),
    "juice_cat": ("cat", "Pomegranate juice"),
    "molasses_cat": ("cat", "Pomegranate molasses"),
    "trees_cat": ("cat", "Punica granatum (trees)"),
    "dishes_cat": ("cat", "Food with pomegranates"),
    "market_search": ("search", "pomegranates market"),
    "press_search": ("search", "pomegranate juicer"),
}

if __name__ == "__main__":
    prev = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
    for slot, (mode, q) in QUERIES.items():
        try:
            hits = from_cat(q) if mode == "cat" else from_search(q)
        except Exception as e:
            print(f"ERR {slot}: {e}")
            hits = []
        prev[slot] = hits[:12]
        print(f"\n=== {slot} ({len(hits)} ok) ===")
        for i, h in enumerate(hits[:6]):
            print(f"  [{i}] {h['title']} | {h['width']}x{h['height']} ({h['aspect']}) | {h['license']} | {h['artist'][:36]} | {h['description'][:60]}")
        time.sleep(0.25)
    (OUT / "candidates.json").write_text(json.dumps(prev, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nUpdated candidates.json")

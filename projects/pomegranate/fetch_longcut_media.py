"""Search Wikimedia Commons categories & clean file queries for King/LongCut photography."""
import json, re, time
from pathlib import Path
import requests

OUT = Path(__file__).parent / "King" / "LongCut" / "media"
OUT.mkdir(parents=True, exist_ok=True)

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "VidgenPomegranateDoc/1.0 (https://commons.wikimedia.org/; educational documentary)"}

ALLOWED_LICENSES = (
    "cc0", "public domain", "pd", "cc by 4.0", "cc by-sa 4.0",
    "cc by 3.0", "cc by-sa 3.0", "cc by 2.0", "cc by-sa 2.0",
    "cc-by-sa-4.0", "cc-by-4.0", "cc-by-sa-3.0", "cc-by-3.0",
)

def clean_html(s):
    if not s:
        return ""
    return " ".join(re.sub(r"<[^>]+>", " ", s).split())

def license_ok(short):
    low = (short or "").lower()
    if "nc" in low or "nd" in low:
        return False
    return any(tok in low for tok in ALLOWED_LICENSES)

def parse_pages(pages, min_w=1200):
    results = []
    for p in pages.values():
        infos = p.get("imageinfo") or []
        if not infos:
            continue
        ii = infos[0]
        if ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < min_w or h < 800:
            continue
        meta = ii.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        lic_url = clean_html(meta.get("LicenseUrl", {}).get("value", ""))
        artist = clean_html(meta.get("Artist", {}).get("value", ""))
        desc = clean_html(meta.get("ImageDescription", {}).get("value", ""))
        if not license_ok(lic):
            continue
        title = p.get("title", "")
        low_all = (title + " " + desc).lower()
        if any(bad in low_all for bad in ("ai-generated", "midjourney", "watercolor", "painting", "engraving", "illustration", "stamp", "logo", "diagram", "svg", "drawing", "map")):
            continue
        results.append({
            "title": title,
            "width": w,
            "height": h,
            "aspect": round(w / h, 2),
            "url": ii["url"],
            "descriptionurl": ii.get("descriptionurl", ""),
            "license": lic,
            "license_url": lic_url,
            "artist": artist[:120],
            "description": desc[:200],
        })
    results.sort(key=lambda x: (1 if 1.15 <= x["aspect"] <= 1.85 else 0, min(x["width"], 4500)), reverse=True)
    return results

def from_category(cat, limit=30):
    params = {
        "action": "query",
        "generator": "categorymembers",
        "gcmtitle": f"Category:{cat}",
        "gcmtype": "file",
        "gcmlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "format": "json",
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return parse_pages(r.json().get("query", {}).get("pages", {}))

def from_search(query, limit=20):
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "format": "json",
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return parse_pages(r.json().get("query", {}).get("pages", {}))

QUERIES = {
    "uluburun_cat": ("cat", "Uluburun shipwreck"),
    "kas_coast": ("search", "intitle:Kas Turkey coast"),
    "flower_buds": ("cat", "Punica granatum (buds)"),
    "flowers": ("cat", "Punica granatum (flowers)"),
    "unripe_fruit": ("cat", "Unripe Punica granatum fruit"),
    "fruit_on_tree": ("cat", "Punica granatum (fruit on trees)"),
    "cross_section": ("search", "intitle:pomegranate section"),
    "cut_half": ("search", "intitle:pomegranate half"),
    "arils": ("search", "intitle:pomegranate arils"),
    "seeds_bowl": ("search", "intitle:pomegranate seeds bowl"),
    "orchard": ("search", "intitle:pomegranate orchard"),
    "harvest": ("search", "intitle:pomegranates"),
    "white_yellow_pom": ("search", "intitle:pomegranate yellow"),
    "juice_press": ("search", "intitle:pomegranate juice"),
    "pomegranate_food": ("search", "intitle:pomegranate salad"),
    "molasses": ("search", "intitle:pomegranate molasses"),
}

if __name__ == "__main__":
    catalog = {}
    for slot, (mode, q) in QUERIES.items():
        try:
            hits = from_category(q) if mode == "cat" else from_search(q)
        except Exception as e:
            print(f"ERR {slot}: {e}")
            hits = []
        catalog[slot] = hits[:10]
        print(f"\n=== {slot} ({len(hits)} ok) ===")
        for i, h in enumerate(hits[:6]):
            print(f"  [{i}] {h['title']} | {h['width']}x{h['height']} ({h['aspect']}) | {h['license']} | {h['artist'][:38]}")
        time.sleep(0.25)
    (OUT / "candidates.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nSaved candidates.json")

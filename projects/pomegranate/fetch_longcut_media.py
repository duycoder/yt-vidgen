"""Search and download verified openly licensed Wikimedia Commons photographs for King/LongCut."""
import json, re, time, urllib.parse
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
    s = re.sub(r"<[^>]+>", " ", s)
    return " ".join(s.split())

def license_ok(short):
    low = (short or "").lower()
    if "nc" in low or "nd" in low:
        return False
    return any(tok in low for tok in ALLOWED_LICENSES)

def search_commons(query, limit=12, min_w=1200):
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
    pages = r.json().get("query", {}).get("pages", {})
    results = []
    for p in pages.values():
        infos = p.get("imageinfo") or []
        if not infos:
            continue
        ii = infos[0]
        mime = ii.get("mime", "")
        if mime not in ("image/jpeg", "image/png"):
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
        # Exclude AI-generated or drawings/maps when looking for real photography
        title = p.get("title", "")
        low_all = (title + " " + desc).lower()
        if any(bad in low_all for bad in ("ai-generated", "midjourney", "dall-e", "stable diffusion", "watercolor", "painting", "engraving", "illustration", "stamp")):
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
    # Prefer landscape photos with good resolution
    results.sort(key=lambda x: (1 if 1.15 <= x["aspect"] <= 1.9 else 0, min(x["width"], 4000)), reverse=True)
    return results

SLOTS = {
    "uluburun_ingot": 'Uluburun copper ingot oxhide Bodrum',
    "uluburun_jars": 'Uluburun amphora OR pithos OR cargo Bodrum',
    "turkey_coast": 'Kaş Lycia Mediterranean coast Turkey sea rocky',
    "flower_bud": '"Punica granatum" bud OR calyx flower closeup',
    "tree_bloom": '"Punica granatum" flowers tree branch',
    "young_fruit": '"Punica granatum" young OR unripe OR green fruit',
    "ripening_branch": 'pomegranate fruit hanging tree leaves',
    "cross_section": 'pomegranate cross section OR cut half membranes',
    "arils_macro": 'pomegranate arils closeup OR macro seeds translucent',
    "orchard": 'pomegranate orchard trees',
    "harvest_basket": 'pomegranates harvest OR basket OR crate market',
    "pale_cultivar": 'white OR yellow OR pink pomegranate fruit cultivar',
    "hands_open": 'opening OR cutting pomegranate hands kitchen',
    "bowl_seeds": 'pomegranate seeds bowl',
    "juicer_press": 'pomegranate juice press OR squeezing',
    "kitchen_dish": 'pomegranate seeds dish OR roasted OR salad kitchen',
}

if __name__ == "__main__":
    catalog = {}
    for slot, q in SLOTS.items():
        try:
            hits = search_commons(q, limit=14)
        except Exception as e:
            print(f"ERR {slot}: {e}")
            hits = []
        catalog[slot] = hits[:6]
        print(f"\n=== {slot} ({len(hits)} ok) ===")
        for i, h in enumerate(hits[:4]):
            print(f"  [{i}] {h['title']} | {h['width']}x{h['height']} ({h['aspect']}) | {h['license']} | {h['artist'][:40]}")
        time.sleep(0.3)
    (OUT / "candidates.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nSaved candidates.json")

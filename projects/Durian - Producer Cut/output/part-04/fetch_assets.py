"""
Fetch verified free Public Domain / CC0 / CC-BY / CC-BY-SA archival and photographic
candidates from Wikimedia Commons for Durian - Producer Cut, Part 4 (A Taste of Borneo).

Zero paid APIs, zero AI generation, strict commercial-safe license filtering (no NC/ND).
Saves candidate images and complete provenance metadata to candidates/manifest.json.
"""
from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

OUT_DIR = Path(__file__).resolve().parent / "candidates"
OUT_DIR.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; local documentary edit)"}
ALLOWED_LICENSE_PATTERNS = (
    "public domain", "pd", "cc0", "cc-zero",
    "cc by", "cc-by", "attribution",
)
FORBIDDEN_LICENSE_PATTERNS = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted", "all rights reserved")


def strip_html(s: str | None) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def is_commercial_safe(lic: str) -> bool:
    low = (lic or "").lower()
    if not low:
        return False
    if any(bad in low for bad in FORBIDDEN_LICENSE_PATTERNS):
        return False
    return any(ok in low for ok in ALLOWED_LICENSE_PATTERNS)


def fetch_by_titles(titles: list[str]) -> list[dict]:
    """Fetch exact File:... pages from Wikimedia Commons."""
    r = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        headers=UA,
        timeout=30,
        params={
            "action": "query",
            "titles": "|".join(titles),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 2000,
            "format": "json",
        },
    )
    r.raise_for_status()
    pages = r.json().get("query", {}).get("pages", {}).values()
    return _parse_pages(pages)


def search_commons(query: str, limit: int = 8) -> list[dict]:
    """Search Wikimedia Commons bitmaps with size preference."""
    r = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        headers=UA,
        timeout=30,
        params={
            "action": "query",
            "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap",
            "gsrnamespace": 6,
            "gsrlimit": limit,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 2000,
            "format": "json",
        },
    )
    r.raise_for_status()
    pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    return _parse_pages(pages)


def _parse_pages(pages) -> list[dict]:
    out = []
    for p in pages:
        if "missing" in p:
            continue
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii:
            continue
        mime = ii.get("mime", "")
        if not mime.startswith("image/") or "svg" in mime or "tiff" in mime and not ii.get("thumburl"):
            continue
        em = ii.get("extmetadata", {})
        lic = strip_html(em.get("LicenseShortName", {}).get("value"))
        if not is_commercial_safe(lic):
            continue
        w, h = ii.get("width") or 0, ii.get("height") or 0
        if w < 600 or h < 450:
            continue
        # Prefer thumburl <= 2000px if original is huge or tiff; otherwise original url
        dl_url = ii.get("thumburl") if (w > 2200 or "tiff" in mime or "png" in mime and w > 1800) else ii.get("url")
        if not dl_url:
            dl_url = ii.get("url")
        out.append({
            "title": p.get("title", ""),
            "url": dl_url,
            "original_url": ii.get("url"),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title', ''))}",
            "width": w,
            "height": h,
            "mime": mime,
            "license": lic,
            "author": strip_html(em.get("Artist", {}).get("value"))[:180],
            "date": strip_html(em.get("DateTimeOriginal", {}).get("value"))[:80],
            "description": strip_html(em.get("ImageDescription", {}).get("value"))[:260],
        })
    return out


EXACT_SLOTS = {
    "wallace_portrait": [
        "File:Alfred Russel Wallace 1862 - Project Gutenberg eText 15997.png",
        "File:Alfred Russel Wallace, ca. 1869.jpg",
        "File:Alfred Russel Wallace - Project Gutenberg eText 15997.jpg",
    ],
    "malay_book": [
        "File:Malay Archipelago title page.jpg",
        "File:Map of Malay Archipelago Wallace 1869.jpg",
        "File:Malay Archipelago Dyak crossing a bamboo bridge.jpg",
        "File:Doorean; Durio stercorae; D. zibethina Linn (William Farquhar Collection, 1819–1823).jpg",
        "File:Durio zibethinus; Doorian; Boorong Brass Brass (William Farquhar Collection, 1819–1823).jpg",
    ],
}

SEARCH_SLOTS = {
    "wallace_extra": [
        "Alfred Russel Wallace 1862 OR 1869 portrait",
    ],
    "malacca_archive": [
        "Malacca 19th century engraving OR painting",
        "Malacca old river OR street historical",
    ],
    "borneo_forest": [
        "Borneo rainforest Sarawak river landscape",
        "Durio zibethinus fruit ground OR fallen OR forest",
    ],
    "dayak_archive": [
        "COLLECTIE TROPENMUSEUM Dajak Borneo",
        "Dayak Borneo bamboo OR longhouse OR basket",
        "tempoyak durian",
        "Borneo ceramic jar OR tempayan OR martavan",
    ],
    "salt_jars_bamboo_rice": [
        "bamboo container OR bamboo tube traditional food Southeast Asia",
        "coarse sea salt wooden bowl OR jar",
        "steamed white rice bowl traditional",
        "earthenware clay storage jars traditional Asia",
    ],
    "almond_custard": [
        "custard bowl almonds dessert",
        "creme caramel OR vanilla custard spoon",
    ],
    "cream_cheese": [
        "cream cheese bowl spread knife",
        "mascarpone OR cream cheese close up",
    ],
    "onion_sauce": [
        "onion sauce OR caramelized onion gravy pan",
        "french onion sauce OR soubise sauce",
    ],
    "sherry": [
        "sherry glass amber wine",
        "oloroso sherry glass",
    ],
    "durian_tree": [
        "Durio zibethinus tree fruit hanging",
        "durian fruits hanging tree branch",
    ],
}


def download_item(item: dict, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 10000:
        return True
    try:
        r = requests.get(item["url"], headers=UA, timeout=30)
        if r.status_code != 200:
            # fallback to original_url
            r = requests.get(item["original_url"], headers=UA, timeout=30)
        if r.status_code == 200 and len(r.content) > 5000:
            dest.write_bytes(r.content)
            return True
    except Exception as e:
        print(f"  download err {dest.name}: {e}")
    return False


def main():
    manifest: dict[str, list[dict]] = {}

    for slot, titles in EXACT_SLOTS.items():
        print(f"\n=== EXACT: {slot} ===")
        items = fetch_by_titles(titles)
        kept = []
        for idx, it in enumerate(items):
            ext = ".png" if "png" in it["mime"] else ".jpg"
            fname = f"{slot}_{idx:02d}{ext}"
            ok = download_item(it, OUT_DIR / fname)
            if ok:
                it["file"] = fname
                kept.append(it)
                print(f"  OK {fname} ({it['width']}x{it['height']}) [{it['license']}] {it['title']}")
            time.sleep(0.2)
        manifest[slot] = kept

    for slot, queries in SEARCH_SLOTS.items():
        print(f"\n=== SEARCH: {slot} ===")
        seen = set()
        kept = []
        for q in queries:
            try:
                items = search_commons(q, limit=6)
            except Exception as e:
                print(f"  search err ({q}): {e}")
                continue
            for it in items:
                if it["title"] in seen:
                    continue
                seen.add(it["title"])
                # prefer landscape or decent resolution
                ratio = it["width"] / max(it["height"], 1)
                if slot not in ("wallace_extra", "malay_book") and ratio < 0.75:
                    continue
                fname = f"{slot}_{len(kept):02d}.jpg"
                if download_item(it, OUT_DIR / fname):
                    it["file"] = fname
                    kept.append(it)
                    print(f"  OK {fname} ({it['width']}x{it['height']}) [{it['license']}] {it['title']}")
                time.sleep(0.25)
                if len(kept) >= 6:
                    break
            if len(kept) >= 6:
                break
        manifest[slot] = kept

    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    total = sum(len(v) for v in manifest.values())
    print(f"\nDone! Saved {total} verified candidates to {OUT_DIR}")


if __name__ == "__main__":
    main()

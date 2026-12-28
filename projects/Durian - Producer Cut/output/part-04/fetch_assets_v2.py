"""
Targeted verified free-license asset fetcher (v2) for Durian - Producer Cut Part 4.
Uses Wikimedia Commons Categories + clean searches + Openverse (strictly PD/CC0/CC-BY/CC-BY-SA).
Zero paid APIs, zero AI generation. Logs complete attribution & license metadata.
"""
from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

OUT_DIR = Path(__file__).resolve().parent / "candidates_v2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution", "pdm", "by", "by-sa")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted", "all rights reserved")


def clean(s: str | None) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def safe_lic(lic: str) -> bool:
    low = (lic or "").lower().strip()
    if not low:
        return False
    if any(b in low for b in FORBIDDEN):
        return False
    return any(a in low for a in ALLOWED)


def _get_json(url: str, params: dict, retries: int = 3) -> dict:
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=UA, params=params, timeout=30)
            if r.status_code == 429:
                time.sleep(2.5 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if attempt == retries - 1:
                print(f"  API error {url}: {e}")
                return {}
            time.sleep(1.5)
    return {}


def _parse_commons(pages, min_w: int = 700, min_h: int = 450) -> list[dict]:
    out = []
    for p in pages:
        if "missing" in p:
            continue
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii:
            continue
        mime = ii.get("mime", "")
        if not mime.startswith("image/") or "svg" in mime or "gif" in mime:
            continue
        em = ii.get("extmetadata", {})
        lic = clean(em.get("LicenseShortName", {}).get("value"))
        if not safe_lic(lic):
            continue
        w, h = ii.get("width") or 0, ii.get("height") or 0
        if w < min_w or h < min_h:
            continue
        url = ii.get("thumburl") if (w > 2200 or "tiff" in mime or "tif" in mime) else ii.get("url")
        if not url:
            url = ii.get("url")
        out.append({
            "source": "wikimedia",
            "title": p.get("title", ""),
            "url": url,
            "original_url": ii.get("url"),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title', ''))}",
            "width": w,
            "height": h,
            "mime": mime,
            "license": lic,
            "author": clean(em.get("Artist", {}).get("value"))[:180],
            "date": clean(em.get("DateTimeOriginal", {}).get("value"))[:80],
            "description": clean(em.get("ImageDescription", {}).get("value"))[:260],
        })
    return out


def commons_category(cat: str, limit: int = 20, min_w: int = 700, min_h: int = 450) -> list[dict]:
    data = _get_json("https://commons.wikimedia.org/w/api.php", {
        "action": "query",
        "generator": "categorymembers",
        "gcmtitle": cat if cat.startswith("Category:") else f"Category:{cat}",
        "gcmtype": "file",
        "gcmlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 2000,
        "format": "json",
    })
    pages = list(data.get("query", {}).get("pages", {}).values())
    return _parse_commons(pages, min_w=min_w, min_h=min_h)


def commons_search(query: str, limit: int = 12, min_w: int = 700, min_h: int = 450) -> list[dict]:
    data = _get_json("https://commons.wikimedia.org/w/api.php", {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 2000,
        "format": "json",
    })
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    return _parse_commons(pages, min_w=min_w, min_h=min_h)


def openverse_search(query: str, limit: int = 10, landscape: bool = True) -> list[dict]:
    params = {
        "q": query,
        "page_size": limit,
        "license": "cc0,pdm,by,by-sa",
    }
    if landscape:
        params["aspect_ratio"] = "wide"
    data = _get_json("https://api.openverse.org/v1/images/", params)
    out = []
    for x in data.get("results", []):
        w, h = x.get("width") or 0, x.get("height") or 0
        if w and w < 900:
            continue
        if w and h and landscape and w / h < 1.15:
            continue
        lic = f"{(x.get('license') or '').upper()} {x.get('license_version') or ''}".strip()
        if not safe_lic(lic):
            continue
        out.append({
            "source": "openverse",
            "title": (x.get("title") or "")[:140],
            "url": x.get("url"),
            "original_url": x.get("url"),
            "page": x.get("foreign_landing_url") or x.get("url"),
            "width": w,
            "height": h,
            "mime": "image/jpeg",
            "license": lic,
            "author": (x.get("creator") or "")[:140],
            "date": "",
            "description": (x.get("title") or "")[:200],
        })
    return out


def download(item: dict, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 8000:
        return True
    for u in (item["url"], item.get("original_url")):
        if not u:
            continue
        try:
            r = requests.get(u, headers=UA, timeout=30)
            if r.status_code == 429:
                time.sleep(3.0)
                r = requests.get(u, headers=UA, timeout=30)
            if r.status_code == 200 and len(r.content) > 6000:
                ct = r.headers.get("content-type", "")
                if "html" in ct.lower():
                    continue
                dest.write_bytes(r.content)
                return True
        except Exception as e:
            print(f"    dl err {dest.name}: {e}")
    return False


JOBS = [
    ("wallace_portrait", [
        ("cat", "Alfred Russel Wallace", 20, 400, 450),
        ("cat", "Photographs of Alfred Russel Wallace", 15, 400, 450),
        ("wsearch", "Alfred Russel Wallace portrait", 10, 400, 450),
    ], 6, False),
    ("book_1869", [
        ("cat", "The Malay Archipelago", 20, 600, 450),
        ("wsearch", "Malay Archipelago Wallace 1869", 10, 600, 450),
    ], 5, False),
    ("durian_ground", [
        ("wsearch", "durian ground fallen", 10, 900, 600),
        ("wsearch", "durian fruit forest", 10, 900, 600),
        ("ov", "durian fruit forest ground", 8, True),
        ("cat", "Durio zibethinus", 20, 900, 600),
    ], 6, True),
    ("durian_tree", [
        ("wsearch", "durian tree fruit hanging", 12, 900, 600),
        ("wsearch", "Durio zibethinus tree", 12, 900, 600),
        ("ov", "durian tree hanging", 8, True),
    ], 6, True),
    ("dayak_borneo", [
        ("wsearch", "COLLECTIE TROPENMUSEUM Dajak Borneo", 12, 700, 500),
        ("cat", "Dayak people", 15, 800, 550),
        ("wsearch", "Sarawak Dayak longhouse", 10, 800, 550),
    ], 6, False),
    ("tempoyak_jars_bamboo", [
        ("cat", "Tempoyak", 12, 700, 500),
        ("wsearch", "tempoyak durian", 10, 700, 500),
        ("wsearch", "Borneo earthenware jar", 10, 700, 500),
        ("wsearch", "bamboo tube cooking traditional", 10, 800, 550),
        ("ov", "bamboo containers jars traditional", 8, True),
    ], 8, True),
    ("salt_and_rice", [
        ("wsearch", "coarse sea salt bowl", 8, 900, 600),
        ("ov", "sea salt bowl", 6, True),
        ("ov", "steamed white rice bowl", 6, True),
        ("wsearch", "white rice bowl", 8, 900, 600),
    ], 6, True),
    ("almond_custard", [
        ("ov", "custard dessert almonds", 8, True),
        ("ov", "vanilla custard bowl", 8, True),
        ("cat", "Custard", 15, 900, 600),
        ("wsearch", "almond custard", 8, 800, 550),
    ], 6, True),
    ("cream_cheese", [
        ("ov", "cream cheese bowl", 8, True),
        ("ov", "cream cheese spread", 8, True),
        ("cat", "Cream cheese", 12, 900, 600),
    ], 6, True),
    ("onion_sauce", [
        ("ov", "caramelized onions pan", 8, True),
        ("ov", "onion sauce gravy", 8, True),
        ("cat", "Caramelized onions", 12, 900, 600),
        ("wsearch", "onion sauce", 10, 800, 550),
    ], 6, True),
    ("sherry", [
        ("ov", "sherry wine glass", 8, True),
        ("cat", "Sherry", 15, 900, 600),
        ("wsearch", "sherry glass", 10, 800, 550),
    ], 6, True),
]


def main():
    manifest = {}
    for slot, steps, max_keep, prefer_landscape in JOBS:
        print(f"\n=== {slot} ===")
        seen = set()
        kept = []
        for step in steps:
            if len(kept) >= max_keep:
                break
            kind = step[0]
            if kind == "cat":
                _, name, lim, mw, mh = step
                cands = commons_category(name, lim, mw, mh)
            elif kind == "wsearch":
                _, q, lim, mw, mh = step
                cands = commons_search(q, lim, mw, mh)
            else:
                _, q, lim, land = step
                cands = openverse_search(q, lim, land)
            # Filter & sort landscape-first when requested
            if prefer_landscape:
                cands.sort(key=lambda c: (0 if (c["width"] and c["height"] and c["width"] >= c["height"]) else 1, -(c["width"] or 0)))
            for c in cands:
                if len(kept) >= max_keep:
                    break
                key = c["page"]
                if key in seen:
                    continue
                seen.add(key)
                if prefer_landscape and c["width"] and c["height"] and c["width"] / c["height"] < 1.0:
                    continue
                fname = f"{slot}_{len(kept):02d}.jpg"
                if download(c, OUT_DIR / fname):
                    c["file"] = fname
                    kept.append(c)
                    print(f"  OK {fname} ({c['width']}x{c['height']}) [{c['source']} | {c['license']}] {c['title'][:75]}")
                time.sleep(0.35)
        manifest[slot] = kept

    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTOTAL SAVED: {sum(len(v) for v in manifest.values())}")


if __name__ == "__main__":
    main()

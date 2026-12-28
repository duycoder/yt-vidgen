"""
Laser-targeted Wikimedia Commons Category & Search fetcher (v3) for Part 4 remaining slots.
Strictly commercial-safe (Public Domain / CC0 / CC BY / CC BY-SA, zero NC/ND).
"""
from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

OUT_DIR = Path(__file__).resolve().parent / "candidates_v3"
OUT_DIR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted", "all rights reserved")


def clean(s: str | None) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def safe_lic(lic: str) -> bool:
    low = (lic or "").lower().strip()
    return bool(low) and not any(b in low for b in FORBIDDEN) and any(a in low for a in ALLOWED)


def api(params: dict) -> dict:
    for attempt in range(3):
        try:
            r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, params=params, timeout=25)
            if r.status_code == 429:
                time.sleep(3.0 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            print(f"  api err: {e}", flush=True)
            time.sleep(1.5)
    return {}


def parse_pages(pages, min_w=700, min_h=450) -> list[dict]:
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
        url = ii.get("thumburl") if (w > 1920 or "tif" in mime) else ii.get("url")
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


def by_cat(cat: str, limit=25, min_w=700, min_h=450):
    d = api({
        "action": "query", "generator": "categorymembers",
        "gcmtitle": f"Category:{cat}", "gcmtype": "file", "gcmlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    return parse_pages(d.get("query", {}).get("pages", {}).values(), min_w, min_h)


def by_search(q: str, limit=15, min_w=700, min_h=450):
    d = api({
        "action": "query", "generator": "search",
        "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    return parse_pages(pages, min_w, min_h)


def by_titles(titles: list[str], min_w=350, min_h=350):
    d = api({
        "action": "query", "titles": "|".join(titles),
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    return parse_pages(d.get("query", {}).get("pages", {}).values(), min_w, min_h)


def download(item: dict, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 5000:
        return True
    for u in (item["url"], item.get("original_url")):
        if not u:
            continue
        try:
            r = requests.get(u, headers=UA, timeout=25)
            if r.status_code == 429:
                time.sleep(3.0)
                r = requests.get(u, headers=UA, timeout=25)
            if r.status_code == 200 and len(r.content) > 5000 and "html" not in r.headers.get("content-type", "").lower():
                dest.write_bytes(r.content)
                return True
        except Exception as e:
            print(f"    dl err {dest.name}: {e}", flush=True)
    return False


SLOTS = [
    ("wallace_1860s", [
        ("titles", [
            "File:Alfred Russel Wallace 1862 - Project Gutenberg eText 15997.png",
            "File:Alfred Russel Wallace, ca. 1869.jpg",
            "File:Alfred Russel Wallace 1895.jpg",
            "File:Alfred Russel Wallace - Project Gutenberg eText 15997.jpg",
            "File:Alfred Russel Wallace 1862.jpg",
            "File:Alfred Russel Wallace 1878.jpg",
            "File:Alfred Russel Wallace.jpg",
        ]),
        ("search", "Alfred Russel Wallace 1862", 8, 350, 400),
        ("search", "Alfred Russel Wallace 1869", 8, 350, 400),
        ("cat", "Photographs of Alfred Russel Wallace", 20, 400, 450),
    ], 5, False),
    ("durian_fallen", [
        ("search", "durian ground", 12, 800, 500),
        ("search", "fallen durian", 10, 800, 500),
        ("search", "Durio zibethinus fruit", 15, 900, 600),
        ("cat", "Durio zibethinus", 20, 900, 600),
    ], 5, True),
    ("borneo_jars_bamboo", [
        ("search", "COLLECTIE TROPENMUSEUM tempajan", 10, 600, 450),
        ("search", "COLLECTIE TROPENMUSEUM martavan", 10, 600, 450),
        ("search", "COLLECTIE TROPENMUSEUM bamboe Borneo", 10, 600, 450),
        ("search", "Dayak jar Borneo", 10, 600, 450),
        ("search", "bamboo container food", 10, 800, 550),
        ("cat", "Bamboo containers", 15, 700, 500),
    ], 6, False),
    ("sea_salt", [
        ("cat", "Sea salt", 20, 900, 600),
        ("search", "coarse sea salt bowl", 10, 900, 600),
    ], 4, True),
    ("custard", [
        ("cat", "Custard", 20, 900, 600),
        ("cat", "Crème caramel", 15, 900, 600),
        ("search", "vanilla custard", 12, 900, 600),
        ("search", "almond custard", 10, 800, 550),
    ], 5, True),
    ("cream_cheese", [
        ("cat", "Cream cheese", 20, 900, 600),
        ("cat", "Mascarpone", 15, 900, 600),
    ], 5, True),
    ("onion_sauce", [
        ("cat", "Caramelized onions", 15, 900, 600),
        ("cat", "Onion sauces", 15, 800, 550),
        ("search", "caramelized onion sauce", 12, 800, 550),
        ("search", "onion gravy", 12, 800, 550),
    ], 5, True),
    ("sherry", [
        ("cat", "Glasses of sherry", 20, 800, 550),
        ("cat", "Sherry", 20, 900, 600),
        ("search", "oloroso sherry glass", 12, 800, 550),
    ], 5, True),
]


def main():
    manifest = {}
    for slot, steps, max_keep, landscape in SLOTS:
        print(f"\n=== {slot} ===", flush=True)
        seen = set()
        kept = []
        for step in steps:
            if len(kept) >= max_keep:
                break
            kind = step[0]
            if kind == "titles":
                cands = by_titles(step[1])
            elif kind == "cat":
                cands = by_cat(step[1], step[2], step[3], step[4])
            else:
                cands = by_search(step[1], step[2], step[3], step[4])
            if landscape:
                cands = [c for c in cands if c["width"] >= c["height"]]
                cands.sort(key=lambda c: -c["width"])
            for c in cands:
                if len(kept) >= max_keep:
                    break
                if c["page"] in seen:
                    continue
                seen.add(c["page"])
                fname = f"{slot}_{len(kept):02d}.jpg"
                if download(c, OUT_DIR / fname):
                    c["file"] = fname
                    kept.append(c)
                    print(f"  OK {fname} ({c['width']}x{c['height']}) [{c['license']}] {c['title'][:80]}", flush=True)
                time.sleep(0.35)
        manifest[slot] = kept
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTOTAL V3 SAVED: {sum(len(v) for v in manifest.values())}", flush=True)


if __name__ == "__main__":
    main()

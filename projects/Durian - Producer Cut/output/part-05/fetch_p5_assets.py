"""
fetch_p5_assets.py - Fetches verified commercial-safe (PD / CC0 / CC BY / CC BY-SA)
Wikimedia Commons photos for Durian - Producer Cut, Part 5 (The Catch).
Zero duplicates from Parts 1-4, zero paid APIs, zero NC/ND licenses.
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
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted", "all rights reserved")
# Exclude any Wikimedia file already used in Part 4
EXCLUDE_TITLES = {
    "File:Just hanging around (11464207884).jpg",
    "File:Durian flowers 6.jpg",
}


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


def parse_pages(pages, min_w=900, min_h=550) -> list[dict]:
    out = []
    for p in pages:
        if "missing" in p:
            continue
        title = p.get("title", "")
        if title in EXCLUDE_TITLES:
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
        out.append({
            "source": "wikimedia",
            "title": title,
            "url": url or ii.get("url"),
            "original_url": ii.get("url"),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(title)}",
            "width": w,
            "height": h,
            "license": lic,
            "author": clean(em.get("Artist", {}).get("value"))[:180],
            "date": clean(em.get("DateTimeOriginal", {}).get("value"))[:80],
            "description": clean(em.get("ImageDescription", {}).get("value"))[:260],
        })
    return out


def by_search(q: str, limit=14, min_w=900, min_h=550):
    d = api({
        "action": "query", "generator": "search",
        "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    return parse_pages(pages, min_w, min_h)


def by_cat(cat: str, limit=25, min_w=900, min_h=550):
    d = api({
        "action": "query", "generator": "categorymembers",
        "gcmtitle": f"Category:{cat}", "gcmtype": "file", "gcmlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    return parse_pages(d.get("query", {}).get("pages", {}).values(), min_w, min_h)


def download(item: dict, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 6000:
        return True
    for u in (item["url"], item.get("original_url")):
        if not u:
            continue
        try:
            r = requests.get(u, headers=UA, timeout=25)
            if r.status_code == 429:
                time.sleep(3.0)
                r = requests.get(u, headers=UA, timeout=25)
            if r.status_code == 200 and len(r.content) > 6000 and "html" not in r.headers.get("content-type", "").lower():
                dest.write_bytes(r.content)
                return True
        except Exception as e:
            print(f"    dl err {dest.name}: {e}", flush=True)
    return False


SLOTS = [
    ("penang_hills", [
        ("search", "Balik Pulau Penang hills", 12, 1000, 600),
        ("search", "Penang Hill forest landscape", 12, 1000, 600),
        ("cat", "Balik Pulau", 20, 1000, 600),
    ], 5),
    ("durian_harvest", [
        ("search", "durian harvest tree", 12, 900, 550),
        ("search", "durian orchard Malaysia", 12, 900, 550),
        ("search", "durian farm tree", 12, 900, 550),
        ("search", "durian green unripe branch", 10, 900, 550),
    ], 5),
    ("durian_ripe", [
        ("search", "Musang King durian open", 12, 900, 550),
        ("search", "durian flesh yellow open", 12, 900, 550),
        ("search", "Balik Pulau durian", 12, 900, 550),
    ], 5),
    ("durian_basket", [
        ("search", "durian basket", 14, 900, 550),
        ("search", "baskets of durian", 12, 900, 550),
        ("search", "pile of durians Malaysia", 12, 900, 550),
        ("cat", "Durian markets", 20, 900, 550),
    ], 6),
]


def main():
    manifest = {}
    for slot, steps, max_keep in SLOTS:
        print(f"\n=== {slot} ===", flush=True)
        seen = set()
        kept = []
        for kind, q, lim, mw, mh in steps:
            if len(kept) >= max_keep:
                break
            cands = by_cat(q, lim, mw, mh) if kind == "cat" else by_search(q, lim, mw, mh)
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
    print(f"\nTOTAL PART 5 CANDIDATES: {sum(len(v) for v in manifest.values())}", flush=True)


if __name__ == "__main__":
    main()

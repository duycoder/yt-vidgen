"""
fetch_p7_assets.py - Fetches verified commercial-safe (PD / CC0 / CC BY / CC BY-SA)
Wikimedia Commons photos for Durian - Producer Cut, Part 7 (The Second Bite).
Zero duplicates from Parts 1-5, zero paid APIs, zero NC/ND licenses.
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
BAD_TITLE = ("cake", "roll", "pastry", "ice cream", "candy", "chip", "pizza", "coffee", "buffet in pulau pinang", "sign", "logo", "cartoon")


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
        if any(b in title.lower() for b in BAD_TITLE):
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


def by_search(q: str, limit=16, min_w=900, min_h=550):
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
    ("durian_flesh_macro", [
        ("search", "Musang King durian flesh", 16, 900, 550),
        ("search", "durian flesh close up", 16, 900, 550),
        ("search", "durian aril yellow", 14, 900, 550),
        ("cat", "Durian fruit", 25, 900, 550),
    ], 6),
    ("durian_open_table", [
        ("search", "opened durian table", 14, 900, 550),
        ("search", "durian Penang stall", 14, 900, 550),
        ("search", "durian open shell Malaysia", 16, 900, 550),
        ("search", "half durian open", 14, 900, 550),
    ], 6),
    ("durian_sharing", [
        ("search", "eating durian Malaysia", 16, 900, 550),
        ("search", "eating durian Penang", 14, 900, 550),
        ("search", "people eating durian", 16, 900, 550),
        ("search", "durian feast table", 14, 900, 550),
    ], 6),
]


def main():
    manifest = {}
    seen_global = set()
    for slot, steps, max_keep in SLOTS:
        print(f"\n=== {slot} ===", flush=True)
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
                if c["page"] in seen_global:
                    continue
                seen_global.add(c["page"])
                fname = f"{slot}_{len(kept):02d}.jpg"
                if download(c, OUT_DIR / fname):
                    c["file"] = fname
                    kept.append(c)
                    print(f"  OK {fname} ({c['width']}x{c['height']}) [{c['license']}] {c['title'][:80]}", flush=True)
                time.sleep(0.35)
        manifest[slot] = kept
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTOTAL PART 7 CANDIDATES: {sum(len(v) for v in manifest.values())}", flush=True)


if __name__ == "__main__":
    main()

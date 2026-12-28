"""
fetch_p8_assets.py - Fetches verified commercial-safe (PD / CC0 / CC BY / CC BY-SA)
Wikimedia Commons photos for Durian - Producer Cut, Part 8 (The Last Piece).
Zero duplicates from Parts 1-7, zero paid APIs, zero NC/ND licenses.
"""
from __future__ import annotations

import html, json, re, time
from pathlib import Path
from urllib.parse import quote
import requests

OUT = Path(__file__).resolve().parent / "candidates"
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted")


def clean(s): return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()
def safe(lic):
    low = (lic or "").lower().strip()
    return bool(low) and not any(b in low for b in FORBIDDEN) and any(a in low for a in ALLOWED)


def api(params):
    for attempt in range(3):
        try:
            r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, params=params, timeout=25)
            if r.status_code == 429:
                time.sleep(3.0 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            print("api err:", e, flush=True)
            time.sleep(1.5)
    return {}


def parse_pages(pages, min_w=700, min_h=450):
    out = []
    for p in pages:
        if "missing" in p: continue
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii: continue
        mime = ii.get("mime", "")
        if not mime.startswith("image/") or "svg" in mime or "gif" in mime: continue
        em = ii.get("extmetadata", {})
        lic = clean(em.get("LicenseShortName", {}).get("value"))
        if not safe(lic):
            print(f"  SKIP [{lic}] {p.get('title','')[:60]}", flush=True)
            continue
        w, h = ii.get("width") or 0, ii.get("height") or 0
        if w < min_w or h < min_h: continue
        url = ii.get("thumburl") if (w > 1920 or "tif" in mime) else ii.get("url")
        out.append({
            "source": "wikimedia", "title": p.get("title", ""),
            "url": url or ii.get("url"), "original_url": ii.get("url"),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title',''))}",
            "width": w, "height": h, "license": lic,
            "author": clean(em.get("Artist", {}).get("value"))[:160],
        })
    return out


def by_titles(titles, min_w=600, min_h=400):
    d = api({"action": "query", "titles": "|".join(titles), "prop": "imageinfo",
             "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600, "format": "json"})
    return parse_pages(d.get("query", {}).get("pages", {}).values(), min_w, min_h)


def by_search(q, limit=14, min_w=900, min_h=550):
    d = api({"action": "query", "generator": "search", "gsrsearch": f"{q} filetype:bitmap",
             "gsrnamespace": 6, "gsrlimit": limit, "prop": "imageinfo",
             "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600, "format": "json"})
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    return parse_pages(pages, min_w, min_h)


def dl(c, dest: Path):
    if dest.exists() and dest.stat().st_size > 5000: return True
    for u in (c["url"], c.get("original_url")):
        if not u: continue
        try:
            r = requests.get(u, headers=UA, timeout=25)
            if r.status_code == 200 and len(r.content) > 5000 and "html" not in r.headers.get("content-type","").lower():
                dest.write_bytes(r.content)
                return True
        except Exception as e:
            print("  dl err:", dest.name, e, flush=True)
    return False


SLOTS = [
    ("mrt_sign", [
        ("titles", [
            "File:Singapore MRT Fines.jpg",
            "File:Singapore Prohibition-signs-03.jpg",
            "File:新加坡地鐵裡的提示禁止號誌包含禁止榴槤.jpg",
        ]),
        ("search", "Singapore MRT no durian sign", 10, 700, 450),
    ], 5, False),
    ("sg_hotel_street", [
        ("search", "Tanjong Pagar Singapore dusk", 10, 1000, 600),
        ("search", "Singapore evening street skyline hotel", 10, 1000, 600),
        ("search", "Singapore Chinatown night street", 10, 1000, 600),
    ], 4, True),
    ("sg_durian_stand", [
        ("titles", [
            "File:Durian stall in Singapore.jpg",
            "File:Durian stall.JPG",
            "File:Durian at market in Singapore 01 - Dec 17, 2011.jpg",
        ]),
        ("search", "Geylang durian Singapore", 12, 900, 550),
        ("search", "durian stall Singapore", 12, 900, 550),
    ], 5, True),
    ("last_piece", [
        ("search", "durian flesh plate", 14, 900, 550),
        ("search", "durian seed pulp", 14, 900, 550),
        ("search", "durian piece plate", 14, 900, 550),
        ("search", "durian aril", 14, 900, 550),
    ], 5, True),
]

manifest = {}
seen = set()
for slot, steps, lim, land in SLOTS:
    print(f"\n=== {slot} ===", flush=True)
    kept = []
    for step in steps:
        if len(kept) >= lim: break
        cands = by_titles(step[1]) if step[0] == "titles" else by_search(step[1], step[2], step[3], step[4])
        if land:
            cands = [c for c in cands if c["width"] >= c["height"]]
            cands.sort(key=lambda c: -c["width"])
        for c in cands:
            if len(kept) >= lim: break
            if c["page"] in seen: continue
            seen.add(c["page"])
            fn = f"{slot}_{len(kept):02d}.jpg"
            if dl(c, OUT / fn):
                c["file"] = fn
                kept.append(c)
                print(f"  OK {fn} ({c['width']}x{c['height']}) [{c['license']}] {c['title'][:75]}", flush=True)
            time.sleep(0.3)
    manifest[slot] = kept
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print("TOTAL P8:", sum(len(v) for v in manifest.values()), flush=True)

"""
Surgical v4 Wikimedia Commons fetcher for clean editorial & Tropenmuseum Borneo assets.
Uses exact culinary/archival terms (bamboe koker, martavan/tempayan, fleur de sel,
nasi putih, creme anglaise, mascarpone, oloroso/amontillado) to avoid retail packaging.
Strictly PD / CC0 / CC BY / CC BY-SA (zero NC/ND).
"""
from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

OUT_DIR = Path(__file__).resolve().parent / "candidates_v4"
OUT_DIR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted", "all rights reserved")
BAD_TITLE = ("supermarket", "carton", "tub", "package", "packaging", "label", "bottle of", "chip", "chocolate", "cookie", "bar ", "sign", "menu", "logo")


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
        if not url:
            url = ii.get("url")
        out.append({
            "source": "wikimedia",
            "title": title,
            "url": url,
            "original_url": ii.get("url"),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(title)}",
            "width": w,
            "height": h,
            "mime": mime,
            "license": lic,
            "author": clean(em.get("Artist", {}).get("value"))[:180],
            "date": clean(em.get("DateTimeOriginal", {}).get("value"))[:80],
            "description": clean(em.get("ImageDescription", {}).get("value"))[:260],
        })
    return out


def by_search(q: str, limit=12, min_w=650, min_h=450):
    d = api({
        "action": "query", "generator": "search",
        "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    return parse_pages(pages, min_w, min_h)


def by_cat(cat: str, limit=20, min_w=800, min_h=550):
    d = api({
        "action": "query", "generator": "categorymembers",
        "gcmtitle": f"Category:{cat}", "gcmtype": "file", "gcmlimit": limit,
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
    ("bamboo_tube", [
        ("search", "COLLECTIE TROPENMUSEUM bamboekoker Borneo", 10, 600, 400),
        ("search", "COLLECTIE TROPENMUSEUM koker bamboe Borneo", 10, 600, 400),
        ("search", "lemang bamboo", 10, 900, 600),
    ], 4, False),
    ("borneo_jar", [
        ("search", "COLLECTIE TROPENMUSEUM tempajan Borneo", 10, 500, 450),
        ("search", "COLLECTIE TROPENMUSEUM martavan Borneo", 10, 500, 450),
        ("search", "martaban jar", 10, 700, 550),
        ("search", "tempayan", 10, 700, 550),
    ], 4, False),
    ("salt_bowl", [
        ("cat", "Fleur de sel", 15, 900, 600),
        ("search", "fleur de sel bowl", 10, 900, 600),
        ("search", "sea salt wooden spoon", 10, 900, 600),
    ], 4, True),
    ("white_rice", [
        ("search", "bowl of white rice", 12, 900, 600),
        ("search", "nasi putih bowl", 10, 900, 600),
        ("cat", "Bowls of rice", 20, 900, 600),
    ], 4, True),
    ("durian_floor", [
        ("search", "durian grass", 10, 900, 600),
        ("search", "durian ground leaves", 10, 900, 600),
        ("search", "durian whole fruit Malaysia", 12, 900, 600),
    ], 4, True),
    ("almond_custard", [
        ("search", "creme anglaise", 12, 900, 600),
        ("search", "almond custard", 10, 800, 550),
        ("cat", "Crème brûlée", 15, 900, 600),
        ("search", "vanilla custard bowl", 12, 900, 600),
    ], 4, True),
    ("cream_cheese", [
        ("cat", "Mascarpone", 15, 900, 600),
        ("search", "cream cheese bowl", 12, 900, 600),
        ("search", "cream cheese knife", 12, 900, 600),
    ], 4, True),
    ("onion_sauce", [
        ("search", "caramelized onions skillet", 12, 900, 600),
        ("search", "caramelized onions pan", 12, 900, 600),
        ("search", "onion gravy", 12, 800, 550),
        ("search", "sauce soubise", 10, 800, 550),
    ], 4, True),
    ("brown_sherry", [
        ("search", "oloroso sherry", 12, 800, 550),
        ("search", "amontillado sherry", 12, 800, 550),
        ("search", "copita sherry", 12, 800, 550),
        ("search", "pedro ximenez glass", 12, 800, 550),
    ], 4, True),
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
            cands = by_cat(step[1], step[2], step[3], step[4]) if step[0] == "cat" else by_search(step[1], step[2], step[3], step[4])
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
    print(f"\nTOTAL V4 SAVED: {sum(len(v) for v in manifest.values())}", flush=True)


if __name__ == "__main__":
    main()

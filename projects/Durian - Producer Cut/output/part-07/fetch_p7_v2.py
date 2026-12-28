"""
fetch_p7_v2.py - Targeted Openverse + Wikimedia Category fetcher for Part 7 (The Second Bite).
Strictly PD / CC0 / CC BY / CC BY-SA (zero NC/ND), landscape, zero duplicates from Parts 1-5.
"""
from __future__ import annotations

import html, json, re, time
from pathlib import Path
from urllib.parse import quote
import requests

OUT = Path(__file__).resolve().parent / "candidates_v2"
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution", "pdm", "by", "by-sa")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted")


def clean(s): return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()
def safe(lic):
    low = (lic or "").lower().strip()
    return bool(low) and not any(b in low for b in FORBIDDEN) and any(a in low for a in ALLOWED)


def openverse(q, limit=12):
    try:
        r = requests.get("https://api.openverse.org/v1/images/", headers=UA, timeout=25, params={
            "q": q, "page_size": limit, "license": "cc0,pdm,by,by-sa", "aspect_ratio": "wide",
        })
        r.raise_for_status()
        out = []
        for x in r.json().get("results", []):
            w, h = x.get("width") or 0, x.get("height") or 0
            if w and w < 900: continue
            if w and h and w / h < 1.1: continue
            lic = f"{(x.get('license') or '').upper()} {x.get('license_version') or ''}".strip()
            if not safe(lic): continue
            out.append({
                "source": "openverse", "title": (x.get("title") or "")[:140],
                "url": x.get("url"), "page": x.get("foreign_landing_url") or x.get("url"),
                "width": w, "height": h, "license": lic, "author": (x.get("creator") or "")[:140],
            })
        return out
    except Exception as e:
        print("ov err:", e, flush=True)
        return []


def commons_cat(cat, limit=30):
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=25, params={
            "action": "query", "generator": "categorymembers",
            "gcmtitle": f"Category:{cat}", "gcmtype": "file", "gcmlimit": limit,
            "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 1600, "format": "json",
        })
        r.raise_for_status()
        out = []
        for p in r.json().get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            if not ii or not ii.get("mime", "").startswith("image/") or "svg" in ii.get("mime", ""): continue
            em = ii.get("extmetadata", {})
            lic = clean(em.get("LicenseShortName", {}).get("value"))
            if not safe(lic): continue
            w, h = ii.get("width") or 0, ii.get("height") or 0
            if w < 900 or h < 600 or w < h: continue
            out.append({
                "source": "wikimedia", "title": p.get("title", ""),
                "url": ii.get("thumburl") if w > 1920 else ii.get("url"),
                "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title',''))}",
                "width": w, "height": h, "license": lic, "author": clean(em.get("Artist", {}).get("value"))[:140],
            })
        return out
    except Exception as e:
        print("cat err:", e, flush=True)
        return []


def dl(it, dest: Path):
    if dest.exists() and dest.stat().st_size > 6000: return True
    try:
        r = requests.get(it["url"], headers=UA, timeout=25)
        if r.status_code == 200 and len(r.content) > 6000 and "html" not in r.headers.get("content-type","").lower():
            dest.write_bytes(r.content)
            return True
    except Exception as e:
        print("dl err:", dest.name, e, flush=True)
    return False


SLOTS = [
    ("flesh", [("ov", "durian flesh close up"), ("ov", "musang king durian"), ("cat", "Durio zibethinus (fruit)")], 6),
    ("open_shell", [("ov", "opened durian shell"), ("ov", "durian table Malaysia"), ("ov", "penang durian")], 6),
    ("sharing", [("ov", "eating durian"), ("ov", "durian friends table"), ("ov", "durian stall eating")], 6),
]

manifest = {}
seen = set()
for slot, steps, lim in SLOTS:
    print(f"\n=== {slot} ===", flush=True)
    kept = []
    for kind, q in steps:
        if len(kept) >= lim: break
        cands = openverse(q, 10) if kind == "ov" else commons_cat(q, 25)
        for c in cands:
            if len(kept) >= lim: break
            if c["page"] in seen: continue
            seen.add(c["page"])
            fn = f"{slot}_{len(kept):02d}.jpg"
            if dl(c, OUT / fn):
                c["file"] = fn
                kept.append(c)
                print(f"  OK {fn} ({c['width']}x{c['height']}) [{c['source']}|{c['license']}] {c['title'][:70]}", flush=True)
            time.sleep(0.25)
    manifest[slot] = kept
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print("TOTAL V2:", sum(len(v) for v in manifest.values()), flush=True)

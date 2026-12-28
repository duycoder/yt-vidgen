"""Fetch modern Singapore evening skyline/hotel streetscape + intimate single durian piece candidates."""
import html, json, re, time
from pathlib import Path
from urllib.parse import quote
import requests

OUT = Path(__file__).resolve().parent / "candidates_v3"
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted")


def clean(s): return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()
def safe(lic):
    low = (lic or "").lower().strip()
    return bool(low) and not any(b in low for b in FORBIDDEN) and any(a in low for a in ALLOWED)


def commons_cat(cat, limit=25):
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
        if w < 1200 or h < 700 or w < h: continue
        out.append({
            "source": "wikimedia", "title": p.get("title", ""),
            "url": ii.get("thumburl") if w > 1920 else ii.get("url"),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title',''))}",
            "width": w, "height": h, "license": lic, "author": clean(em.get("Artist", {}).get("value"))[:160],
        })
    out.sort(key=lambda c: -c["width"])
    return out


def commons_search(q, limit=15):
    r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=25, params={
        "action": "query", "generator": "search", "gsrsearch": f"{q} filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": limit, "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600, "format": "json",
    })
    r.raise_for_status()
    pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    out = []
    for p in pages:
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
            "width": w, "height": h, "license": lic, "author": clean(em.get("Artist", {}).get("value"))[:160],
        })
    return out


def dl(c, dest: Path):
    if dest.exists() and dest.stat().st_size > 5000: return True
    r = requests.get(c["url"], headers=UA, timeout=25)
    if r.status_code == 200 and len(r.content) > 5000 and "html" not in r.headers.get("content-type","").lower():
        dest.write_bytes(r.content)
        return True
    return False


manifest = {}
seen = set()
for slot, fn_call, lim in [
    ("sg_modern", lambda: commons_cat("Singapore at night", 20), 4),
    ("sg_hotel_modern", lambda: commons_cat("Hotels in Singapore", 20), 4),
    ("single_piece", lambda: commons_search("durian pulp", 16) + commons_search("durian flesh", 16), 6),
]:
    print(f"\n=== {slot} ===", flush=True)
    kept = []
    for c in fn_call():
        if len(kept) >= lim: break
        if c["page"] in seen: continue
        if any(x in c["title"] for x in ("PJ DSC", "Duren.jpg", "Air Itam", "Pulau Pinang", "Magsaysay")): continue
        seen.add(c["page"])
        fn = f"{slot}_{len(kept):02d}.jpg"
        if dl(c, OUT / fn):
            c["file"] = fn
            kept.append(c)
            print(f"  OK {fn} ({c['width']}x{c['height']}) [{c['license']}] {c['title'][:75]}", flush=True)
        time.sleep(0.25)
    manifest[slot] = kept
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print("TOTAL V3:", sum(len(v) for v in manifest.values()), flush=True)

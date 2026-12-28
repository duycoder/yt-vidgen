"""Fetch Singapore evening streetscape and single durian piece candidates via Wikimedia Categories."""
import html, json, re, time
from pathlib import Path
from urllib.parse import quote
import requests

OUT = Path(__file__).resolve().parent / "candidates_v2"
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted")


def clean(s): return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()
def safe(lic):
    low = (lic or "").lower().strip()
    return bool(low) and not any(b in low for b in FORBIDDEN) and any(a in low for a in ALLOWED)


def commons_cat(cat, limit=30):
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
        if w < 1000 or h < 650 or w < h: continue
        out.append({
            "source": "wikimedia", "title": p.get("title", ""),
            "url": ii.get("thumburl") if w > 1920 else ii.get("url"),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title',''))}",
            "width": w, "height": h, "license": lic, "author": clean(em.get("Artist", {}).get("value"))[:160],
        })
    out.sort(key=lambda c: -c["width"])
    return out


def dl(c, dest: Path):
    if dest.exists() and dest.stat().st_size > 5000: return True
    r = requests.get(c["url"], headers=UA, timeout=25)
    if r.status_code == 200 and len(r.content) > 5000 and "html" not in r.headers.get("content-type","").lower():
        dest.write_bytes(r.content)
        return True
    return False


SLOTS = [
    ("sg_night", ["Tanjong Pagar", "Singapore at night"], 5),
    ("last_piece", ["Durio zibethinus (fruit)", "Durian"], 8),
]

manifest = {}
seen = set()
for slot, cats, lim in SLOTS:
    print(f"\n=== {slot} ===", flush=True)
    kept = []
    for cat in cats:
        if len(kept) >= lim: break
        for c in commons_cat(cat, 30):
            if len(kept) >= lim: break
            if c["page"] in seen: continue
            # Avoid files already used in Parts 4, 5, 7
            if any(x in c["title"] for x in ("Just hanging", "Air Itam", "Pulau Pinang", "PJ DSC", "Duren.jpg", "Magsaysay")):
                continue
            seen.add(c["page"])
            fn = f"{slot}_{len(kept):02d}.jpg"
            if dl(c, OUT / fn):
                c["file"] = fn
                kept.append(c)
                print(f"  OK {fn} ({c['width']}x{c['height']}) [{c['license']}] {c['title'][:75]}", flush=True)
            time.sleep(0.25)
    manifest[slot] = kept
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print("TOTAL V2:", sum(len(v) for v in manifest.values()), flush=True)

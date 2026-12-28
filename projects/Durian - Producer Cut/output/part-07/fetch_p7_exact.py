"""Fetch 8 exact Wikimedia Commons durian eating/open-shell/Penang files for Part 7."""
import html, json, re, time
from pathlib import Path
from urllib.parse import quote
import requests

OUT = Path(__file__).resolve().parent / "candidates_v3"
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted")

TITLES = [
    "File:Durian Pulp 2.JPG",
    "File:Durian Pulp 2a.JPG",
    "File:Durian fruit opened PJ DSC 0802.jpg",
    "File:Durian eating at Magsaysay Davao City.jpg",
    "File:Durio oxleyanus eating sarawak.jpg",
    "File:Penag Durian Farm Resort.JPG",
    "File:Durian Air Itam Penang.jpg",
    "File:Duren.jpg",
    "File:Durio L13 fruit open.jpg",
]

r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=25, params={
    "action": "query", "titles": "|".join(TITLES),
    "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
    "iiurlwidth": 1600, "format": "json",
})
r.raise_for_status()
saved = []
for i, p in enumerate(r.json().get("query", {}).get("pages", {}).values()):
    if "missing" in p:
        print("MISSING:", p.get("title"), flush=True)
        continue
    ii = (p.get("imageinfo") or [{}])[0]
    em = ii.get("extmetadata", {})
    lic = html.unescape(re.sub(r"<[^>]+>", " ", em.get("LicenseShortName", {}).get("value") or "")).strip()
    low = lic.lower()
    if any(b in low for b in FORBIDDEN) or not any(a in low for a in ALLOWED):
        print(f"SKIP [{lic}] {p.get('title')}", flush=True)
        continue
    url = ii.get("thumburl") if (ii.get("width") or 0) > 1920 else ii.get("url")
    data = requests.get(url or ii.get("url"), headers=UA, timeout=25)
    if data.status_code != 200:
        data = requests.get(ii.get("url"), headers=UA, timeout=25)
    if data.status_code == 200 and len(data.content) > 5000:
        fname = f"p7ex_{len(saved):02d}.jpg"
        (OUT / fname).write_bytes(data.content)
        info = {
            "file": fname, "source": "wikimedia", "title": p.get("title", ""),
            "width": ii.get("width"), "height": ii.get("height"), "license": lic,
            "author": html.unescape(re.sub(r"<[^>]+>", " ", em.get("Artist", {}).get("value") or "")).strip()[:160],
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title', ''))}",
        }
        saved.append(info)
        print(f"OK {fname} ({info['width']}x{info['height']}) [{lic}] {info['title']}", flush=True)
    time.sleep(0.25)

(OUT / "manifest.json").write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
print("TOTAL V3:", len(saved), flush=True)

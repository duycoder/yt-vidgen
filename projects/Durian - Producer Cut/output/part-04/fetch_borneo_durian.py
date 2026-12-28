"""Fetch 3 exact Sarawak/Borneo durian files from Wikimedia Commons (commercial-safe check)."""
import html, json, re
from pathlib import Path
from urllib.parse import quote
import requests

OUT = Path(__file__).resolve().parent / "candidates_v6"
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted")

TITLES = [
    "File:Wilddurian.jpg",
    "File:Marianne North (1830-1890) - Durian Fruit from a Large Tree, Sarawak, Borneo - MN550 - Marianne North Gallery.jpg",
    "File:Durian.jpg",
    "File:Durio kutejensis oxleyanus graveolens sarawak.jpg",
]

r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=25, params={
    "action": "query", "titles": "|".join(TITLES),
    "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
    "iiurlwidth": 1920, "format": "json",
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
    url = ii.get("thumburl") or ii.get("url")
    data = requests.get(url, headers=UA, timeout=25)
    if data.status_code != 200:
        data = requests.get(ii.get("url"), headers=UA, timeout=25)
    fname = f"borneo_{i:02d}.jpg"
    (OUT / fname).write_bytes(data.content)
    info = {
        "file": fname,
        "title": p.get("title", ""),
        "width": ii.get("width"),
        "height": ii.get("height"),
        "license": lic,
        "author": html.unescape(re.sub(r"<[^>]+>", " ", em.get("Artist", {}).get("value") or "")).strip()[:160],
        "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title', ''))}",
    }
    saved.append(info)
    print(f"OK {fname} ({info['width']}x{info['height']}) [{lic}] {info['title']}", flush=True)

(OUT / "manifest.json").write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")

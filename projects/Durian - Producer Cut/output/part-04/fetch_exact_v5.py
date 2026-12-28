"""
Fetch exact iconic Wikipedia lead images + verified Wikimedia Commons files (~10 seconds).
Verifies Wikimedia Commons commercial-safe license (PD/CC0/CC BY/CC BY-SA) for every file.
"""
from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

OUT_DIR = Path(__file__).resolve().parent / "candidates_v5"
OUT_DIR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "DurianDocResearch/1.0 (https://commons.wikimedia.org; educational documentary)"}
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted", "all rights reserved")


def clean(s: str | None) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def safe_lic(lic: str) -> bool:
    low = (lic or "").lower().strip()
    return bool(low) and not any(b in low for b in FORBIDDEN) and any(a in low for a in ALLOWED)


def wp_lead_file_titles(articles: list[str]) -> dict[str, str]:
    """Return {article: 'File:...'} for Wikipedia article lead images."""
    r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=25, params={
        "action": "query",
        "titles": "|".join(articles),
        "prop": "pageimages",
        "piprop": "name",
        "redirects": 1,
        "format": "json",
    })
    r.raise_for_status()
    out = {}
    for p in r.json().get("query", {}).get("pages", {}).values():
        pi = p.get("pageimage")
        if pi and not pi.lower().endswith(".svg"):
            out[p.get("title", "")] = "File:" + pi
    return out


def commons_info(file_titles: list[str]) -> dict[str, dict]:
    out = {}
    # batch by 15
    for i in range(0, len(file_titles), 15):
        batch = file_titles[i:i + 15]
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=25, params={
            "action": "query",
            "titles": "|".join(batch),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 1600,
            "format": "json",
        })
        r.raise_for_status()
        for p in r.json().get("query", {}).get("pages", {}).values():
            if "missing" in p:
                continue
            ii = (p.get("imageinfo") or [{}])[0]
            if not ii:
                continue
            em = ii.get("extmetadata", {})
            lic = clean(em.get("LicenseShortName", {}).get("value"))
            if not safe_lic(lic):
                print(f"  SKIP license [{lic}] {p.get('title')}", flush=True)
                continue
            w, h = ii.get("width") or 0, ii.get("height") or 0
            url = ii.get("thumburl") if (w > 1920 or "tif" in ii.get("mime", "")) else ii.get("url")
            out[p.get("title", "")] = {
                "source": "wikimedia",
                "title": p.get("title", ""),
                "url": url or ii.get("url"),
                "original_url": ii.get("url"),
                "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(p.get('title', ''))}",
                "width": w,
                "height": h,
                "license": lic,
                "author": clean(em.get("Artist", {}).get("value"))[:180],
                "date": clean(em.get("DateTimeOriginal", {}).get("value"))[:80],
                "description": clean(em.get("ImageDescription", {}).get("value"))[:260],
            }
    return out


def main():
    articles = [
        "Sherry", "Oloroso", "Amontillado",
        "Custard", "Crème anglaise", "Almond",
        "Cream cheese", "Onion sauce", "Sauce soubise",
        "Sea salt", "Salt", "White rice", "Cooked rice",
        "Bamboo", "Tempoyak", "The Malay Archipelago",
        "Alfred Russel Wallace",
    ]
    leads = wp_lead_file_titles(articles)
    print("Wikipedia leads found:", len(leads), flush=True)

    exact_files = [
        "File:Marianne North (1830-1890) - Durian Fruit from a Large Tree, Sarawak, Borneo - MN550 - Wikimedia Commons.jpg",
        "File:Copita-of-amontillado.jpg",
        "File:Bowl of white rice 02.jpg",
        "File:White rice.jpg",
        "File:Custard.jpg",
        "File:Sea Salt.jpg",
        "File:Malay Archipelago title page.jpg",
        "File:Alfred Russel Wallace 1862 - Project Gutenberg eText 15997.png",
        "File:Alfred Russel Wallace 1895.jpg",
    ]

    all_titles = list(dict.fromkeys(list(leads.values()) + exact_files))
    infos = commons_info(all_titles)

    saved = []
    for idx, (title, info) in enumerate(infos.items()):
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", title.removeprefix("File:"))[:42].strip("_").lower()
        fname = f"{idx:02d}_{slug}.jpg"
        dest = OUT_DIR / fname
        for u in (info["url"], info["original_url"]):
            if not u:
                continue
            try:
                r = requests.get(u, headers=UA, timeout=25)
                if r.status_code == 200 and len(r.content) > 4000 and "html" not in r.headers.get("content-type", "").lower():
                    dest.write_bytes(r.content)
                    info["file"] = fname
                    saved.append(info)
                    print(f"  OK {fname} ({info['width']}x{info['height']}) [{info['license']}] {title[:75]}", flush=True)
                    break
            except Exception as e:
                print(f"  err {fname}: {e}", flush=True)
        time.sleep(0.25)

    (OUT_DIR / "manifest.json").write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTOTAL V5 SAVED: {len(saved)}", flush=True)


if __name__ == "__main__":
    main()

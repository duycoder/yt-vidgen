"""
fetch_p6_cats.py - Direct categorymembers fetch from exact Wikimedia Commons categories:
  - Category:Musang King
  - Category:Durio zibethinus
  - Category:Durian
  - File:Penag Durian Farm Resort.JPG
  - File:Malvales - Durio zibethinus - 1.jpg
Only 4 API calls total (zero CirrusSearch, zero 429 throttling).
"""
from __future__ import annotations

import html
import json
import re
import time
import urllib.parse
from pathlib import Path

import cv2
import numpy as np
import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "candidates_v4"
OUT.mkdir(exist_ok=True)
PROJ = ROOT.parent.parent

S = requests.Session()
S.headers.update({"User-Agent": "DurianDocResearch/1.3 (https://commons.wikimedia.org; educational documentary)"})
ALLOWED = ("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution")
FORBIDDEN = ("nc", "nd", "noncommercial", "noderiv", "fair use", "copyrighted")


def clean(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def safe(lic: str) -> bool:
    low = (lic or "").lower().strip()
    return bool(low) and not any(b in low for b in FORBIDDEN) and any(a in low for a in ALLOWED)


def load_used() -> set[str]:
    used = set()
    for cf in (PROJ / "output").rglob("credits*.json"):
        for it in json.loads(cf.read_text(encoding="utf-8")):
            if it.get("page"):
                used.add(urllib.parse.unquote(it["page"]).lower())
    return used


def fetch_cat(cat: str, limit: int = 35) -> list[dict]:
    time.sleep(1.2)
    r = S.get("https://commons.wikimedia.org/w/api.php", timeout=25, params={
        "action": "query", "generator": "categorymembers",
        "gcmtitle": f"Category:{cat}", "gcmtype": "file", "gcmlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    r.raise_for_status()
    return list(r.json().get("query", {}).get("pages", {}).values())


def fetch_titles(titles: list[str]) -> list[dict]:
    time.sleep(1.2)
    r = S.get("https://commons.wikimedia.org/w/api.php", timeout=25, params={
        "action": "query", "titles": "|".join(titles),
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600, "format": "json",
    })
    r.raise_for_status()
    return list(r.json().get("query", {}).get("pages", {}).values())


def main():
    used = load_used()
    sources = [
        ("exact", fetch_titles(["File:Penag Durian Farm Resort.JPG", "File:Malvales - Durio zibethinus - 1.jpg"]), 4),
        ("mk", fetch_cat("Musang King", 30), 6),
        ("zib", fetch_cat("Durio zibethinus", 35), 6),
        ("dur", fetch_cat("Durian", 35), 6),
    ]
    kept = []
    for tag, pages, lim in sources:
        print(f"\n=== {tag} ({len(pages)} raw pages) ===", flush=True)
        got = 0
        for p in pages:
            if got >= lim:
                break
            title = p.get("title", "")
            ii = (p.get("imageinfo") or [{}])[0]
            if not ii or ii.get("mime", "") not in ("image/jpeg", "image/png"):
                continue
            em = ii.get("extmetadata", {})
            lic = clean(em.get("LicenseShortName", {}).get("value"))
            if not safe(lic):
                continue
            w, h = ii.get("width") or 0, ii.get("height") or 0
            if w < 1000 or h < 650 or w / max(h, 1) < 1.15:
                continue
            page_url = ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title)}"
            pg = urllib.parse.unquote(page_url).lower()
            if pg in used:
                continue
            if any(bad in title.lower() for bad in ("nasi", "fried rice", "pancake", "ice cream", "cake", "mooncake", "candy", "pizza", "crepe", "sign", "prohibit")):
                continue
            size_b = ii.get("size") or 0
            dl_url = ii.get("url") if (size_b and size_b <= 7_000_000) else (ii.get("thumburl") or ii.get("url"))
            try:
                time.sleep(0.8)
                rr = S.get(dl_url, timeout=25)
                if rr.status_code != 200 or len(rr.content) < 8000:
                    continue
                im = cv2.imdecode(np.frombuffer(rr.content, np.uint8), cv2.IMREAD_COLOR)
                if im is None or im.shape[1] < 950:
                    continue
                if im.shape[1] > 2200:
                    sc = 2200 / im.shape[1]
                    im = cv2.resize(im, (2200, int(im.shape[0] * sc)), interpolation=cv2.INTER_AREA)
                fn = f"{tag}_{got:02d}.jpg"
                cv2.imwrite(str(OUT / fn), im, [cv2.IMWRITE_JPEG_QUALITY, 93])
                used.add(pg)
                kept.append({
                    "file": fn, "title": title, "width": w, "height": h, "license": lic,
                    "author": clean(em.get("Artist", {}).get("value"))[:140] or "Wikimedia Commons Contributor",
                    "page": page_url,
                })
                got += 1
                print(f"  + {fn} ({w}x{h}) [{lic}] {title[:65]}", flush=True)
            except Exception as e:
                print(f"  ! skip {title[:45]}: {e}", flush=True)

    (OUT / "manifest.json").write_text(json.dumps(kept, indent=2, ensure_ascii=False), encoding="utf-8")
    if kept:
        tw, th, cols = 480, 300, 4
        rows = (len(kept) + cols - 1) // cols
        grid = np.zeros((rows * th, cols * tw, 3), dtype=np.uint8)
        for i, it in enumerate(kept):
            rr, cc = divmod(i, cols)
            im = cv2.imread(str(OUT / it["file"]))
            sm = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
            cv2.rectangle(sm, (0, 0), (tw, 46), (10, 14, 18), -1)
            cv2.putText(sm, f"{it['file']} ({it['width']}x{it['height']})", (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (90, 230, 255), 1, cv2.LINE_AA)
            cv2.putText(sm, f"{it['license']} | {it['title'][5:44]}", (6, 39), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (235, 230, 215), 1, cv2.LINE_AA)
            grid[rr*th:(rr+1)*th, cc*tw:(cc+1)*tw] = sm
        cv2.imwrite(str(OUT / "p6_v4_grid.jpg"), grid, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"TOTAL V4: {len(kept)}")


if __name__ == "__main__":
    main()

"""
fetch_p6_v3.py - Polite (1.8s delay) Wikimedia Commons targeted fetch for Part 6's remaining slots:
  - whole_shell: sharp whole unopened spiky durian shell (Scene 3 tap/sniff & Scene 8 mystery closer)
  - vendor_stand: clean fruit stand / seller sorting durians without masks (Scene 6)
  - cultivar_flesh: high-res golden/pale durian flesh for D11 vs Musang King tasting board (Scene 7)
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
OUT = ROOT / "candidates_v3"
OUT.mkdir(exist_ok=True)
PROJ = ROOT.parent.parent

S = requests.Session()
S.headers.update({"User-Agent": "DurianDocResearch/1.2 (https://commons.wikimedia.org; educational documentary)"})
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


def search_commons(q: str, limit: int = 18) -> list[dict]:
    time.sleep(1.8)
    r = S.get("https://commons.wikimedia.org/w/api.php", timeout=25, params={
        "action": "query", "generator": "search", "gsrsearch": f"{q} filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": limit, "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600, "format": "json",
    })
    r.raise_for_status()
    pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    out = []
    for p in pages:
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
        size_b = ii.get("size") or 0
        out.append({
            "title": p.get("title", ""),
            "url": ii.get("url") if (size_b and size_b <= 7_000_000) else (ii.get("thumburl") or ii.get("url")),
            "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(p.get('title',''))}",
            "width": w, "height": h, "license": lic,
            "author": clean(em.get("Artist", {}).get("value"))[:140] or "Wikimedia Commons Contributor",
        })
    return out


def main():
    used = load_used()
    # Also exclude PattayaPatrol DSCF0613 / TarnishedPath Durian_flesh_image_2 / already-seen
    queries = [
        ("whole_shell", ["Durio zibethinus fruit", "durian spikes whole"], 6),
        ("vendor_stand", ["durian seller", "durian Penang", "durian orchard"], 6),
        ("cultivar_flesh", ["Musang King durian", "durian flesh yellow"], 5),
    ]
    all_items = []
    for slot, qlist, lim in queries:
        print(f"\n=== {slot} ===", flush=True)
        got = 0
        for q in qlist:
            if got >= lim:
                break
            try:
                hits = search_commons(q, 16)
            except Exception as e:
                print(f"  ! query err {q}: {e}", flush=True)
                continue
            print(f"  [{q}] -> {len(hits)} hits", flush=True)
            for c in hits:
                if got >= lim:
                    break
                pg = urllib.parse.unquote(c["page"]).lower()
                if pg in used:
                    continue
                if any(bad in c["title"].lower() for bad in ("census", "macaque", "monkey", "nasi goreng", "fried rice", "cheese roll", "durian_flesh_image")):
                    continue
                try:
                    time.sleep(0.9)
                    rr = S.get(c["url"], timeout=25)
                    if rr.status_code != 200 or len(rr.content) < 8000:
                        continue
                    im = cv2.imdecode(np.frombuffer(rr.content, np.uint8), cv2.IMREAD_COLOR)
                    if im is None or im.shape[1] < 950:
                        continue
                    if im.shape[1] > 2200:
                        sc = 2200 / im.shape[1]
                        im = cv2.resize(im, (2200, int(im.shape[0] * sc)), interpolation=cv2.INTER_AREA)
                    fn = f"{slot}_{got:02d}.jpg"
                    cv2.imwrite(str(OUT / fn), im, [cv2.IMWRITE_JPEG_QUALITY, 93])
                    used.add(pg)
                    c["file"] = fn
                    c["slot"] = slot
                    all_items.append(c)
                    got += 1
                    print(f"    + {fn} ({c['width']}x{c['height']}) [{c['license']}] {c['title'][:65]}", flush=True)
                except Exception as e:
                    print(f"    ! dl err: {e}", flush=True)

    (OUT / "manifest.json").write_text(json.dumps(all_items, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build grid combining new v3 downloads + 4 unchecked local gems
    extra_local = [
        ("LOCAL sg_stand_00", PROJ / "output/part-08/candidates/sg_durian_stand_00.jpg"),
        ("LOCAL sg_stand_01", PROJ / "output/part-08/candidates/sg_durian_stand_01.jpg"),
        ("LOCAL p7ex_04 (eat)", PROJ / "output/part-07/candidates_v3/p7ex_04.jpg"),
        ("LOCAL orang_asli", PROJ / "output/part-08/candidates_v3/single_piece_04.jpg"),
    ]
    tiles = [(f"{it['file']} ({it['width']}x{it['height']}) {it['license']}", OUT / it["file"]) for it in all_items]
    tiles += [(lbl, p) for lbl, p in extra_local if p.exists()]

    tw, th = 480, 300
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    grid = np.zeros((rows * th, cols * tw, 3), dtype=np.uint8)
    for i, (lbl, fp) in enumerate(tiles):
        rr, cc = divmod(i, cols)
        im = cv2.imread(str(fp))
        if im is None:
            continue
        sm = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(sm, (0, 0), (tw, 36), (10, 14, 18), -1)
        cv2.putText(sm, lbl[:48], (6, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (90, 230, 255), 1, cv2.LINE_AA)
        grid[rr*th:(rr+1)*th, cc*tw:(cc+1)*tw] = sm
    cv2.imwrite(str(OUT / "p6_v3_grid.jpg"), grid, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"Done! {len(all_items)} new v3 photos -> {OUT / 'p6_v3_grid.jpg'}")


if __name__ == "__main__":
    main()

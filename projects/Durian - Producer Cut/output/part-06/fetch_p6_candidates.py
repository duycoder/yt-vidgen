"""
fetch_p6_candidates.py - Searches Wikimedia Commons for commercial-safe (PD/CC0/CC BY/CC BY-SA,
strictly NO NC/ND) high-res landscape candidates for Durian Part 6 (Which One First?),
excluding every image already used in Parts 1-5, 7, 8, and builds contact sheets for visual audit.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
CANDS = ROOT / "candidates"
CANDS.mkdir(parents=True, exist_ok=True)
PROJ = ROOT.parent.parent

UA = "DurianDocumentaryBot/1.0 (https://commons.wikimedia.org; educational documentary)"

ALLOWED_LICENSES = (
    "cc0", "public domain", "pd-", "cc-by-4.0", "cc by 4.0", "cc-by-3.0", "cc by 3.0",
    "cc-by-2.0", "cc by 2.0", "cc-by-sa-4.0", "cc by-sa 4.0", "cc-by-sa-3.0", "cc by-sa 3.0",
    "cc-by-sa-2.0", "cc by-sa 2.0", "cc-by-sa-2.5", "cc by-sa 2.5",
)


def load_used_pages() -> set[str]:
    used = set()
    for cf in (PROJ / "output").rglob("credits*.json"):
        try:
            for item in json.loads(cf.read_text(encoding="utf-8")):
                if item.get("page"):
                    used.add(urllib.parse.unquote(item["page"]).lower())
                if item.get("title"):
                    used.add(item["title"].lower())
        except Exception:
            pass
    return used


def strip_html(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def is_commercial_safe(lic: str) -> bool:
    l = (lic or "").lower()
    if not l:
        return False
    if "nc" in l or "nd" in l or "non-commercial" in l or "fair use" in l or "copyrighted" in l:
        return False
    return any(ok in l for ok in ALLOWED_LICENSES)


def api_json(params: dict) -> dict:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_bucket(bucket: str, queries: list[str], used_pages: set[str], limit: int = 5) -> list[dict]:
    results = []
    seen_titles = set()
    for q in queries:
        if len(results) >= limit:
            break
        data = api_json({
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrlimit": 14,
            "gsrsearch": q,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 1920,
        })
        pages = list((data.get("query") or {}).get("pages", {}).values())
        pages.sort(key=lambda p: p.get("index", 999))
        for p in pages:
            if len(results) >= limit:
                break
            title = p.get("title", "")
            if title in seen_titles:
                continue
            seen_titles.add(title)
            ii = (p.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            if mime not in ("image/jpeg", "image/png"):
                continue
            w, h = int(ii.get("width", 0)), int(ii.get("height", 0))
            if w < 1200 or h < 700 or w / max(h, 1) < 1.15:
                continue
            meta = ii.get("extmetadata") or {}
            lic = strip_html((meta.get("LicenseShortName") or {}).get("value", ""))
            if not is_commercial_safe(lic):
                continue
            page_url = ii.get("descriptionurl", "")
            if urllib.parse.unquote(page_url).lower() in used_pages or title.lower() in used_pages:
                continue
            author = strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons Contributor"
            dl_url = ii.get("thumburl") or ii.get("url")
            fn = f"{bucket}_{len(results):02d}.jpg"
            dst = CANDS / fn
            try:
                req = urllib.request.Request(dl_url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=25) as r:
                    raw = r.read()
                arr = np.frombuffer(raw, np.uint8)
                im = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if im is None or im.shape[1] < 1000:
                    continue
                cv2.imwrite(str(dst), im, [cv2.IMWRITE_JPEG_QUALITY, 93])
                used_pages.add(urllib.parse.unquote(page_url).lower())
                results.append({
                    "bucket": bucket,
                    "file": fn,
                    "title": title,
                    "author": author[:120],
                    "license": lic,
                    "orig_size": f"{w}x{h}",
                    "saved_size": f"{im.shape[1]}x{im.shape[0]}",
                    "page": page_url,
                })
                print(f"  + {fn} ({w}x{h}) [{lic}] {title[:70]}", flush=True)
            except Exception as e:
                print(f"  ! skip {title[:50]}: {e}", flush=True)
            time.sleep(0.30)
        time.sleep(0.30)
    return results


def build_grid(items: list[dict], out_path: Path):
    if not items:
        return
    tw, th = 480, 300
    cols = 4
    rows = (len(items) + cols - 1) // cols
    grid = np.zeros((rows * th, cols * tw, 3), dtype=np.uint8)
    for i, it in enumerate(items):
        rr, cc = divmod(i, cols)
        im = cv2.imread(str(CANDS / it["file"]))
        if im is None:
            continue
        sm = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(sm, (0, 0), (tw, 48), (10, 14, 18), -1)
        cv2.putText(sm, f"{it['file']} ({it['orig_size']})", (8, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.50, (90, 230, 255), 1, cv2.LINE_AA)
        cv2.putText(sm, f"{it['license']} | {it['title'][5:42]}", (8, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (235, 230, 215), 1, cv2.LINE_AA)
        grid[rr * th:(rr + 1) * th, cc * tw:(cc + 1) * tw] = sm
    cv2.imwrite(str(out_path), grid, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"Wrote contact sheet: {out_path}", flush=True)


def main():
    used = load_used_pages()
    print(f"Loaded {len(used)} excluded refs from prior parts.", flush=True)
    buckets = [
        ("orchard",   ["durian orchard Malaysia", "durian harvest Penang", "durian tree plantation Malaysia"], 4),
        ("inspect",   ["holding durian", "durian seller Malaysia", "durian spikes close up"], 5),
        ("crowd",     ["eating durian Malaysia", "durian stall Penang", "durian table Malaysia"], 4),
        ("avocado",   ["avocado toast brunch", "halved ripe avocado kitchen", "avocado slice cutting board"], 5),
        ("stand",     ["durian stall Malaysia", "durian market seller", "durian roadside stall"], 4),
        ("musang",    ["Musang King durian", "Mao Shan Wang durian", "Durio zibethinus flesh yellow"], 5),
        ("single",    ["single durian fruit whole", "Durio zibethinus fruit wood", "durian whole green spikes"], 4),
    ]
    all_items = []
    for bname, queries, lim in buckets:
        print(f"\n=== Bucket: {bname} ===", flush=True)
        all_items.extend(search_bucket(bname, queries, used, limit=lim))

    (CANDS / "manifest.json").write_text(json.dumps(all_items, indent=2, ensure_ascii=False), encoding="utf-8")
    mid = (len(all_items) + 1) // 2
    build_grid(all_items[:mid], CANDS / "p6_grid1.jpg")
    build_grid(all_items[mid:], CANDS / "p6_grid2.jpg")
    print(f"\nTotal downloaded: {len(all_items)} verified commercial-safe candidates.")


if __name__ == "__main__":
    main()

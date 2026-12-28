"""
fetch_p6_v2.py - Curated Wikimedia Commons Category + bitmap search downloader for Durian Part 6.
Strictly commercial-safe (PD/CC0/CC BY/CC BY-SA, zero NC/ND), landscape >= 1200px wide,
and strictly excludes every URL/title already used in Parts 1-5, 7, 8.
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
CANDS = ROOT / "candidates_v2"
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
    if any(bad in l for bad in ("nc", "nd", "non-commercial", "fair use", "copyrighted")):
        return False
    return any(ok in l for ok in ALLOWED_LICENSES)


def api_json(params: dict) -> dict:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def query_pages(mode: str, query: str, limit: int = 30) -> list[dict]:
    if mode == "cat":
        params = {
            "action": "query",
            "format": "json",
            "generator": "categorymembers",
            "gcmtitle": f"Category:{query}",
            "gcmtype": "file",
            "gcmlimit": limit,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 1600,
        }
    else:
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrlimit": limit,
            "gsrsearch": f"{query} filetype:bitmap",
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 1600,
        }
    data = api_json(params)
    pages = list((data.get("query") or {}).get("pages", {}).values())
    pages.sort(key=lambda p: p.get("index", 999))
    return pages


def collect_bucket(bucket: str, sources: list[tuple[str, str]], used_pages: set[str], limit: int = 6) -> list[dict]:
    results = []
    seen = set()
    for mode, q in sources:
        if len(results) >= limit:
            break
        try:
            pages = query_pages(mode, q, limit=25)
        except Exception as e:
            print(f"  ! query err ({mode}:{q}): {e}", flush=True)
            continue
        print(f"  [{mode}:{q}] -> {len(pages)} raw pages", flush=True)
        for p in pages:
            if len(results) >= limit:
                break
            title = p.get("title", "")
            if title in seen:
                continue
            seen.add(title)
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime", "") not in ("image/jpeg", "image/png"):
                continue
            w, h = int(ii.get("width", 0)), int(ii.get("height", 0))
            size_bytes = int(ii.get("size", 0))
            if w < 1200 or h < 700 or w / max(h, 1) < 1.18:
                continue
            meta = ii.get("extmetadata") or {}
            lic = strip_html((meta.get("LicenseShortName") or {}).get("value", ""))
            if not is_commercial_safe(lic):
                continue
            page_url = ii.get("descriptionurl", "")
            if urllib.parse.unquote(page_url).lower() in used_pages or title.lower() in used_pages:
                continue
            author = strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons Contributor"
            # Prefer original direct URL if <= 8 MB to avoid thumbnailer throttling; else thumburl
            dl_url = ii.get("url") if (size_bytes and size_bytes <= 8_000_000) else (ii.get("thumburl") or ii.get("url"))
            fn = f"{bucket}_{len(results):02d}.jpg"
            dst = CANDS / fn
            try:
                req = urllib.request.Request(dl_url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=25) as r:
                    raw = r.read()
                im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
                if im is None or im.shape[1] < 1000:
                    continue
                if im.shape[1] > 2200:
                    sc = 2200 / im.shape[1]
                    im = cv2.resize(im, (2200, int(im.shape[0] * sc)), interpolation=cv2.INTER_AREA)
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
                print(f"    + {fn} ({w}x{h}) [{lic}] {title[:70]}", flush=True)
            except Exception as e:
                print(f"    ! skip {title[:45]}: {e}", flush=True)
            time.sleep(0.45)
        time.sleep(0.45)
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
        cv2.putText(sm, f"{it['license']} | {it['title'][5:44]}", (8, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (235, 230, 215), 1, cv2.LINE_AA)
        grid[rr * th:(rr + 1) * th, cc * tw:(cc + 1) * tw] = sm
    cv2.imwrite(str(out_path), grid, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"Wrote contact sheet: {out_path}", flush=True)


def main():
    used = load_used_pages()
    print(f"Loaded {len(used)} excluded refs from prior parts.", flush=True)

    buckets = [
        ("orchard", [
            ("cat", "Durio zibethinus trees"),
            ("search", "durian orchard Penang"),
            ("search", "durian farm Malaysia"),
            ("cat", "Durian in Malaysia"),
        ], 6),
        ("inspect", [
            ("search", "durian seller hands"),
            ("search", "durian opening knife"),
            ("cat", "Durian stalls"),
            ("search", "durian market Malaysia"),
        ], 6),
        ("avocado", [
            ("cat", "Avocado toast"),
            ("cat", "Halved avocados"),
            ("search", "avocado brunch plate"),
        ], 6),
        ("stand", [
            ("cat", "Durian stalls in Malaysia"),
            ("search", "durian stall Malaysia"),
            ("search", "durian Penang stall"),
            ("cat", "Durian markets"),
        ], 6),
        ("musang", [
            ("search", "Musang King"),
            ("search", "Mao Shan Wang"),
            ("cat", "Opened durian"),
            ("cat", "Durian flesh"),
        ], 6),
        ("single", [
            ("cat", "Durio zibethinus (fruit)"),
            ("cat", "Durians"),
            ("search", "durian shell spikes"),
        ], 6),
    ]

    all_items = []
    for bname, sources, lim in buckets:
        print(f"\n=== Bucket: {bname} ===", flush=True)
        all_items.extend(collect_bucket(bname, sources, used, limit=lim))

    (CANDS / "manifest.json").write_text(json.dumps(all_items, indent=2, ensure_ascii=False), encoding="utf-8")
    for idx in range(0, len(all_items), 12):
        chunk = all_items[idx:idx + 12]
        build_grid(chunk, CANDS / f"p6_v2_grid{idx // 12 + 1}.jpg")
    print(f"\nTotal downloaded: {len(all_items)} verified commercial-safe candidates.")


if __name__ == "__main__":
    main()

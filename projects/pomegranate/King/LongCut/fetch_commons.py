"""Search and download verified CC/PD photographs from Wikimedia Commons for LongCut."""
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "photos_candidates"
OUT.mkdir(parents=True, exist_ok=True)
UA = "VidgenPomegranateDoc/1.0 (https://commons.wikimedia.org; educational documentary)"

ALLOWED_LICENSES = (
    "cc by",
    "cc-by",
    "cc0",
    "public domain",
    "pd-",
    "pd ",
)

DIRECT_TITLES = [
    "File:Uluburun copper ingot oxhide shaped.jpg",
    "File:Uluburun glass ingots 2.jpg",
    "File:Punica granatum fruit setting.jpg",
    "File:Young pomegranate fruits and flower.jpg",
    "File:Punica granatum Developping fruits.jpg",
    "File:Pomegranate (opened).jpg",
    "File:Baby pomegranates cross sections.jpg",
    "File:Half cut pomegranate.jpg",
    "File:Granada Mollar de Elche DOP.jpg",
]

SEARCH_GROUPS = {
    "uluburun": [
        "Uluburun Bodrum amphora",
        "Uluburun shipwreck Bodrum",
    ],
    "flower_dev": [
        "Punica granatum young fruit",
        "Punica granatum flower close",
        "Punica granatum bud flower",
    ],
    "cross_section": [
        "Pomegranate cross section",
        "Punica granatum section",
        "cut pomegranate halves",
    ],
    "harvest_cultivar": [
        "Pomegranate harvest basket",
        "Pomegranate orchard trees",
        "Mollar de Elche pomegranate",
        "yellow pomegranate Punica granatum",
    ],
    "kitchen": [
        "Pomegranate seeds bowl",
        "Pomegranate arils bowl",
        "Pomegranate juice press",
        "Pomegranate molasses",
    ],
}


def api_get(params):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def strip_html(s):
    if not s:
        return ""
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return " ".join(s.split())


def query_info(titles):
    results = []
    for i in range(0, len(titles), 20):
        batch = titles[i : i + 20]
        data = api_get(
            {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": 2000,
                "format": "json",
            }
        )
        for page in data.get("query", {}).get("pages", {}).values():
            if "imageinfo" not in page:
                continue
            ii = page["imageinfo"][0]
            mime = ii.get("mime", "")
            if mime not in ("image/jpeg", "image/png"):
                continue
            w, h = ii.get("width", 0), ii.get("height", 0)
            if w < 900 or h < 600:
                continue
            meta = ii.get("extmetadata", {})
            lic_short = strip_html(meta.get("LicenseShortName", {}).get("value", ""))
            lic_url = strip_html(meta.get("LicenseUrl", {}).get("value", ""))
            artist = strip_html(meta.get("Artist", {}).get("value", ""))
            desc = strip_html(meta.get("ImageDescription", {}).get("value", ""))[:220]
            low = lic_short.lower()
            if not any(tok in low for tok in ALLOWED_LICENSES):
                continue
            if "nc" in low or "nd" in low:
                continue
            results.append(
                {
                    "title": page["title"],
                    "width": w,
                    "height": h,
                    "mime": mime,
                    "url": ii.get("thumburl") or ii.get("url"),
                    "orig_url": ii.get("url"),
                    "page_url": "https://commons.wikimedia.org/wiki/"
                    + urllib.parse.quote(page["title"].replace(" ", "_"), safe=":_(),-."),
                    "artist": artist[:120],
                    "license": lic_short,
                    "license_url": lic_url,
                    "description": desc,
                }
            )
        time.sleep(0.3)
    return results


def search_titles(query, limit=6):
    data = api_get(
        {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srnamespace": 6,
            "srlimit": limit,
            "format": "json",
        }
    )
    return [item["title"] for item in data.get("query", {}).get("search", [])]


def safe_name(title):
    stem = title.replace("File:", "").replace(" ", "_")
    stem = re.sub(r"[^A-Za-z0-9._()-]+", "_", stem)
    return stem[:90]


def main():
    seen = set()
    tagged = {}

    for t in DIRECT_TITLES:
        seen.add(t)
        tagged[t] = "direct"

    for group, queries in SEARCH_GROUPS.items():
        for q in queries:
            try:
                found = search_titles(q, limit=6)
                for t in found:
                    if t not in seen:
                        seen.add(t)
                        tagged[t] = group
                time.sleep(0.25)
            except Exception as exc:
                print(f"Search failed for {q!r}: {exc}")

    infos = query_info(list(seen))
    print(f"Found {len(infos)} valid CC/PD candidates >= 900x600")

    # Prefer landscape or near-square photos, cap at 36 candidates
    infos.sort(key=lambda x: (0 if tagged.get(x["title"]) == "direct" else 1, -(x["width"] / max(1, x["height"]) >= 1.15), -x["width"]))
    chosen = infos[:36]

    manifest = []
    for idx, item in enumerate(chosen, 1):
        fname = f"{idx:02d}_{tagged.get(item['title'], 'other')}_{safe_name(item['title'])}"
        if not fname.lower().endswith((".jpg", ".jpeg", ".png")):
            fname += ".jpg" if item["mime"] == "image/jpeg" else ".png"
        dest = OUT / fname
        item["local_file"] = fname
        item["group"] = tagged.get(item["title"], "other")
        if not dest.exists():
            try:
                req = urllib.request.Request(item["url"], headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=25) as r:
                    dest.write_bytes(r.read())
                time.sleep(0.35)
                print(f"[{idx:02d}] OK {item['width']}x{item['height']} {item['license']} | {item['title']}")
            except Exception as exc:
                print(f"[{idx:02d}] ERR {item['title']}: {exc}")
                continue
        manifest.append(item)

    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(manifest)} candidates to {OUT}")


if __name__ == "__main__":
    main()

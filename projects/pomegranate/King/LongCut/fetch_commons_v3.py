"""Fetch verified CC/PD Wikimedia Commons photographs to replace 2D fruit/flower drawings in LongCut-v3."""
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "photos_candidates_v3"
OUT.mkdir(parents=True, exist_ok=True)
UA = "VidgenPomegranateDoc/1.0 (https://commons.wikimedia.org; educational documentary)"
ALLOWED = ("cc by", "cc-by", "cc0", "public domain", "pd-", "pd ")

QUERIES = {
    "male_flower": [
        "Punica granatum flower side",
        "Punica granatum flower macro",
        "Pomegranate flower calyx side",
        "Punica granatum flower section",
    ],
    "vertical_cut": [
        "Pomegranate cut in half vertical",
        "Pomegranate longitudinal section",
        "Punica granatum fruit cut",
        "Pomegranate half crown",
    ],
    "single_aril": [
        "Pomegranate seed macro",
        "Pomegranate arils close up",
        "Punica granatum seeds macro",
    ],
    "wedges": [
        "Pomegranate segments",
        "Pomegranate quarters",
        "Pomegranate split open",
        "Pomegranate pieces",
    ],
    "press": [
        "pomegranate juicer",
        "pomegranate press juice",
        "fresh pomegranate juice squeeze",
    ],
    "ruby_fruit": [
        "Pomegranate red fruit",
        "Punica granatum ripe fruit",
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
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def main():
    seen = {}
    for grp, qs in QUERIES.items():
        for q in qs:
            try:
                d = api_get({"action": "query", "list": "search", "srsearch": q, "srnamespace": 6, "srlimit": 5, "format": "json"})
                for it in d.get("query", {}).get("search", []):
                    seen.setdefault(it["title"], grp)
                time.sleep(0.25)
            except Exception as e:
                print("Search err", q, e)

    titles = list(seen.keys())
    items = []
    for i in range(0, len(titles), 20):
        d = api_get({
            "action": "query",
            "titles": "|".join(titles[i:i+20]),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 1800,
            "format": "json",
        })
        for p in d.get("query", {}).get("pages", {}).values():
            if "imageinfo" not in p:
                continue
            ii = p["imageinfo"][0]
            if ii.get("mime") not in ("image/jpeg", "image/png"):
                continue
            w, h = ii.get("width", 0), ii.get("height", 0)
            if w < 800 or h < 600:
                continue
            meta = ii.get("extmetadata", {})
            lic = strip_html(meta.get("LicenseShortName", {}).get("value", ""))
            low = lic.lower()
            if not any(t in low for t in ALLOWED) or "nc" in low or "nd" in low:
                continue
            items.append({
                "title": p["title"],
                "group": seen[p["title"]],
                "width": w,
                "height": h,
                "mime": ii["mime"],
                "url": ii.get("thumburl") or ii.get("url"),
                "page_url": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_"), safe=":_(),-."),
                "artist": strip_html(meta.get("Artist", {}).get("value", ""))[:120],
                "license": lic,
                "license_url": strip_html(meta.get("LicenseUrl", {}).get("value", "")),
                "description": strip_html(meta.get("ImageDescription", {}).get("value", ""))[:220],
            })
        time.sleep(0.25)

    # Keep up to 5 best per group
    by_grp = {}
    for it in items:
        by_grp.setdefault(it["group"], []).append(it)
    chosen = []
    for grp, lst in by_grp.items():
        lst.sort(key=lambda x: (-x["width"]))
        chosen.extend(lst[:5])

    manifest = []
    for idx, it in enumerate(chosen, 1):
        stem = re.sub(r"[^A-Za-z0-9._()-]+", "_", it["title"].replace("File:", "").replace(" ", "_"))[:75]
        fname = f"{idx:02d}_{it['group']}_{stem}"
        if not fname.lower().endswith((".jpg", ".jpeg", ".png")):
            fname += ".jpg" if it["mime"] == "image/jpeg" else ".png"
        dest = OUT / fname
        it["local_file"] = fname
        if not dest.exists():
            try:
                req = urllib.request.Request(it["url"], headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=25) as r:
                    dest.write_bytes(r.read())
                time.sleep(0.3)
                print(f"[{idx:02d}] {it['group']:13s} OK {it['width']}x{it['height']} {it['license']} | {it['title']}", flush=True)
            except Exception as e:
                print(f"[{idx:02d}] ERR {it['title']}: {e}", flush=True)
                continue
        manifest.append(it)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(manifest)} v3 candidates to {OUT}")


if __name__ == "__main__":
    main()

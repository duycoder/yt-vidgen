"""Download crisp public-domain Wikimedia Commons flags (US, Spain, Turkmenistan) and sharp landscape pomegranate tree photo."""
import html, json, re, time, urllib.parse, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
FLAGS = BASE / "flags"
FLAGS.mkdir(parents=True, exist_ok=True)
TREE_OUT = BASE / "photos_candidates_v6"
TREE_OUT.mkdir(parents=True, exist_ok=True)
UA = "VidgenPomegranateDoc/1.0 (https://commons.wikimedia.org)"

FLAG_FILES = {
    "us.png": "File:Flag of the United States.svg",
    "es.png": "File:Flag of Spain.svg",
    "tm.png": "File:Flag of Turkmenistan.svg",
}


def api_get(params):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def strip_html(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())


def main():
    # 1. Fetch flags as crisp 320px wide PNGs via Commons imageinfo thumburl
    d = api_get({
        "action": "query",
        "titles": "|".join(FLAG_FILES.values()),
        "prop": "imageinfo",
        "iiprop": "url",
        "iiurlwidth": 320,
        "format": "json",
    })
    by_title = {p["title"]: p["imageinfo"][0].get("thumburl") for p in d["query"]["pages"].values() if "imageinfo" in p}
    for out_name, title in FLAG_FILES.items():
        url = by_title.get(title)
        assert url, f"Missing flag URL for {title}"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            (FLAGS / out_name).write_bytes(r.read())
        print(f"[OK] Flag {out_name} <- {title}", flush=True)
        time.sleep(0.25)

    # 2. Fetch ultra-sharp landscape pomegranate tree with fruits photos
    seen = set()
    for q in ["Punica granatum fruit tree branch", "Ripe pomegranate on tree", "Pomegranate tree fruit"]:
        res = api_get({"action": "query", "list": "search", "srsearch": q, "srnamespace": 6, "srlimit": 6, "format": "json"})
        for it in res.get("query", {}).get("search", []):
            seen.add(it["title"])
        time.sleep(0.2)

    info = api_get({
        "action": "query",
        "titles": "|".join(list(seen)[:20]),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 2000,
        "format": "json",
    })
    cands = []
    for p in info["query"]["pages"].values():
        if "imageinfo" not in p:
            continue
        ii = p["imageinfo"][0]
        if ii.get("mime") != "image/jpeg":
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < 1800 or w <= h:  # strictly sharp landscape!
            continue
        meta = ii.get("extmetadata", {})
        lic = strip_html(meta.get("LicenseShortName", {}).get("value", ""))
        low = lic.lower()
        if not any(t in low for t in ("cc by", "cc-by", "cc0", "public domain")) or "nc" in low or "nd" in low:
            continue
        cands.append({
            "title": p["title"], "width": w, "height": h,
            "url": ii.get("thumburl") or ii.get("url"),
            "page_url": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_"), safe=":_(),-."),
            "artist": strip_html(meta.get("Artist", {}).get("value", ""))[:120],
            "license": lic, "license_url": strip_html(meta.get("LicenseUrl", {}).get("value", "")),
        })
    cands.sort(key=lambda x: -x["width"])
    cands = cands[:6]
    manifest = []
    for idx, it in enumerate(cands, 1):
        fname = f"{idx:02d}_" + re.sub(r"[^A-Za-z0-9._()-]+", "_", it["title"].replace("File:", "").replace(" ", "_"))[:70]
        if not fname.lower().endswith(".jpg"):
            fname += ".jpg"
        req = urllib.request.Request(it["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            (TREE_OUT / fname).write_bytes(r.read())
        it["local_file"] = fname
        manifest.append(it)
        print(f"[{idx:02d}] OK {it['width']}x{it['height']} {it['license']} | {it['title']}", flush=True)
        time.sleep(0.25)
    (TREE_OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

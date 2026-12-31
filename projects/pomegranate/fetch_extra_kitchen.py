"""Fetch 3 clean kitchen photos from Wikimedia Commons and append to media_manifest.json."""
import json, re, time
from pathlib import Path
import requests
from PIL import Image, ImageOps, ImageDraw, ImageFont

OUT = Path(__file__).parent / "King" / "LongCut" / "media"
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "VidgenPomegranateDoc/1.0 (https://commons.wikimedia.org/; educational documentary)"}
ALLOWED = ("cc0", "public domain", "pd", "cc by 4.0", "cc by-sa 4.0", "cc by 3.0", "cc by-sa 3.0", "cc by 2.0", "cc by-sa 2.0")

def clean_html(s):
    return " ".join(re.sub(r"<[^>]+>", " ", s or "").split())

EXTRA = {
    "arils_whitebowl": "File:Bright red pomegranate seeds arranged in a white bowl on a dark surface suitable for culinary presentation.jpg",
    "arils_close": "File:Pomegranate arils.jpg",
    "molasses_glass": "File:Pomegranate molasses.jpg",
    "pomegranate_cut": "File:Pomegranate (36573935733).jpg",
}

if __name__ == "__main__":
    manifest = json.loads((OUT / "media_manifest.json").read_text(encoding="utf-8"))
    r = requests.get(API, params={
        "action": "query", "titles": "|".join(EXTRA.values()),
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 2400, "format": "json",
    }, headers=HEADERS, timeout=30)
    r.raise_for_status()
    data = r.json().get("query", {})
    norm = {n["from"]: n["to"] for n in data.get("normalized", [])}
    pages = {p["title"]: p for p in data.get("pages", {}).values() if "missing" not in p}
    added = []
    for key, t in EXTRA.items():
        p = pages.get(norm.get(t, t))
        if not p or not p.get("imageinfo"):
            print("MISSING:", key, t)
            continue
        ii = p["imageinfo"][0]
        meta = ii.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        lic_url = clean_html(meta.get("LicenseUrl", {}).get("value", ""))
        artist = clean_html(meta.get("Artist", {}).get("value", ""))
        desc = clean_html(meta.get("ImageDescription", {}).get("value", ""))
        if "nc" in lic.lower() or "nd" in lic.lower() or not any(a in lic.lower() for a in ALLOWED):
            print("BAD LIC:", key, lic)
            continue
        dl = ii.get("thumburl") or ii["url"]
        fname = f"{key}.jpg"
        fpath = OUT / fname
        resp = requests.get(dl, headers=HEADERS, timeout=60)
        resp.raise_for_status()
        fpath.write_bytes(resp.content)
        with Image.open(fpath) as im:
            w, h = ImageOps.exif_transpose(im).size
        manifest[key] = {
            "file": fname, "title": p["title"], "artist": artist, "license": lic,
            "license_url": lic_url, "commons_url": ii.get("descriptionurl", ""),
            "description": desc[:260], "width": w, "height": h,
        }
        added.append(key)
        print(f"OK {key:18s} {w}x{h} | {lic:14s} | {artist[:38]}")
        time.sleep(0.2)
    (OUT / "media_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    if added:
        tw, th = 360, 230
        sheet = Image.new("RGB", (len(added) * tw, th), (24, 24, 24))
        dr = ImageDraw.Draw(sheet)
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
        for i, k in enumerate(added):
            im = ImageOps.fit(ImageOps.exif_transpose(Image.open(OUT / manifest[k]["file"])).convert("RGB"), (tw, th - 28))
            sheet.paste(im, (i * tw, 0))
            dr.text((i * tw + 8, th - 24), f"{k} ({manifest[k]['license']})", fill=(255, 245, 220), font=font)
        sheet.save(OUT / "media_extra_sheet.jpg", quality=88)

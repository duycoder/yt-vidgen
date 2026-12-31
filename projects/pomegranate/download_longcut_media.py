"""Download verified Wikimedia Commons photos + full license metadata for King/LongCut."""
import json, re, time
from pathlib import Path
import requests
from PIL import Image, ImageOps, ImageDraw, ImageFont

OUT = Path(__file__).parent / "King" / "LongCut" / "media"
OUT.mkdir(parents=True, exist_ok=True)
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "VidgenPomegranateDoc/1.0 (https://commons.wikimedia.org/; educational documentary)"}

ALLOWED = ("cc0", "public domain", "pd", "cc by 4.0", "cc by-sa 4.0", "cc by 3.0", "cc by-sa 3.0", "cc by 2.0", "cc by-sa 2.0")

def clean_html(s):
    return " ".join(re.sub(r"<[^>]+>", " ", s or "").split())

def fetch_titles(title_map):
    """Fetch imageinfo for a dict of key -> 'File:...'."""
    titles = list(title_map.values())
    r = requests.get(API, params={
        "action": "query",
        "titles": "|".join(titles),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 2400,
        "format": "json",
    }, headers=HEADERS, timeout=30)
    r.raise_for_status()
    data = r.json().get("query", {})
    norm = {n["from"]: n["to"] for n in data.get("normalized", [])}
    pages = {p["title"]: p for p in data.get("pages", {}).values() if "missing" not in p}
    out = {}
    for key, t in title_map.items():
        t2 = norm.get(t, t)
        p = pages.get(t2)
        if not p or not p.get("imageinfo"):
            print(f"MISSING: {key} -> {t}")
            continue
        ii = p["imageinfo"][0]
        meta = ii.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        lic_url = clean_html(meta.get("LicenseUrl", {}).get("value", ""))
        artist = clean_html(meta.get("Artist", {}).get("value", ""))
        desc = clean_html(meta.get("ImageDescription", {}).get("value", ""))
        if "nc" in lic.lower() or "nd" in lic.lower() or not any(a in lic.lower() for a in ALLOWED):
            print(f"BAD LICENSE: {key} ({lic})")
            continue
        dl_url = ii.get("thumburl") or ii["url"]
        ext = ".png" if ii.get("mime") == "image/png" and not ii.get("thumburl") else ".jpg"
        fname = f"{key}{ext}"
        fpath = OUT / fname
        if not fpath.exists():
            resp = requests.get(dl_url, headers=HEADERS, timeout=60)
            resp.raise_for_status()
            fpath.write_bytes(resp.content)
            time.sleep(0.25)
        with Image.open(fpath) as im:
            im = ImageOps.exif_transpose(im)
            w, h = im.size
        out[key] = {
            "file": fname,
            "title": p["title"],
            "artist": artist,
            "license": lic,
            "license_url": lic_url,
            "commons_url": ii.get("descriptionurl", ""),
            "description": desc[:260],
            "width": w,
            "height": h,
        }
        print(f"OK {key:18s} {w}x{h} | {lic:14s} | {artist[:38]} | {p['title']}")
    return out

def search_one(query, min_w=1400):
    r = requests.get(API, params={
        "action": "query", "generator": "search", "gsrsearch": query,
        "gsrnamespace": 6, "gsrlimit": 15,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "format": "json",
    }, headers=HEADERS, timeout=20)
    r.raise_for_status()
    pages = r.json().get("query", {}).get("pages", {})
    cands = []
    for p in pages.values():
        infos = p.get("imageinfo") or []
        if not infos: continue
        ii = infos[0]
        if ii.get("mime") not in ("image/jpeg", "image/png"): continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < min_w or h < 900 or w < h: continue
        meta = ii.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        if "nc" in lic.lower() or "nd" in lic.lower() or not any(a in lic.lower() for a in ALLOWED):
            continue
        title = p["title"]
        desc = clean_html(meta.get("ImageDescription", {}).get("value", ""))
        low = (title + " " + desc).lower()
        if any(b in low for b in ("ai-generated", "midjourney", "painting", "watercolor", "illustration", "drawing", "stamp", "logo", "svg")):
            continue
        cands.append((w, title, lic, clean_html(meta.get("Artist", {}).get("value", ""))[:40]))
    cands.sort(reverse=True)
    return cands

SELECTED = {
    # Archaeology / Uluburun
    "ingot": "File:Uluburun copper ingot oxhide shaped.jpg",
    "ulu_jars": "File:Uluburun10.jpg",
    "ulu_cargo2": "File:Uluburun11.jpg",
    "ulu_model": "File:Uluburun1.jpg",
    # Botany: buds, flowers, tree bloom, developing fruit
    "bud": "File:PomegranateFlowerBud.JPG",
    "bud_open": "File:Flora of Israel Beginning of flowering of Pomegranate (14530646974).jpg",
    "flower_mhnt": "File:(MHNT) Punica granatum - Flower.jpg",
    "flower_branch": "File:Pomegranate flowers (Punica granatum), Ponte de Sor, Portugal (approx. GPS location) julesvernex2.jpg",
    "fruit_tree2": "File:2019-09-09 - Grenade.jpg",
    "fruit_split2": "File:Eksplozja granatu.jpg",
    # Inside fruit & seeds
    "opened": "File:Pomegranate (opened).jpg",
    "seeds_macro2": "File:Graine de grenadier.JPG",
    # Orchard & harvest / cultivars
    "orchard_wide": "File:Magshimim Pomegranate's Orchard.jpg",
    "harvest_pile": "File:Pomegranates at farmers market (43134440935).jpg",
    "harvest_stack": "File:Pomegranates (Punica granatum) stacked at market stall 02.jpg",
    "harvest_crate": "File:POMEGRANATES.jpg",
    # Kitchen / juice / molasses
    "juice_fresh": "File:Fresh granate apple juice (1).jpg",
    "juice_vendor": "File:2016 Bangkok, Dystrykt Samphanthawong, Ulica Yaowarat, Świeżo wyciskane soki z granatu (01).jpg",
    "molasses_pour": "File:Pomegranate Molasses.jpg",
}

if __name__ == "__main__":
    # Also find 4 targeted extras: unripe/green young pomegranate, halved cross section, arils in a bowl, hands/cutting board
    extra_queries = {
        "young_green": "unripe pomegranate green",
        "cross_half": "pomegranate halved cut",
        "arils_bowl": "pomegranate seeds bowl",
        "white_pom": "white pomegranate arils",
    }
    for k, q in extra_queries.items():
        cands = search_one(q, min_w=1200)
        print(f"EXTRA {k}: {cands[:3]}")
        if cands:
            SELECTED[k] = cands[0][1]
        time.sleep(0.2)

    manifest = fetch_titles(SELECTED)
    (OUT / "media_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build a labelled visual contact sheet for review
    keys = list(manifest.keys())
    cols = 4
    tw, th = 360, 220
    rows = (len(keys) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (24, 24, 24))
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    for idx, k in enumerate(keys):
        r0, c0 = divmod(idx, cols)
        im = ImageOps.exif_transpose(Image.open(OUT / manifest[k]["file"])).convert("RGB")
        im = ImageOps.fit(im, (tw, th - 28), Image.Resampling.LANCZOS)
        sheet.paste(im, (c0 * tw, r0 * th))
        dr.rectangle((c0 * tw, r0 * th + th - 28, (c0 + 1) * tw, (r0 + 1) * th), fill=(20, 20, 20))
        dr.text((c0 * tw + 8, r0 * th + th - 25), f"{k} ({manifest[k]['license']})", fill=(255, 245, 220), font=font)
    sheet.save(OUT / "media_contact_sheet.jpg", quality=88)
    print(f"\nDownloaded {len(manifest)} verified photos and saved media_contact_sheet.jpg")

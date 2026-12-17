import concurrent.futures as cf
import html
import io
import json
import re
from pathlib import Path
import requests
from PIL import Image, ImageOps, ImageDraw, ImageFont

WORK = Path("work")
OUT = WORK / "media"
OUT.mkdir(exist_ok=True)
HEADERS = {"User-Agent": "FruitEducationShort/1.0 (Wikimedia attribution research)"}
PICKS = {
    "bbq": "15-minutes-easy-vegan-BBQ-Pulled-Jackfruit-burgers -37.jpg",
    "bbq2": "Hamburguesa Jackfruit.jpg",
    "bbq3": "Hamburger z szarpanym jackfruitem (Poznan) (2).jpg",
    "bbq4": "Hamburger z szarpanym jackfruitem (Poznan) (1).jpg",
    "prep1": "Jackfruit for curry 01.jpg",
    "prep2": "Jackfruit for curry 02.jpg",
    "prep3": "Jackfruit for curry 03.jpg",
    "prep4": "Artocarpus heterophyllus young jackfruit.JPG",
    "curry1": "Jackfruit curry, Kerala.jpg",
    "curry2": "Raw Jackfruit Curry.jpg",
    "curry3": "Jackfruit curry 2023.jpg",
    "curry4": "Baby jack fruit curry-Sri Lanka.jpg",
    "curry5": "Jackfruit curry.jpg",
    "curry6": "Unripe Jackfruit & Potato Curry - Kolkata 2011-02-25 1731.JPG",
    "tree1": "Jackfruit Tree Kerala.jpg",
    "tree2": "Jack fruit tree in kerala.JPG",
    "tree3": "Jackfruits.JPG",
    "tree4": "Jackfruit from Kerala.jpg",
    "tree5": "Jack fruits and tree.jpg",
    "tree6": "Ambalavayal jackfruit tree.jpg",
    "tree7": "Jackfruit 01.jpg",
    "tree8": "Jackfruit Ripe Tree Balamuri Coorg Feb24 D72 25699.jpg",
    "tree9": "Jack fruit kerala.JPG",
    "ripe1": "Ripe jackfruit.jpg",
    "ripe2": "Ripe Jackfruit.jpg",
    "ripe3": "Jackfruit opened.jpg",
    "ripe4": "Jackfruit flesh.jpg",
    "ripe5": "Jackfruit Bangladesh (3).jpg",
    "ripe6": "Jackfruit cut open.jpg",
    "ripe7": "Jackfruit (Artocarpus heterophyllus) and its flesh.jpg",
}

def fetch(item):
    key, title = item
    response = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        params={"format":"json","action":"query","redirects":1,"titles":"File:"+title,
                "prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":960},
        headers=HEADERS,timeout=20)
    response.raise_for_status()
    page = next(iter(response.json()["query"]["pages"].values()))
    if "imageinfo" not in page:
        return key, {"title":title,"error":"missing"}
    info = page["imageinfo"][0]
    def get(field):
        return html.unescape(re.sub(r"<[^>]*>", "", info["extmetadata"].get(field,{}).get("value",""))).strip()
    record = {"title":page["title"][5:],"author":get("Artist"),"licence":get("LicenseShortName"),
              "licence_url":get("LicenseUrl"),"page":info["descriptionurl"],"original":info["url"],
              "description":get("ImageDescription"),"width":info["width"],"height":info["height"]}
    if record["licence"] not in {"CC0","Public domain","CC BY 2.0","CC BY 2.5","CC BY 3.0","CC BY 4.0","CC BY-SA 2.0","CC BY-SA 2.5","CC BY-SA 3.0","CC BY-SA 4.0"}:
        return key, record
    try:
        pic = requests.get(info.get("thumburl",info["url"]),headers=HEADERS,timeout=20)
        if pic.status_code != 200:
            pic = requests.get(info["url"],headers=HEADERS,timeout=30)
        pic.raise_for_status()
        source = ImageOps.exif_transpose(Image.open(io.BytesIO(pic.content))).convert("RGB")
        source.thumbnail((1780,1780))
        source.save(OUT/f"{key}.jpg",quality=94)
    except Exception as error:
        record["error"]=str(error)
    return key, record

with cf.ThreadPoolExecutor(max_workers=6) as pool:
    results = dict(pool.map(fetch,PICKS.items()))
(WORK/"media-candidates.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
grid=Image.new("RGB",(1200,((len(PICKS)+5)//6)*174),(23,28,25))
d=ImageDraw.Draw(grid)
font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",14)
for i,(key,row) in enumerate(results.items()):
    x,y=(i%6)*200,(i//6)*174
    path=OUT/f"{key}.jpg"
    if path.exists():
        im=ImageOps.contain(Image.open(path),(194,140))
        grid.paste(im,(x+(200-im.width)//2,y))
    d.text((x+5,y+143),f"{key} | {row.get('licence','missing')}",font=font,fill="white")
    print(key,row.get("licence"),row.get("author"),row.get("description","")[:180],row.get("error",""))
grid.save(WORK/"media-contact.jpg",quality=92)

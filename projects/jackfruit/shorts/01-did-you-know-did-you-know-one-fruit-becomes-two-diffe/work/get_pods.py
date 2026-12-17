import concurrent.futures as cf
import json
from pathlib import Path
source=Path("work/get_media.py").read_text(encoding="utf-8-sig").split("with cf.ThreadPoolExecutor")[0]
ns={}
exec(source.split("PICKS = {")[0]+"def fetch("+source.split("def fetch(",1)[1],ns)
Image,ImageDraw,ImageFont,ImageOps=[ns[x] for x in ('Image','ImageDraw','ImageFont','ImageOps')]
more={
 "pods1":"Jackfruit Flesh chopped.jpg",
 "pods2":"Jackfruit flesh with the seed inside shown.jpg",
 "pods3":"Artocarpus heterophyllus - Jackfruit Flesh - Kolkata 2014-06-19 4941.JPG",
 "pods4":"Artocarpus heterophyllus - Jackfruit Flesh - Kolkata 2014-06-19 4944.JPG",
 "pods5":"Artocarpus heterophyllus - Jackfruit Flesh - Kolkata 2014-06-19 4945.JPG",
 "pods6":"Artocarpus heterophyllus - Flickr - Alex Popovkin, Bahia, Brazil (5).jpg",
 "pods7":"Artocarpus heterophyllus - Flickr - Alex Popovkin, Bahia, Brazil (6).jpg",
 "pods8":"JackfruitArils&Seeds.jpg",
 "pods9":"Jack Fruit Opened.jpg",
}
import inspect
src=fetch_code=source.split("def fetch(",1)[1]
src=src.replace('info.get("thumburl",info["url"])','info.get("thumburl",info["url"]).split("?")[0]').replace('requests.get(info["url"],','requests.get(info["url"].split("?")[0],')
exec("def fetch("+src,ns)
with cf.ThreadPoolExecutor(max_workers=4) as pool:
    rows=dict(pool.map(ns['fetch'],more.items()))
work=Path('work')
old=json.loads((work/'media-candidates.json').read_text(encoding='utf-8'))
(work/'media-candidates.json').write_text(json.dumps(old|rows,indent=2,ensure_ascii=False),encoding='utf-8')
grid=Image.new("RGB",(1100,((len(more)+4)//5)*176),(23,28,25))
d=ImageDraw.Draw(grid); font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",14)
for i,(key,row) in enumerate(rows.items()):
    x,y=(i%5)*220,(i//5)*176
    path=work/'media'/f'{key}.jpg'
    if path.exists():
        im=ImageOps.contain(Image.open(path),(212,143))
        grid.paste(im,(x+(220-im.width)//2,y))
    d.text((x+5,y+146),f"{key} | {row.get('licence','missing')}",font=font,fill="white")
    print(key,row.get('licence'),row.get('description','')[:130],row.get('error',''))
grid.save(work/'pods-contact.jpg',quality=91)


import concurrent.futures as cf
import json
from pathlib import Path
source=Path("work/get_media.py").read_text(encoding="utf-8-sig").split("with cf.ThreadPoolExecutor")[0]
ns={}
exec(source.split("PICKS = {")[0]+"def fetch("+source.split("def fetch(",1)[1],ns)
Image,ImageDraw,ImageFont,ImageOps=[ns[x] for x in ('Image','ImageDraw','ImageFont','ImageOps')]
more={
 "gold1":"Jack Fruit Opened.jpg",
 "gold2":"Jack fruit split a.jpg",
 "gold3":"Jack fruit split b.jpg",
 "gold4":"Jackfruit - internals.jpg",
 "gold5":"Jackfruit detail.jpg",
 "gold6":"Jackfruit - ചക്ക കുറുകെ മുറിച്ചത്.JPG",
 "gold7":"Jackfruit (68715683).jpeg",
 "gold8":"Selling Jackfruit in Bangkok3.jpg",
 "gold9":"JackfruitArils&Seeds.jpg",
 "gold10":"Jack Fruit (4389277220).jpg",
 "gold11":"SZ 深圳 Shenzhen 寶安 BaoAn 沙井 Shajing 京基百納 Kingkey Banner 購物商城 盒馬鮮生 Freshippo Store 大樹菠蘿 jackfruit September 2024 01.jpg",
 "gold12":"Artocarpus heterophyllus (fruit section).JPG",
 "gold13":"Jack Fruit - പ്ലാവ്, ചക്ക.jpg",
 "gold14":"Jackfruit - Kerala's official fruit.jpg",
 "gold15":"Jackfruit (21642068203).jpg",
 "tree10":"Jackfruit tree (Artocarpus heterophyllus) heavily laden with fruit in an Indian village 01.jpg",
 "tree11":"Jackfruit tree (Artocarpus heterophyllus) heavily laden with fruit in an Indian village 02.jpg",
 "tree12":"Jackfruit tree (Artocarpus heterophyllus) heavily laden with fruit in an Indian village 03.jpg",
 "tree13":"Jackfruit closeup.jpg",
}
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
grid.save(work/'more-contact.jpg',quality=91)

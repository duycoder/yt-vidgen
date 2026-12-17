import concurrent.futures as cf
import json
from pathlib import Path
import runpy

source=Path("work/get_media.py").read_text(encoding="utf-8-sig").split("with cf.ThreadPoolExecutor")[0]
head=source.split("PICKS = {")[0]
fetch="def fetch(" + source.split("def fetch(",1)[1]
ns={}
exec(head+fetch,ns)
Image,ImageDraw,ImageFont,ImageOps=[ns[x] for x in ('Image','ImageDraw','ImageFont','ImageOps')]
more={
 "cut1":"Street vendor slicing fresh jackfruit.jpg",
 "cut2":"Jackfruit split open, from Queensland Australia..jpg",
 "cut3":"Artocarpus heterophyllus.jpg",
 "cut4":"Jackfruit NS-1 01 Asit.jpg",
 "cut5":"Jackfruitarils&seeds.jpg",
 "cut6":"Selling jackfruit in Bangkok3.jpg",
 "cut7":"Jackfruit flesh and seeds.jpg",
 "cut8":"Jackfruits in Vietnam.jpg",
 "cut9":"Jackfruit seeds and flesh.jpg",
 "cut10":"Jackfruit open.jpg",
 "cut11":"Jackfruit pods.jpg",
 "cut12":"Jackfruit 03.jpg",
 "cut13":"Jackfruit 02.jpg",
 "cut14":"Jackfruit in India.jpg",
 "cut15":"Jackfruit on the hand.jpg",
 "cut16":"Nangka (jackfruit).jpg",
 "cut17":"Jackfruit at a market.jpg"
}
headers=ns['HEADERS']; requests=ns['requests']
r=requests.get('https://commons.wikimedia.org/w/api.php',params={'format':'json','action':'query','list':'categorymembers','cmtitle':'Category:Artocarpus heterophyllus (fruit)','cmtype':'file|subcat','cmlimit':200},headers=headers,timeout=20)
print('\n'.join(x['title'] for x in r.json()['query']['categorymembers']))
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
grid.save(work/'ripe-contact.jpg',quality=91)

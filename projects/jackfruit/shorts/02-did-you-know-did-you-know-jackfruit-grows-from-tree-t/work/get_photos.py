from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, urllib.request, urllib.parse, re, html
from PIL import Image, ImageOps, ImageDraw
names = {
"cluster":"Jackfruit growing on tree trunk.jpg", "kerala":"Jackfruits.JPG", "kerala-wide":"Jackfruit Tree Kerala.jpg", "kerala-fruit":"Jack fruit on tree.jpg", "tamil":"Jackfruit tree, Kanyakumari.jpg", "west":"Jack fruits and tree.jpg", "forest":"Tree full of jackfruit.jpg", "shiroli":"'Jackfruit' tree in Shiroli forests of Ratnagiri District in India,.JPG", "small":"Small Jackfruit.jpg", "buds":"Jack Fruit Buds.jpg", "flower":"Arto heterophyllus pistillate infl Pj.jpg", "young":"Artocarpus heterophyllus 04 - Young fruit.jpg", "malaysia":"Artocarpus heterophyllus 290519214.jpg", "thai":"Artocarpus heterophyllus 392255926.jpg", "phil":"Artocarpus heterophyllus 370562838.jpg", "cacao-red":"Theobroma cacao (red pods - Haiti).jpg", "cacao-green":"Cacao-pod hg.jpg", "cacao-tree":"Theobroma cacao.jpg", "cacao-pods":"Cocoa Pods.JPG", "cacao-starr":"Starr 070321-6025 Theobroma cacao.jpg", "low":"Jack fruit tree 01.jpg","gujarat":"Jackfruit tree.jpg","apple":"Apples on tree 2011 G1.jpg","mango":"Mangoes on tree.jpg",
}
base=Path("work/photos");base.mkdir(exist_ok=True)
def read(url):
 req=urllib.request.Request(url,headers={"User-Agent":"FruitFactsShort/1.0 (Wikimedia attribution and education editor)"})
 with urllib.request.urlopen(req,timeout=22) as response: return response.read()
def fetch(row):
 k,n=row
 n=n.replace(" ","_")
 h=hashlib.md5(n.encode()).hexdigest()
 q=urllib.parse.quote(n)
 try:
  src=read(f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}")
  (base/f"{k}.jpg").write_bytes(src)
 except Exception as e: print("IMAGE",k,e,flush=True)
 try:
  src=read(f"https://commons.wikimedia.org/wiki/File:{q}").decode()
  (base/f"{k}.html").write_text(src,encoding="utf-8")
  license = set(re.findall(r"https://creativecommons.org/(?:licenses/(?:by|by-sa)/[\d.]+|publicdomain/(?:zero|mark)/1.0)/",src))
  print("PAGE",k,sorted(license), "PD-SELF" if re.search(r"pd-self|released.*into the public domain",src,re.I) else "",flush=True)
 except Exception as e: print("PAGE",k,e,flush=True)
with ThreadPoolExecutor(max_workers=5) as ex: list(ex.map(fetch,names.items()))
files=sorted(base.glob("*.jpg"))+[Path("work/upload-preview.jpg")]
tile_w,tile_h=215,264
sheet=Image.new("RGB",(tile_w*6,tile_h*((len(files)+5)//6)),(19,28,23))
d=ImageDraw.Draw(sheet)
for i,path in enumerate(files):
 source=ImageOps.exif_transpose(Image.open(path));source.thumbnail((tile_w-12,tile_h-28))
 x,y=(i%6)*tile_w,(i//6)*tile_h
 sheet.paste(source,(x+(tile_w-source.width)//2,y+(tile_h-25-source.height)//2))
 d.text((x+8,y+tile_h-21),path.stem, fill="white")
sheet.save("work/asset-sheet.jpg",quality=91)

from pathlib import Path
import re, html, hashlib, urllib.request, urllib.parse
from PIL import Image, ImageOps, ImageDraw
names={"ground":"Low Jackfruit.jpg","uganda":"A jack fruit tree with ripening jack fruit.jpg","cacao-ccby":"Theobroma cacao 367206005.jpg","fruit-bark":"Artocarpus heterophyllus (Jackfruit) (28260497833).jpg","cacao-pods":"Cocoa Pods.JPG","low":"Jack fruit tree 01.jpg","small":"Small Jackfruit.jpg","buds":"Jack Fruit Buds.jpg","forest":"Tree full of jackfruit.jpg","apple":"Apples on tree 2011 G1.jpg","mango":"Mangoes on tree.jpg","thai":"Artocarpus heterophyllus 392255926.jpg","malaysia":"Artocarpus heterophyllus 290519214.jpg"}
base = Path("work/photos")
def read(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"FruitFactsShort/1.0 (educational video editor)"}),timeout=12) as r: return r.read()
for key, name in names.items():
 n=name.replace(" ","_"); q=urllib.parse.quote(n); h=hashlib.md5(n.encode()).hexdigest()
 page=base/f"{key}.html"; target=base/f"{key}.jpg"
 try:
  if not page.exists(): page.write_bytes(read(f"https://commons.wikimedia.org/wiki/File:{q}"))
  if target.exists(): continue
  s=page.read_text(encoding="utf-8")
  thumbs=re.findall(r'//upload\.wikimedia\.org/wikipedia/commons/thumb/[^" ,<>]+',s)
  links=list(dict.fromkeys([f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}"]+["https:"+html.unescape(a) for a in thumbs if q.lower() in a.lower() and ("960px" in a or "1280px" in a or "500px" in a)]))
  for url in links:
   try:
    data=read(url)
    target.write_bytes(data)
    print(key,len(data),flush=True)
    break
   except Exception as e: print(key,e,flush=True)
 except Exception as e: print(key,e,flush=True)
files=sorted(base.glob("*.jpg"))
tile_w,tile_h=215,264
sheet=Image.new("RGB",(tile_w*6,tile_h*((len(files)+5)//6)),(19,28,23)); d=ImageDraw.Draw(sheet)
for i,path in enumerate(files):
 source=ImageOps.exif_transpose(Image.open(path)); source.thumbnail((tile_w-12,tile_h-28))
 x,y=(i%6)*tile_w,(i//6)*tile_h
 sheet.paste(source,(x+(tile_w-source.width)//2,y+(tile_h-25-source.height)//2)); d.text((x+8,y+tile_h-21),path.stem,fill="white")
sheet.save("work/asset-sheet-2.jpg",quality=91)

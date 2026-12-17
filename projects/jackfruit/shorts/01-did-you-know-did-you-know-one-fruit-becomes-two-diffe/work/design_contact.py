from pathlib import Path
from PIL import Image,ImageDraw
work=Path("work")
files=list(sorted(work.glob("preview-*.jpg")))+list(sorted((work/"media").glob("pods*.jpg")))
w,h=200,350
out=Image.new("RGB",(w*6,(h+26)*((len(files)+5)//6)),(20,24,22))
d=ImageDraw.Draw(out)
for i,p in enumerate(files):
    x,y=i%6*w,i//6*(h+26)
    pic=Image.open(p); pic.thumbnail((w,h))
    out.paste(pic,(x+(w-pic.width)//2,y+(h-pic.height)//2))
    d.text((x+8,y+h+3),p.stem,fill='white')
out.save(work/"design-contact.jpg",quality=93)

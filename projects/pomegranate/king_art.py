from PIL import Image,ImageDraw,ImageOps,ImageFont,ImageFilter
import numpy as np,cv2 as cv,json,math,subprocess
from pathlib import Path
from functools import lru_cache
d=Path(__file__).parent/'King'
cv.setNumThreads(3)
W,H=1280,720
paper=(247,242,228)
ink=(40,56,47)
red=(151,39,51)
gold=(184,127,55)
def ease(z):
    v=max(0.,min(1.,z))
    return v*v*(3-2*v)
@lru_cache(24)
def font(size,serif):
    return ImageFont.truetype('C:/Windows/Fonts/'+('georgia.ttf' if serif else 'segoeui.ttf'),size)
def txt(g,x,y,s,size,c=ink,serif=True,anchor='la'):
    g.text((x,y),s,font=font(size,serif),fill=c,anchor=anchor)
def wrap(img):
    return cv.cvtColor(np.array(img),cv.COLOR_RGB2BGR)
def base(kicker,heading):
    im=Image.new('RGB',(W,H),paper)
    g=ImageDraw.Draw(im)
    txt(g,72,55,kicker,21,red,False)
    txt(g,70,98,heading,45)
    return im,g
photos=dict(valley='Thebes',annexe='The_Tomb',whole='Pomegranate_fruit',boat='Bodrum',orchard='Pomegranate_tree',flower='Punica_',branch='Cracked_',still='Pomegranate_tree',inside='Pomegranate_fruit',macro='Pomegranate_seed',bowl='Pomegranate_seed',plate='Salad_',juice='Pomegranate_juice',spoon='Pomegranate_mol',endfruit='Pomegranate_crown')
@lru_cache(4)
def photo(key):
    if key=='hold':key='boat'
    path=next(f for f in d.glob(photos.get(key,key)+'*') if f.suffix in ['.jpg','.png'] and not f.name.startswith('photo'))
    a=ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    a.thumbnail((3100,2200),Image.Resampling.LANCZOS)
    return wrap(a)
def crop(key,w,h,z,x,y):
    im=photo(key)
    ih,iw=im.shape[:2]
    scale=max(w/iw,h/ih)*z
    mx=min(0,max(w-iw*scale,w/2-x*iw*scale))
    my=min(0,max(h-ih*scale,h/2-y*ih*scale))
    return cv.warpAffine(im,np.float32([[scale,0,mx],[0,scale,my]]),(w,h),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
def vignette(g,im,rows):
    shade=Image.new('RGBA',(W,270))
    dr=ImageDraw.Draw(shade)
    for j in range(270):
        dr.line((0,j,W,j),fill=(18,18,12,int(211*(1-j/270)**1.6)))
    for i,line in enumerate(rows):
        txt(dr,71,44+i*51,line,40 if i==0 else 25,'#fff5df',i==0)
    arr=np.array(shade)
    opacity=arr[:,:,3:4].astype('f')/255
    im[:270]=im[:270]*(1-opacity)+arr[:,:,2::-1]*opacity
# An original schematic profile. The reference plate stays outside the edit.
@lru_cache(1)
def silver_art():
    # Four samples per source unit keep the engraving continuous during zooms.
    S=5
    img=Image.new('RGB',(400*S,440*S),paper)
    draw=ImageDraw.Draw(img)
    def point(x,y):
        return round((200+x)*S),round((229+y)*S)
    def path(pts,color,width=1):
        draw.line([point(x,y) for x,y in pts],fill=color,width=round(width*S),joint='curve')
    def oval(x,y,a,b,color):
        draw.ellipse([point(x-a,y-b),point(x+a,y+b)],fill=color)
    def curve(a,b,c,d):
        t=np.linspace(0,1,72)[:,None]
        return (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d
    oval(0,187,122,9,(229,220,201))
    oval(0,186,87,5,(197,189,172))
    profile=curve(np.array([60,-65]),np.array([60,-42]),np.array([160,-63]),np.array([160,52]))
    bottom=curve(np.array([160,52]),np.array([160,142]),np.array([95,186]),np.array([0,186]))
    side=np.vstack([profile,bottom])
    body=np.vstack([side,side[::-1]*[-1,1]])
    crown=[(-60,-55),(-61,-125),(-72,-158),(-96,-188),(-63,-171),(-42,-151),(-48,-211),(-22,-183),(-5,-152),(5,-215),(25,-185),(32,-153),(58,-207),(54,-157),(92,-188),(69,-144),(60,-115),(60,-55)]
    def silver(points,radius,high):
        mask=Image.new('L',img.size)
        ImageDraw.Draw(mask).polygon([point(x,y) for x,y in points],fill=255)
        stops=[-1,-.88,-.64,-.47,-.28,.01,.35,.61,.87,1]
        values=[98,155,204,244,211,171,152,103,69,123]
        x=(np.arange(img.width)/S-200)/radius
        lum=np.interp(x,stops,values)
        y=np.arange(img.height)[:,None]/S-229
        level=lum+high*np.exp(-((y-24)/78)**2)-30*np.clip((y-83)/95,0,1)
        metal=np.stack([level-2,level+3,level+2],axis=2)
        img.paste(Image.fromarray(np.clip(metal,0,255).astype('uint8')),mask=mask)
        path(points,(96,103,98),.8)
        return mask
    silver(body,160,11)
    neck=silver(crown,65,0)
    plain=img.copy()
    for sign in [-1,1]:
        for x0,y0,x1,y1 in [(5,-215,0,-117),(58,-207,31,-121),(92,-188,55,-123)]:
            path([(x0*sign,y0+2),(x1*sign,y1)],(110,117,110),.8)
    img.paste(plain,mask=ImageOps.invert(neck))
    for y0 in (-120,-112,-66,-60):
        path([(x,y0+5*(1-(x/60)**2)) for x in range(-59,60)],(86,92,86),1)
    for j in range(8):
        path([(x,-56+7*(1-(x/61)**2)+j) for x in range(-60,61)],(97+j*9,103+j*9,99+j*9),1.3)
    def bend(x):return 19-23*(x/160)**2
    for shift in [-23,-19,19,23]:
        w=133 if shift==-23 else 137 if shift==-19 else 155
        path([(x,bend(x)+shift) for x in range(-w,w+1)],(72,80,78),1.1)
    for k in range(-4,5):
        x=32*k
        y=bend(x)
        width=1-.42*(x/140)**2
        for j in range(6):
            a=j*math.pi/3
            cx=x+7*width*math.cos(a)
            cy=y+7*math.sin(a)
            oval(cx,cy,4*width,4,(73,85,82))
            oval(cx,cy,3.1*width,3.1,(223,223,211))
        oval(x,y,3.5*width,3.5,(95,104,94))
        if k<4:
            for sign in [1,-1]:
                m=x+16
                path([(m-5,bend(m)),(m,bend(m)+7*sign),(m+5,bend(m)),(m,bend(m)+sign*3),(m-5,bend(m))],(93,101,95),1)
    return img

def vessel(im,cx,cy,s,reveal=1):
    w,h=round(400*s),round(440*s)
    art=silver_art().resize((w,h),Image.Resampling.LANCZOS)
    if reveal<1:
        y=max(0,round((425-418*reveal)*s))
        art=art.crop((0,y,w,h))
    else:y=0
    im.paste(art,(round(cx-200*s),round(cy-229*s)+y))
def card(key,u):
    im,g=base('EGYPT    /    VALLEY OF THE KINGS','Object 469' if key=='vase' else 'Silverwork' if key=='detail' else 'A familiar outline')
    if key=='return':
        vessel(im,360,399,1.05)
        art=Image.fromarray(crop('whole',561,480,1.44,.698,.45)[:,:,::-1])
        im.paste(art,(642,145))
        txt(g,361,642,'Silver vessel',24,ink,True,'ma')
        txt(g,917,642,'Fresh pomegranate',24,ink,True,'ma')
    else:
        vessel(im,901,401,1.09+.04*u,ease(u*1.8) if key=='vase' else 1)
        if key=='vase':
            txt(g,74,251,'Tutankhamun’s tomb',36)
            txt(g,74,314,'Annexe   /   1927–28 season',26,ink,False)
            txt(g,74,407,'Silver vase in the form',34,red)
            txt(g,74,454,'of a pomegranate',34,red)
        else:
            for y,label,delay,x in [(413,'Floral band',0,774),(220,'Crown',.48,855)]:
                a=ease((u-delay)*5)
                if a:
                    txt(g,74,y,label,32,red,True,'lm')
                    left=g.textbbox((74,y),label,font=font(32,True),anchor='lm')[2]+28
                    tip=round(left+(x-left)*a)
                    g.line((left,y,tip,y),fill=gold,width=2)
                    if a>.99:
                        g.ellipse((x-5,y-5,x+5,y+5),fill=gold,outline=paper,width=2)
    txt(g,74,666,'Interpretive drawing   /   H. Carter, vol. III, plate LXXIII A',19,ink,False)
    return wrap(im)
@lru_cache(1)
def mapbase():
    im=Image.new('RGB',(W,H),(158,192,191))
    g=ImageDraw.Draw(im)
    for f in json.loads((d/'land.json').read_text())['features']:
        geo=f['geometry']
        for ring in geo['coordinates']:
            if geo['type']=='MultiPolygon':ring=ring[0]
            if not any(15<x<49 and 19<y<43 for x,y in ring):continue
            g.polygon([xy(x,y) for x,y in ring],fill=(235,222,185),outline=(188,166,126))
    txt(g,398,308,'MEDITERRANEAN  SEA',20,(40,90,91),False,'mm')
    txt(g,450,540,'E G Y P T',22,ink,False,'mm')
    txt(g,636,74,'T Ü R K I Y E',23,ink,False,'mm')
    return im
def xy(x,y):return (round(640+(x-31)*40),round(360-(y-30.6)*46))
def mapshot(u):
    im=mapbase().copy()
    g=ImageDraw.Draw(im)
    for lon,lat,title,k in [(32.6,25.74,'Luxor',0),(29.69,36.13,'Uluburun',.49)]:
        if u<k:continue
        x,y=xy(lon,lat)
        r=round(10+20*(1-ease((u-k)*4)))
        g.ellipse((x-r,y-r,x+r,y+r),fill=red,outline=paper,width=3)
        txt(g,x+23,y-21,title,30,ink)
    return wrap(im)
def grain(g,x,y,r):
    g.ellipse((x-r,y-r,x+r,y+r),fill=(163,29,51),outline=(124,18,37),width=2)
    g.ellipse((x-r*.64,y-r*.7,x-r*.09,y-r*.12),fill=(248,159,138))
def kitchen(key,u):
    if key=='diagram':
        im,g=base('BOTANY    /    SEED COAT','A closer look at one seed')
        for w,h,c in [(194,175,red),(186,166,'#eb6460'),(95,84,'#eec492'),(73,60,'#ffebbc')]:
            g.ellipse((390-w,385-h,390+w,385+h),fill=c)
        for i,(y,tx,name) in enumerate([(276,488,'Juicy outer coat'),(406,469,'Firm inner coat'),(498,388,'Seed interior')]):
            if u>.1+.21*i:
                g.line((tx,y if i==0 else 394,676,y),fill=ink,width=2)
                txt(g,700,y-23,name,29)
        txt(g,72,641,'Seed structure varies by cultivar   /   schematic section',22,ink,False)
    elif key=='water':
        im,g=base('KITCHEN    /    SEPARATING THE FRUIT','Water separates the loose pieces')
        g.pieslice((249,-51,1031,592),0,180,fill='#c1dedc',outline='#578a89',width=4)
        g.line((249,270,1031,270),fill='#598d91',width=2)
        for j in range(18):
            x=405+(j*89)%456
            y=295+j%3*50+(266-((x-640)/25)**2-j%3*49-j%4*19)*ease(u*1.65-j*.018)
            grain(g,x,y,16)
        for j in range(5):
            x=425+89*j
            y=402-131*ease(u*1.8-j*.1)
            g.polygon([(x-27,y),(x-14,y-17),(x+12,y-10),(x+23,y+6),(x,y+13)],fill='#fffcde',outline='#cbb793')
        txt(g,72,214,'Pith floats',27,ink)
        txt(g,891,553,'Seeds sink',27,red)
    else:
        im,g=base('KITCHEN    /    REDUCTION','From juice to syrup')
        y=round(327+104*ease(u))
        g.rounded_rectangle((213,309,965,537),46,fill='#9e9991')
        g.rounded_rectangle((952,322,1170,347),12,fill='#785e46')
        g.rectangle((227,306,951,489),fill='#ebe5d6')
        g.rectangle((227,y,951,489),fill=(round(186-74*u),28,51))
        for j in range(9):
            x=309+j*72
            t=(u*1.7+j*.34)%1
            g.arc((x+20*t,y-36-116*t,x+59+20*t,y+17-116*t),65,188,fill=tuple(int(a+(b-a)*t) for a,b in zip((146,148,139),paper)),width=3)
        txt(g,74,616,'Water evaporates as the juice cooks.',29)
    return wrap(im)


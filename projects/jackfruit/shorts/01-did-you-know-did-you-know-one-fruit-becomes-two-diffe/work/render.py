"""Render the jackfruit Short from the supplied audio and local production assets."""
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json
import math
import random
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
WIDTH, HEIGHT, FPS = 1080, 1920, 30
DURATION = 56.5
WHITE = "#FFFDF2"
GOLD = "#FFE155"
GREEN = "#D5F473"
INK = "#111B16"
FONT_PATH = Path("C:/Windows/Fonts/DejaVuSansCondensed-Bold.ttf")
MEDIA = WORK / "media"
SCENES = json.loads((ROOT / "timings.json").read_text(encoding="utf-8-sig"))
OBSERVATIONS = json.loads((WORK / "word-observations.json").read_text(encoding="utf-8"))
cv2.setNumThreads(2)

@dataclass(frozen=True)
class Shot:
    start: float
    picture: str
    mode: str = "full"
    x: float = .5
    y: float = .49
    z: float = 1.
    pan: float = .025
    tag: str = ""

SHOTS = [
    Shot(0, "tree4", x=.47, y=.50, z=1.13, pan=-.025),
    Shot(2.42, "pods3", "display", x=.51, tag="SWEET"),
    Shot(4.10, "bbq", "display", x=.71, tag="SAVOURY"),
    Shot(SCENES[1]["start"], "tree2", x=.57, y=.51, pan=-.02),
    Shot(9.97, "tree3", x=.46, y=.48, z=1.06),
    Shot(12.70, "tree11", x=.54, y=.43, pan=-.02),
    Shot(SCENES[2]["start"], "prep3", x=.47, y=.55, z=1.03),
    Shot(18.20, "prep1", "display", x=.50, y=.51, tag="YOUNG JACKFRUIT"),
    Shot(20.85, "curry3", "display", x=.51, y=.54, tag="JACKFRUIT CURRY"),
    Shot(SCENES[3]["start"], "curry3", x=.62, y=.59, z=1.1),
    Shot(26.12, "fibres", "diagram"),
    Shot(28.85, "bbq", "macro", x=.71, y=.64),
    Shot(SCENES[4]["start"], "bbq", "display", x=.58, y=.55, tag="BBQ JACKFRUIT"),
    Shot(33.76, "bbq", "display", x=.76, y=.59, z=1.35, tag="BBQ JACKFRUIT"),
    Shot(35.88, "bbq3", x=.55, y=.47, z=1.03, pan=-.025),
    Shot(SCENES[5]["start"], "gold3", "display", x=.49, y=.48),
    Shot(40.82, "pods2", "display", x=.45, y=.52),
    Shot(43.57, "pods3", "display", x=.49, y=.52, tag="RIPE JACKFRUIT"),
    Shot(SCENES[6]["start"], "curry3+pods3", "split"),
    Shot(49.66, "curry1+pods4", "split"),
    Shot(52.42, "tree1", x=.57, y=.55, z=1.05, pan=-.026),
    Shot(54.36, "tree4", x=.47, y=.50, z=1.04),
]

HEADLINES = [
    (("ONE FRUIT.", WHITE, 143), ("TWO DIFFERENT", GOLD, 112), ("FOODS?!", GOLD, 151)),
    (("MEET THE GIANT", WHITE, 106), ("JACKFRUIT", GREEN, 151)),
    (("YOUNG =", GREEN, 139), ("FIRM & SAVOURY", WHITE, 103)),
    (("IT PULLS APART", WHITE, 110), ("LIKE MEAT!", GOLD, 144)),
    (("HELLO, VEGAN", WHITE, 120), ("PULLED PORK!", GOLD, 123)),
    (("RIPE =", GOLD, 154), ("GOLDEN & SWEET!", WHITE, 98)),
    (("ONE TREE.", WHITE, 143), ("TWO FOOD", GOLD, 134), ("IDENTITIES.", GOLD, 120)),
]
QUESTION = (("SAVOURY OR", WHITE, 127), ("SWEET?", GOLD, 160))
QUESTION_START = 53.10
STARTS = [round(scene["start"] * FPS) for scene in SCENES]
CUTS = [round(shot.start * FPS) for shot in SHOTS] + [round(DURATION * FPS)]

@dataclass(frozen=True)
class Layer:
    rgb: np.ndarray
    alpha: np.ndarray

    @property
    def width(self):
        return self.rgb.shape[1]

    @property
    def height(self):
        return self.rgb.shape[0]

def layer(im):
    rgb = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGBA2BGR)
    return Layer(rgb, np.asarray(im.getchannel("A"))[..., None].astype(np.float32) / 255)

def paste(frame, item, x, y):
    x, y = round(x), round(y)
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + item.width, WIDTH), min(y + item.height, HEIGHT)
    if x0 >= x1 or y0 >= y1:
        return
    region = frame[y0:y1, x0:x1]
    b, c = y0-y, x0-x
    src = item.rgb[b:b+y1-y0, c:c+x1-x0]
    alpha = item.alpha[b:b+y1-y0, c:c+x1-x0]
    region[:] = region + (src.astype(np.float32)-region)*alpha

@lru_cache(maxsize=None)
def font(size):
    return ImageFont.truetype(str(FONT_PATH), size)

def letter_spans(words, size):
    face = font(size)
    return [round(face.getlength(word)) for word in words]

@lru_cache(maxsize=None)
def lettering(words, size, fills, stroke=8, max_width=923):
    face = font(size)
    margin = stroke + 8
    widths = letter_spans(words, size)
    gap = round(face.getlength(" "))
    w = sum(widths) + gap*(len(words)-1) + margin*2
    bbox = face.getbbox("Ágp", anchor="lt")
    h = bbox[3] + margin*2 + 9
    im = Image.new("RGBA", (w,h))
    d = ImageDraw.Draw(im)
    x = margin
    d.fontmode = "L"
    for word, width, fill in zip(words,widths,fills):
        d.text((x,margin+4),word,font=face,fill=fill,anchor="lt",stroke_width=stroke,stroke_fill=INK)
        x += width + gap
    if w > max_width:
        im = im.resize((max_width,h),Image.Resampling.LANCZOS)
    return layer(im)

@lru_cache(maxsize=None)
def label(text, fill):
    face = font(42)
    width = round(face.getlength(text)) + 62
    im = Image.new("RGBA",(width,76))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,width-1,75),radius=37,fill=fill,outline=INK,width=4)
    d.text((width/2,39),text,font=face,fill=INK,anchor="mm")
    return layer(im)

def mascot_art():
    im = Image.new("RGBA",(420,520))
    d = ImageDraw.Draw(im)
    rng = random.Random(27)
    cx, cy, rx, ry = 207, 269, 135, 192
    shape = []
    for i in range(124):
        angle = i*math.tau/124
        spike = 1 + (rng.uniform(.013,.070) if i%2 else rng.uniform(-.019,.000))
        shape.append((cx+rx*math.cos(angle)*spike,cy+ry*math.sin(angle)*spike))
    d.line(((189,118),(187,66),(210,26)),fill=INK,width=32,joint="curve")
    d.line(((189,118),(187,66),(210,26)),fill="#B48B56",width=16,joint="curve")
    d.polygon([(203,79),(238,38),(288,32),(337,45),(297,83),(247,99)],fill="#6CAF54",outline=INK,width=8)
    d.line(((216,78),(281,59),(316,50)),fill="#C4E65E",width=5)
    d.polygon(shape,fill="#A3C749",outline=INK,width=10)
    d.ellipse((102,105,261,366),fill="#B8D652")
    for y in range(112,444,23):
        for x in range(86+(y//23%2)*9,334,20):
            if ((x-cx)/125)**2+((y-cy)/178)**2 < 1 and (y < 208 or y>360 or x<114 or x>301):
                r=rng.randint(4,9)
                d.polygon(((x-r,y),(x+1,y-r),(x+r,y-1),(x+3,y+r)), fill=rng.choice(("#7A9B3C","#71933A","#8DAB3D","#D4E979")))
    for ex in (158,252):
        d.ellipse((ex-32,216,ex+33,294),fill=WHITE,outline=INK,width=7)
        d.ellipse((ex-9,240,ex+18,279),fill=INK)
        d.ellipse((ex+4,242,ex+13,252),fill="white")
        d.arc((ex-29,190,ex+28,216),196,333,fill=INK,width=9)
    d.ellipse((117,293,151,311),fill="#F08E67")
    d.ellipse((263,296,297,314),fill="#F08E67")
    d.ellipse((181,298,233,359),fill="#402A23",outline=INK,width=7)
    d.ellipse((191,333,224,352),fill="#F08E67")
    d.ellipse((110,144,131,186),fill="#D8E984")
    return im.crop(im.getbbox())

MASCOT = mascot_art()

@lru_cache(maxsize=220)
def mascot_pose(tick, large):
    t = tick / FPS
    scale = (1 + .035*math.sin(6*t)) * (1.1 if large else 1)
    w = round(257*scale)
    h = round(MASCOT.height*w/MASCOT.width)
    im = MASCOT.resize((w,h),Image.Resampling.LANCZOS)
    return layer(im.rotate(11+3*math.sin(t*5),resample=Image.Resampling.BICUBIC,expand=True))

@lru_cache(maxsize=None)
def photo(key):
    image = cv2.imread(str(MEDIA / f"{key}.jpg"))
    if image is None:
        raise FileNotFoundError(key)
    return image

def crop(source,w,h,x=.5,y=.5,z=1.):
    sh,sw=source.shape[:2]
    scale=max(w/sw,h/sh)*z
    left=np.clip(x*sw-w/(2*scale),0,sw-w/scale)
    top=np.clip(y*sh-h/(2*scale),0,sh-h/scale)
    affine=np.array([[scale,0,-left*scale],[0,scale,-top*scale]],np.float32)
    return cv2.warpAffine(source,affine,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)

def shade_table(mode):
    y = np.arange(HEIGHT,dtype=np.float32)
    dark = np.interp(y,[0,300,430,545,660,780,1180,1320,1450,1540,1919],
                     [.66,.58,.47,.36,.15,.01,.01,.11,.47,.56,.68])
    if mode == "display" or mode == "macro":
        dark = np.interp(y,[0,480,640,860,1080,1260,1480,1919],
                          [.82,.77,.63,.53,.53,.62,.75,.83])
    if mode == "split":
        dark = np.interp(y,[0,306,565,680,1160,1280,1490,1919],
                          [.85,.75,.57,.26,.12,.43,.63,.73])
    return dark.astype(np.float32)[:,None,None]

SHADE = {mode:shade_table(mode) for mode in ("full","display","split","macro")}

@lru_cache(maxsize=None)
def shade_buffers(mode):
    factor = SHADE[mode]
    # Channel bias keeps the shadows green while the photos retain their highlights.
    dark_color = np.array((12,24,13) if mode not in ("macro","display") else (16,24,16),np.float32)
    shape = (HEIGHT, WIDTH, 3)
    return np.broadcast_to(1-factor,shape).copy(), np.broadcast_to((factor*dark_color).astype(np.uint8),shape).copy()

def shade(frame,mode):
    keep, bias = shade_buffers(mode)
    return cv2.add(cv2.multiply(frame,keep,dtype=cv2.CV_8U),bias)

@lru_cache(maxsize=26)
def blurred_photo(key):
    im=crop(photo(key),270,480,.52,.52,1.05)
    return cv2.GaussianBlur(im,(0,0),15)

def card(frame, source, rect, x, y, z, edge):
    ix, iy, w, h = rect
    cv2.rectangle(frame,(ix-6,iy-6),(ix+w+5,iy+h+5),(14,24,16),-1)
    cv2.rectangle(frame,(ix-3,iy-3),(ix+w+2,iy+h+2),edge,-1)
    frame[iy:iy+h,ix:ix+w]=crop(source,w,h,x,y,z)

def split_background(shot, p):
    keys=shot.picture.split("+")
    left=crop(photo(keys[0]),540,HEIGHT,.51+.026*p,.53,1+.065*p)
    right=crop(photo(keys[1]),540,HEIGHT,.46-.026*p,.52,1+.065*p)
    frame=shade(np.concatenate((left,right),axis=1),"split")
    # Centred crop panels preserve more of each dish on a phone.
    for idx,key in enumerate(keys):
        x=42+idx*493
        color=(108,225,183) if idx==0 else (73,221,246)
        card(frame,photo(key),(x,725,466,505),.51,.54,1.02+.082*p,color)
        tag=label("SAVOURY CURRY" if idx==0 else "SWEET PODS",GREEN if idx==0 else GOLD)
        paste(frame,tag,x+233-tag.width/2,1198)
    return frame

@lru_cache(maxsize=1)
def diagram_bg():
    y,x=np.mgrid[0:HEIGHT,0:WIDTH]
    light=np.maximum(0,1-np.sqrt(((x-540)/780)**2+((y-980)/1000)**2))
    base=np.stack((17+light*13,26+light*38,17+light*24),axis=2).astype(np.uint8)
    for x1 in range(45, WIDTH, 64):
        for y1 in range(630, 1340, 64):
            cv2.circle(base,(x1,y1),2,(38,64,46),-1,cv2.LINE_AA)
    return base

def ellipse(frame, xy, radii, color, width=-1):
    cv2.ellipse(frame,xy,radii,0,0,360,color,width,cv2.LINE_AA)

def line(frame, points, fill, width):
    cv2.polylines(frame,[np.asarray(points,np.int32)],False,fill,width,cv2.LINE_AA)

def fork(frame, x, y, angle):
    ca,sa=math.cos(angle),math.sin(angle)
    def p(a,b):
        return round(x+a*ca-b*sa),round(y+a*sa+b*ca)
    for color,outline in [((24,27,26),8),((216,225,222),0)]:
        line(frame,[p(0,-220),p(0,-81),p(0,-39)],color,23+outline)
        line(frame,[p(-35,-49),p(-27,-26),p(0,-19),p(27,-26),p(35,-49)],color,12+outline)
        for offset in [-35,-12,12,35]:
            line(frame,[p(offset,-48),p(offset,25)],color,8+outline)

def fibre_diagram(p):
    frame=diagram_bg().copy()
    spread=32+170*min(1,max(0,(p-.18)/.58))**.82
    ellipse(frame,(544,1001),(423,279),(12,21,15))
    ellipse(frame,(536,974),(411,270),(39,57,44))
    ellipse(frame,(536,974),(391,250),(28,40,29))
    ellipse(frame,(536,974),(377,237),(38,51,37),3)
    rng=random.Random(73)
    for i in range(86):
        side = -1 if i%2 else 1
        a=rng.uniform(0,1)
        x0=540+side*(spread*a+10)+rng.uniform(-53,53)
        y0=974+rng.uniform(-104,105)*(.56+.38*a)
        dx=rng.uniform(37,125)*side
        dy=rng.uniform(-47,50)
        hue=rng.choice(((88,157,215),(106,181,230),(122,198,247),(76,136,187),(67,112,151)))
        pts=[]
        for q in np.linspace(0,1,12):
            pts.append((x0+dx*q,y0+dy*q+math.sin(q*math.pi)*rng.uniform(8,17)))
        line(frame,[(x+2,y+5) for x,y in pts],(22,29,24),rng.randint(7,12))
        line(frame,pts,hue,rng.randint(4,9))
    fork(frame,536-round(spread*.9),945,-.61)
    fork(frame,536+round(spread*.9),945,.58)
    if p>.40:
        for sign in (-1,1):
            ox=540+sign*round(spread+108)
            oy=1117
            line(frame,[(ox-sign*30,oy),(ox+sign*18,oy)],(122,220,244),5)
            line(frame,[(ox+sign*4,oy-12),(ox+sign*19,oy),(ox+sign*4,oy+12)],(122,220,244),5)
    return frame

def visual(shot,p):
    if shot.mode=="diagram":
        return fibre_diagram(p)
    if shot.mode=="split":
        return split_background(shot,p)
    source=photo(shot.picture)
    if shot.mode in ("display","macro"):
        bg=cv2.resize(blurred_photo(shot.picture),(WIDTH,HEIGHT),interpolation=cv2.INTER_LINEAR)
        frame=shade(bg,shot.mode)
        if shot.mode=="macro":
            card(frame,source,(73,693,934,584),.77-.018*p,.73,3.4+.29*p,(98,168,233))
        else:
            card(frame,source,(47,686,986,601),shot.x+shot.pan*p,shot.y,shot.z+.085*p,(106,192,219))
        if shot.tag:
            accent=GREEN if shot.tag in ("SAVOURY","YOUNG JACKFRUIT","JACKFRUIT CURRY") else GOLD
            item=label(shot.tag,accent)
            paste(frame,item,540-item.width/2,1248)
        return frame
    return shade(crop(source,WIDTH,HEIGHT,shot.x+shot.pan*p,shot.y,shot.z+.12*p),"full")

def normalize(word):
    return "".join(ch for ch in word.casefold() if ch.isalnum())

def timed_captions():
    chunks=[]
    for scene, observations in zip(SCENES,OBSERVATIONS,strict=True):
        text=scene["voice"].split()
        if [normalize(x) for x in text]!=[normalize(x["text"]) for x in observations]:
            raise ValueError(f"Transcript differs in scene {scene['scene']}")
        start=0
        for i,word in enumerate(text):
            boundary=word[-1] in ",.!?…" or i-start==2 or i==len(text)-1
            if not boundary:
                continue
            clip=tuple(text[start:i+1])
            times=[round(max(scene["start"],x["start"]-.025)*FPS) for x in observations[start:i+1]]
            if start == 0:
                times[0] = round(scene["start"] * FPS)
            end_seconds=min(scene["end"]+.10,observations[i]["end"]+.27)
            if i+1<len(text):
                end_seconds=min(end_seconds,observations[i+1]["start"]-.025)
            end=max(times[-1]+1,round(end_seconds*FPS))
            chunks.append((times[0],end,tuple(times),clip))
            start=i+1
    return chunks

CAPTIONS=timed_captions()
CAPTION_STARTS=[entry[0] for entry in CAPTIONS]

def caption(frame, index):
    k=bisect_right(CAPTION_STARTS,index)-1
    if k<0:
        return
    start,end,times,words=CAPTIONS[k]
    if index>=end:
        return
    current=bisect_right(times,index)-1
    fills=tuple(GOLD if i==current else WHITE for i in range(len(words)))
    item=lettering(words,82,fills,stroke=8,max_width=904)
    lift=round(9*max(0,1-(index-start)/5))
    paste(frame,item,512-item.width/2,1402+lift)

def headline(frame, index, scene_idx, shot_idx):
    when=index/FPS
    question=when>=QUESTION_START
    entries=QUESTION if question else HEADLINES[scene_idx]
    start=round(QUESTION_START*FPS) if question else STARTS[scene_idx]
    y=325 if len(entries)==3 else 345
    for i,(line_text,fill,size) in enumerate(entries):
        words=tuple(line_text.split())
        item=lettering(words,size,(fill,)*len(words),stroke=9,max_width=929)
        local=max(0,index-start-i)
        dx=0 if scene_idx==0 else (1 if i%2==0 else -1)*min(103,(WIDTH-item.width)/2-35)*max(0,1-local/8)**3
        gy=0 if scene_idx==0 else round(18*max(0,1-local/8)**3)
        paste(frame,item,540-item.width/2+dx,y+gy)
        y += round(size*.85)
    if shot_idx==0 or question:
        pose=mascot_pose(index if shot_idx==0 else index-round(QUESTION_START*FPS),shot_idx==0)
        base_x,base_y=(725,974) if shot_idx==0 else (716,978)
        paste(frame,pose,base_x,base_y+8*math.sin(when*6))

def render_frame(index, with_caption=True):
    shot_idx=bisect_right(CUTS,index)-1
    scene_idx=max(0,bisect_right(STARTS,index)-1)
    p=(index-CUTS[shot_idx])/(CUTS[shot_idx+1]-CUTS[shot_idx])
    frame=visual(SHOTS[shot_idx],p)
    headline(frame,index,scene_idx,shot_idx)
    if with_caption:
        caption(frame,index)
    return frame

def write_frame(path,index,with_caption=True):
    frame=render_frame(index,with_caption)
    if not cv2.imwrite(str(path),frame):
        raise RuntimeError(f"Could not write {path}")

def render_video():
    cover=ROOT/"cover.png"
    write_frame(cover,2*FPS,False)
    draft=WORK/"encode-short.mp4"
    command=[
        "ffmpeg","-hide_banner","-loglevel","warning","-y","-nostdin",
        "-f","rawvideo","-pix_fmt","bgr24","-s",f"{WIDTH}x{HEIGHT}","-r",str(FPS),"-i","pipe:0",
        "-i","voice.m4a","-map","0:v:0","-map","1:a:0",
        "-c:v","libx264","-preset","fast","-crf","18","-threads","6","-pix_fmt","yuv420p",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
        "-c:a","copy","-movflags","+faststart",str(draft)
    ]
    with subprocess.Popen(command,cwd=ROOT,stdin=subprocess.PIPE) as process:
        try:
            for index in range(CUTS[-1]):
                if index in CUTS:
                    print(f"{index/FPS:05.2f}s  {SHOTS[bisect_right(CUTS,index)-1].picture}",flush=True)
                process.stdin.write(memoryview(render_frame(index)).cast("B"))
        finally:
            process.stdin.close()
        if process.wait():
            raise RuntimeError("FFmpeg encode failed")
    draft.replace(ROOT/"short.mp4")

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--preview":
        for t in map(float,sys.argv[2:]):
            write_frame(WORK/f"preview-{t:05.2f}.jpg",round(t*FPS))
        write_frame(WORK/"preview-cover.jpg",60,False)
    else:
        render_video()



import bisect
import functools
import json
import math
import random
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
PROJECT = ROOT.parents[1]
LIBRARY = PROJECT / "edit_codex" / "assets"
PREVIOUS = ROOT.parent / "01-did-you-know-did-you-know-japan-puts-fruit-in-its-bat" / "work" / "imgs"
FFMPEG = next((PROJECT / "edit_codex/vendor/imageio_ffmpeg/binaries").glob("*.exe"))
FONTS = Path("C:/Windows/Fonts")
W, H, FPS = 1080, 1920, 30
FRAMES = 1671
GOLD = "#ffda54"
IVORY = "#fff9eb"
INK = "#142019"
PIC = {
    "market": PREVIOUS / "s02a_market_basket.jpg",
    "scratch": PREVIOUS / "s02c_scratch_peel.jpg",
    "oil": PREVIOUS / "s06a_peel_macro.jpg",
    "grater": PREVIOUS / "s06b_grating_zest.jpg",
    "chef": PREVIOUS / "s07b_chef_seafood.jpg",
    "hero": PREVIOUS / "s07c_hero_finale.jpg",
    "basket": LIBRARY / "basket.jpeg",
    "whole": LIBRARY / "whole2.jpg",
    "rind": LIBRARY / "rind.jpg",
    "soup": LIBRARY / "yuzu_dish.jpg",
    "kosho": LIBRARY / "kosho.jpg",
    "bonbons": LIBRARY / "plate_yuzu.jpg",
    "pagoda": PROJECT / "pics/p06_s01_2.jpg",
    "seeded": WORK / "seeded.jpg",
    "slice": WORK / "slice.jpg",
    "fish": WORK / "fish.jpg",
    "salmon": WORK / "salmon.jpg",
}
TIMINGS = json.loads((ROOT / "timings.json").read_text(encoding="utf-8-sig"))
TITLES = [
    (("ALMOST NO", "JUICE?!"), 166),
    (("MEET THE", "YUZU"), 172),
    (("MORE SEEDS.", "LESS JUICE."), 145),
    (("THE SECRET IS", "IN THE PEEL"), 143),
    (("AROMATIC OILS", "= BIG FLAVOUR"), 137),
    (("A LITTLE PEEL.", "HUGE IMPACT."), 140),
    (("THE BEST PART", "WAS NEVER", "THE JUICE"), 124),
]
# Cut, asset, framing, focal point, start/end camera scale, and treatment.
SHOTS = [
    (0.00, "market",  "full", (.50, .53), 1.04, 1.14, "hook"),
    (2.58, "basket",  "full", (.51, .51), 1.00, 1.12, ""),
    (5.14, "whole",   "full", (.49, .40), 1.02, 1.12, "roll"),
    (7.83, "pagoda",  "card", (.49, .56), 1.02, 1.12, ""),
    (10.51,"rind",    "full", (.72, .44), 1.01, 1.17, ""),
    (13.46,"seeded",  "card", (.50, .52), 1.00, 1.05, "cut"),
    (15.83,"seeded",  "detail",(.53, .79),1.02, 1.10, "seeds"),
    (18.10,"slice",   "inset",(.50, .51), 1.00, 1.08, "pith"),
    (20.42,"grater",  "full", (.52, .55), 1.03, 1.11, "zest"),
    (22.85,"soup",    "card", (.48, .59), 1.02, 1.11, ""),
    (25.42,"rind",    "full", (.72, .42), 1.22, 1.34, "reveal"),
    (27.91,"oil",     "full", (.49, .54), 1.02, 1.11, ""),
    (30.39,"scratch", "full", (.50, .50), 1.03, 1.15, ""),
    (32.89,"oil",     "diagram",(.50,.50),1.06, 1.15, ""),
    (35.26,"hero",    "full", (.69, .71), 1.40, 1.58, ""),
    (37.66,"chef",    "full", (.50, .54), 1.02, 1.10, "zest"),
    (40.13,"salmon",  "card", (.55, .55), 1.02, 1.10, ""),
    (42.55,"kosho",   "pair", (.53, .55), 1.01, 1.12, ""),
    (45.19,"hero",    "full", (.51, .61), 1.03, 1.12, ""),
    (47.76,"hero",    "full", (.61, .66), 1.27, 1.40, ""),
    (50.18,"fish",    "card", (.53, .53), 1.03, 1.11, ""),
    (52.59,"chef",    "full", (.52, .74), 1.24, 1.36, ""),
]
def frame_at(seconds):
    return math.ceil(seconds * FPS - 1e-7)

CUTS = [frame_at(shot[0]) for shot in SHOTS]
SCENES = [0] + [frame_at(scene["start"]) for scene in TIMINGS[1:]]
assert set(SCENES).issubset(CUTS)
assert max(b-a for a,b in zip(CUTS,CUTS[1:] + [FRAMES])) <= 94

CAPTION_GROUPS = [
    "What if I|told you|this citrus|became famous|for something|other than|its juice?",
    "Meet yuzu.|A strange-looking|Japanese citrus|with thick,|bumpy skin,|plenty of seeds,|and surprisingly|little juice.",
    "Cut one open,|and you'll notice|something unusual.|Lots of seeds,|thick white pith,|and very|little liquid.",
    "So why did|Japanese cooks|keep using it?|Because the real|treasure wasn't|inside the fruit.|It was|on the outside.",
    "Its thick peel|contains|aromatic oils.|Scratch it gently,|and those|fragrant compounds|escape into|the air,|creating an|incredible citrus smell.",
    "That's why chefs|value its fragrance|so much.|Even a little|fresh zest|can transform fish,|sauces,|and desserts.",
    "Here's the twist:|yuzu never needed|more juice|to become special.|Its greatest flavour|was hiding|in its skin.|The full story|is on|the channel.",
]
def token(text):
    return re.sub("[^a-z'-]", "", text.lower())

def captions():
    words = json.loads((WORK / "words.json").read_text(encoding="utf-8"))
    transcript = []
    for i, (text, start, end, _) in enumerate(words):
        normalized = token(text)
        next_word = token(words[i+1][0]) if i+1 < len(words) else ""
        if normalized in {"side", "looking", "who"}:
            continue
        if normalized == "strange" and next_word == "looking":
            normalized, end = "strange-looking", words[i+1][2]
        if normalized == "use" and next_word == "who":
            normalized, end = "yuzu", words[i+1][2]
        if normalized == "meat":
            normalized = "meet"
        transcript.append((normalized, start, end))
    result = []
    index = 0
    for scene_i, groups in enumerate(CAPTION_GROUPS):
        scene = TIMINGS[scene_i]
        assert groups.replace("|", " ") == scene["voice"]
        sequence = groups.split("|")
        for group_i, group in enumerate(sequence):
            display = group.split()
            spoken = transcript[index:index+len(display)]
            assert [token(word) for word in display] == [word[0] for word in spoken], (display,spoken)
            index += len(display)
            starts = [max(scene["start"], word[1]) for word in spoken]
            end = max(spoken[-1][2], scene["end"]) if group_i == len(sequence)-1 else spoken[-1][2]
            next_start = transcript[index][1] if index<len(transcript) else FRAMES / FPS
            if group_i == len(sequence)-1 and scene_i < len(SCENES)-1:
                next_start = SCENES[scene_i+1]/FPS
            result.append((starts[0], min(end+.41, next_start), display, starts))
    assert index == len(transcript)
    return result

CAPTIONS = captions()
CAPTION_STARTS = [cue[0] for cue in CAPTIONS]

@functools.cache
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)

def ease(u):
    u = max(0,min(1,u))
    return u*u*(3-2*u)

def gradient(stops, width=W, height=H):
    line = Image.new("L", (1,height))
    for (start,a), (end,b) in zip(stops,stops[1:]):
        for y in range(start,end):
            line.putpixel((0,y), round(a+(b-a)*(y-start)/(end-start)))
    return line.resize((width,height))

SCRIM = gradient([(0,97),(280,123),(360,178),(635,164),(765,24),(955,0),
                  (1195,5),(1340,108),(1510,140),(1690,138),(1920,176)])
CARD_SCRIM = gradient([(0,70),(480,95),(680,69),(1060,35),(1390,130),(1920,180)])
DARK = Image.new("RGB",(W,H),"#0d1814")

@functools.cache
def photo(name):
    source = ImageOps.exif_transpose(Image.open(PIC[name])).convert("RGB")
    source = ImageEnhance.Color(source).enhance(1.06)
    return ImageEnhance.Contrast(source).enhance(1.045)

def crop(source, size, zoom, xy):
    w,h=size
    scale=max(w/source.width,h/source.height)*zoom
    cw,ch=w/scale,h/scale
    x=min(source.width-cw,max(0,source.width*xy[0]-cw/2))
    y=min(source.height-ch,max(0,source.height*xy[1]-ch/2))
    return source.transform(size,Image.Transform.EXTENT,(x,y,x+cw,y+ch),Image.Resampling.BICUBIC)

@functools.cache
def rounded(size, radius):
    mask=Image.new("L",size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,size[0]-1,size[1]-1),radius,fill=255)
    return mask

@functools.cache
def backdrop(name):
    base=crop(photo(name),(216,384),1.08,(.5,.51)).filter(ImageFilter.GaussianBlur(30))
    base=base.resize((W,H),Image.Resampling.BILINEAR)
    return Image.composite(DARK,Image.blend(base,DARK,.64),CARD_SCRIM)

def put_photo(frame, source, box, zoom, xy, radius=23):
    x,y,w,h=box
    pen=ImageDraw.Draw(frame)
    pen.rounded_rectangle((x-2,y-2,x+w+1,y+h+1),radius+2,fill="#dfdfba")
    frame.paste(crop(source,(w,h),zoom,xy),(x,y),rounded((w,h),radius))

def spark(draw,x,y,r,fill):
    draw.polygon([(x,y-r),(x+r*.22,y-r*.20),(x+r,y),(x+r*.22,y+r*.20),(x,y+r),
                  (x-r*.22,y+r*.20),(x-r,y),(x-r*.22,y-r*.20)],fill=fill)

@functools.cache
def sticker():
    image=Image.new("RGBA",(258,248))
    pen=ImageDraw.Draw(image)
    pen.ellipse((18,32,232,232),fill="#fff9e6")
    rng=random.Random(179)
    points=[]
    for i in range(108):
        rad=i*math.tau/108
        spacing=1+rng.uniform(-.023,.023)
        points.append((126+95*math.cos(rad)*spacing,135+86*math.sin(rad)*spacing))
    pen.polygon(points,fill="#e69b22",outline="#22291b",width=5)
    pen.ellipse((36,57,209,198),fill="#ffd74c")
    pen.ellipse((56,65,184,126),fill="#ffe17b")
    for _ in range(98):
        x,y=rng.randrange(38,214),rng.randrange(62,215)
        if ((x-126)/84)**2+((y-137)/74)**2<1.0:
            r=rng.choice((1,1,2,3))
            pen.ellipse((x-r,y-r,x+r,y+r),fill=rng.choice(("#efac27","#ffea91","#ffcc3c")))
    pen.polygon([(121,61),(133,40),(154,32),(177,36),(166,54),(150,61)],fill="#3b6d42",outline="#263b29",width=4)
    pen.line((127,56,162,42),fill="#9ec565",width=2)
    for left,top in ((78,108),(151,108)):
        pen.ellipse((left,top,left+19,top+29),fill="#231d1a")
        pen.ellipse((left+4,top+3,left+9,top+10),fill="#fff9eb")
    pen.line((73,98,88,91,97,94),fill="#372c20",width=4)
    pen.line((148,94,158,91,175,96),fill="#372c20",width=4)
    pen.ellipse((65,142,92,153),fill="#ee9641")
    pen.ellipse((156,142,183,153),fill="#ee9641")
    pen.ellipse((111,135,140,170),fill="#39241c")
    pen.ellipse((119,156,133,166),fill="#ec945e")
    spark(pen,219,52,17,"#fff5b3")
    spark(pen,234,77,9,"#fff9eb")
    return image

@functools.cache
def diagram_panel():
    panel=Image.new("RGB",(900,586),"#162a20")
    pen=ImageDraw.Draw(panel)
    pen.rounded_rectangle((0,0,899,585),29,fill="#162a20",outline="#b7bd86",width=2)
    pen.line((42,56,102,56),fill=GOLD,width=5)
    pen.text((125,56),"INSIDE THE PEEL",font=font("Rubik-Bold.ttf",26),anchor="lm",fill=IVORY)
    # Enlarged cutaway, with the yellow outer layer above white pith.
    surface=[(82+i,334+round(16*math.sin(i/75))) for i in range(736)]
    pen.polygon(surface+[(817,500),(82,500)],fill="#f3e0b1")
    pen.polygon(surface+[(x,y+50) for x,y in reversed(surface)],fill="#ffc746")
    rng=random.Random(813)
    for i in range(380):
        x=rng.randrange(90,807);y=rng.randrange(361,494)
        if y>392+16*math.sin((x-82)/75):
            pen.ellipse((x,y,x+2,y+2),fill="#dac399")
    for x in [156,249,343,444,549,651,745]:
        y=334+round(16*math.sin((x-82)/75))+34
        pen.ellipse((x-13,y-9,x+13,y+10),fill="#e89929",outline="#91601f",width=2)
    pen.line([(600,374),(629,443),(692,443)],fill="#594626",width=3)
    pen.text((710,442),"OIL GLAND",font=font("Rubik-Bold.ttf",19),anchor="lm",fill="#342f1e")
    return panel

def draw_diagram(frame,elapsed):
    panel=diagram_panel().copy()
    pen=ImageDraw.Draw(panel)
    x0,y0=444,308
    pen.line([(399,304),(444,318),(489,304)],fill="#fff0b3",width=4)
    for i in range(16):
        f=(elapsed*.78-i*.091)%1.0
        if f>.96:
            continue
        angle=1.0+(i%6)*.25
        spread=36+(i%4)*22
        x=x0+math.cos(angle)*spread*f*2
        y=y0-f*(105+(i%5)*25)
        r=(3+i%4)*(.66+.34*math.sin(math.pi*f))
        pen.ellipse((x-r,y-r,x+r,y+r),fill=("#fbdc72","#fff0b3","#d99946")[i%3])
    pen.text((x0,139),"AROMA",font=font("Rubik-Bold.ttf",29),anchor="mm",fill=GOLD)
    frame.paste(panel,(87,706),rounded(panel.size,28))

def draw_particles(frame,elapsed,mode):
    pen=ImageDraw.Draw(frame)
    if mode=="zest":
        for i in range(11):
            f=(elapsed*.74+i*.104)%1
            x=500+math.cos(i*1.72+f*3)*(29+f*99)
            y=1005+f*258
            r=1.7+(i%3)*.55
            pen.line((x-r,y-r,x+r,y+r*1.5),fill=("#ffdf68","#ffe5a3","#ebb447")[i%3],width=3)
    if mode=="cut" and elapsed<.56:
        p=ease(elapsed/.46)
        points=(110+850*p,718+540*p)
        pen.line((points[0]-74,points[1]+55,points[0],points[1]),fill="#fff8d5",width=8)
        spark(pen,*points,24,GOLD)
    if mode in {"seeds","pith"}:
        p=ease(elapsed/.45)
        if mode=="seeds":
            # The line terminates beside the seed cluster in the right half.
            line=[(691,1019),(776,938),(907,938)]
        else:
            line=[(762,1030),(797,947),(928,947)]
        x,y=line[0]
        pen.ellipse((x-9,y-9,x+9,y+9),outline=GOLD,width=4)
        if p>.36:
            pen.line(line,fill=GOLD,width=4)
            label="SEEDS" if mode=="seeds" else "PITH"
            pen.rounded_rectangle((line[-1][0]-127,line[-1][1]-47,line[-1][0]+3,line[-1][1]-8),15,fill="#17261e")
            pen.text((line[-1][0]-62,line[-1][1]-27),label,font=font("Rubik-Bold.ttf",25),fill=IVORY,anchor="mm")

def background(index, n):
    _, name, mode, (x,y), z0,z1,effect=SHOTS[index]
    last=CUTS[index+1] if index+1<len(CUTS) else FRAMES
    elapsed=(n-CUTS[index])/FPS
    p=(n-CUTS[index])/(last-CUTS[index])
    zoom=z0+(z1-z0)*ease(p)
    x += (p-.5)*.026
    if mode=="full":
        source=photo(name)
        if effect=="roll":
            angle=-2.1+4.2*ease(p)
            source=source.rotate(angle,Image.Resampling.BICUBIC,expand=False,fillcolor="#19231a")
            zoom*=1.055
        frame=crop(source,(W,H),zoom,(x,y))
        frame=Image.composite(DARK,frame,SCRIM)
    else:
        frame=backdrop(name).copy()
        if mode=="diagram":
            draw_diagram(frame,elapsed)
        elif mode=="pair":
            put_photo(frame,photo("kosho"),(82,754,414,491),zoom,(x,y))
            put_photo(frame,photo("bonbons"),(518,754,414,491),zoom,(.46,.48))
            pen=ImageDraw.Draw(frame)
            for box,label in [(289,"YUZU KOSHŌ"),(725,"YUZU BONBONS")]:
                pen.rounded_rectangle((box-164,1210,box+164,1259),17,fill="#14251d")
                pen.text((box,1235),label,font=font("Rubik-Bold.ttf",26),anchor="mm",fill=IVORY)
        else:
            source=photo(name)
            box=(81,697,912,627)
            if mode=="detail":
                box=(81,760,912,533)
                source=source.crop((145,302,680,553))
                x,y=.51,.54
            elif mode=="inset":
                box=(217,706,646,620)
            put_photo(frame,source,box,zoom,(x,y))
    draw_particles(frame,elapsed,effect)
    return frame

@functools.cache
def title_plate(scene_index, line, accented):
    lines,size=TITLES[scene_index]
    label=lines[line]
    face=font("impact.ttf",size)
    while face.getlength(label)>864:
        size-=1
        face=font("impact.ttf",size)
    box=face.getbbox(label,stroke_width=10)
    out=Image.new("RGBA",(box[2]-box[0]+14,box[3]-box[1]+16))
    pen=ImageDraw.Draw(out)
    xy=(5-box[0],5-box[1])
    pen.text((xy[0]+3,xy[1]+6),label,font=face,fill="#0b1610",stroke_width=10,stroke_fill="#0b1610")
    pen.text(xy,label,font=face,fill=GOLD if accented else IVORY,stroke_width=8,stroke_fill="#172018")
    return out

def title(frame, scene_index, t):
    y=386 if scene_index==0 else 348
    lines,size=TITLES[scene_index]
    age=t-SCENES[scene_index]/FPS
    pen=ImageDraw.Draw(frame)
    if scene_index==0:
        pen.rounded_rectangle((83,310,346,363),26,fill=GOLD)
        pen.text((214,337),"DID YOU KNOW?",font=font("Rubik-Bold.ttf",25),anchor="mm",fill=INK)
    else:
        pen.rounded_rectangle((89,311,150,318),3,fill=GOLD)
    for j in range(len(lines)):
        accent=j==len(lines)-1 and (scene_index!=3 or t>=26.66)
        art=title_plate(scene_index,j,accent)
        slide=0 if scene_index==0 else ((-1 if j%2==0 else 1)*48*(1-ease((age-j*.055)/.22)))
        if scene_index==3 and j==1 and 26.66<=t<26.99:
            bump=1+.053*math.sin(math.pi*(t-26.66)/.33)
            art=art.resize((round(art.width*bump),round(art.height*bump)),Image.Resampling.BICUBIC)
        frame.paste(art,(round(77+slide),y),art)
        y+=round(size*.82)+9

@functools.cache
def caption_plate(words, active):
    size=71
    combined=" ".join(words)
    while font("Rubik-Bold.ttf",size).getlength(combined)>825:
        size-=1
    face=font("Rubik-Bold.ttf",size)
    width=round(face.getlength(combined))+36
    art=Image.new("RGBA",(width,110))
    pen=ImageDraw.Draw(art)
    x=18
    for i, word in enumerate(words):
        pen.text((x,48),word,fill=GOLD if active==i else "#ffffff",font=face,anchor="lm",
                 stroke_width=8,stroke_fill="#111a14")
        x+=face.getlength(word+" ")
    return art

def subtitles(frame,t):
    i=bisect.bisect_right(CAPTION_STARTS,t)-1
    if i<0 or t>=CAPTIONS[i][1]:
        return
    start,_,words,starts=CAPTIONS[i]
    active=bisect.bisect_right(starts,t)-1
    art=caption_plate(tuple(words),active)
    delta=t-start
    if delta<.12:
        zoom=.98+.049*math.sin(math.pi*delta/.12)
        art=art.resize((round(art.width*zoom),round(art.height*zoom)),Image.Resampling.BICUBIC)
    frame.paste(art,(508-art.width//2,1411-art.height//2),art)

def end_question(frame,t):
    if t<52.59:
        return
    pen=ImageDraw.Draw(frame)
    offset=round(20*(1-ease((t-52.59)/.25)))
    y=1217+offset
    pen.rounded_rectangle((119,y,899,y+87),43,fill="#19271e",outline=GOLD,width=3)
    spark(pen,163,y+43,17,GOLD)
    pen.text((524,y+43),"HAVE YOU TRIED YUZU?",font=font("Rubik-Bold.ttf",46),anchor="mm",fill=IVORY)

def frame_image(n, caption=True):
    t=n/FPS
    cut=bisect.bisect_right(CUTS,n)-1
    scene=bisect.bisect_right(SCENES,n)-1
    frame=background(cut,n)
    title(frame,scene,t)
    if cut==0:
        mascot=sticker().rotate(7+4*math.sin(t*4.2),Image.Resampling.BICUBIC,expand=True)
        frame.paste(mascot,(90,1056-round(17*abs(math.sin(t*3.3)))),mascot)
    end_question(frame,t)
    if caption:
        subtitles(frame,t)
    return frame

def preview():
    samples=[0,2,3.1,5.4,8.4,11.6,13.73,16.91,18.6,21.25,23.57,26.78,29.9,31.4,
             34.32,36.12,38.55,41.8,43.7,46.65,48.55,51.2,53.65,55.65]
    contact=Image.new("RGB",(1200,4*373),"#142019")
    pen=ImageDraw.Draw(contact)
    for i,time in enumerate(samples):
        frame=frame_image(round(time*FPS)).resize((195,347),Image.Resampling.LANCZOS)
        x,y=i%6*200,i//6*373
        contact.paste(frame,(x+2,y))
        pen.text((x+9,y+350),f"{time:.2f}s",font=font("arialbd.ttf",15),fill=IVORY)
    contact.save(WORK/"preview.jpg",quality=94)
    frame_image(60,caption=False).save(ROOT/"cover.png",optimize=True)

def render():
    temp=WORK/"short-render.mp4"
    cmd=[str(FFMPEG),"-hide_banner","-nostdin","-loglevel","error","-y","-f","rawvideo",
         "-pix_fmt","rgb24","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","-","-i",str(ROOT/"voice.m4a"),
         "-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","fast","-crf","18",
         "-vf","scale=out_color_matrix=bt709,format=yuv420p","-color_primaries","bt709","-color_trc","bt709",
         "-colorspace","bt709","-c:a","copy","-movflags","+faststart",str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        try:
            for n in range(FRAMES):
                if n in CUTS:
                    print(f"Frame {n}/{FRAMES} ({n/FPS:.2f}s)",flush=True)
                process.stdin.write(frame_image(n).tobytes())
        finally:
            process.stdin.close()
        if process.wait()!=0:
            raise RuntimeError("FFmpeg failed to encode the short")
    temp.replace(ROOT/"short.mp4")

if __name__=="__main__":
    if "--preview" in sys.argv:
        preview()
    else:
        render()


from pathlib import Path
import cv2 as cv,numpy as np,json,subprocess,sys,math
from PIL import Image,ImageDraw,ImageFont
import soundfile as sf
from .inserts import glints,draw_panel
from .faces import speaking_map
p=Path(__file__).resolve().parent
out=p/'output'
pics=p/'pics'
cv.setNumThreads(3)
W,H=1280,720
fps=24
def panel(k):
    if k==0:
        return cv.imread(str(out/'style_anchor.jpg'))
    idx=(k-1)//4
    sheet=cv.imread(str(out/f'sheet{idx}.jpg'))
    h,w=sheet.shape[:2]
    cx,cy=cuts.get(idx,(w//2,h//2))
    x=(k-1)%2
    y=((k-1)//2)%2
    img=sheet[cy+5:h-3 if y else h] if y else sheet[3:cy-5]
    img=img[:,cx+5:w-3] if x else img[:,3:cx-5]
    return img
cuts={}
def getpic(k):
    dest=pics/f'{k:02}.jpg'
    im=panel(k)
    cv.imwrite(str(dest),im,[cv.IMWRITE_JPEG_QUALITY,97])
    return cv.resize(im,(W,H),interpolation=cv.INTER_CUBIC)
def smooth(x):
    x=min(1,max(x,0))
    return x*x*(3-2*x)
def label(im,lines,size=48):
    layer=Image.new('RGBA',(W,H))
    draw=ImageDraw.Draw(layer)
    font=ImageFont.truetype('C:/Windows/Fonts/georgia.ttf',size)
    y=H-66-size*len(lines)
    for j in range(255):
        draw.line((0,H-j-1,W,H-j-1),fill=(14,8,6,int(205*(1-j/255)**1.3)))
    draw.line((62,y-16,139,y-16),fill='#edb75d',width=3)
    for s in lines:
        draw.text((60,y),s,font=font,fill='#ffeed4',stroke_width=1,stroke_fill='#332016')
        y+=size+6
    return cv.cvtColor(np.array(Image.alpha_composite(Image.fromarray(cv.cvtColor(im,cv.COLOR_BGR2RGB)).convert('RGBA'),layer)),cv.COLOR_RGBA2BGR)

def motion(pic,im,voice,seconds):
    maps=[]
    def bend(x,y,rx,ry,dx,dy):
        weight=np.exp(-((X-x)/rx)**2-((Y-y)/ry)**2)
        mx[:]-=dx*weight
        my[:]-=dy*weight
    X,Y=np.meshgrid(np.arange(320,dtype='f')*4,np.arange(180,dtype='f')*4)
    mx=np.zeros_like(X)
    my=np.zeros_like(Y)
    if pic==1:
        bend(465,353,160,190,-18,-4)
        bend(717,358,160,190,18,4)
    if pic==2:
        bend(422,589,110,102,-61,25)
    if pic==0:
        bend(586,529,138,85,-45,-16)
        bend(430,493,79,87,21,14)
        bend(401,215,163,150,9,14)
    if pic==5:
        bend(849,196,220,180,13,7)
    if pic==7:
        bend(485,451,172,89,15,8)
    if pic==8:
        bend(648,377,111,112,12,-21)
    if pic==9:
        bend(530,258,165,159,12,17)
    if pic==10:
        bend(690,220,170,158,-25,21)
    if pic==11:
        bend(743,366,498,228,-20,-9)
    if pic==12:
        bend(939,148,97,123,18,-14)
        bend(351,212,101,134,-11,9)
    if pic==15:
        bend(521,237,115,125,-10,12)
    if pic==16:
        bend(371,253,107,169,13,12)
        bend(942,338,214,169,15,5)
    if pic==17:
        bend(547,500,130,91,12,-16)
    if pic==19:
        bend(488,272,222,227,21,13)
    if pic==20:
        bend(479,220,139,146,-4,-15)
    if pic==21:
        bend(622,416,161,197,-14,8)
    if pic==22:
        bend(646,332,236,214,0,17)
    if pic==23:
        bend(884,309,304,199,25,-17)
    if pic==24:
        bend(641,342,124,144,12,-8)
        bend(503,476,157,83,15,-17)
        bend(661,505,138,83,-9,-9)
    if pic==25:
        bend(642,306,253,256,7,9)
    if pic==26:
        bend(640,305,251,258,-7,12)
    if pic==27:
        bend(704,343,174,137,-16,-14)
    if pic==28:
        bend(527,554,377,172,18,-7)
    if pic==29:
        bend(392,233,153,251,13,20)
    if pic==30:
        bend(497,476,148,73,-23,9)
    if pic==31:
        bend(655,255,570,236,0,-18)
    if pic==32:
        bend(630,437,590,275,18,1)
    if pic==36:
        bend(719,356,194,150,18,11)
    if mx.any() or my.any():
        maps.append((mx.copy(),my.copy(),lambda t:smooth(t/min(4,seconds))+.09*math.sin(2*t)))
    return maps

def framegen(shot,index):
    pic=shot['pic']
    a,b=shot['start'],shot['end']
    count=round(b*fps)-round(a*fps)
    im=getpic(pic)
    maps=motion(pic,im,shot['line'],b-a)
    speech=speaking_map(im,pic,shot['line']) if index in (30,31) else None
    inset={18:12,19:17,21:16,22:15,25:0,26:21,28:27,34:21,36:9,38:6,39:4,41:7,43:34,44:3,45:2,46:21,48:23,49:34}
    art=panel(inset[index]) if index in inset else None
    for j in range(count):
        t=j/fps
        progress=j/max(1,count-1)
        phase=smooth(progress)
        zoom=1.02+.115*(phase if index%2==0 else 1-phase)
        cx,cy=.5,.5
        if shot.get('flowing'):
            zoom=1.015+.20*(phase if index%2==0 else 1-phase)
            cx,cy=details.get(pic,(.5,.48))
        elif b-a>9 and .55<progress<.86:
            zoom+=.22
            cx,cy=details.get(pic,(.5,.47))
        tx=(1-zoom)*W*cx
        ty=(1-zoom)*H*cy
        base=speech(j,t) if speech else im
        if maps and not speech:
            dx,dy,func=maps[0]
            amp=func(t)
            dx=dx*amp
            dy=dy*amp
            for xx,yy,fn in maps[1:]:
                dx+=xx*fn(t)
                dy+=yy*fn(t)
            base=cv.remap(base,gridx+cv.resize(dx,(W,H)),gridy+cv.resize(dy,(W,H)),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        frame=cv.warpAffine(base,np.float32([[zoom,0,tx],[0,zoom,ty]]),(W,H))
        if pic in (0,12,15,19,29,36):
            glints(frame,t)
        if art is not None:
            if shot.get('flowing'):
                fade=smooth((progress-.31)/.12)*smooth((.86-progress)/.12)
                if fade>0:
                    layer=frame.copy()
                    draw_panel(layer,art,1+t,2+b-a,index%2)
                    frame=cv.addWeighted(frame,1-fade,layer,fade,0)
            else:
                draw_panel(frame,art,t-(b-a)*.36,(b-a)*.52,index%2)
        if index==39:
            frame=label(frame,['Sindos, northern Greece','Early 5th century BCE'],37)
        if index==40:
            frame=label(frame,['Clay pomegranate   /   Museum of Thessaloniki, 8211','Illustrated reconstruction'],27)
        if index==44 and t>6:
            frame=label(frame,['Homeric Hymn to Demeter'],38)
        if index==34:
            frame=label(frame,['One third below. Two thirds above.'],39)
        if index in (30,31):
            frame=label(frame,['Demeter' if index==30 else 'Persephone'],36)
        if index==51 and t>1.8:
            frame=cv.convertScaleAbs(frame,alpha=1-smooth((t-1.8)/2))
        if index==4:
            frame=label(frame,['Why the Pomegranate','Meant Both Life and Death'],55)
        if index==2 or pic==34:
            frame=label(frame,["Artist’s reconstruction"],27)
        if index==0 and t<.65:
            frame=cv.convertScaleAbs(frame,alpha=smooth(t/.65))
        yield frame
gridx,gridy=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'))
details={5:(.74,.55),6:(.36,.48),7:(.44,.62),8:(.5,.48)}
def render(start,end):
    shots=json.loads((out/'timeline.json').read_text())
    for i in range(start,end):
        dest=out/(f'opening{i:02}.mp4' if i<5 else f'dialogue{i:02}.mp4' if i in (30,31) else f'cut{i:02}.mp4')
        if dest.exists():continue
        tmp=dest.with_suffix('.partial.mp4')
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','24','-i','-','-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',str(tmp)],stdin=subprocess.PIPE)
        for frame in framegen(shots[i],i):
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError(i)
        tmp.replace(dest)
        print(i,shots[i]['pic'],shots[i]['end'],flush=True)
if __name__=='__main__':
    render(*map(int,sys.argv[1:]))

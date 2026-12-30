from .king_art import *
import soundfile as sf,textwrap,math
from collections import OrderedDict
from urllib.parse import quote
from datetime import timedelta
r=24000
fps=24
lines=[l.split('|') for l in (d/'english.txt').read_text(encoding='utf8').strip().splitlines()]
audio=[]
caps=[]
clock=0
def stamp(t):
    ms=round(t*1000)
    return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
scenes=[]
for key,s in lines:
    v,sr=sf.read(d/f'{key}.wav')
    assert sr==r
    v*=.089/np.sqrt(np.mean(v*v))
    pad=.93 if key in ['whole','pair','compare','still','water','spoon'] else .47
    start=clock+.82
    stop=start+len(v)/r
    scenes.append((clock,key))
    audio.append(np.pad(v,(round(.82*r),round(pad*r))))
    clock+=len(audio[-1])/r
    tokens=s.split()
    pieces=[]
    while len(' '.join(tokens))>77:
        aim=len(' '.join(tokens))/math.ceil(len(' '.join(tokens))/76)
        j=min(range(1,len(tokens)),key=lambda q:abs(len(' '.join(tokens[:q]))-aim)-(10 if tokens[q-1].endswith(('.',',')) else 0))
        pieces.append(' '.join(tokens[:j]))
        tokens=tokens[j:]
    pieces.append(' '.join(tokens))
    t=start
    for piece in pieces:
        b=t+(stop-start)*(len(piece)+1)/(len(s)+1)
        caps.append(f'{len(caps)+1}\n{stamp(t)} --> {stamp(b)}\n'+textwrap.fill(piece,40))
        t=b
(d/'King.srt').write_text('\n\n'.join(caps)+'\n',encoding='utf8')
(d/'cues.json').write_text(json.dumps(scenes,indent=1))
print('Duration',clock,flush=True)
n=round(clock*fps)
def score():
    v=np.concatenate(audio)
    bg=next((d.parents[2]/'music/Ambient').glob('Healing.mp3'))
    raw=subprocess.check_output(['ffmpeg','-v','error','-ss','8','-i',str(bg),'-t',str(clock+.5),'-ar','24000','-ac','1','-f','f32le','-'])
    x=np.frombuffer(raw,dtype='<f4').copy()[:len(v)]
    gains=np.array([np.sqrt(np.mean(b*b)) for b in np.array_split(x,round(clock))])
    level=.021/np.maximum(gains,.35*np.median(gains))
    level=np.convolve(np.pad(level,2,mode='edge'),[.1,.2,.4,.2,.1],mode='valid')
    t=np.arange(len(x))/r
    x*=np.interp(t,np.arange(len(level))+.5,level)*np.clip(t/1.3,0,1)*np.clip((clock-t)/3,0,1)
    mix=x+v
    sf.write(d/'mix.wav',np.where(abs(mix)>.84,np.sign(mix)*(.84+.12*np.tanh((abs(mix)-.84)/.12)),mix),r)
titles={'valley':['Valley of the Kings','Luxor, Egypt'],'annexe':['Tutankhamun’s burial chamber','The vase was found in the adjoining annexe.'],'whole':['From a King’s Tomb to Your Kitchen','The Journey of the Pomegranate'],'boat':['Uluburun shipwreck','Museum reconstruction, Bodrum'],'orchard':['The pomegranate tree','Punica granatum'],'flower':['The flower'],'inside':['Inside the fruit'],'bowl':['In the kitchen'],'spoon':['Pomegranate molasses']}
focus={'annexe':(.68,.38,1.22),'boat':(.46,.43,1.02),'hold':(.48,.81,1.56),'whole':(.715,.443,1.47),'orchard':(.48,.46,1.02),'inside':(.26,.58,1.68),'flower':(.57,.40,1.1),'branch':(.45,.54,1.11),'endfruit':(.410,.53,1.45),'macro':(.62,.41,1.31),'spoon':(.53,.66,1.05),'still':(.47,.22,1.14)}
@lru_cache(12)
def heading(key):
    layer=Image.new('RGBA',(W,270))
    draw=ImageDraw.Draw(layer)
    for j in range(270):
        draw.line((0,j,W,j),fill=(15,12,6,round(209*(1-j/270)**1.55)))
    for i,s in enumerate(titles[key]):
        txt(draw,69,45+i*52,s,41 if i==0 else 25,'#fff5df',i==0)
    a=np.asarray(layer)
    return a[:,:,2::-1],a[:,:,3:4].astype('f')/255
def shot(i,t):
    start,key=scenes[i]
    stop=scenes[i+1][0] if i+1<len(scenes) else clock
    u=ease((t-start+.68)/(stop-start+1.36))
    if key in photos or key=='hold':
        x,y,z=focus.get(key,(.5,.52,1.02))
        if key=='whole':x,y,z=.725,.358,1.26
        a=crop(key,W,H,z+.115*(u if i%2==0 else 1-u),x+.025*(u-.5),y)
        if key in titles:
            col,alpha=heading(key)
            f=alpha*ease((t-start-.18)/.8)*ease((stop-t-.4)/.9)
            a[:270]=a[:270]*(1-f)+col*f
        return a
    if key in ['vase','detail','return']:return card(key,u)
    if key=='map':return mapshot(u)
    if key in ['water','diagram','reduce']:return kitchen(key,u)
    if key in ['cargo','pair','compare']:
        im,g=base(*{'cargo':('ULUBURUN    /    PLANT REMAINS','Food aboard the ship'),'pair':('EASTERN MEDITERRANEAN','Two kinds of evidence'),'compare':('BOTANY    /    THE CALYX','The same structure, months apart')}[key])
        if key=='cargo':
            for j,word in enumerate(['Almonds','Figs','Pomegranate seeds']):
                txt(g,80,244+92*j,word,32,ink if j!=2 else red)
                g.line((81,300+92*j,81+366*ease(3*u-j*.58),300+92*j),fill=gold,width=2)
            im.paste(Image.fromarray(crop('macro',600,438,1+.15*u,.52,.5)[:,:,::-1]),(596,184))
            txt(g,595,644,'Modern pomegranate seeds',21,ink,False)
        else:
            if key=='pair':
                vessel(im,349,393,1.02)
                names=['Silver vessel  /  Egypt','Pomegranate seeds today']
                b='macro'
            else:
                im.paste(Image.fromarray(crop('flower',550,413,1.22,.57,.46)[:,:,::-1]),(68,188))
                names=['Flower','Fruit']
                b='endfruit'
            im.paste(Image.fromarray(crop(b,550,413,1.14+.14*u,.43,.5)[:,:,::-1]),(661,188))
            for n0,name in enumerate(names):txt(g,335+n0*596,634,name,26,ink,True,'ma')
        return wrap(im)
    if key=='calyx':
        im=crop('flower',W,H,1.55,.555,.43)
        im[:,:,:]=cv.convertScaleAbs(im,alpha=.84)
        pt=(round(100+381*ease(u*2)),round(131+176*ease(u*2)))
        cv.line(im,(100,131),pt,(160,212,250),2,cv.LINE_AA)
        cv.circle(im,pt,6,(177,224,252),-1,cv.LINE_AA)
        cv.putText(im,'CALYX',(79,106),cv.FONT_HERSHEY_SIMPLEX,1.1,(242,251,255),2,cv.LINE_AA)
        return im
    raise ValueError(key)
def frames():
    idx=0
    for j in range(n):
        t=j/fps
        if idx+1<len(scenes) and t>=scenes[idx+1][0]:
            idx+=1
            print(idx,scenes[idx][1],round(t,1),flush=True)
        a=shot(idx,t)
        for k in (idx,idx+1):
            if 0<k<len(scenes) and abs(t-scenes[k][0])<.72:
                f=ease((t-scenes[k][0]+.72)/1.44)
                other=shot(k if idx<k else k-1,t)
                a=cv.addWeighted(a,1-f if idx<k else f,other,f if idx<k else 1-f,0)
        if t>clock-1.7:a=cv.convertScaleAbs(a,alpha=ease((clock-t)/1.7))
        yield a
if __name__=='__main__':
    score()
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','24','-i','-','-i','mix.wav','-i','King.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','libx264','-preset','veryfast','-threads','5','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata','title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate','-metadata','comment=See Credits.txt for photographic attribution, CC BY-SA 4.0 and music credits.','-movflags','+faststart','Journey.mp4']
    with subprocess.Popen(cmd,cwd=d,stdin=subprocess.PIPE) as enc:
        for frame in frames():
            enc.stdin.write(frame.tobytes())
    assert enc.returncode==0

from .cut import panel, motion, smooth, fps, W, H, out, cv, np, json, subprocess, Image, ImageFont, ImageDraw
from .faces import speaking_map
from functools import lru_cache
from pathlib import Path
d=out/'Onyx/Documentary'
rows=json.loads((d.parent/'timings.json').read_text())
# time, painting, start and finish magnification, focal point
edits=[(0,36,1.01,1.09,.35,.60),(5.6,34,1.03,1.16,.50,.47),
       (14.5,5,1.03,1.12,.71,.5),(21.25,6,1.04,1.24,.58,.42),
       (28.8,5,1.39,1.58,.365,.19),(35.4,1,1.04,1.14,.48,.53),
       (42.7,6,1.28,1.44,.32,.52),(50.7,2,1.06,1.2,.51,.53),
       (57.35,6,1.48,1.69,.35,.55),(64,2,1.28,1.09,.6,.56)]
for k,row in enumerate(rows[3:],3):
    if k==25:continue
    pic=row['pic']
    z0,z1=(1.015,1.143) if k%2 else (1.15,1.025)
    if k==24:z0,z1=1.015,1.085
    if k==46:z0,z1=1.03,1.075
    edits.append((row['new_start'],pic,z0,z1,.50,.47))
    if k==20:edits.append((row['new_start']+7.1,0,1.23,1.36,.46,.76))
    if k==27:edits.append((row['new_start']+7.8,26,1.12,1.035,.5,.48))
    if k==33:edits.append((row['new_start']+5.8,6,1.03,1.12,.46,.48))
    if k==40:edits.append((row['new_start']+6.2,27,1.05,1.12,.48,.5))
    if k==45:edits.append((row['new_start']+5.9,21,1.02,1.11,.5,.55))
nframes=14632
end=nframes/fps
(d/'shots.json').write_text(json.dumps(edits,indent=1))
@lru_cache(3)
def source(i):
    pic=edits[i][1]
    im=cv.resize(panel(pic),(W,H),interpolation=cv.INTER_CUBIC)
    return im,motion(pic,im,0,8)

@lru_cache(2)
def talk(i):
    pic=edits[i][1]
    return speaking_map(source(i)[0],pic,pic)
def scene(i,t):
    start,pic,za,zb,x,y=edits[i]
    stop=edits[i+1][0] if i+1<len(edits) else end
    u=np.clip((t-start+.55)/(stop-start+1.1),0,1)
    z=za+(zb-za)*(.4*u+.6*smooth(u))
    im,maps=source(i)
    if pic in (25,26):
        speech_time=t-rows[pic]['new_start']
        if speech_time>=0:
            im=talk(i)(round(speech_time*fps),speech_time)
        maps=[]
    if maps:
        dx,dy,_=maps[0]
        amp=float(smooth(u)*.8)
        im=cv.remap(im,gridx+cv.resize(dx*amp,(W,H)),gridy+cv.resize(dy*amp,(W,H)),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    return cv.warpAffine(im,np.float32([[z,0,(1-z)*x*W],[0,z,(1-z)*y*H]]),(W,H))
def prepare(lines,size):
    base=Image.new('RGBA',(W,240))
    pen=ImageDraw.Draw(base)
    font=ImageFont.truetype('C:/Windows/Fonts/georgia.ttf',size)
    for j in range(240):
        pen.line((0,j,W,j),fill=(22,15,9,round(218*(1-j/240)**1.15)))
    for i,txt in enumerate(lines):
        pen.text((73,49+(size+8)*i),txt,font=font,fill='#fff1d6',stroke_width=1,stroke_fill='#392516')
    a=np.asarray(base)
    return a[:,:,2::-1],a[:,:,3:4].astype('f')/255
titles=[(0.6,5.1,prepare(['Sindos, northern Greece'],30)),(6.2,13.8,prepare(['Clay pomegranate, fifth century BCE','Artist’s reconstruction'],29)),(14.9,20.95,prepare(['Why the Pomegranate','Meant Both Life and Death'],44)),(111,119,prepare(['Homeric Hymn to Demeter','Ancient Greek poetry'],32)),(345.2,349.8,prepare(['Demeter'],31)),(356,358.9,prepare(['Persephone'],31)),(390,398,prepare(['One third of the year below','Two thirds above'],31)),(452,460,prepare(['Sindos, northern Greece','Early fifth century BCE'],31)),(508,518,prepare(['Archaeological Museum of Thessaloniki','Illustrated reconstruction'],28))]
gridx,gridy=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'))
def produce(begin=0,finish=nframes):
    i=0
    for j in range(begin,finish):
        t=j/fps
        while i+1<len(edits) and t>=edits[i+1][0]:
            i+=1
            print(i,round(t,2),flush=True)
        im=scene(i,t)
        for k in (i,i+1):
            if 0<k<len(edits):
                r=.48 if 349<edits[k][0]<360 else .65
                delta=t-edits[k][0]
                if abs(delta)<r:
                    a=smooth((delta+r)/(2*r))
                    other=scene(k if i<k else k-1,t)
                    im=cv.addWeighted(im,1-a if i<k else a,other,a if i<k else 1-a,0)
        for a,b,(color,mask) in titles:
            if a<t<b:
                opacity=mask*smooth((t-a)/.7)*smooth((b-t)/.7)
                im[:240]=im[:240]*(1-opacity)+color*opacity
        if t<1 or t>end-2.5:
            im=cv.convertScaleAbs(im,alpha=smooth(t)*smooth((end-t)/2.5))
        yield im
if __name__=='__main__':
    with subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-s','1280x720','-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-threads','5','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','picture.mp4'],cwd=d,stdin=subprocess.PIPE) as enc:
        for im in produce():
            enc.stdin.write(im.tobytes())
    assert enc.returncode==0

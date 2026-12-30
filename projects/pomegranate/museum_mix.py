import numpy as np, json, soundfile as sf, subprocess, textwrap
from pathlib import Path
p=Path(__file__).resolve().parent
o=p/'output'
d=o/'Onyx/Documentary'
library=p.parents[1]/'music'
sr=24000
def read(f):
    x,r=sf.read(f,dtype='float32')
    assert r==sr
    return x
def stamp(t):
    a=round(t*1000)
    return f'00:00:{a//1000:02},{a%1000:03}'
dialog=np.zeros(21*sr,dtype='f')
captions=[]
for k,(s,t) in enumerate(zip(json.loads((d/'lines.json').read_text()),[.66,7.25,10.8,14.82])):
    a=read(d/f'opening{k}.wav')
    a*=.088/np.sqrt(np.mean(a*a))
    i=round(t*sr)
    dialog[i:i+len(a)]=a
    captions.append(f'{k+1}\n{stamp(t)} --> {stamp(t+len(a)/sr)}\n'+textwrap.fill(s,49))
subs=(d.parent/'English.srt').read_text(encoding='utf8').strip().split('\n\n')
(d/'Documentary.srt').write_text('\n\n'.join(captions+[str(i)+'\n'+s.split('\n',1)[1] for i,s in enumerate(subs[5:],5)])+'\n',encoding='utf8')
voice=np.concatenate([dialog]+[read(d.parent/f'part {k}.wav') for k in range(2,9)])
length=len(voice)/sr
music=np.zeros(len(voice),dtype='f')
credits=json.loads((library/'credits.json').read_text(encoding='utf8'))
sources=[]
for name,start,end,offset in [('Healing',0,344,7),('Heartwarming',338,407,1),('Healing',401,length,273)]:
    path=library/'Ambient'/(name+'.mp3')
    raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(offset),'-i',str(path),'-t',str(end-start+.1),'-af','highpass=f=110,lowpass=f=8500','-ar',str(sr),'-ac','1','-f','f32le','-'])
    l=round(start*sr)
    h=round(end*sr)
    x=np.frombuffer(raw,'<f4')[:h-l].copy()
    assert len(x)==h-l
    rms=np.array([np.sqrt(np.mean(block**2)) for block in np.array_split(x,round(end-start))])
    target=.021
    gains=target/np.clip(rms,.32*np.median(rms),3*np.median(rms))
    gains=np.convolve(np.pad(gains,2,mode='edge'),[.1,.2,.4,.2,.1],mode='valid')
    t=np.arange(len(x))/sr
    x*=np.interp(t,np.arange(len(rms))+.5,gains)
    x*=np.sin(np.clip(t/(1.5 if start==0 else 6),0,1)*np.pi/2)
    x*=np.sin(np.clip((end-start-t)/6,0,1)*np.pi/2)
    music[l:h]+=x
    if credits[path.name] not in sources:sources.append(credits[path.name])
music*=np.interp(np.arange(len(voice))/sr,[0,3,20,25,350,352,359,363,602,608],[1.3,1,1.05,1,1,.58,.58,1,1,1.15])
mix=voice+music
for f,x in [('voice',voice),('background',music),('master',mix)]:
    print(f,np.round([10*np.log10(np.mean(y*y)+1e-10) for y in np.array_split(x,11)],1))
    sf.write(d/(f+'.wav'),np.where(abs(x)>.86,np.sign(x)*(.86+.1*np.tanh((abs(x)-.86)/.1)),x),sr)
(d/'Credits.txt').write_text('\n\n'.join(sources)+'\n\nEdited for duration, crossfaded and mixed under narration.\nIllustrations made in Google Flow. Museum objects and historical scenes are artistic reconstructions.\n',encoding='utf8')


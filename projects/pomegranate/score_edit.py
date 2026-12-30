from pathlib import Path
import soundfile as sf
import subprocess,numpy as np,json
p=Path(__file__).resolve().parent
o=p/'output'
d=o/'Onyx'
sr=24000
def read(f):
    a,r=sf.read(f,dtype='float32')
    assert r==sr
    return a
tracks=[read(o/'onyx-intro.wav')]+[read(d/f'part {k}.wav') for k in range(2,9)]
voice=np.concatenate(tracks)
times=np.cumsum([len(v) for v in tracks])/sr
print(times,flush=True)
score=np.zeros_like(voice)
# Crossfade the two underworld cues and let the warmer motif emerge on the return.
cues=[('Long Note Two',0,times[2]+5,5),('Long Note Four',times[2]-5,times[4]+5,42),('Healing',times[4]-5,times[5]+5,36),('Long Note Two',times[5]-5,times[6]+4,230),('Healing',times[6]-4,times[7],152)]
for i,(name,start,stop,offset) in enumerate(cues):
    l=round(start*sr)
    h=round(stop*sr)
    path=p.parents[1]/'music/Ambient'/(name+'.mp3')
    b=subprocess.check_output(['ffmpeg','-v','error','-ss',str(offset),'-i',str(path),'-t',str(stop-start+.2),'-ar',str(sr),'-ac','2','-f','f32le','-'])
    x=np.frombuffer(b,dtype='<f4').reshape(-1,2)[:h-l].mean(axis=1)
    # Smooth changes in recording level over 3 seconds.
    rms=np.array([np.sqrt(np.mean(y*y)) for y in np.array_split(x,round(len(x)/sr))])
    gain=np.clip(np.median(rms)/np.maximum(rms,.0001),.5,3)
    gain=np.convolve(np.pad(gain,(2,2),mode='edge'),[.1,.2,.4,.2,.1],mode='valid')
    sec=np.arange(len(x))/sr
    x*=np.interp(sec,np.arange(len(gain))+.5,gain)
    x*=.027/np.sqrt(np.mean(x*x))
    powers=np.array([np.sqrt(np.mean(block*block)) for block in np.array_split(x,round(len(x)/sr))])
    trim=np.minimum(1,.035/np.maximum(powers,.0001))
    x*=np.interp(sec,np.arange(len(trim))+.5,np.convolve(np.pad(trim,1,mode='edge'),[.25,.5,.25],mode='valid'))
    fade_in=21 if i==0 else 8 if i==4 else 10
    fade_out=5 if i==4 else 8 if i==3 else 10
    x*=np.sin(1.570796*np.clip(sec/fade_in,0,1))*np.sin(1.570796*np.clip((stop-start-sec)/fade_out,0,1))
    score[l:h]+=x
score[:21*sr]=0
score[21*sr:24*sr]*=np.linspace(.78,1,3*sr)
# Ease the music down under the dialogue and bring it back in at the reunion.
t=np.arange(len(score))/sr
score*=np.interp(t,[0,349,352,359,363,602,606,609.67],[1,1,.58,.58,1,1,1.4,1])
mix=voice+score
sf.write(d/'scored.wav',np.where(abs(mix)>.85,np.sign(mix)*(.85+.10*np.tanh((abs(mix)-.85)/.10)),mix),sr)
print('music RMS by 30s block',np.round([10*np.log10(np.mean(x*x)+1e-10) for x in np.array_split(score[21*sr:],20)],1))
print('clip fraction',np.mean(abs(mix)>.96))
credits=json.loads((p.parents[1]/'music/credits.json').read_text(encoding='utf8'))
(d/'Music-credits.txt').write_text('\n\n'.join(credits[n+'.mp3'] for n in dict.fromkeys(c[0] for c in cues))+'\nEdited, crossfaded and mixed for this film.\n')


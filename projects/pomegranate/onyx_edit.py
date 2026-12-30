from pathlib import Path
import json,subprocess,re,time
import numpy as np,soundfile as sf
p=Path(__file__).resolve().parent
o=p/'output'
d=o/'Onyx'
shots=json.loads((o/'timeline.json').read_text())[5:]
files=(o/'calm.txt').read_text().splitlines()[1:]
assert len(files)==len(shots)-2
aud,sr=sf.read(o/'onyx-intro.wav')
audio=[aud]
total=len(aud)
subs=(o/'Hook.srt').read_text().strip().split('\n\n')
def stamp(t):
 ms=round(t*1000)
 return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def seconds(s):
 h,m,t=s.replace(',','.').split(':')
 return int(h)*3600+int(m)*60+float(t)
def cue(a,b,txt):
 caps.append(f'{len(caps)+1}\n{stamp(a)} --> {stamp(b)}\n{txt}')
caps=[]
for sub,a,b in zip(subs,[.9,4.765,8.203,12.004,15.95],[4.445,7.883,11.684,15.08,19.282]):
 cue(a,b,sub.split('\n',2)[2])
audio_files=[]
for i,s in enumerate(shots):
 f=d/f'{i}.wav'
 for attempt in range(600):
  if f.exists() and f.stat().st_size>44:break
  time.sleep(1)
 x,r=sf.read(f)
 assert r==sr
 start=total/sr
 total+=len(x)
 end=total/sr
 audio.append(x)
 s['new_start']=start
 s['new_end']=end
 for sub in subs[5:]:
  _,times,words=sub.split('\n',2)
  a,b=map(seconds,times.split(' --> '))
  if s['start']-.001<=a<s['end']-.001:
   scale=(end-start)/(s['end']-s['start'])
   cue(start+max(0,a-s['start'])*scale,min(end,start+(b-s['start'])*scale),words)
 if i==0:continue
 name=f'scene{i:02}.mp4'
 audio_files.append(name)
 if (d/name).exists():continue
 if i==1:
  src='calm.mp4'
  n=round(end*24)
  dur=47.58333
 else:
  src=files[i-2].split("'")[1]
  n=round(end*24)-round(start*24)
  dur=s['end']-s['start']
 scale=n/(24*dur)
 vf=f'setpts={scale:.9f}*PTS,fps=24,tpad=stop_mode=clone:stop_duration=1'
 subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(o/src),'-vf',vf,'-frames:v',str(n),'-an','-c:v','libx264','-threads','3','-preset','ultrafast','-crf','16','-pix_fmt','yuv420p',str(d/name)],check=True)
 print(i,round(end,1),flush=True)
music,r=sf.read(o/'intro_music.wav')
sec=np.arange(len(music))/sr
env=np.interp(sec,[0,.08,.7,1.1,3.4,3.9,4.5,7,8,14.6,15.5,18,18.9,20.3,21,32,36,41],[0,.053,.05,.024,.024,.041,.025,.027,.022,.024,.009,.009,.055,.052,.021,.019,.013,0])
parts=json.loads((o/'shots.json').read_text())
for k in range(2,9):
 a=np.concatenate([audio[j+1] for j,row in enumerate(parts) if row['part']==k])
 a*=.092/np.sqrt(np.mean(a*a))
 sf.write(d/f'part {k}.wav',a,sr,subtype='FLOAT')
audio=np.concatenate([audio[0]]+[sf.read(d/f'part {k}.wav')[0] for k in range(2,9)])
audio[21*sr:len(music)]+=music[21*sr:]*env[21*sr:]/np.sqrt(np.mean(music**2))
sf.write(d/'mix.wav',np.clip(audio,-.96,.96),sr)
(d/'English.srt').write_text('\n\n'.join(caps)+'\n',encoding='utf8')
(d/'timings.json').write_text(json.dumps(shots,indent=2))
(d/'edit.txt').write_text(''.join(f"file '{f}'\n" for f in audio_files))
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i','edit.txt','-i','mix.wav','-i','English.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','160k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata','comment=Long Note Two by Kevin MacLeod (incompetech.com) CC BY 4.0 https://creativecommons.org/licenses/by/4.0/','-movflags','+faststart','Pomegranate-Onyx.mp4'],cwd=d,check=True)
print(total/sr,len(caps))

from .cut import *
import textwrap
subprocess.run(['ffmpeg','-v','error','-y','-ss','5','-i',str(p.parents[1]/'music/Ambient/Long Note Two.mp3'),'-t','42','-ar','24000','-ac','1',str(out/'intro_music.wav')],check=True)
voice,sr=sf.read(out/'narration.wav')
voice[:21*sr]=0
lines=["Someone buried a young woman with a pomegranate.","It was made of clay, and painted red.","Look inside a real one. Hundreds of seeds.","To the ancient Greeks, that meant new life.","So why put a symbol of life in a grave?"]
subs=[]
def stamp(t):
 ms=round(t*1000)
 return f'00:00:{ms//1000:02},{ms%1000:03}'
for i,start in enumerate([.85,4.45,8.05,11.75,15.7]):
 x,r=sf.read(out/f'hook{i}.wav')
 assert r==sr
 pos=round(start*sr)
 voice[pos:pos+len(x)]=x*.10/np.sqrt(np.mean(x*x))
 subs.append(f'{i+1}\n{stamp(start)} --> {stamp(start+len(x)/r)}\n'+textwrap.fill(lines[i],36))
srt=(out/'English.srt').read_text(encoding='utf8').split('\n\n')[8:]
(out/'Hook.srt').write_text('\n\n'.join(subs+[str(i)+'\n'+s.split('\n',1)[1] for i,s in enumerate(srt,6) if s.strip()]),encoding='utf8')
music,r=sf.read(out/'intro_music.wav')
sec=np.arange(len(music))/sr
env=np.interp(sec,[0,.08,.7,1.1,3.4,3.9,4.5,7,8,14.6,15.5,18,18.9,20.3,21,32,36,41],[0,.053,.05,.024,.024,.041,.025,.027,.022,.024,.009,.009,.055,.052,.021,.019,.013,0])
voice[:len(music)]+=music*env/np.sqrt(np.mean(music**2))
print('peak',max(abs(voice)),flush=True)
sf.write(out/'Hook.wav',voice/max(1,max(abs(voice))/.97),sr)
shots=[
 (0,4,1.05,1.19,.54,.52),
 (3.2,3,1.04,1.3,.50,.58),
 (6.95,34,1.25,1.32,.50,.56),
 (8.15,1,1.29,1.07,.5,.51),
 (10.5,2,1.06,1.19,.46,.53),
 (12.4,5,1.18,1.04,.67,.44),
 (15.35,0,1.05,1.29,.46,.73),
 (18.25,3,1.28,1.1,.50,.59),
 (21,5,1.12,1.24,.74,.44),
 (24,6,1.19,1.06,.55,.55),
 (27.15,5,1.4,1.57,.72,.59),
 (31.6,34,1.53,1.27,.5,.23),
 (35.2,6,1.03,1.18,.44,.54),
 (41.3,2,1.17,1.06,.6,.48),
 (46.5,2,1,1,.5,.5)]
images={k:cv.resize(panel(k),(W,H),interpolation=cv.INTER_CUBIC) for _,k,*_ in shots}
images[3]=label(images[3],["Artist’s reconstruction"],26)
card=label(cv.convertScaleAbs(images[3],alpha=.69),['Why the Pomegranate','Meant Both Life and Death'],54)
cap=cv.VideoCapture(str(out/'cut07.mp4'))
_,next_frame=cap.read()
cap.release()
def view(i,t):
 if i==14:return next_frame
 start,num,z0,z1,x,y=shots[i]
 u=smooth((t-start+.55)/(shots[i+1][0]-start+1.1))
 z=z0+(z1-z0)*u
 source=card if i==7 else images[num]
 return cv.warpAffine(source,np.float32([[z,0,(1-z)*W*x],[0,z,(1-z)*H*y]]),(W,H))
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-s','1280x720','-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-threads','4',str(out/'revised.mp4')],stdin=subprocess.PIPE)
for j in range(round(47.5984167*24)):
 t=j/24
 i=max(k for k,s in enumerate(shots) if t>=s[0])
 d=t-shots[i][0]
 frame=view(i,t)
 if i and d<1.08:
  alpha=smooth(d/1.08)
  frame=cv.addWeighted(view(i-1,t),1-alpha,frame,alpha,0)
 if t<.38:frame=cv.convertScaleAbs(frame,alpha=smooth(t/.38))
 proc.stdin.write(frame.tobytes())
proc.stdin.close()
assert proc.wait()==0
files=['revised.mp4']+[f'dialogue{i:02}.mp4' if i in (30,31) else f'cut{i:02}.mp4' for i in range(7,52)]
(out/'smooth.txt').write_text(''.join(f"file '{f}'\n" for f in files))
for title,duration in [('Hook-preview',47.58),('Pomegranate-v2',528.322)]:
 subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i','smooth.txt','-i','Hook.wav','-i','Hook.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','160k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata','comment=Long Note Two by Kevin MacLeod (incompetech.com) CC BY 4.0 https://creativecommons.org/licenses/by/4.0/','-t',str(duration),'-movflags','+faststart',title+'.mp4'],cwd=out,check=True)
 print(title,flush=True)

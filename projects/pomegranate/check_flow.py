from pathlib import Path
import subprocess,cv2 as cv,json,numpy as np,soundfile as sf
d=Path(__file__).resolve().parent/'output/Onyx'
v=d/'Pomegranate-Onyx-Smooth.mp4'
subprocess.run(['ffmpeg','-v','error','-y','-i','flowing.mp4','-i','scored.wav','-i','English.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata','comment=Long Note Two, Long Note Four, Healing by Kevin MacLeod (incompetech.com). CC BY 4.0 https://creativecommons.org/licenses/by/4.0/','-movflags','+faststart',v.name],cwd=d,check=True)
cap=cv.VideoCapture(str(v))
prev=None
diffs=[]
n=0
while True:
 ok,im=cap.read()
 if not ok:break
 sm=cv.resize(im,(128,72),interpolation=cv.INTER_AREA)
 if prev is not None:diffs.append(np.mean(cv.absdiff(prev,sm)))
 prev=sm
 n+=1
cap.release()
print(n,n/24,'largest frame changes',[(round((i+1)/24,2),round(diffs[i],2)) for i in np.argsort(diffs)[-6:]])
assert n==14632
x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(v),'-vn','-ac','1','-ar','24000','-f','f32le','-']),dtype='<f4')
print('audio',len(x)/24000,'peak',abs(x).max())
plain=np.concatenate([sf.read(d/f'part {i}.wav')[0] for i in range(2,9)])
residual=x[21*24000:21*24000+len(plain)]-plain
print('minimum background RMS per 10 seconds',min(10*np.log10(np.mean(block**2)+1e-10) for block in np.array_split(residual,59)))
subprocess.run(['ffmpeg','-y','-v','error','-ss','45','-i',str(v),'-t','38','-map','0:v','-map','0:a','-c:v','libx264','-preset','veryfast','-crf','18','-threads','4','-c:a','aac','-b:a','192k','-movflags','+faststart','Music-and-motion.mp4'],cwd=d,check=True)

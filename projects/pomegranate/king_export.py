from .king_art import *
import subprocess as sp
def ff(args):
 sp.run(['ffmpeg','-v','error','-y']+args,cwd=d,check=True)
ff(['-loop','1','-framerate','24','-i','credits.png','-t','12','-vf','fade=t=in:st=0:d=0.7,fade=t=out:st=11:d=1','-c:v','libx264','-threads','4','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','endcard.mp4'])
(d/'cut.txt').write_text("file 'Journey.mp4'\nduration 252.791667\nfile 'endcard.mp4'\n")
ff(['-f','concat','-safe','0','-i','cut.txt','-i','mix.wav','-i','King.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-af','apad=whole_dur=264.791667','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata','title=From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate','-metadata','comment=Photography: Wikimedia Commons under CC BY-SA and CC BY; see Credits.txt. Music: Healing, Kevin MacLeod (incompetech.com), CC BY 4.0.','-movflags','+faststart','From-a-Kings-Tomb-to-Your-Kitchen.mp4'])
ff(['-i','From-a-Kings-Tomb-to-Your-Kitchen.mp4','-t','75','-map','0:v','-map','0:a','-map','0:s','-c','copy','-movflags','+faststart','Preview.mp4'])
print('Exported',flush=True)
cap=cv.VideoCapture(str(d/'From-a-Kings-Tomb-to-Your-Kitchen.mp4'))
frames=[]
i=0
prev=None
diff=[]
times=[round(t*24)+68 for t,k in json.loads((d/'cues.json').read_text())]+[6150]
while True:
 ok,im=cap.read()
 if not ok:break
 small=cv.resize(im,(222,125),interpolation=cv.INTER_AREA)
 if i in times:frames.append(small)
 if prev is not None:diff.append(cv.absdiff(small,prev).mean())
 prev=small
 i+=1
print('frames',i,'samples',len(frames),'largest changes outside fades',np.max(diff[:6010]),np.argmax(diff[:6010])/24)
assert i==6355 and len(frames)==28
cv.imwrite(str(d/'Frames.jpg'),np.vstack([np.hstack(frames[k:k+4]) for k in range(0,28,4)]))
ff(['-i','From-a-Kings-Tomb-to-Your-Kitchen.mp4','-vn','-f','null','-'])

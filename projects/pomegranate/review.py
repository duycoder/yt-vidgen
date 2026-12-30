from pathlib import Path
import numpy as np, cv2 as cv, json
import subprocess as sp
p=Path(__file__).parent/'output'
shots=json.loads((p/'timeline.json').read_text())
video=p/'Pomegranate.mp4'
cap=cv.VideoCapture(str(video))
assert cap.isOpened()
rate=cap.get(cv.CAP_PROP_FPS)
assert abs(cap.get(cv.CAP_PROP_FRAME_COUNT)/rate-shots[-1]['end'])<.08
samples=[]
for i,s in enumerate(shots):
    cap.set(cv.CAP_PROP_POS_MSEC,1000*(s['start']+.59*(s['end']-s['start'])))
    ok,frame=cap.read()
    assert ok and frame.shape==(720,1280,3) and frame.std()>8,i
    samples.append(cv.resize(frame,(192,108),interpolation=cv.INTER_AREA))
cap.release()
cv.imwrite(str(p/'review.jpg'),np.vstack([np.hstack(samples[i:i+4]) for i in range(0,len(samples),4)]))
sp.run(['ffmpeg','-v','error','-xerror','-i',str(video),'-f','null','-'],check=True)
print('Decoded all streams, checked',len(samples),'shots.')


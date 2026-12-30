from .king_movie import *
import zipfile
orig=d/'Journey.mp4'
keys=json.loads(subprocess.check_output(['ffprobe','-v','error','-skip_frame','nokey','-select_streams','v','-show_entries','frame=pts_time','-of','json',str(orig)]))['frames']
pts=[round(float(k['pts_time'])*24) for k in keys]+[n]
spans=[(max(t for t in pts if t/24<x),min(t for t in pts if t/24>y)) for x,y in [(15,34.5),(80,93.3),(243.9,252.76)]]
print(spans,flush=True)
def ff(args):
    subprocess.run(['ffmpeg','-v','error','-y']+args,cwd=d,check=True)
edges=[0]+[v for pair in spans for v in pair]
ff(['-i','Journey.mp4','-an','-map','0:v','-c','copy','-f','segment','-segment_times',','.join(str(t/24-.01) for t in edges[1:-1]),'-reset_timestamps','1','orig%02d.mp4'])
def amended():
    i=0
    for lower,upper in spans:
        for j in range(lower,upper):
            t=j/fps
            while i+1<len(scenes) and t>=scenes[i+1][0]:i+=1
            a=shot(i,t)
            for k in (i,i+1):
                if 0<k<len(scenes) and abs(t-scenes[k][0])<.72:
                    f=ease((t-scenes[k][0]+.72)/1.44)
                    other=shot(k if i<k else k-1,t)
                    a=cv.addWeighted(a,1-f if i<k else f,other,f if i<k else 1-f,0)
            if t>clock-1.7:a=cv.convertScaleAbs(a,alpha=ease((clock-t)/1.7))
            yield j,a
gen=amended()
for i,(l,h) in enumerate(spans):
    with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-threads','5','-crf','16','-pix_fmt','yuv420p',f'fixed{i}.mp4'],cwd=d,stdin=subprocess.PIPE) as enc:
        for j in range(l,h):
            index,frame=next(gen)
            assert index==j
            enc.stdin.write(frame.tobytes())
    assert enc.returncode==0
    print('finished',i,flush=True)
items=['orig00.mp4','fixed0.mp4','orig02.mp4','fixed1.mp4','orig04.mp4','fixed2.mp4']
(d/'polish.txt').write_text(''.join(f"file '{f}'\nduration {(edges[k+1]-edges[k])/24:.9f}\n" for k,f in enumerate(items))+"file 'endcard.mp4'\n")
full='From-a-Kings-Tomb-to-Your-Kitchen-v2.mp4'
ff(['-f','concat','-safe','0','-i','polish.txt','-i','From-a-Kings-Tomb-to-Your-Kitchen.mp4','-map','0:v','-map','1:a','-map','1:s','-map_metadata','1','-c','copy','-movflags','+faststart',full])
ff(['-i',full,'-t','75','-map','0:v','-map','0:a','-map','0:s','-c','copy','-movflags','+faststart','Preview-v2.mp4'])
cap=cv.VideoCapture(str(d/full))
assert int(cap.get(cv.CAP_PROP_FRAME_COUNT))==6355
frames=[]
for t in [3,11,21,32,37,46,54,65,77,85,100,249]:
    cap.set(cv.CAP_PROP_POS_FRAMES,t*24)
    ok,im=cap.read()
    assert ok
    if t==32:cv.imwrite(str(d/'Silverwork-v2.png'),im)
    frames.append(cv.resize(im,(300,169),interpolation=cv.INTER_AREA))
cap.release()
cv.imwrite(str(d/'Silver-review.jpg'),np.vstack([np.hstack(frames[j:j+3]) for j in range(0,12,3)]))
ff(['-v','error','-xerror','-i',full,'-f','null','-'])
with zipfile.ZipFile(d/'King-delivery-v2.zip','w') as z:
    for f in [full,'King.srt','Credits.txt','Chapters.txt','Narration.md','Sources.md','Silver-review.jpg']:z.write(d/f,f)
print('Checked export')

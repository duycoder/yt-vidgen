from .documentary import *
import subprocess as sp
def cmd(args):
    return sp.run(['ffmpeg','-v','error','-y']+args,cwd=d,check=True)
if __name__=='__main__':
    keys=json.loads(sp.check_output(['ffprobe','-v','error','-skip_frame','nokey','-select_streams','v:0','-show_entries','frame=pts_time','-of','json','picture.mp4'],cwd=d))['frames']
    points=[round(float(k['pts_time'])*24) for k in keys]
    a=max(k for k in points if k/24<344)
    b=min(k for k in points if k/24>360)
    print(a,b,flush=True)
    cmd(['-i','picture.mp4','-c','copy','-f','segment','-reset_timestamps','1','-segment_times',f'{a/24-.01},{b/24-.01}','block%d.mp4'])
    with sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-s','1280x720','-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-threads','4','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','speakers.mp4'],stdin=sp.PIPE,cwd=d) as proc:
        for frame in produce(a,b):
            proc.stdin.write(frame.tobytes())
    assert proc.returncode==0
    (d/'film.txt').write_text("file 'block0.mp4'\nduration "+str(a/24)+"\nfile 'speakers.mp4'\nduration "+str((b-a)/24)+"\nfile 'block2.mp4'\n")
    final='Pomegranate-Documentary.mp4'
    cmd(['-f','concat','-safe','0','-i','film.txt','-i','master.wav','-i','Documentary.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata','title=Why the Pomegranate Meant Both Life and Death','-metadata','comment=Healing and Heartwarming by Kevin MacLeod (incompetech.com), CC BY 4.0 https://creativecommons.org/licenses/by/4.0/','-movflags','+faststart',final])
    cmd(['-i',final,'-t','75','-map','0:v','-map','0:a','-map','0:s','-c','copy','-movflags','+faststart','Opening-75s.mp4'])
    print('Exported',flush=True)
    cap=cv.VideoCapture(str(d/final))
    last=None
    changes=[]
    samples=[]
    count=0
    while True:
        ok,frame=cap.read()
        if not ok:break
        x=cv.resize(frame,(144,81),interpolation=cv.INTER_AREA)
        if count%144==48:samples.append(x)
        if last is not None:changes.append(cv.absdiff(x,last).mean())
        last=x
        count+=1
    cap.release()
    print(count,flush=True)
    assert count==14632
    cv.imwrite(str(d/'scan-after.jpg'),np.vstack([np.hstack(samples[i:i+6]) for i in range(0,102,6)]))
    changes=np.array(changes)
    print('peak delta excluding fade',changes[24:-65].max(),'at',(np.argmax(changes[24:-65])+25)/24)
    checks=[]
    for j,s in enumerate(edits):
        n=round(s[0]*24)
        if j:checks.append([s[0],s[1],round(float(np.max(changes[n-12:n+12])),2)])
    (d/'scan.json').write_text(json.dumps(dict(frames=count,transitions=checks),indent=2))
    audio=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',final,'-ar','24000','-ac','1','-f','f32le','-'],cwd=d),'<f4')
    print('Audio',len(audio)/24000,abs(audio).max())


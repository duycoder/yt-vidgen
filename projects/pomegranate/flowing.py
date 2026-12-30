from .cut import *
d=out/'Onyx'
rows=json.loads((d/'timings.json').read_text())
def opening():
    src=cv.VideoCapture(str(d/'scene01.mp4'))
    while True:
        ok,im=src.read()
        if not ok:break
        yield im
    src.release()
def sequence():
    tail=[]
    for i in range(1,len(rows)):
        row=rows[i]
        a=round(row['new_start']*fps) if i>1 else 0
        b=round(row['new_end']*fps)
        lead=0 if i==1 else 7 if i in (25,26,27) else 18
        post=0 if i==46 else 7 if i+1 in (25,26,27) else 18
        shot=dict(row,start=(a-lead)/fps,end=(b+post)/fps,flowing=True)
        if i==1:
            gen=opening()
        elif i in (25,26):
            gen=framegen(dict(shot,start=a/fps,end=b/fps),i+5)
        else:
            gen=framegen(shot,i+5)
        pending=[]
        for j in range(b-a+lead+post):
            if i==1 and j>=b:
                im=last
            elif i in (25,26) and j<lead:
                if j==0:first=next(gen)
                im=first
            elif i in (25,26) and j==lead:
                im=first
            elif i in (25,26) and j>=b-a+lead:
                im=last
            else:
                im=next(gen)
            last=im
            if j<2*lead:
                alpha=smooth(j/(2*lead-1))
                yield cv.addWeighted(tail[j],1-alpha,im,alpha,0)
            elif j>=b-a+lead-post:
                pending.append(im)
            else:
                yield im
        tail=pending
        print(i,b,flush=True)
if __name__=='__main__':
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-s','1280x720','-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-threads','5','-crf','17','-pix_fmt','yuv420p','flowing.mp4']
    with subprocess.Popen(cmd,cwd=d,stdin=subprocess.PIPE) as encoder:
        for frame in sequence():
            encoder.stdin.write(frame.tobytes())
    assert encoder.returncode==0

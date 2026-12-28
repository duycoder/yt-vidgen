from pathlib import Path
import numpy as np, cv2, subprocess as sp, os
from PIL import Image,ImageDraw,ImageFont
os.chdir(Path(__file__).resolve().parent)
W,H=1920,1080
fps=24
cv2.setNumThreads(3)
def font(size,face='arialbd'):
    return ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size)
def overlay(title,sub):
    im=Image.new('RGBA',(W,H))
    draw=ImageDraw.Draw(im)
    for y in range(600,H):
        draw.line((0,y,W,y),fill=(5,13,14,int(177*((y-600)/480)**1.1)))
    draw.rectangle((110,820,168,826),fill='#FFCB4D')
    draw.text((110,849),title,font=font(66,'georgiab'),fill='#fff9eb')
    draw.text((114,946),sub,font=font(26),fill='#ffd777')
    return np.asarray(im)
def stamp():
    im=Image.new('RGBA',(W,H))
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((89,68,435,121),radius=6,fill=(12,18,18,190))
    draw.text((108,81),'AI REENACTMENT',font=font(25),fill='white')
    return np.asarray(im)
def blend(frame,layer,alpha):
    if alpha<=0:return frame
    sl=np.s_[600:H,:] if layer[820,110,3] else np.s_[68:122,89:436]
    mask=layer[sl][:,:,3:4].astype('float32')*(alpha/255)
    frame[sl]=frame[sl]*(1-mask)+layer[sl][:,:,2::-1]*mask
    return frame
def drawscene(src,n):
    ih,iw=src.shape[:2]
    size=max(W/iw,H/ih)
    def frame(t):
        z=size*(1.015+0.085*t)
        return cv2.warpAffine(src,np.float32([[z,0,(W-iw*z)*.5],[0,z,(H-ih*z)*.5]]),(W,H),flags=cv2.INTER_LINEAR)
    return frame
def build():
    cuts=[(0,5,'Melbourne','AUSTRALIA    /    2018'),(8.08,1,'',''),(12.58,2,'',''),(16.63,3,'',''),(22.16,6,'Penang','MALAYSIA'),(25.04,4,'',''),(29.22,3,'',''),(31.38,4,'','')]
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','24','-i','-','-i','../../voices/part 1.m4a','-map','0:v','-map','1:a','-c:v','libx264','-threads','6','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart','preview.tmp.mp4']
    proc=sp.Popen(cmd,stdin=sp.PIPE)
    mark=stamp()
    cupboard=cv2.imread('cupboard.png')
    h,w=cupboard.shape[:2]
    detail=drawscene(cupboard[int(h*.28):int(h*.92),int(w*.36):],1)
    for j,(start,n,title,sub) in enumerate(cuts):
        end=cuts[j+1][0] if j+1<len(cuts) else 35.5
        a,b=round(start*fps),round(end*fps)
        cap=None
        if n in (1,3,4) and Path(f'{n}.mp4').exists():
            cap=cv2.VideoCapture(str(n)+'.mp4')
            count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            rate=cap.get(cv2.CAP_PROP_FPS)
            assert count and rate
            offset={1:0.0,6:5.52,7:3.90}.get(j,0)
            span=min((b-a)/fps, max(0,count/rate-offset))
            if span<0.5:
                offset=max(0,count/rate-(b-a)/fps)
                span=count/rate-offset
            ix=-1
        else:
            still=drawscene(cv2.imread(str(n)+'.png'),n)
        layer=overlay(title,sub) if title else None
        print(n,start,end,flush=True)
        for k in range(a,b):
            t=(k-a)/(b-a)
            if cap:
                sec=offset+t*span
                target=min(count-1,round(sec*rate))
                while ix<target:
                    ok,raw=cap.read()
                    assert ok
                    ix+=1
                if j==1:
                    h,w=raw.shape[:2]
                    raw=raw[:h*3//5,:w*3//5]
                if j==6:
                    h,w=raw.shape[:2]
                    raw=raw[h//8:h-h//8,w//8:w-w//8]
                frame=cv2.resize(raw,(W,H),interpolation=cv2.INTER_CUBIC)
            else:
                frame=still(t)
            if j==1 and k>=round(10.375*fps):
                cut=round(10.375*fps)
                frame=detail((k-cut)/(b-cut))
            if layer is not None:blend(frame,layer,min(1,t*8,(1-t)*8))
            if start<16:blend(frame,mark,1)
            if k<7 or k>836:frame=cv2.convertScaleAbs(frame,alpha=min(k/7,(851-k)/15))
            proc.stdin.write(frame.tobytes())
        if cap:cap.release()
    proc.stdin.close()
    assert proc.wait()==0
    os.replace('preview.tmp.mp4','Durian-Part-01-Cupboard-v2.mp4')
if __name__=='__main__':build()

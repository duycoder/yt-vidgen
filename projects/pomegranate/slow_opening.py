from .cut import panel, out, smooth, W, H, fps
from PIL import Image, ImageDraw, ImageFont
import cv2 as cv
import numpy as np
import subprocess

# Dissolves straddle the cue, keeping both camera moves in motion.
shots = [
    (0, 3, 1.01, 1.16, .5, .56),
    (8.1, 1, 1.15, 1.025, .5, .56),
    (23.8, 5, 1.04, 1.22, .71, .46),
    (30.7, 34, 1.18, 1.35, .50, .20),
    (35.2, 6, 1.04, 1.17, .43, .55),
    (41.8, 2, 1.16, 1.04, .52, .45),
]
end = 47.5984167
images = [cv.resize(panel(s[1]), (W,H), interpolation=cv.INTER_CUBIC) for s in shots]

def overlay(lines, size, y):
    layer = Image.new('RGBA',(W,H))
    draw = ImageDraw.Draw(layer)
    font = ImageFont.truetype('C:/Windows/Fonts/georgia.ttf',size)
    for j in range(380):
        draw.line((0,j,W,j),fill=(16,9,7,round(218*(1-j/380)**1.2)))
    draw.line((82,y-15,162,y-15),fill='#edb75d',width=3)
    for line in lines:
        draw.text((80,y),line,font=font,fill='#ffeed4',stroke_width=1,stroke_fill='#21140f')
        y+=size+10
    rgba=np.asarray(layer)
    return rgba[:380,:,2::-1].copy(),rgba[:380,:,3:4].astype('f')/255

credit=overlay(['Artist’s reconstruction'],29,74)
title=overlay(['Why the Pomegranate','Meant Both Life and Death'],49,78)

def view(i,t):
    start,_,z0,z1,x,y=shots[i]
    stop=shots[i+1][0] if i+1<len(shots) else end
    u=smooth((t-start+1)/(stop-start+2))
    z=z0+(z1-z0)*u
    mat=np.float32([[z,0,(1-z)*W*x],[0,z,(1-z)*H*y]])
    return cv.warpAffine(images[i],mat,(W,H),flags=cv.INTER_CUBIC)

def frame(t):
    i=max(k for k,s in enumerate(shots) if s[0]<=t)
    im=view(i,t)
    for k in (i,i+1):
        if 0<k<len(shots) and abs(t-shots[k][0])<1:
            a=smooth((t-shots[k][0]+1)/2)
            im=cv.addWeighted(view(k-1,t),1-a,view(k,t),a,0)
    for start,stop,(rgb,mask) in [(0.45,7.1,credit),(18.16,23.4,title)]:
        if start<t<stop:
            alpha=mask*smooth((t-start)/.7)*smooth((stop-t)/.7)
            im[:380]=im[:380]*(1-alpha)+rgb*alpha
    if t<.5:
        im=cv.convertScaleAbs(im,alpha=smooth(t/.5))
    return im

if __name__=='__main__':
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-s','1280x720','-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-threads','4','-pix_fmt','yuv420p','calm.mp4']
    with subprocess.Popen(cmd,cwd=out,stdin=subprocess.PIPE) as encoder:
        for j in range(round(end*fps)):
            encoder.stdin.write(frame(j/fps).tobytes())
    assert encoder.returncode==0
    files=(out/'smooth.txt').read_text().splitlines()
    files[0]="file 'calm.mp4'"
    (out/'calm.txt').write_text('\n'.join(files)+'\n')
    for name,duration in [('Opening-v3',47.58),('Pomegranate-v3',528.322)]:
        subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i','calm.txt','-i','Pomegranate-v2.mp4','-map','0:v','-map','1:a','-map','1:s','-map_metadata','1','-c','copy','-t',str(duration),'-movflags','+faststart',name+'.mp4'],cwd=out,check=True)
        print(name,flush=True)

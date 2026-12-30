import numpy as np
import cv2 as cv
import soundfile as sf
from pathlib import Path
def speaking_map(im,pic,line):
    cx,cy,width,angle,eyes=landmarks[pic]
    data,rate=sf.read(Path(__file__).parent/f'output/line{line}.wav')
    levels=[]
    for offset in range(0,len(data),rate//24):
        chunk=data[offset:offset+rate//24]
        levels.append(np.sqrt(np.mean(chunk**2)))
    scale=np.percentile(levels,94)
    rms=np.clip(np.array(levels)/max(scale,.001),0,1)
    gap=np.convolve(rms,[.18,.64,.18],mode='same')
    y,x=np.mgrid[214:508,506:778].astype('f')
    lift=(x-cx)*angle
    across=(x-cx)/(width*.5)
    dy=y-cy-lift
    mouth=np.exp(-across**4)*np.exp(-(dy/(width*.19))**2)
    jaw=np.exp(-((x-cx)/width)**2-((y-cy-width*.45)/(.62*width))**2)
    blink=np.zeros_like(x)
    for ex,ey,ew in eyes:
        blink+=np.exp(-((x-ex)/ew)**4-((y-ey)/(ew*.65))**2)*(y-ey)
    displacement=mouth*np.tanh(dy/2)*width*.059+jaw*width*.049
    def animate(frame,t):
        amp=float(gap[min(frame,len(gap)-1)])
        close=max(0,1-abs(t-1.27)/.13)
        shift=amp*displacement
        copy=im.copy()
        copy[214:508,506:778]=cv.remap(im,x,(y-shift+close*blink*1.9).astype('f'),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        if amp>.11:
            a=round(width*.37*(.66+amp*.34))
            h=max(1,round(width*.047*amp))
            temp=copy[cy-h-9:cy+h+10,cx-a-3:cx+a+4]
            layer=temp.copy()
            cv.ellipse(layer,(a+3,h+9),(a,h),angle*57,0,360,(18,14,46),-1,cv.LINE_AA)
            cv.addWeighted(layer,.76,temp,.24,0,dst=temp)
        return copy
    return animate
landmarks={
    25:(638,400,99,.01,[(579,269,32),(699,270,31)]),
    26:(638,406,91,0,[(576,281,34),(699,281,34)])
}

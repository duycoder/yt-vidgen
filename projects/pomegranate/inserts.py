import cv2 as cv
import numpy as np
from math import sin, pi
def ease(f):
    t=max(0,min(1,f))
    return t*t*(3-2*t)
def draw_panel(canvas,painting,seconds,duration,side):
    k=ease(seconds/.4)*ease((duration-seconds)/.38)
    if k<=0:return
    width=452
    height=612
    x=int(-width+(width+38)*k) if side==0 else int(1280-(width+38)*k)
    y=54
    x1=max(x,0)
    x2=min(x+width,1280)
    if x2<=x1:return
    h,w=painting.shape[:2]
    scale=max(width/w,height/h)*(1.03+.08*seconds/duration)
    tmp=cv.warpAffine(painting,np.float32([[scale,0,width/2-w*scale/2],[0,scale,height/2-h*scale/2]]),(width,height))
    cv.rectangle(tmp,(0,0),(width-1,height-1),(20,12,9),9)
    cv.rectangle(tmp,(5,5),(width-6,height-6),(148,193,232),2)
    canvas[y:y+height,x1:x2]=tmp[:,x1-x:x2-x]
def glints(frame,sec):
    for i in range(19):
        x=int((19+i*139+sec*8)%1280)
        y=int((761+i*337-sec*(6+i%5))%720)
        a=.16*(.5+.5*sin(sec*1.8+i))
        roi=frame[max(0,y-3):y+4,max(0,x-3):x+4]
        cv.addWeighted(roi,1-a,np.full_like(roi,(110,183,245)),a,0,dst=roi)


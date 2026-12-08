from functools import lru_cache
from math import sin, cos, pi
from pathlib import Path
from random import Random

from PIL import Image, ImageFont

from drawing import Canvas, CREAM, GOLD, INK, ORANGE, TEAL, RESAMPLE


WORK = Path(__file__).resolve().parent
EPISODE = WORK.parent
CHARACTER = EPISODE.parents[1] / 'character'
SIZE = (286, 286)
CENTER = (143, 164)
LEAF = '#62a254'
LEAF_DARK = '#367257'


def body(c):
    c.path((127,86), [(124,72,129,60,139,58), (147,56,153,58,153,63),
                       (144,65,140,74,144,85)], '#95704a', INK, 5, True)
    c.path((138,71), [(116,71,96,59,95,42), (112,41,133,45,140,61), (138,71)], LEAF_DARK, INK, 4.5)
    c.path((139,68), [(148,44,173,36,188,40), (188,56,167,75,139,72), (139,68)], LEAF, INK, 4.5)
    c.path((143,68), [(156,61,171,53,179,46)], outline='#b4ce73', width=2.7)
    c.path((135,65), [(124,61,114,55,104,49)], outline='#80ad69', width=2.4)
    c.path((83,94), [(96,84,113,83,126,81), (137,76,156,80,165,82),
                     (178,83,187,85,197,92), (211,97,224,105,230,118),
                     (241,126,238,141,244,152), (252,164,249,179,243,187),
                     (242,201,232,208,222,219), (213,233,199,234,189,238),
                     (173,246,159,241,146,246), (132,248,119,246,110,243),
                     (96,247,84,238,74,233), (58,230,52,218,44,211),
                     (36,201,35,192,33,182), (26,171,32,161,33,151),
                     (30,138,40,128,44,119), (48,105,68,97,83,94)], GOLD, INK, 6, True)
    c.path((35,173), [(39,194,51,213,72,221), (108,239,160,240,207,216),
                       (224,207,236,190,245,171), (246,184,241,200,225,214),
                       (215,231,200,230,188,237), (175,244,158,239,146,244),
                       (136,246,123,245,110,241), (98,245,84,236,75,231),
                       (58,228,53,215,46,209), (38,198,37,185,35,173)], '#f5aa37')
    c.path((57,126), [(70,105,103,97,125,97)], outline='#ffeca0', width=6)
    c.path((56,139), [(59,133,60,132,62,130)], outline='#ffeca0', width=4)
    for index, (x,y) in enumerate(((73,123),(90,107),(105,115),(122,99),(146,96),(165,103),
                                   (182,103),(200,107),(211,119),(223,129),(227,146),(235,159),
                                   (228,180),(222,191),(201,207),(220,203),(190,226),(163,232),
                                   (143,221),(126,229),(102,222),(82,215),(67,203),(53,183),
                                   (49,158),(62,151),(78,200),(106,210),(177,217),(231,171),
                                   (51,197),(64,216),(78,112),(195,115),(206,129),(159,93),
                                   (184,233),(116,237),(237,151),(217,216),(96,231),(59,168))):
        radius = (1.4,2.3,2.85,1.75)[index%4]
        c.oval((x-radius,y-radius,x+radius,y+radius), '#dc8e2d' if y>184 else '#e8a037')
        if index%3 == 0:
            c.oval((x-radius+1,y-radius-1,x+radius-1,y-radius+1), '#ffe887')


def legs(c, pose='neutral'):
    shift = {'neutral': 0, 'happy': 2, 'surprised': -3, 'thinking': 0, 'laughing': 4, 'proud': 4}[pose]
    for x, direction in ((109,-1),(170,1)):
        c.path((x,224), [(x+2*direction,242,x+3*direction,249,x+(9+shift)*direction,257)], outline=INK, width=16)
        c.path((x,224), [(x+2*direction,242,x+3*direction,249,x+(9+shift)*direction,257)], outline=ORANGE, width=8)
        end = x+(10+shift)*direction
        c.oval((end-13,250,end+13,267), ORANGE, INK, 4.5)
        c.arc((end-9,252,end+9,262), 205, 300, '#ffd17a', 2)


ARM_POSES = {
    'neutral': ((30,183,23,200),(252,181,258,194)),
    'happy': ((27,178,15,164),(252,169,264,151)),
    'surprised': ((26,169,16,141),(253,167,270,136)),
    'thinking': ((28,187,43,203),(248,187,199,185)),
    'laughing': ((31,197,56,206),(255,191,234,208)),
    'proud': ((29,196,61,204),(252,191,226,201)),
}


def arm(c, side, spec, hand='round'):
    x0, y0 = (40,173) if side == -1 else (238,171)
    ex, ey, x, y = spec
    curve = [(ex,ey,ex,ey,x,y)]
    c.path((x0,y0), curve, outline=INK, width=16)
    c.path((x0,y0), curve, outline=ORANGE, width=8.5)
    if hand in ('wave', 'thumb', 'point'):
        if hand == 'wave':
            tip = (x-4*side,y-12)
        elif hand == 'thumb':
            tip = (x-2*side,y-14)
        else:
            tip = (x+13*side,y+1)
        c.line(((x,y),tip), INK, 13)
        c.line(((x,y),tip), ORANGE, 7)
    c.oval((x-8.5,y-8,x+8.5,y+8), ORANGE, INK, 3.3)
    c.arc((x-5.5,y-5,x+5.5,y+5), 190, 263, '#ffcb77', 2)


def eyes(c, expression='neutral', gaze=(0,0), blink=False):
    gx, gy = gaze
    for n, x in enumerate((110,169)):
        direction = -1 if n == 0 else 1
        y = 143 - 1.5*n
        yb = 113 - 2*n
        if expression == 'surprised':
            c.path((x-13,yb-6), [(x-9,yb-20,x+8,yb-21,x+15,yb-9)], outline=INK, width=4.3)
        elif expression == 'thinking' and n == 1:
            c.path((x-12,yb-4), [(x-6,yb-17,x+8,yb-16,x+14,yb-7)], outline=INK, width=4.3)
        elif expression == 'proud':
            c.path((x-12,yb-1), [(x-6,yb-8,x+7,yb-10,x+14,yb-5)], outline=INK, width=4.3)
        else:
            c.path((x-13,yb-1), [(x-7,yb-10,x+7,yb-11,x+14,yb-5)], outline=INK, width=4.3)
        if blink or expression in ('laughing','relaxed'):
            c.path((x-17,y+3), [(x-8,y-13,x+7,y-13,x+17,y+1)], outline=INK, width=4.5)
            c.line(((x+direction*14,y-1),(x+direction*19,y-5)), INK, 2.7)
            continue
        wide = expression=='surprised'
        r, h = (25,30) if wide else (23,26)
        c.oval((x-r,y-h,x+r,y+h), '#fff9ed', INK, 4.8)
        if expression=='proud' and n==1:
            c.path((x-20,y-12), [(x-5,y-16,x+9,y-15,x+21,y-13)], outline='#e4c1a6', width=2)
        px, py = x+gx+1, y+gy+3
        pr = 8 if wide else 10
        c.oval((px-pr,py-pr-2,px+pr,py+pr+2), '#442f26')
        c.oval((px-5,py-7,px+1.5,py-.5), '#fff9ed')
        c.oval((px+3,py+3,px+5.6,py+5.6), '#d59876')
    for x in (76,201):
        c.oval((x-9,169,x+9,177),'#f3a46a')
        for ox in (-4, 2, 6):
            c.oval((x+ox-1,171,x+ox+1,173),'#dc8a50')


def mouth(c, shape='closed'):
    if shape == 'think':
        c.path((130,184), [(137,178,144,179,149,181)], outline=INK, width=4.2)
    elif shape == 'closed':
        c.path((119,180), [(128,193,150,197,162,179)], outline=INK, width=4.4)
        c.path((158,178), [(162,178,164,179,165,181)], outline=INK, width=2.6)
    elif shape == 'round':
        c.oval((126,174,154,205), '#733c32', INK, 4.5)
        c.path((131,198), [(135,191,144,191,149,198),(144,204,135,204,131,198)], '#ff8e7c')
    elif shape == 'small':
        c.path((119,179), [(135,183,149,184,161,177),(159,193,146,201,132,197),(124,194,119,188,119,179)], '#733c32', INK, 4.4)
        c.path((127,182), [(138,184,149,184,157,180),(156,186,144,188,135,187),(130,187,128,185,127,182)], '#fff9ed')
    else:
        c.path((113,177), [(130,183,151,182,168,175),(167,193,155,208,139,209),(124,208,115,196,113,177)], '#733c32', INK, 4.5)
        c.path((119,180), [(135,184,151,183,163,178),(160,185,154,189,138,189),(128,189,123,186,119,180)], '#fff9ed')
        c.path((127,201), [(136,191,149,193,155,200),(146,208,134,207,127,201)], '#ff917b')


def towel(c):
    c.path((70,103), [(74,89,91,85,107,84),(117,84,120,81,126,79),(136,76,141,83,153,81),
                      (164,80,169,75,185,83),(203,93,210,105,215,116),(216,124,209,127,201,124),
                      (187,111,174,107,158,105),(131,101,109,101,88,112),(77,117,68,114,70,103)], '#fff8e7', INK, 4.5)
    c.path((76,107), [(105,91,146,92,177,101),(190,105,200,112,209,119)], outline='#ddc9ac', width=3)
    c.path((174,86), [(183,89,190,93,196,100)], outline='#e5d4b8', width=2.5)
    for x,y in [(89,98),(101,93),(122,89),(150,89),(164,87),(185,96),(200,106)]:
        c.line(((x,y),(x+2,y)), '#e9d9c1', 1.1)


@lru_cache(maxsize=100)
def layer(kind, variant='neutral', gaze=(0,0), blink=False):
    c = Canvas(SIZE, 4)
    if kind == 'body':
        body(c)
    elif kind == 'legs':
        legs(c,variant)
    elif kind == 'eyes':
        eyes(c,variant,gaze,blink)
    elif kind == 'mouth':
        mouth(c,variant)
    elif kind == 'towel':
        towel(c)
    return c.im.resize((572,572),RESAMPLE.LANCZOS)


def sprite(expression='neutral', opening='closed', gaze=(0,0), blink=False, arms=None, hands=('round','round'), feet=True, cloth=False):
    c = Canvas(SIZE)
    if feet:
        c.paste(layer('legs',expression if expression in ARM_POSES else 'neutral'))
    arms = ARM_POSES[expression] if arms is None else arms
    arm(c,-1,arms[0],hands[0])
    arm(c,1,arms[1],hands[1])
    c.paste(layer('body'))
    c.paste(layer('eyes',expression,gaze,blink))
    c.paste(layer('mouth',opening))
    if cloth:
        c.paste(layer('towel'))
    if expression=='thinking':
        arm(c,1,arms[1])
    return c.im


def fruit(c, x, y, s=1, turn=0):
    def p(u,v):
        a = turn*pi/180
        return x+s*(u*cos(a)-v*sin(a)), y+s*(v*cos(a)+u*sin(a))

    def path(start, segments, fill, pen, weight, close=False):
        pts = [tuple(k for i in range(0,len(seg),2) for k in p(*seg[i:i+2])) for seg in segments]
        c.path(p(*start),pts,fill,pen,weight*s,close)

    path((-26,-23),[(-22,-29,-14,-29,-8,-31),(0,-35,9,-30,15,-30),(23,-29,27,-25,30,-20),
                     (39,-15,36,-9,39,-4),(43,1,39,9,36,13),(31,22,26,22,22,25),
                     (14,28,9,27,2,29),(-4,31,-14,26,-20,25),(-27,25,-33,19,-35,13),
                     (-41,9,-43,3,-40,-4),(-41,-11,-35,-20,-26,-23)], '#ffcd50', INK, 3.5, True)
    path((-39,5),[(-28,19,-9,23,11,19),(25,16,32,11,39,4),(36,20,19,28,3,28),(-17,28,-29,24,-35,13),(-38,11,-39,8,-39,5)], '#efa73d', None, 0)
    path((-26,-16),[(-20,-22,-11,-23,-3,-23)], None,'#ffea90', 3)
    path((-3,-29),[(-3,-33,-1,-37,2,-38),(5,-40,9,-34,6,-33),(3,-33,3,-30,3,-29)], '#8c5b32', INK, 2)
    path((4,-30),[(11,-44,26,-45,32,-40),(26,-30,13,-26,4,-30)], '#6eaa56', INK, 2.3, True)
    for i,(u,v) in enumerate(((-31,-7),(-25,5),(-22,-12),(-16,-22),(-15,13),(-12,3),(-5,-13),(-4,20),
                               (3,-21),(7,5),(10,15),(13,-11),(18,-22),(22,-2),(26,10),(30,-10),(-31,12))):
        a,b=p(u,v)
        rr=s*(1.25 if i%3 else 1.8)
        c.oval((a-rr,b-rr,a+rr,b+rr),'#db942d')


def export():
    CHARACTER.mkdir(exist_ok=True)
    for kind,variant,filename in [('body','neutral','body'),('legs','neutral','legs'),('eyes','neutral','eyes_open'),
                                  ('mouth','closed','mouth_closed'),('mouth','small','mouth_talking_small'),
                                  ('mouth','wide','mouth_talking_wide'),('mouth','round','mouth_talking_round')]:
        layer(kind,variant).save(CHARACTER / f'{filename}.png')
    layer('eyes','neutral',(0,0),True).save(CHARACTER / 'eyes_closed.png')
    for j, side in enumerate(('left','right')):
        c = Canvas(SIZE,4)
        arm(c,(-1,1)[j],ARM_POSES['neutral'][j])
        c.im.resize((572,572),RESAMPLE.LANCZOS).save(CHARACTER / f'arm_{side}.png')
    sheet = Canvas((926,873))
    font = ImageFont.truetype(str(WORK/'LilitaOne-Regular.ttf'),48)
    for i,(expression,opening,gaze) in enumerate([('neutral','closed',(0,0)),('happy','small',(0,0)),('surprised','round',(0,3)),
                                                 ('thinking','think',(7,-5)),('laughing','wide',(0,0)),('proud','closed',(-3,0))]):
        art=sprite(expression,opening,gaze)
        art.save(CHARACTER / f'pose_{expression}.png')
        x,y=25+(i%3)*300,10+(i//3)*315
        sheet.paste(art,x,y)
        sheet.d.text(sheet.coords((x+143,y+283)),expression.title(),font=font,fill=INK,anchor='mm')
    for i,(lab,kind,variant,box,blink) in enumerate([('Eyes open','eyes','neutral',(78,100,202,170),False),
                                         ('Blink','eyes','neutral',(78,100,202,170),True),
                                         ('Closed','mouth','closed',(106,169,175,212),False),
                                         ('Small','mouth','small',(106,169,175,212),False),
                                         ('Wide','mouth','wide',(106,169,175,212),False),
                                         ('Round','mouth','round',(106,169,175,212),False)]):
        art=layer(kind,variant,(0,0),blink).crop(sheet.coords(box))
        x=83+i*152
        sheet.paste(art,x-art.width/4,718-art.height/4)
        sheet.d.text(sheet.coords((x,769)),lab,font=font,fill=INK,anchor='mm')
    sheet.d.text(sheet.coords((463,836)),'YUZU BOI',font=ImageFont.truetype(str(WORK/'LilitaOne-Regular.ttf'),69),
                 fill=TEAL,anchor='mm')
    sheet.im.save(CHARACTER / 'reference_sheet.png')


if __name__ == '__main__':
    export()

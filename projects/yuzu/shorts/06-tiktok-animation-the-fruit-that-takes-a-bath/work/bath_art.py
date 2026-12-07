from functools import lru_cache
from math import sin
from random import Random

from PIL import Image, ImageChops, ImageFont

from drawing import Canvas, CREAM, GOLD, INK, TEAL
from yuzu_art import WORK, fruit


@lru_cache(maxsize=60)
def font(size, heavy=False):
    file = 'LilitaOne-Regular.ttf' if heavy else 'Nunito.ttf'
    f = ImageFont.truetype(str(WORK/file), size*2)
    if not heavy:
        f.set_variation_by_axes([900])
    return f


def words(c, x, y, text, size, fill, heavy=False, stroke=None, width=0):
    c.d.text(c.coords((x,y)), text, fill=fill, font=font(size,heavy), anchor='mm',
             stroke_width=round(width*c.s), stroke_fill=stroke)


def wooden_line(c, x, y, length, color, width=1):
    c.path((x,y), [(x-4,y+length*.28,x+4,y+length*.70,x+1,y+length)], outline=color, width=width)


def pine(c, x,y,s, fill, snow):
    c.line(((x,y),(x,y+110*s)), '#6d8c8a', 2*s)
    for k in range(4):
        py=y+(4+k*17)*s
        side=(12+k*6)*s
        c.path((x,py),[(x-side*.3,py+9*s,x-side*.82,py+17*s,x-side,py+22*s),
                       (x-side*.45,py+26*s,x+side*.45,py+26*s,x+side,py+23*s),
                       (x+side*.77,py+17*s,x+side*.28,py+10*s,x,py)], fill)
        c.path((x,py),[(x-side*.33,py+8*s,x-side*.59,py+12*s,x-side*.74,py+17*s),
                       (x-side*.3,py+18*s,x-side*.17,py+13*s,x,py+15*s),
                       (x+side*.36,py+18*s,x+side*.60,py+17*s,x+side*.7,py+17*s),
                       (x+side*.37,py+9*s,x+side*.25,py+6*s,x,py)], snow)


@lru_cache(maxsize=4)
def window(winter):
    c=Canvas((347,245))
    c.rect((0,9,346,241),'#e5b78f',radius=21)
    c.rect((5,2,341,231),'#965c48',radius=20,outline=INK,width=3)
    c.rect((12,9,334,223),'#e8af77',radius=15,outline='#754a39',width=2)
    glass = Canvas((347,245))
    moods = ('#9dced1','#c8e9e1','#f0fcf8') if winter else ('#b6d9d1','#fce6a5','#fff4ce')
    glass.rect((22,19,324,214),moods[0],radius=8)
    if winter:
        glass.oval((253,32,285,64),'#f9f5db')
        glass.path((22,126),[(57,119,69,97,101,82),(119,72,134,56,148,65),(161,72,183,110,208,119),
                             (238,95,255,108,272,108),(296,109,315,101,324,94),(324,213),(22,213)], '#a9ccce')
        glass.path((46,120),[(74,105,97,88,110,77),(126,64,137,57,148,65),(154,68,162,81,169,89),
                             (150,85,146,84,139,89),(129,93,127,86,122,85),(110,84,104,96,90,91),
                             (74,105,70,108,46,120)], '#e3f1ee')
        glass.path((22,166),[(64,140,110,149,146,156),(208,168,262,133,324,149),(324,214),(22,214)], '#d5ebe6')
        for x,y,s in ((42,88,.95),(78,110,.77),(288,91,1.1),(313,122,.73),(106,134,.48),(264,124,.54)):
            pine(glass,x,y,s,'#679795','#e7f4f1')
        glass.path((22,190),[(77,175,125,194,163,184),(224,168,276,174,324,186),(324,213),(22,213)], '#f3f8ef')
        glass.path((118,186),[(163,185,186,183,221,181)],outline='#c1ddd8',width=2)
        glass.rect((193,142,258,183),'#ca9476',outline='#627e79',width=2)
        glass.rect((201,152,215,165),'#fae9a7',radius=1,outline='#826b5f',width=1.6)
        glass.rect((226,150,244,182),'#9c7462',radius=1,outline='#826b5f',width=1.6)
        glass.path((177,144),[(195,139,207,122,214,110),(225,114,239,119,249,120),
                              (255,130,266,141,276,145),(265,149,198,149,177,144)],'#4b7575','#547675',2)
        glass.path((181,140),[(195,133,205,123,213,108),(226,111,241,118,250,118),(258,128,266,137,275,139),
                              (271,142,250,140,243,137),(224,141,216,135,204,140),(196,143,187,141,181,140)], '#f5f8eb')
    else:
        glass.oval((224,42,269,87),'#ffe8a6')
        glass.path((22,135),[(61,125,97,99,142,113),(174,117,200,151,225,145),
                             (260,119,299,118,324,132),(324,213),(22,213)], '#9cbbad')
        glass.path((22,165),[(71,145,132,138,189,160),(221,175,274,155,324,155),(324,213),(22,213)], '#799d91')
        for x,y,s in ((37,79,1.17),(72,104,.82),(303,96,.94)):
            pine(glass,x,y,s,'#56877f','#83a199')
        glass.path((36,172),[(51,160,68,153,85,153)],outline='#a0b7a0',width=2)
        for x,y in [(97,58),(277,76),(157,50)]:
            glass.path((x-10,y),[(x-6,y-7,x,y-7,x+4,y-1),(x+9,y-6,x+14,y-5,x+17,y)],outline='#eef1cd',width=2)
    mask=Canvas((347,245))
    mask.rect((22,19,324,211),'white',radius=8)
    glass.im.putalpha(ImageChops.multiply(glass.im.getchannel('A'),mask.im.getchannel('A')))
    c.paste(glass.im)
    c.rect((22,19,324,211),None,radius=8,outline='#784f41',width=2.4)
    c.rect((167,20,175,212),'#d39c70',outline='#865747',width=1.7)
    c.rect((22,118,324,126),'#d39c70',outline='#865747',width=1.7)
    c.rect((1,209,345,229),'#f0bd85',radius=6,outline='#865747',width=2.4)
    c.line(((13,214),(330,214)),'#ffdfa9',2.2)
    return c.im


def folded_towels(c):
    c.oval((373,475,494,497),'#d5a681')
    c.rect((399,452,475,475),'#f2daaf',radius=8,outline='#a67758',width=2.3)
    c.rect((406,440,479,460),'#f9efd5',radius=7,outline='#a67758',width=2.3)
    c.rect((402,425,470,444),'#f9efd5',radius=7,outline='#a67758',width=2.3)
    for x in (422,429,436):
        c.line(((x,428),(x-1,439)),'#c1cbb4',2)
    c.line(((411,457),(462,457)),'#e1bd8e',1.8)
    c.rect((380,474,492,483),'#cb9162',radius=3,outline='#95664f',width=2.5)
    c.path((393,482),[(391,493),(397,494),(407,483)],'#b98561','#95664f',1.6)
    c.path((473,482),[(477,495),(481,494),(481,482)],'#b98561','#95664f',1.6)


@lru_cache(maxsize=5)
def room(shot):
    c=Canvas(color='#f5dfb6')
    c.rect((0,0,540,960),'#f5dfb6')
    c.oval((-138,-98,677,796),'#fae9c5')
    c.oval((-42,-99,581,694),'#fceecf')
    for x in (-3,65,126,198,269,342,418,481,538):
        c.line(((x,0),(x,487)),'#ebd3ab',1.5)
    rng=Random(37)
    for _ in range(32):
        x,y=rng.uniform(5,535),rng.uniform(0,484)
        wooden_line(c,x,y,rng.uniform(9,35),'#f0d8b2',1.1)
    c.rect((0,487,540,800),'#eac497')
    for i,x in enumerate(range(-12,544,46)):
        c.rect((x,493,x+44,800), ['#e8bf90','#ebc69a','#ecc99d'][i%3])
        c.line(((x+45,494),(x+45,780)),'#cf9d77',1.6)
        for j in range(3):
            xx=x+rng.uniform(6,38)
            yy=509+j*53+rng.uniform(0,40)
            wooden_line(c,xx,yy,rng.uniform(19,68),'#ddb087',1.25)
    c.rect((0,490,540,507),'#eec397',outline='#bd8b68',width=2)
    c.line(((0,494),(540,494)),'#ffdcaf',2)
    c.rect((0,788,540,960),'#e5b98b')
    c.line(((0,789),(540,789)),'#b98162',3)
    for y in (829,878,937):
        c.line(((0,y),(540,y)),'#cd986e',2.2)
    for x in range(-15,570,104):
        c.line(((x,790),(270+(x-270)*1.45,960)),'#d19c72',1.5)
    c.oval((35,738,505,839),'#d29a73')
    c.oval((68,754,476,828),'#c28a66')
    if shot==3:
        c.paste(window(True),98,200)
    else:
        c.paste(window(False).resize((538,380),Image.Resampling.LANCZOS),59,218 if shot!=4 else 190)
    if shot != 3:
        folded_towels(c)
    return c.im


@lru_cache(maxsize=1)
def tub_back():
    c=Canvas()
    c.oval((44,478,493,618),'#875b48',INK,4.5)
    c.oval((43,474,493,610),'#ba7950',INK,4.8)
    c.oval((56,484,480,601),'#f9cd8f',INK,3.0)
    c.oval((66,494,470,592),'#745648','#8d563f',2.2)
    c.oval((69,507,467,594),'#569895')
    c.oval((72,511,464,594),'#84c2b8')
    c.path((84,546),[(135,523,257,520,334,531),(389,535,426,546,440,558),
                     (389,580,127,589,84,546)],'#a8d8c7')
    c.path((65,516),[(123,480,329,476,454,511)],outline='#ffe2a9',width=2.3)
    return c.im


TUB_SIDE = [(50,655,56,718,71,757),(83,784,170,795,266,795),
            (363,795,449,781,465,755),(480,715,488,648,489,550),
            (481,590,376,605,268,606),(162,605,59,589,47,550)]


@lru_cache(maxsize=1)
def tub_front():
    c=Canvas()
    c.path((47,550),TUB_SIDE,'#cf8b59',INK,4.5)
    boards=Canvas()
    rng=Random(98)
    for i,x in enumerate(range(49,490,32)):
        bx=268+(x-268)*.86
        boards.path((x,559),[(x+5,685,bx-2,741,bx,800),(bx+27,800),
                             (bx+24,741,x+35,659,x+32,559)],
                    ['#df9e67','#e5a971','#cd8a58','#d89964'][i%4])
        boards.path((x,560),[(x+1,664,bx-2,729,bx,802)],outline='#ac704d',width=1.7)
        for j in range(4):
            yy=604+j*39+rng.uniform(-12,12)
            xx=x+rng.uniform(7,23)+(bx-x)*(yy-552)/235
            wooden_line(boards,xx,yy,rng.uniform(13,31),'#c5875a' if (i+j)%3 else '#f1bb80',1.35)
    mask=Canvas()
    mask.path((47,550),TUB_SIDE,'#ffffff')
    boards.im.putalpha(ImageChops.multiply(boards.im.getchannel('A'),mask.im.getchannel('A')))
    c.paste(boards.im)
    c.path((47,550),TUB_SIDE,outline=INK,width=4.3,close=True)
    for y in (622,720):
        left=51 if y==622 else 61
        right=485 if y==622 else 477
        c.path((left,y),[(99,y+28,173,y+33,266,y+34),(374,y+33,438,y+23,right,y-1),
                         (right-3,y+14),(443,y+40,357,y+49,269,y+49),(162,y+49,100,y+40,left+3,y+15)],
               '#a46850','#794c41',2.5)
        c.path((left+3,y+5),[(105,y+32,179,y+36,266,y+38),(365,y+38,439,y+28,right-3,y+5)],
               outline='#ca8761',width=2)
        for x in (88,146,390,451):
            dy=(1-abs(x-266)/220)*37
            c.oval((x-2.4,y+dy+2,x+2.4,y+dy+7),'#735044')
    c.path((43,542),[(53,565,133,583,268,583),(383,583,467,561,493,539),(492,555),
                     (479,582,380,603,268,605),(153,605,67,583,45,560),(43,542)],'#e9ae73',INK,3.8)
    c.path((45,544),[(60,564,150,584,268,584),(387,584,465,563,491,542)],outline='#ffe0a6',width=3.6)
    return c.im


@lru_cache(maxsize=1)
def end_background():
    c=Canvas(color='#f7cc64')
    c.oval((-74,48,618,771),'#ffdd80')
    c.oval((-12,109,550,755),'#ffe89d')
    c.oval((89,238,443,590),'#fff2b8')
    c.oval((101,250,431,579),None,'#fffae0',2)
    c.path((0,746),[(112,713,226,746,327,762),(412,779,473,767,540,738),(540,960),(0,960)],'#f4c35a')
    c.path((0,797),[(111,747,211,776,321,806),(411,827,488,813,540,788),(540,960),(0,960)],'#efb74e')
    c.path((0,797),[(111,747,211,776,321,806),(411,827,488,813,540,788)],outline='#fddd7d',width=2)
    for x,y,s,a in ((39,740,.70,-21),(483,766,.79,23),(490,297,.51,-22),(42,311,.4,17)):
        fruit(c,x,y,s,a)
    for x,y,s in ((108,280,11),(441,247,10),(66,439,9),(463,423,14),(78,563,10),
                  (441,549,7),(128,754,8),(417,757,8),(329,824,10),(56,846,9),(500,621,8)):
        c.star(x,y,s,'#fff9d5')
    return c.im

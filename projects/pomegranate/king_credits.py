from .king_art import *
from urllib.parse import quote
import html,re
import soundfile as sf
lib=d.parents[2]/'music'
files=['Thebes','The_Tomb','Bodrum','Pomegranate_fruit','Pomegranate_tree','Punica','Cracked','Pomegranate_crown','Pomegranate_seed','Salad','Pomegranate_juice','Pomegranate_mol']
authors=[]
sources=[]
for prefix in files:
    f=next(d.glob(prefix+'*.html'))
    body=f.read_text(encoding='utf8')
    s=html.unescape(' '.join(re.sub(r'<[^>]+>',' ',body).split()))
    author=re.split(r' Licensing| Camera location| This image| This is a featured| 16:51| Permission| Other versions',s.split('Author ',1)[1])[0].strip()
    if prefix=='The_Tomb':author=author.split(' /')[0].replace('Photo by: ','')
    if prefix=='Pomegranate_crown':author='Eitan f'
    if prefix=='Pomegranate_tree':author=author.split(' (')[0]
    if prefix=='Thebes':author=author.split(' This')[0]
    artists=author[:46]
    authors.append(artists)
    ext='.png' if prefix=='Pomegranate_seed' else '.jpg'
    href='https://commons.wikimedia.org/wiki/File:'+quote(f.stem+ext,safe='_-.,()')
    licence='https://creativecommons.org/licenses/by-sa/4.0/'
    if prefix in ['Thebes','Punica']:licence='https://creativecommons.org/licenses/by/4.0/'
    if prefix=='Pomegranate_crown':licence='Public domain (released by photographer)'
    if prefix=='Pomegranate_seed':licence='https://creativecommons.org/licenses/by-sa/3.0/'
    sources.append(f'{f.stem.replace("_"," ")}\n{artists}\n{href}\n{licence}')
print(ascii(authors))
lead='From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate'
credit=json.loads((lib/'credits.json').read_text(encoding='utf8'))['Healing.mp3']
(d/'Credits.txt').write_text(lead+'\n\nPhotography via Wikimedia Commons. Cropped, resized, panned and dissolved. Adapted photos retain their respective licenses below. No endorsement implied.\n\n'+'\n\n'.join(sources)+'\n\n'+credit+'\nTrimmed, levelled and faded under narration.\n\nMap: Natural Earth, 1:50m land, public domain, cropped and annotated. https://www.naturalearthdata.com/\nNarration: Kokoro Onyx. Vessel is an original interpretive drawing informed by Carter, vol. III, plate LXXIII A.\n',encoding='utf8')
marks=json.loads((d/'cues.json').read_text())
def mm(t):
 s=round(t)
 return f'{s//60}:{s%60:02}'
chapters=[(0,'A silver vase in the Valley of the Kings'),(5,'Pomegranates at sea'),(10,'From flower to crown'),(16,'Inside the seed'),(19,'In the kitchen'),(25,'Back to the crown')]
(d/'Chapters.txt').write_text('\n'.join(mm(marks[j][0])+' '+name for j,name in chapters))
im,g=base('FILM CREDITS    /    PHOTOGRAPHY','The Journey of the Pomegranate')
subjects=['Valley of the Kings','Burial chamber','Ship reconstruction','Fruit and cross section','Pomegranate tree','Flower','Fruit on the branch','Crown','Seeds','Salad','Juice','Molasses']
for j,(name,person) in enumerate(zip(subjects,authors)):
    x=71+580*(j//6)
    y=191+52*(j%6)
    txt(g,x,y,name,19,red,False)
    txt(g,x+220,y,person,19,ink,False)
g.line((72,514,1199,514),fill=gold,width=2)
txt(g,72,538,'Photography via Wikimedia Commons   /   Licenses and source links in Credits.txt',22,ink,False)
txt(g,72,577,'Map: Natural Earth      •      Music: “Healing” by Kevin MacLeod (CC BY 4.0)',22,ink,False)
txt(g,72,617,'Silver vase: interpretive drawing after Howard Carter, vol. III, plate LXXIII A',22,ink,False)
im.save(d/'credits.png')


import json,subprocess,re,wave,math,textwrap
from pathlib import Path
import vidgen
import numpy as np
import soundfile as sf
p=Path(__file__).resolve().parent
out=p/'output'
rows=json.loads((out/'shots.json').read_text())
shots=[]
captions=[]
rate=24000
clock=0
def stamp(t):
    ms=round(t*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def add(pic,start,end,words,line=-1):
    shots.append(dict(pic=pic,start=start,end=end,line=line))
    words=words.replace('**','')
    groups=[]
    for sentence in re.split(r'(?<=[.!?]) +',words):
        tokens=sentence.split()
        while tokens:
            length=len(' '.join(tokens))
            if length<=74:
                groups.append(' '.join(tokens))
                break
            limit=length/math.ceil(length/72)
            k=min(range(1,len(tokens)),key=lambda j:abs(len(' '.join(tokens[:j]))-limit)-(6 if tokens[j-1].endswith(',') else 0))
            groups.append(' '.join(tokens[:k]))
            tokens=tokens[k:]
    weights=[max(14,len(g)) for g in groups]
    pos=0
    for g,w in zip(groups,weights):
        a=start+(end-start)*pos/sum(weights)
        pos+=w
        b=start+(end-start)*pos/sum(weights)
        g=textwrap.fill(g,width=40,break_long_words=False)
        captions.append(f'{len(captions)+1}\n{stamp(a)} --> {stamp(b)}\n{g}\n')
with wave.open(str(out/'narration.wav'),'wb') as audio:
    audio.setparams((1,2,rate,0,'NONE','NONE'))
    for n in range(1,9):
        file=p/f'voices/part {n}.m4a'
        buf=subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-ar',str(rate),'-ac','1','-f','s16le','-'])
        audio.writeframes(buf)
        dur=len(buf)/(rate*2)
        print(n,round(clock,2),round(dur,2),flush=True)
        if n==1:
            intro=(p/'texts/script.md').read_text().split('## Part 02')[0]
            for pic,a,b,txt in zip([1,2,3,4,3],[0,6.6,10.7,15,17.5],[6.6,10.7,15,17.5,dur],re.findall(r'(.+?) \[pause',intro)):
                add(pic,a,b,txt)
        else:
            seq=[(i,r) for i,r in enumerate(rows) if r['part']==n]
            lengths=[sf.info(out/f'line{i}.wav').duration for i,r in seq]
            t=clock
            for (i,r),d in zip(seq,lengths):
                end=t+d*dur/sum(lengths)
                add(r['pic'],t,end,r['text'],i)
                t=end
        clock+=dur
(out/'timeline.json').write_text(json.dumps(shots,indent=2))
(out/'English.srt').write_text('\n'.join(captions),encoding='utf8')
print(len(shots),clock)

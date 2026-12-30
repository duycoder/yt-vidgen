import studio,vidgen,re,json,subprocess
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent
out=p/'output'
cfg=studio.voice_cfg(p)
md=p/'texts/script.md'
intro=md.read_text(encoding='utf8').split('## Part 02')[0].strip()
blocks=(p/'story.txt').read_text(encoding='utf8').split('## ')[1:]
parts=[intro]
timeline=[]
for number,block in enumerate(blocks,2):
    title,*rows=block.strip().splitlines()
    paragraphs=[]
    for line in rows:
        shot,words=line.split('|')
        pic,_,speaker=shot.partition('@')
        paragraphs.append(words+' [pause 0.55s]')
        timeline.append(dict(part=number,pic=int(pic),voice=speaker or 'am_liam',text=words))
    parts.append('## '+title+'\n\n'+'\n\n'.join(paragraphs))
md.write_text('\n\n'.join(parts)+'\n',encoding='utf8')
(out/'shots.json').write_text(json.dumps(timeline,indent=2))
for n in range(2,9):
    clips=[]
    for i,row in enumerate(timeline):
        if row['part']!=n:continue
        path=out/f'line{i}.wav'
        if not path.exists():
            voice=row['voice']
            options=dict(cfg,voice=voice,pad_start=.1,pad_end=.12)
            if voice!='am_liam':
                options.update(speed=.95,lang='en-gb' if voice.startswith('b') else 'en-us')
            wav,sr=studio.synth([(row['text'],.55)],options)
            import soundfile as sf
            sf.write(path,wav,sr)
        else:
            import soundfile as sf
            wav,sr=sf.read(path)
        clips.append(wav)
        print(n,i,len(wav)/sr,flush=True)
    studio.write_m4a(np.concatenate(clips),sr,p/f'voices/part {n}.m4a',cfg['loudness'],constant_level=True)

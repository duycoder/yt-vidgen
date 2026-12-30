import studio,json,numpy as np,soundfile as sf
from pathlib import Path
p=Path(__file__).resolve().parent
o=p/'output'
d=o/'Onyx'
d.mkdir(exist_ok=True)
cfg=dict(json.loads((p/'voice.json').read_text()),voice='am_onyx',speed=.94,sentence_pause=.34,clause_pause=.19)
(d/'voice.json').write_text(json.dumps(cfg,indent=2))
rows=json.loads((o/'shots.json').read_text())
for i,row in enumerate(rows):
 f=d/f'{i}.wav'
 if f.exists():continue
 if row['voice']=='am_liam':
  x,r=studio.synth([(row['text'],.55)],dict(cfg,pad_start=.1,pad_end=.12))
 else:x,r=sf.read(o/f'line{i}.wav')
 sf.write(f,x,r)
 print(i,round(len(x)/r,2),flush=True)

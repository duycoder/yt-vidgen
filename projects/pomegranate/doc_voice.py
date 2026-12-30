from pathlib import Path
import studio, soundfile as sf, json, numpy as np
p=Path(__file__).resolve().parent
d=p/'output/Onyx/Documentary'
d.mkdir(exist_ok=True)
cfg=json.loads((d.parent/'voice.json').read_text())
lines=['In northern Greece, archaeologists found a small clay pomegranate in the tomb of a young woman.', 'It dates to the fifth century B.C.','Traces of red paint still cling to the clay.','In ancient Greece, this fruit could represent both fertility and the world of the dead.']
for i,s in enumerate(lines):
 x,r=studio.synth([(s,.03)],dict(cfg,pad_start=.06,pad_end=.08))
 sf.write(d/f'opening{i}.wav',x,r)
 print(i,len(x)/r,flush=True)
(d/'lines.json').write_text(json.dumps(lines))

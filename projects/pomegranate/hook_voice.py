from pathlib import Path
import studio,soundfile as sf
p=Path(__file__).resolve().parent
cfg=studio.voice_cfg(p)
lines=["Someone buried a young woman with a pomegranate.","It was made of clay, and painted red.","Look inside a real one. Hundreds of seeds.","To the ancient Greeks, that meant new life.","So why put a symbol of life in a grave?"]
for i,line in enumerate(lines):
 a,r=studio.synth([(line,0.05)],dict(cfg,pad_start=.08,pad_end=.1))
 sf.write(p/f'output/hook{i}.wav',a,r)
 print(i,len(a)/r)

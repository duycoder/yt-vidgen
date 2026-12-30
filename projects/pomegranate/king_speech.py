from pathlib import Path
import studio,json,soundfile as sf,numpy as np
p=Path(__file__).parent
d=p/'King'
cfg=json.loads((p/'output/Onyx/voice.json').read_text())
for line in (d/'english.txt').read_text().strip().splitlines():
    key,words=line.split('|')
    file=d/(key+'.wav')
    if file.exists():continue
    wav,r=studio.synth([(words,.2)],dict(cfg,pad_start=.14,pad_end=.13))
    sf.write(file,wav,r,subtype='FLOAT')
    print(key,len(wav)/r,flush=True)

import concurrent.futures as cf
import json
import subprocess
from pathlib import Path
work = Path('work')
scenes = json.loads(Path('timings.json').read_text(encoding='utf-8-sig'))
def align(row):
    i,start,end = row['scene'],row['start'],row['end']
    offset = max(0, start-.14)
    sample = str(work/f'align-{i}.wav')
    subprocess.run(['ffmpeg','-v','error','-y','-nostdin','-ss',str(offset),'-i','voice.m4a','-t',str(end-offset+.18),'-ar','16000','-ac','1',sample],check=True)
    subprocess.run(['ffmpeg','-v','error','-nostdin','-i',sample,
        '-af',f'whisper=model=work/ggml-base.en-q5_1.bin:language=en:use_gpu=false:queue=12:max_len=1:format=json:destination=work/whisper-{i}.json','-f','null','NUL'],check=True)
    words = [json.loads(x) for x in (work/f'whisper-{i}.json').read_text(encoding='utf-8').splitlines() if x.strip()]
    for w in words:
        w['start'] = round(offset+w['start']/1000, 3)
        w['end'] = round(offset+w['end']/1000, 3)
    return words
with cf.ThreadPoolExecutor(max_workers=2) as pool:
    data = list(pool.map(align,scenes))
(work/'word-observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
for scene,words in zip(scenes,data):
    print(scene['scene'],' '.join(f"{w['text']}@{w['start']:.2f}" for w in words))


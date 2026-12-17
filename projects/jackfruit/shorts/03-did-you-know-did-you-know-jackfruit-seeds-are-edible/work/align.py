import json, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

model = '../01-did-you-know-did-you-know-one-fruit-becomes-two-diffe/work/ggml-base.en-q5_1.bin'
scenes = json.loads(Path('timings.json').read_text(encoding='utf-8-sig'))

def transcribe(scene):
    start = max(0, scene['start'] - .13)
    duration = scene['end'] + .22 - start
    path = Path('work') / f"whisper-{scene['scene']}.jsonl"
    filt = (f'atrim=duration={duration:.3f},whisper=model={model}:language=en:queue=15:'
            f'use_gpu=false:destination={path.as_posix()}:format=json:max_len=1')
    subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', 'voice.m4a',
                    '-af', filt, '-f', 'null', 'NUL'], check=True)
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines()]
    return [(round(row['start'] / 1000 + start, 3), row['text'].strip()) for row in rows]

with ThreadPoolExecutor(2) as pool:
    observed = list(pool.map(transcribe, scenes))
Path('work/observed-words.json').write_text(json.dumps(observed, indent=2), encoding='utf-8')
for scene, words in zip(scenes, observed):
    print(scene['scene'], words)

from pathlib import Path
import sys,subprocess,json
project=Path('../..').resolve()
sys.path[:0]=[str(project/'edit_codex/align_vendor')]
from faster_whisper import WhisperModel
import numpy as np
ff=next((project/'edit_codex/vendor/imageio_ffmpeg/binaries').glob('*.exe'))
audio=subprocess.run([str(ff),'-v','error','-i','voice.m4a','-ac','1','-ar','16000','-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout
voice=np.frombuffer(audio,dtype='<f4')
print('audio duration',len(voice)/16000,flush=True)
model=WhisperModel(str(project/'edit_codex/whisper'),device='cpu',compute_type='int8',cpu_threads=4)
segments,_=model.transcribe(voice,language='en',beam_size=4,word_timestamps=True,condition_on_previous_text=False,initial_prompt='Yuzu, yuzu zest, aromatic oils and citrus peel.')
words=[]
for segment in segments:
 print(segment.start,segment.end,segment.text,flush=True)
 words.extend([[word.word.strip(),word.start,word.end,round(word.probability,3)] for word in segment.words])
Path('work/words.json').write_text(json.dumps(words,indent=2),encoding='utf-8')

from pathlib import Path
import subprocess,sys,json
p=Path(__file__).resolve().parent
out=p/'output'
shots=json.loads((out/'timeline.json').read_text())
n=int(sys.argv[1]) if len(sys.argv)>1 else len(shots)
files=[f'opening{i:02}.mp4' if i<5 else f'dialogue{i:02}.mp4' if i in (30,31) else f'cut{i:02}.mp4' for i in range(n)]
assert all((out/file).exists() for file in files)
(out/'edit.txt').write_text(''.join(f"file '{file}'\n" for file in files))
name='Pomegranate' if n==len(shots) else 'Opening'
args=['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i','edit.txt','-i','narration.wav','-i','English.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','160k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata','title=Why the Pomegranate Meant Both Life and Death','-movflags','+faststart','-t',str(shots[n-1]['end']),name+'.mp4']
subprocess.run(args,cwd=out,check=True)

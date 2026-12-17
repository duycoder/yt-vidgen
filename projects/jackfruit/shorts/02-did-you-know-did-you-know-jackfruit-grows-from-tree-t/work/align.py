import subprocess, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
scenes=json.loads(Path("timings.json").read_text(encoding="utf-8-sig"))
def run(scene):
 i=scene["scene"]
 start,end=scene["start"],scene["end"]
 start=max(0,start-.13)
 bound=end+.2
 name=f"work/word-{i}.json"
 filt=f"whisper=model=work/ggml-base.en.bin:language=en:queue=15:use_gpu=false:destination={name}:format=json:max_len=1"
 subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-ss",f"{start:.3f}","-i","voice.m4a","-t",f"{bound-start:.3f}","-af",f"atrim=duration={bound-start:.3f},"+filt,"-f","null","NUL"],check=True)
 rows=[json.loads(line) for line in Path(name).read_text(encoding="utf-8-sig").splitlines()]
 for row in rows:
  row["start"]=round(row["start"]/1000+start,3)
  row["end"]=round(row["end"]/1000+start,3)
 return rows
with ThreadPoolExecutor(2) as pool:
 all_rows=list(pool.map(run,scenes))
Path("work/words.json").write_text(json.dumps(all_rows,indent=2),encoding="utf-8")

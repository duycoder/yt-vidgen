from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import json,subprocess
p=Path('../..')
ff=next((p/'edit_codex/vendor/imageio_ffmpeg/binaries').glob('*.exe'))
for name in ['soba_clip','chef_clip']:
 for s in [1,4,7]:
  subprocess.run([str(ff),'-v','error','-y','-ss',str(s),'-i',str(p/f'edit_codex/assets/{name}.webm'),'-frames:v','1','-vf','scale=390:-2',f'work/{name}-{s}.png'])
credits=json.loads((p/'pics/credits.json').read_text(encoding='utf-8-sig'))
items=sorted((p/'edit_codex/assets').glob('*.jpg'))+sorted((p/'edit_codex/assets').glob('*.jpeg'))+sorted(Path('work').glob('*-[147].png'))+[p/'pics'/f'{k}.jpg' for k,v in credits.items() if not v['license'].startswith('unknown')]
canvas=Image.new('RGB',(1200,((len(items)+5)//6)*142),'#10201b');d=ImageDraw.Draw(canvas)
for i,f in enumerate(items):
 try: im=ImageOps.contain(ImageOps.exif_transpose(Image.open(f)).convert('RGB'),(194,114))
 except OSError: continue
 x=i%6*200;y=i//6*142
 canvas.paste(im,(x+(200-im.width)//2,y));d.text((x+4,y+116),f.stem,fill='white')
canvas.save('work/archive-contact.jpg',quality=92)


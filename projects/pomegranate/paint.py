from pathlib import Path
import flow_images as flow,shutil,sys
sys.stdout.reconfigure(encoding='utf-8')
p=Path('projects/pomegranate').resolve()
out=p/'output'
ref=Path('C:/Users/duynn/AppData/Local/Temp/codex-clipboard-4de40eab-87a2-491d-8873-c0331cbbb5e5.png')
keys={'FLOW_MCP_DIR':str(out/'flow_runtime')}
anchor=out/'style_anchor.jpg'
from PIL import Image
def gen(prompt,refs,dest):
 f=flow.run_flow(p,prompt,refs,keys)
 im=Image.open(f).convert('RGB')
 im.save(dest,quality=96)
 print(dest,im.size,flush=True)
if not anchor.exists():
 gen('Single widescreen narrative oil painting matching only reference brushwork, Pre-Raphaelite realism, luminous skin, antique gold, deep olive shadows, ivory fabric, burgundy. Ancient Greek myth. Waist-up two shot. On left young adult Persephone with chestnut waves, ivory peplos gold brooch, lips closed, gazing down toward a single red pomegranate seed on the palm of dark bearded Hades in wine red mantle on right. Stone columns. Greek antiquity, no knights or medieval garments. No text.',[ref],anchor)
subjects=[
"hands splitting red pomegranate over a wooden table; extreme macro translucent seeds rolling on oak; small ancient red clay pomegranate with four closed sepals inside limestone sarcophagus; wide ancient Greek cemetery in northern Greece under olive trees",
"pomegranate blossoms and fruit on tree; sliced fruit with many chambers white membranes; ancient Greek potter pressing red clay into a round mold; Greek woman offering a small clay pomegranate before statue of Demeter in sanctuary",
"Persephone picking wildflowers with companions; close up white narcissus; black horses drawing chariot through crack in meadow; mature Demeter in dark blue veil holding twin torches by night",
"Demeter and torch bearing Hecate meeting at sunrise; radiant Helios pointing to horizon before Demeter; Demeter sitting alone in temple of Eleusis grieving; Greek farmer and ox plowing dry field",
"dry grain in hand of Greek farmer; empty granary with one clay jar; Hermes wearing winged sandals descending dark stairway; Persephone rising joyfully from stone seat beside Hades",
"extreme macro one ruby pomegranate aril on palm; front closeup adult Persephone looking down lips closed face centered symmetrical; Hermes driving golden chariot with Persephone up into daylight; Demeter blue veil embracing Persephone in ivory",
"closeup mature Demeter blue veil concerned face centered frontal lips closed; closeup Persephone chestnut hair ivory dress looking directly ahead centered mouth closed neutral soft light; hands mother and daughter clasped; spring meadow surrounding sanctuary of Eleusis",
"Persephone in ivory descending into shadows of ancient Greek underworld; Demeter scattering grain across a field; emerging green shoots among earth; workers in golden wheat harvest",
"ancient Greek pottery workshop red pigment and fine brush on bench; alone small round clay replica of pomegranate with four closed sepals and traces of red paint on limestone; aerial northern Greek cemetery at sunset; pomegranate tree branch above stone grave wall with distant sea"
]
for i,s in enumerate(subjects):
 dest=out/f'sheet{i}.jpg'
 if dest.exists():continue
 gen('A precise 2 by 2 storyboard grid of FOUR different equal size full bleed horizontal oil paintings, edge to edge touching at exact center, each quadrant a complete 16:9 scene. No margins, dividers, captions, lettering or frames. Match our previous Pre-Raphaelite oil painting technique and Greek characters, Persephone chestnut waves ivory gown gold laurel, Hades black beard burgundy mantle, Demeter mature blue veil. Depict only subjects listed, in reading order upper left, upper right, lower left, lower right: '+s+'.', [],dest)


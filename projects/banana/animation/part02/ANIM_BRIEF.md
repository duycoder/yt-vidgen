# Animation brief: banana · Part 2. The Fruit That Humans Had to Reinvent

Working folder: `D:/MMO/social tools/yt-vidgen/projects/banana/animation` (cd there first). The film is "The Banana Wars: How One Fruit Helped Destroy Central American Democracies".
You write the animated scenes for **Part 2 only**: the file `part02/index.html`.

## How
Use the toondoc skill: read `C:/Users/NguyenDuy/.claude/skills/toondoc/SKILL.md` and `C:/Users/NguyenDuy/.claude/skills/toondoc/references/ky-thuat.md`
first, and look at the full example `C:/Users/NguyenDuy/.claude/skills/toondoc/templates/example-banana-16x9/index.html`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: 🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm) = a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft glows, objects lit from one side, cute simple creatures, bright rounded label tags.
Read `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/SKILL.md` and its demo `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/template.html` for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, telling what the narration says. You may reuse and adapt its drawing code.
The page must still follow the toondoc page contract, because toondoc's build.py renders it: `window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, `DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep `T.captions()` style subtitles or draw your own synced to the sentence times.
Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with `tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with `<script type="importmap">{"imports":{"three":"../vendor/three/three.module.js"}}</script>` and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in `D:/MMO/social tools/claude-animation-skills/kit/node_modules/three/examples/jsm`: copy only the files you need into `../vendor/three/addons/`. Never load anything from the internet.

## Already prepared in `part02/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
| a1 | 0.57–3.99 | Wild bananas weren't the convenient snacks you know today. |
| a2 | 4.41–7.89 | Their ancestors grew in Southeast Asia and New Guinea. |
| a3 | 8.23–15.57 | Many had thick skins, relatively little edible flesh, and large, hard seeds that made eating them difficult. |
| a4 | 16.03–19.07 | But some plants carried unusual genetic changes. |
| b1 | 19.52–24.66 | Their fruits developed without fully formed seeds, producing soft flesh instead. |
| b2 | 25.04–27.72 | Early farmers recognized something valuable. |
| b3 | 28.12–31.30 | They selected plants with fewer seeds, more flesh, and better flavor. |
| b4 | 31.50–41.24 | Over generations, they cultivated different banana species and their natural hybrids, creating varieties that were easier to eat and more useful as food. |
| c1 | 41.50–44.74 | The modern banana is largely a human creation. |
| c2 | 45.02–46.10 | There's another unusual detail. |
| c3 | 46.10–51.48 | Most familiar dessert bananas are sterile or have very limited fertility. |
| c4 | 51.48–55.22 | They don't reproduce reliably through ordinary seeds. |
| c5 | 55.64–58.78 | Instead, farmers grow new plants from underground shoots. |
| d1 | 59.15–71.77 | These shoots produce plants that are genetically very similar to the parent, although occasional mutations and other variations can still occur. |
| d2 | 71.78–78.84 | The banana was becoming a crop shaped by human selection rather than ordinary reproduction. |

Total length: 80.83s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): none yet, you set the look.

## Check before you stop
1. `python -X utf8 "C:/Users/NguyenDuy/.claude/skills/toondoc/scripts/build.py" part02 --preview` with 8-12 times spread over the part,
   then Read `part02/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `part02/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.

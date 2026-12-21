# Animation brief: banana · Part 4. The Railway That Built an Empire

Working folder: `D:/MMO/social tools/yt-vidgen/projects/banana/animation` (cd there first). The film is "The Banana Wars: How One Fruit Helped Destroy Central American Democracies".
You write the animated scenes for **Part 4 only**: the file `part04/index.html`.

## How
Use the toondoc skill: read `C:/Users/NguyenDuy/.claude/skills/toondoc/SKILL.md` and `C:/Users/NguyenDuy/.claude/skills/toondoc/references/ky-thuat.md`
first, and look at the full example `C:/Users/NguyenDuy/.claude/skills/toondoc/templates/example-banana-16x9/index.html`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: 🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm) = a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft glows, objects lit from one side, cute simple creatures, bright rounded label tags.
Read `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/SKILL.md` and its demo `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/template.html` for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, telling what the narration says. You may reuse and adapt its drawing code.
The page must still follow the toondoc page contract, because toondoc's build.py renders it: `window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, `DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep `T.captions()` style subtitles or draw your own synced to the sentence times.
Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with `tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with `<script type="importmap">{"imports":{"three":"../vendor/three/three.module.js"}}</script>` and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in `D:/MMO/social tools/claude-animation-skills/kit/node_modules/three/examples/jsm`: copy only the files you need into `../vendor/three/addons/`. Never load anything from the internet.

## Already prepared in `part04/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
| a1 | 0.57–7.25 | In the late nineteenth century, Minor Keith arrived in Costa Rica with an ambitious railway project. |
| a2 | 7.27–11.73 | He wanted to connect the country's interior to its Caribbean coast. |
| a3 | 12.19–16.19 | The railway would make it easier to move people, goods, and exports. |
| a4 | 16.69–19.57 | But building it was enormously difficult. |
| b1 | 20.22–27.22 | Tropical conditions, financial problems, disease, and the demands of construction made the project expensive. |
| b2 | 27.72–33.76 | Workers faced dangerous conditions, and Keith's finances became increasingly strained. |
| b3 | 34.20–37.36 | The Costa Rican government also struggled with its debts. |
| c1 | 37.73–43.60 | Keith eventually received extensive land concessions and other benefits in exchange for his railway work. |
| c2 | 43.74–48.56 | Those concessions provided land for an unexpected business opportunity. |
| c3 | 48.56–49.95 | Bananas could be planted alongside the railway. |
| c4 | 50.55–57.60 | The trains could carry the harvest directly to Caribbean ports, connecting plantations with international markets. |
| d1 | 57.90–61.12 | The land provided the growing space. |
| d2 | 61.66–65.54 | The railway provided access to the world. |
| d3 | 65.56–74.94 | Keith had found a way to turn a struggling infrastructure project into the foundation of a major fruit business. |

Total length: 76.88s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): none yet, you set the look.

## Check before you stop
1. `python -X utf8 "C:/Users/NguyenDuy/.claude/skills/toondoc/scripts/build.py" part04 --preview` with 8-12 times spread over the part,
   then Read `part04/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `part04/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.

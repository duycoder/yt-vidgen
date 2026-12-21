# Animation brief: banana · Part 9. The Banana the World Almost Lost

Working folder: `D:/MMO/social tools/yt-vidgen/projects/banana/animation` (cd there first). The film is "The Banana Wars: How One Fruit Helped Destroy Central American Democracies".
You write the animated scenes for **Part 9 only**: the file `part09/index.html`.

## How
Use the toondoc skill: read `C:/Users/NguyenDuy/.claude/skills/toondoc/SKILL.md` and `C:/Users/NguyenDuy/.claude/skills/toondoc/references/ky-thuat.md`
first, and look at the full example `C:/Users/NguyenDuy/.claude/skills/toondoc/templates/example-banana-16x9/index.html`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: 🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm) = a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft glows, objects lit from one side, cute simple creatures, bright rounded label tags.
Read `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/SKILL.md` and its demo `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/template.html` for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, telling what the narration says. You may reuse and adapt its drawing code.
The page must still follow the toondoc page contract, because toondoc's build.py renders it: `window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, `DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep `T.captions()` style subtitles or draw your own synced to the sentence times.
Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with `tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with `<script type="importmap">{"imports":{"three":"../vendor/three/three.module.js"}}</script>` and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in `D:/MMO/social tools/claude-animation-skills/kit/node_modules/three/examples/jsm`: copy only the files you need into `../vendor/three/addons/`. Never load anything from the internet.

## Already prepared in `part09/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
| a1 | 0.59–6.07 | The same industrial system that made bananas affordable also created a biological weakness. |
| a2 | 6.07–11.51 | International exporters needed fruit that looked consistent, ripened predictably, and survived long journeys. |
| a3 | 11.51–17.77 | Over time, commercial production became heavily dependent on a small number of varieties. |
| a4 | 18.01–21.63 | Before the nineteen fifties, the star of international banana exports was Gros Michel. |
| b1 | 21.91–30.20 | It was famous for its rich flavor and became the foundation of a huge export industry. |
| b2 | 30.39–32.55 | But it had a serious weakness. |
| b3 | 33.08–42.40 | Panama disease, caused by a soil-dwelling fungus, attacked the plant through its roots and eventually killed it. |
| c1 | 42.97–49.87 | Once infected, plantation soil could remain unsuitable for growing susceptible bananas for many years. |
| c2 | 50.21–54.57 | Plantations across the American tropics suffered enormous damage. |
| c3 | 54.97–61.59 | During the nineteen fifties and sixties, the industry gradually shifted from Gros Michel to another variety. |
| d1 | 62.22–64.52 | That replacement was Cavendish. |
| d2 | 65.30–72.70 | Gros Michel disappeared from mainstream international exports, but it didn't become extinct. |
| d3 | 73.00–77.02 | It continued to exist and is still grown in some parts of the world. |
| d4 | 77.02–82.44 | Changing bananas also meant changing the entire supply chain. |
| e1 | 82.70–90.10 | Cavendish was more susceptible to bruising, so companies increasingly relied on cardboard boxes to protect the fruit. |
| e2 | 90.36–95.08 | Refrigeration, transportation systems, packaging, and artificial ripening also had to adapt to the new variety. |
| e3 | 95.46–102.12 | Cavendish wasn't the same banana, but it could be grown commercially and transported over long distances. |
| f1 | 102.53–106.06 | And the industry returned to a familiar problem. |
| f2 | 106.08–117.27 | Most commercial Cavendish plants are genetically very similar because they're propagated through shoots rather than ordinary seeds. |
| f3 | 117.58–123.31 | That means a disease capable of attacking one plant can threaten entire plantations. |
| g1 | 123.57–129.01 | Today, Tropical Race Four, or TR4, is a serious threat to Cavendish production. |
| g2 | 129.25–135.09 | It's a different form of Panama disease from the strain that devastated Gros Michel. |
| g3 | 135.13–146.17 | Cavendish accounts for just under half of global banana production, with an estimated annual production volume of around fifty million tonnes. |
| h1 | 146.64–150.26 | This doesn't mean all bananas are heading toward extinction. |
| h2 | 150.60–158.70 | More than a thousand banana varieties exist worldwide, with much greater genetic diversity than the commercial export industry suggests. |
| h3 | 158.90–162.02 | But the industry had built its success around uniformity. |
| h4 | 162.02–165.72 | Now that same uniformity makes its most familiar variety vulnerable. |

Total length: 167.72s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): none yet, you set the look.

## Check before you stop
1. `python -X utf8 "C:/Users/NguyenDuy/.claude/skills/toondoc/scripts/build.py" part09 --preview` with 8-12 times spread over the part,
   then Read `part09/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `part09/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.

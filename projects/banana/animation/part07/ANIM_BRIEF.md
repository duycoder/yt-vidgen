# Animation brief: banana · Part 7. The Land That Started an International Conflict

Working folder: `D:/MMO/social tools/yt-vidgen/projects/banana/animation` (cd there first). The film is "The Banana Wars: How One Fruit Helped Destroy Central American Democracies".
You write the animated scenes for **Part 7 only**: the file `part07/index.html`.

## How
Use the toondoc skill: read `C:/Users/NguyenDuy/.claude/skills/toondoc/SKILL.md` and `C:/Users/NguyenDuy/.claude/skills/toondoc/references/ky-thuat.md`
first, and look at the full example `C:/Users/NguyenDuy/.claude/skills/toondoc/templates/example-banana-16x9/index.html`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: 🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm) = a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft glows, objects lit from one side, cute simple creatures, bright rounded label tags.
Read `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/SKILL.md` and its demo `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/template.html` for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, telling what the narration says. You may reuse and adapt its drawing code.
The page must still follow the toondoc page contract, because toondoc's build.py renders it: `window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, `DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep `T.captions()` style subtitles or draw your own synced to the sentence times.
Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with `tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with `<script type="importmap">{"imports":{"three":"../vendor/three/three.module.js"}}</script>` and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in `D:/MMO/social tools/claude-animation-skills/kit/node_modules/three/examples/jsm`: copy only the files you need into `../vendor/three/addons/`. Never load anything from the internet.

## Already prepared in `part07/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
| a1 | 0.59–4.09 | In Guatemala, United Fruit faced a different challenge. |
| a2 | 4.47–11.01 | It owned enormous areas of agricultural land, much of which wasn't being cultivated. |
| a3 | 11.01–22.71 | In nineteen fifty-two, President Jacobo Árbenz introduced Decree Nine Hundred, an agrarian reform program designed to redistribute unused portions of large estates. |
| b1 | 23.02–26.14 | The scale of the proposed reform was remarkable. |
| b2 | 26.64–37.82 | According to historical US government estimates, if the law were fully implemented, around one thousand seven hundred and ten agricultural holdings would be affected. |
| b3 | 38.00–44.80 | Together, these properties represented more than half of Guatemala's privately held agricultural acreage. |
| c1 | 45.06–59.02 | Landowners would receive twenty-five-year bonds paying three percent interest, with compensation calculated using the land values they had declared for tax purposes. |
| c2 | 59.24–64.20 | United Fruit had previously attempted to have some of its land revalued. |
| d1 | 64.48–72.88 | But the government calculated compensation using the declared tax values rather than the much higher values the company later claimed. |
| d2 | 73.06–80.02 | The dispute over land valuation became one of the central conflicts between United Fruit and the Guatemalan government. |
| d3 | 80.16–83.42 | The company saw the reform as a serious financial threat and began fighting it. |

Total length: 85.46s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): none yet, you set the look.

## Check before you stop
1. `python -X utf8 "C:/Users/NguyenDuy/.claude/skills/toondoc/scripts/build.py" part07 --preview` with 8-12 times spread over the part,
   then Read `part07/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `part07/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.

# Animation brief: banana · Part 6. The Workers Who Paid for Cheap Bananas

Working folder: `D:/MMO/social tools/yt-vidgen/projects/banana/animation` (cd there first). The film is "The Banana Wars: How One Fruit Helped Destroy Central American Democracies".
You write the animated scenes for **Part 6 only**: the file `part06/index.html`.

## How
Use the toondoc skill: read `C:/Users/NguyenDuy/.claude/skills/toondoc/SKILL.md` and `C:/Users/NguyenDuy/.claude/skills/toondoc/references/ky-thuat.md`
first, and look at the full example `C:/Users/NguyenDuy/.claude/skills/toondoc/templates/example-banana-16x9/index.html`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: 🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm) = a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft glows, objects lit from one side, cute simple creatures, bright rounded label tags.
Read `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/SKILL.md` and its demo `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/template.html` for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, telling what the narration says. You may reuse and adapt its drawing code.
The page must still follow the toondoc page contract, because toondoc's build.py renders it: `window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, `DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep `T.captions()` style subtitles or draw your own synced to the sentence times.
Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with `tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with `<script type="importmap">{"imports":{"three":"../vendor/three/three.module.js"}}</script>` and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in `D:/MMO/social tools/claude-animation-skills/kit/node_modules/three/examples/jsm`: copy only the files you need into `../vendor/three/addons/`. Never load anything from the internet.

## Already prepared in `part06/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
| a1 | 0.59–6.47 | Behind those affordable bananas were workers whose lives depended on the plantation system. |
| a2 | 7.03–15.55 | In Colombia's Magdalena region, plantation workers faced low wages, insecure employment, and difficult living conditions. |
| a3 | 15.87–20.07 | They weren't asking for extraordinary privileges. |
| b1 | 20.41–31.59 | In nineteen twenty-eight, their demands included compensation for workplace accidents, hygienic housing, paid rest days, better hospital services, and higher wages for the lowest-paid workers. |
| b2 | 31.93–38.47 | They also wanted something particularly important: an end to payment through company credit vouchers. |
| c1 | 38.83–45.85 | Instead of receiving money they could freely spend, some workers depended on company stores and credit arrangements. |
| c2 | 46.29–51.19 | They wanted regular cash payments and direct employment contracts. |
| c3 | 51.29–56.37 | Their strike threatened the movement of bananas through the region. |
| c4 | 56.49–59.03 | The government sent soldiers into the area. |
| d1 | 59.29–62.21 | At Ciénaga, troops opened fire on a gathering of strikers. |
| d2 | 62.89–66.87 | The event became known as the Banana Massacre. |
| d3 | 66.89–68.81 | The exact death toll remains disputed. |
| d4 | 69.43–71.93 | The workers had demanded basic rights. |
| d5 | 72.33–77.89 | The response became one of the darkest chapters in the history of the banana industry. |

Total length: 79.89s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): none yet, you set the look.

## Check before you stop
1. `python -X utf8 "C:/Users/NguyenDuy/.claude/skills/toondoc/scripts/build.py" part06 --preview` with 8-12 times spread over the part,
   then Read `part06/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `part06/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.

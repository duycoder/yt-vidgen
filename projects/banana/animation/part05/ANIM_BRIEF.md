# Animation brief: banana · Part 5. The Company That Controlled the Journey

Working folder: `D:/MMO/social tools/yt-vidgen/projects/banana/animation` (cd there first). The film is "The Banana Wars: How One Fruit Helped Destroy Central American Democracies".
You write the animated scenes for **Part 5 only**: the file `part05/index.html`.

## How
Use the toondoc skill: read `C:/Users/NguyenDuy/.claude/skills/toondoc/SKILL.md` and `C:/Users/NguyenDuy/.claude/skills/toondoc/references/ky-thuat.md`
first, and look at the full example `C:/Users/NguyenDuy/.claude/skills/toondoc/templates/example-banana-16x9/index.html`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: 🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm) = a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft glows, objects lit from one side, cute simple creatures, bright rounded label tags.
Read `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/SKILL.md` and its demo `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/template.html` for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, telling what the narration says. You may reuse and adapt its drawing code.
The page must still follow the toondoc page contract, because toondoc's build.py renders it: `window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, `DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep `T.captions()` style subtitles or draw your own synced to the sentence times.
Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with `tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with `<script type="importmap">{"imports":{"three":"../vendor/three/three.module.js"}}</script>` and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in `D:/MMO/social tools/claude-animation-skills/kit/node_modules/three/examples/jsm`: copy only the files you need into `../vendor/three/addons/`. Never load anything from the internet.

## Already prepared in `part05/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
| a1 | 0.57–5.87 | In eighteen ninety-nine, the United Fruit Company was formed through the merger of major banana interests. |
| a2 | 5.95–7.95 | It wasn't simply another plantation business. |
| a3 | 8.37–15.35 | It brought together land, railways, ports, shipping operations, and distribution networks across the Caribbean and Central America. |
| b1 | 15.58–22.28 | And bananas made this integrated system especially valuable. |
| b2 | 22.42–28.54 | Commercial export bananas are generally harvested green, not ripe. |
| c1 | 29.14–33.46 | This gives companies time to transport them before they become too soft. |
| c2 | 33.78–44.26 | Through controlled transportation, refrigeration, and artificial ripening, companies could deliver a highly perishable fruit to customers thousands of miles away. |
| c3 | 44.66–46.88 | United Fruit understood this. |
| c4 | 47.28–53.24 | It could influence not only where bananas were grown, but also how they reached international markets. |
| d1 | 53.54–59.06 | The company acquired vast areas of land, operated important transport infrastructure, and helped shape local economies. |
| d2 | 59.38–65.68 | It also provided employment and infrastructure in communities where public services were limited. |
| e1 | 65.92–69.28 | But the balance of power wasn't equal. |
| e2 | 69.28–78.42 | When one company controlled so many essential connections, local farmers and governments had limited room to negotiate. |
| e3 | 78.56–79.40 | American writer O. |
| f1 | 79.72–93.40 | Henry used the expression banana republic in his nineteen-oh-one short story *The Admiral*, which was later included in his nineteen-oh-four book *Cabbages and Kings*. |
| g1 | 93.55–99.45 | The stories drew inspiration from Honduras and its dependence on foreign business interests. |
| g2 | 99.95–102.41 | The business wasn't just selling bananas. |
| g3 | 102.79–106.59 | It was controlling the route from the plantation to the customer. |

Total length: 108.54s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): none yet, you set the look.

## Check before you stop
1. `python -X utf8 "C:/Users/NguyenDuy/.claude/skills/toondoc/scripts/build.py" part05 --preview` with 8-12 times spread over the part,
   then Read `part05/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `part05/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.

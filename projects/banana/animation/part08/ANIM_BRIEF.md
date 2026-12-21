# Animation brief: banana · Part 8. The CIA Coup That Changed Guatemala

Working folder: `D:/MMO/social tools/yt-vidgen/projects/banana/animation` (cd there first). The film is "The Banana Wars: How One Fruit Helped Destroy Central American Democracies".
You write the animated scenes for **Part 8 only**: the file `part08/index.html`.

## How
Use the toondoc skill: read `C:/Users/NguyenDuy/.claude/skills/toondoc/SKILL.md` and `C:/Users/NguyenDuy/.claude/skills/toondoc/references/ky-thuat.md`
first, and look at the full example `C:/Users/NguyenDuy/.claude/skills/toondoc/templates/example-banana-16x9/index.html`.
Follow its scene rules (picture tells exactly what the words say, a new action every 2-4 s, consistent characters,
generic people instead of real portraits, no camera shake or flashes, short labels only).

STYLE: 🪐 Vector phẳng kiểu Kurzgesagt (thử nghiệm) = a Kurzgesagt-like flat vector look: deep saturated backgrounds, rounded geometric shapes, soft glows, objects lit from one side, cute simple creatures, bright rounded label tags.
Read `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/SKILL.md` and its demo `C:/Users/NguyenDuy/.claude/skills/kurzgesagt/template.html` for this look (colours, shapes, lighting, motion, captions). That skill makes 4-second 9:16 reels; here you re-create its look for the whole part at **16:9 1920x1080**, scene after scene, telling what the narration says. You may reuse and adapt its drawing code.
The page must still follow the toondoc page contract, because toondoc's build.py renders it: `window.seek(t)` draws the frame for time t as a pure function of t (no clocks, no requestAnimationFrame loops, no Math.random without a fixed seed), plus `window.READY`, `DURATION` and `SFX` as in the toondoc example. Keep loading timing.js and env.js, and keep `T.captions()` style subtitles or draw your own synced to the sentence times.
Libraries already in the working folder: `vendor/gsap.min.js` (drive a paused timeline with `tl.seek(t)` inside seek) and `vendor/three/three.module.js` (load with `<script type="importmap">{"imports":{"three":"../vendor/three/three.module.js"}}</script>` and render one frame per seek; use `preserveDrawingBuffer:true`). three.js addons are in `D:/MMO/social tools/claude-animation-skills/kit/node_modules/three/examples/jsm`: copy only the files you need into `../vendor/three/addons/`. Never load anything from the internet.

## Already prepared in `part08/` (do not change them)
`voice.wav` is the finished voice-over of this part (the channel's own narration), `timing.js` has every sentence's
start and end, `env.js` drives lip sync, `lines.json` lists the ids. **Do not run voice.py and do not run build.py
with --voice.** Time everything with `st(id)`, `en(id)`, `at(id,'word')` from these ids:

| id | seconds | sentence |
|---|---|---|
| a1 | 0.57–6.53 | United Fruit's conflict with Guatemala quickly became part of a much larger political struggle. |
| a2 | 7.03–16.65 | The company lobbied American officials, presented the land reform as a threat to its interests, and helped promote concerns about communist influence. |
| a3 | 16.97–23.15 | Washington was already deeply suspicious of Guatemala's political direction during the Cold War. |
| b1 | 23.62–28.30 | President Árbenz had allowed communists to participate in political life. |
| b2 | 28.88–35.04 | His government also supported organized labor and challenged the power of traditional landowners. |
| c1 | 35.40–40.96 | United Fruit's interests and American anti-communist policy began to overlap. |
| c2 | 41.50–50.00 | The CIA organized Operation PBSUCCESS, supporting an opposition force and a wider campaign of propaganda and psychological pressure. |
| d1 | 50.27–54.87 | On June twenty-seventh, nineteen fifty-four, Árbenz resigned. |
| d2 | 54.89–58.49 | But United Fruit alone didn't cause the coup. |
| d3 | 58.49–68.17 | The intervention involved American strategic calculations, domestic political opposition, military pressure, and corporate lobbying. |
| d4 | 68.39–71.93 | The consequences lasted far beyond the company's land dispute. |
| d5 | 71.99–74.29 | The land reform was reversed. |
| e1 | 74.65–86.99 | Guatemala entered a prolonged period of political instability and repression, helping set the stage for decades of violence and civil war. |
| f1 | 86.99–100.87 | The expression banana republic now had another powerful example behind it: a country where foreign commercial interests and outside political intervention could help shape national decisions. |

Total length: 102.07s. Scene letter changes = picture changes in the slideshow version.

## Keep the film consistent across parts
- `shared.js` (in the working folder) is loaded by every part. Put recurring characters' options, new props and new
  characters there, never inside the skill folder. Load it in index.html right after lib/props.js:
  `<script src="../shared.js"></script>`.
- `CAST.md` lists the film's recurring characters. Read it first, reuse those characters exactly, and add any new
  recurring one you create.
- Parts already animated (open them to match the look): none yet, you set the look.

## Check before you stop
1. `python -X utf8 "C:/Users/NguyenDuy/.claude/skills/toondoc/scripts/build.py" part08 --preview` with 8-12 times spread over the part,
   then Read `part08/preview/sheet.png`: no empty scene, no cut-off face, text never over a face, eyes have pupils.
2. `... --motion` at 3 times and Read `part08/preview/motion.png`: things really move.
3. Fix what you see and check again. Do NOT render the full video (vidgen renders it after you).

When done, reply with 3-6 lines: the scenes you made, the characters you added to CAST.md, anything uncertain.

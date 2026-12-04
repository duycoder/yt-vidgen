# Yuzu re-edit notes

| Goal | Edit |
| --- | --- |
| 00:25–00:32 · Cut-open fruit | Cut to real yuzu halves at 00:25. The close framing shows the large seeds, pale flesh, and thick rind. The cut returns to the original shot progression around 00:33. |
| 02:04 · Winter bath | Replaced the horizontal blur with a 15-frame cross-dissolve from 02:04.521 to 02:05.021. Both bath views and their existing camera moves carry through the dissolve. The original **Yuzu-yu** and **Winter Solstice Bath** cues remain in sync. |
| 05:57–06:04 · Fine dining | Replaced the exhibition wall with plated salmon with yuja crème fraîche. The chapter still opens on the original restaurant kitchen wide shot. The same exhibition reappeared just after that wide shot, so I replaced that angle with the project's existing sushi-chef photo as a closer view of restaurant preparation. |
| 07:20–07:26 · Yuzu alternatives | Replaced the storefront with a close-up of a retail jar and open jar of preserved yuzu peel. The original **Yuzu Alternatives** and **Juice · Frozen · Dried Peel** label styling and timing carry over. The grocery interior follows at the original point. |
| 08:39–end · Continue watching | Used the existing kitchen shot and darkened its right side beneath a small **Watch Next** cue. The layout fades up over the closing question and stays visible through the last frame. The cut ends after the full question and “Tell me in the comments,” trimming about 0.96 seconds of post-speech tail. |

I kept the optional opening, harvest and 06:45 commercial-form revisions out of this pass to preserve the surrounding cut. The plated dish and retail jar are photographs of documented yuzu uses. The alternatives photo illustrates the preserved form and the lower third lists the three options named by the narrator.

## YouTube Studio

I chose **The Strange History of the Persimmon: Fruit of the Gods** as the primary recommendation. Use **The History of Mango: Why You Only Ever Eat One Clone** if the persimmon video is unavailable for selection. [Persimmon documentary](https://www.youtube.com/watch?v=Z4ukhOiJgj4) · [Mango documentary](https://www.youtube.com/watch?v=5NJS7YjeyH4)

Add one **Video → Choose specific video** element on the revised upload, from **08:39.000** to the end. Place its thumbnail beneath **Watch Next** on the right, approximately within x = 1090–1760 and y = 345–722 on the 1920×1080 canvas. The MP4 provides the background and cue. The clickable element requires creator-side setup and preview in Studio. [YouTube end-screen instructions](https://support.google.com/youtube/answer/6388789?hl=en)

## Sources and verification

The three stock photos were added to `output/credits.txt`. They were cropped and given a small push-in. The preserved-yuzu crop retains the source photo's CC BY-SA 2.0 terms. [Yuzu halves](https://commons.wikimedia.org/wiki/File:Citrus_junos_fruits.jpg) · [Plated salmon](https://commons.wikimedia.org/wiki/File:Salmon_with_doenjang,_yuja_cr%C3%A8me_fra%C3%AEche.jpg) · [Preserved yuzu](https://commons.wikimedia.org/wiki/File:Korean_tea-Yujacha-05.jpg)

The sequence keeps the original mixed narration and music. The retained AAC packets have the same content and timestamps as the current cut through the closing trim. The revised runtime is 08:44.458, down from 08:45.421. The FFmpeg edit windows are in `output/edit_codex_v2.json`.

The exported H.264/AAC file decoded from the first frame to the end without errors. I reviewed the original and revised frame sequences at each edit and at the brief's timestamps. The contact sheets are in `improve_codex/qa_frames/`, and `improve_codex/qa_report.json` records the format, runtime, and packet comparison.

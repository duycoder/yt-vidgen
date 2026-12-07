# Yuzu thorn Short

**Master** is 52.00 s at 1080 × 1920, 30 fps, with H.264 video and the original bm_lewis AAC narration. The audio file is 51.484 s, leaving 0.516 s of picture after its end. The opener runs from frame 0 and the first voice line starts near 0.25 s. Every later scene starts on the first 30 fps frame at or after the supplied scene timestamp.

**Edit** uses 23 shots, with 22 cuts. The visual tease starts in the first frame. The macro introduces the thorns at 15.47 s and the headline pops on “thorns” near 21.47 s, inside the reveal scene beginning at 19.75 s. The peel payoff comes with the spoken “a peel” near 32.6 s. The closing question appears near 48.44 s and holds across the final match cut back to the opening fruit.

| Scene begins | Headline | Visual and motion |
|---:|---|---|
| 0.00 s | THIS CITRUS FIGHTS BACK! | Orchard fruit close-up, original startled yuzu mascot and a punch-in to hanging fruit. |
| 4.48 s | MEET THE FAMOUS YUZU | Licensed market basket photos, ending on a close crop of the bumpy skin. |
| 12.97 s | LOOK CLOSER... | Green yuzu, then two progressively closer views of the thorn illustration. |
| 19.75 s | SERIOUS THORNS. DIFFICULT HARVEST. | Gloved harvest illustration and a cut to the macro on the spoken reveal. |
| 27.42 s | THE TREASURE IS IN THE PEEL | Grater, seafood and zest detail, intercut with a close view of the peel. |
| 36.44 s | HARD TO PICK. IMPOSSIBLE TO FORGET. | Thumb on the textured peel, tighter view of zest and a return to the fruit. |
| 45.79 s | THE FULL STORY IS ON THE CHANNEL | Orchard pullback, real yuzu foliage by a pagoda, and the closing question over the loop back to the hero image. |

The cover is the 2.00 s frame before subtitles are drawn. The scene and word timings come from the supplied script and narration, with local speech alignment between the scene anchors. Generated illustrations carry the on-screen label “ILLUSTRATION”.

## Format and audio verification

FFprobe confirmed 1,560 frames, H.264, 1080 × 1920, 30 fps, yuv420p and 48 kHz mono AAC. The file decoded without errors, its MP4 index precedes the media, and the source and export match on both AAC packet and decoded PCM SHA-256.

## Rendered frame verification

Reviewed FFmpeg frame grabs at the opening, spoken thorn reveal, peel payoff and final frame. The headlines and captions fit within the safe area. The final frame still carries the closing question. The cover was reviewed at its full 1080 × 1920 size.

## YouTube Studio

**Title**

```text
Why Yuzu Trees Fight Back 🌵 #shorts
```

Paste [caption.txt](caption.txt) into the description. It includes the long-video link, hashtags and photo attribution.

**Pinned comment**

```text
Would you pick yuzu? 🧤 Yes / 🙅 Pass
▶ Full story: https://www.youtube.com/watch?v=zUbC-03zo5M
```

Set **Related video** to *The History of Yuzu: The Citrus That Conquered Fine Dining*. The project review identifies this video by ID. Confirm viewers on the channel can open the linked version before publishing.

## Render source

`work/render.py` uses Pillow and FFmpeg with the script, original recording, alignment JSON and visual assets. From the Short folder, run `python work/render.py` or use `--preview` followed by timestamps to render stills.

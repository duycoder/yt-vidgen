# Yuzu bath Short

**A 53.90 s vertical Funny Story** with original mascot animation and the supplied English bm_lewis narration. The 53.413 s source audio leaves 0.487 s of picture after the track ends. The opening is visible at frame zero. Each later scene begins on the first 30 fps frame at or after its timestamp in `timings.json`.

| Scene start | Headline | Visual beat |
|---:|---|---|
| 0.00 s | FRUIT IN THE BATHTUB?! | The mascot floats in a wooden tub alongside whole yuzu, with steam and ripples visible. |
| 4.35 s | Meet Yuzu! | Cheerful mascot by a snowy wooden building, then photos of yuzu and a zesting close-up. |
| 12.44 s | Wait... I'M THE BATH BOMB?! | A hand lowers fruit into the bath, followed by a splash cut timed to “throw.” |
| 20.74 s | It's Called YUZU-YU! | A real yuzu-bath photo leads into an illustrated snowy-window scene and a shot at the waterline. “Yuzu-yu” is spoken around 21.2 s. |
| 28.04 s | MY SKIN IS THE SECRET! | Floating fruit and a proud mascot, with “PEEL OILS” and rising lines for citrus scent. |
| 36.37 s | FRUIT SPA: FIVE STARS! | Towel, stars and a relaxed pose carry the luxury spa punchline around 40 s. |
| 41.85 s | THE FULL STORY IS ON THE CHANNEL! | The bathhouse and chef-zesting shots lead back to the tub. “Would you try a yuzu bath?” appears at about 50.5 s and stays visible to the loop. |

The edit uses 23 shots. English subtitles match the supplied script, with word highlights timed by local alignment and scene anchors. The 2.00 s cover frame contains the headline and mascot with subtitles omitted.

## Format and audio verification

FFprobe confirmed a 53.900 s MP4 with 1,617 frames, 1080 × 1920, 30 fps, H.264/yuv420p and 48 kHz mono AAC. The file decoded successfully and its MP4 index precedes the media. The original and export audio match on both AAC packet and decoded PCM SHA-256.

## Rendered frame verification

Reviewed FFmpeg grabs at 0.00, 23.80, 40.30 and 53.866 s, plus the 1080 × 1920 cover. The mascot is visible on frame zero. Headlines, dialogue subtitles and the final question are legible inside the safe area.

## Upload copy

**Title**

```text
Japan’s Bath Ritual Uses FRUIT?! 🛁 #shorts
```

Paste [caption.txt](caption.txt) for the description, hashtags and required photo credits.

**Pinned comment**

```text
Would you try a yuzu bath? 🛁 Yes / 🙅 Pass
▶ Full story: https://www.youtube.com/watch?v=zUbC-03zo5M
```

Set **Related video** to *The History of Yuzu: The Citrus That Conquered Fine Dining*. Its ID comes from the long video's project review. Check that the linked copy is available to the channel's viewers.

## Render source

`work/render.py` uses Pillow, the local alignment JSON and FFmpeg. Run it from the Short folder with `python work/render.py`. Provide `--preview` followed by timestamps for still previews.

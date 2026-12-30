# Antigravity handoff · From a King’s Tomb to Your Kitchen: The Journey of the Pomegranate

## Start here

Continue the existing film in this vidgen workspace. The creator likes the latest direction and wants a longer episode. The latest export runs 4:24.79 including 12 seconds of credits. Aim for **12 minutes** within the creator's 10–15 minute range. No long cut has been made yet. This handoff is the stopping point.

Watch [the approved opening](King/Preview-v2.mp4) and [the current master](King/From-a-Kings-Tomb-to-Your-Kitchen-v2.mp4) first. Preserve the opening through 01:15, including the narration, grade, pacing, music, map, and corrected drawing. The 75-second mark lands within the ship's plant-remains segment. Continue through the end of its sentence before adding material. Use the full master as the source for that splice. Preserve the old exports and scripts. Work in a new King/LongCut directory.

The old 10:10 Onyx film and its mythology script belong to an abandoned concept. The approved film lives in **projects/pomegranate/King**. Use English for the channel, Vietnamese for progress notes, and show production milestones in chat.

## What the creator cares about

- A relaxing factual documentary. Use the physical object, archaeological evidence, botany, and cooking. Avoid imagined motives, deity dialogue, suspense hooks and invented explanations. Give the viewer time to look.
- Onyx is the chosen US narrator. Use the exact settings in output/Onyx/voice.json, including 0.94×. The user rejected Liam as too energetic. Keep background music present throughout, roughly 12 dB under speech. The approved music is the local track credited in King/Credits.txt. Avoid ominous drones. Keep pauses natural.
- Open on real photographs. Use the same warm ivory, muted red, dark green and Georgia typography for interpretive plates. Alternate photographs, measured camera moves, 2D diagrams and maps. Real footage of hands opening fruit or stirring juice would help if available with a documented license. Label museum reconstructions, modern specimens and interpretive images accurately.
- The creator flagged flashing, mismatched pictures, fast changes, jerky zooms, secondary panels covering the subject, and clipped text. Start with one subject per shot and a continuous slow move. Use the existing 1.44-second centered dissolves where appropriate. Anchor type after camera transforms, leave subtitle space, and time each reveal to the exact spoken phrase.
- At 00:25–00:34 the original drawing had jagged slanted pointers, stray lines and diagonal scratches. The approved correction is in king_art.py, cached high-resolution silver_art(), vessel() and card(). See King/Silverwork-v2.png. Keep the horizontal leaders, dot endpoints and floral engraving in every appearance, including the comparisons and ending.

## Proposed 12-minute edit

These timings are editorial targets. Measure actual narration before locking the timeline.

| Time | Subject and images |
| --- | --- |
| 00:00–01:15 | Approved v2 opening through the first view of plant remains. Carry the sentence across the boundary. |
| 01:15–03:00 | Compare a shaped silver vessel and the remains from Uluburun. Explain how the excavation catalogue, the museum reconstruction and preserved food remains answer different questions. Use a labelled detail of the cargo, then return to the two sites on the map. |
| 03:00–05:00 | Follow a flower through fruit set. Show the difference between flower types, annotate the sepals and show why the crown remains. Use a dated sequence from one tree only if the source really documents it. |
| 05:00–07:00 | Open a fruit along its membranes. Show the chambers, a single juicy seed, the outer seed coat and the firmer interior. Use the scientific diagram and a macro photograph to explain differences in texture. |
| 07:00–08:30 | Explain harvest timing, cultivar variation and why the fruit won't continue ripening after picking. Compare verified cultivars if clearly identified. |
| 08:30–11:15 | Demonstrate scoring and separating the fruit, floating off pith, pressing juice, and gentle reduction into molasses. Give each action a clear visual result. Use an illustrated pan with a falling liquid level and a real spoonful of syrup. |
| 11:15–12:00 | Return to the flower, the fresh crown and the silver rim. Allow time for photo and music credits. |

Aim initially for about 1,450–1,600 spoken English words including the existing opening. Measure a representative Onyx section and adjust the word count. Expand the evidence and demonstrations rather than repeating images or stretching audio.

## Research and rights

Start with [Sources.md](King/Sources.md), [Credits.txt](King/Credits.txt), [current narration](King/Narration.md), [timings](King/cues.json) and [contact sheet](King/Frames.jpg). Recheck primary sources before new claims. The Oxford record is Carter object 469, a silver vessel from the annexe. The photo shows the burial chamber. The drawing is an interpretation after Carter volume III, page 130 and plate LXXIII A. The Oxford scan is for reference. Keep it out of the film. Uluburun is a separate archaeological find. The map locates two sites and does not document a direct trading route. The seeds in the photo are modern. Avoid attributing a meal to the king or a destination to those particular seeds.

Keep the original Commons file pages, authors, changes, licenses and music credit with the export. Add credits for all new assets. Verify attribution and share-alike obligations before publication. Recheck the graphic against the botanical source, including the persistent calyx and the seed coat.

## Working files and build traps

Run Python modules from the repository root. This cut uses custom Pillow/OpenCV, FFmpeg, soundfile and the existing local Kokoro workflow. Read the scripts below before running them. Several write files on import. Fork them for LongCut and point the output paths at that new directory first.

- king_art.py — image selection, cropping, illustrated vessel, map and animated science panels. Keep the original photo and land.json paths pointing to King. Fonts use the Windows Fonts folder.
- king_speech.py — reads King/english.txt in scene_key|spoken words format. Existing WAVs are skipped by filename. Give rewritten lines new keys or key the cache by text and voice settings. Keep original WAVs. Reuse the approved first lines.
- king_movie.py — constructs audio, timing, captions and frames. It writes cues and subtitles on import. Update the visual dispatch, title and focus tables for every new key. Its music function assumes one track is long enough. For a longer cut, use licensed cues and measured crossfades. Rebuild the music from the voice stems. Avoid layering a new score on top of an already scored MP4.
- king_credits.py — refresh the credits and chapters. Replace the fixed scene indices with current timings.
- king_export.py and king_polish.py — original export and targeted v2 repair. Both contain fixed timing, frame counts or ranges. Do not run them unmodified on a longer timeline. Derive the film duration, credit start and expected frame count from the actual new audio. Render the corrected silver artwork directly in the long cut.

## Before delivery

1. Check the locked first 75 seconds against Preview-v2.mp4, particularly the callouts at 00:25–00:34 and the change from the ship to seeds.
2. Scan the entire exported film, review a contact sheet of every scene, and inspect transitions for flash frames, double images, clipped labels, and incorrect photo timing. Listen to the voice/music balance at the start, middle and end if audio playback is available. Disclose any checks you could not perform.
3. Verify duration, audio sync, English caption timing, credits and full decode. Deliver a separate long master, 75-second preview, SRT, narration, chapters, sources, credits and a ZIP. Keep the approved v2 available for comparison.


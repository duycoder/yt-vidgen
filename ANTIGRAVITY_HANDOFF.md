# Durian documentary handoff for Antigravity

**[Additional editing notes for Parts 5–8](ANTIGRAVITY_PARTS_05_08.md)** cover the remaining 13 scenes, including shot timing, transitions, offline asset options and the final cut. Part 4 now has a working folder with map and asset preparation files. Check its progress before moving to Part 5.

**Resume at Part 4, A Taste of Borneo.** The user reports that credits have run out. Work offline with existing assets and local tools. Pause all paid generation, automatic retries, and Flow submissions until the user confirms a fresh budget. The last Flow quote was 10 credits for two Part 3 clips. The remaining balance is unverified.

## Open the right project

Workspace on this machine is `D:\MMO\social tools\yt-vidgen`. All paths below are relative to [Durian - Producer Cut](<projects/Durian - Producer Cut/>). This English-language YouTube food history documentary is aimed at US viewers. The separate Durian folder is an earlier project.

Use the local workspace. The producer cut is untracked, many media files are ignored, and the working tree includes app changes. A fresh git clone alone will miss the footage and edits. Preserve the user's files and existing exports. For another machine, copy the entire producer cut including voices, texts and output subfolders. Keep credentials and browser profiles private.

## Latest edits

| Part | Runtime | Watch | Rebuild from |
| --- | --- | --- | --- |
| 1 The Cupboard | 35.5 s | [Flow v3](<projects/Durian - Producer Cut/output/pilot/Durian-Part-01-Cupboard-v3.mp4>) | `output/pilot/render_v3.py` |
| 2 The First Bite | 47.0 s | [Smooth](<projects/Durian - Producer Cut/output/part-02/Durian-Part-02-Smooth.mp4>) | `output/part-02/render_smooth.py` |
| 3 Two Smells | 59.4 s | [Latest export](<projects/Durian - Producer Cut/output/part-03/Durian-Part-03-Two-Smells.mp4>) | `output/part-03/render.py` |

Parts 1–3 are individual edits totaling 2:21.9. Part 3 has been delivered for review. Parts 4–8 have narration and a plan. The combined episode is pending. The eight planned voice tracks total 453.2 seconds (7:33.2) before editorial adjustments.

- Part 1 v3 replaces awkward firefighter motion with a new Flow take. Cut before the door closes again. Keep the AI reenactment label.
- Part 2 uses short centered dissolves and hard cuts for jokes. Its shell-opening footage depends on `output/pilot/3.mp4`. The hand-lift and tasting shots use stills after Flow failures.
- Part 3 uses `output/part-02/raw8.mp4` for the onions. Inside `output/part-03`, raw11 is the lab drop and raw10 is the man breathing. The final renderer has the correct assignment. Preserve the illustration label, the two-vial reveal at 26.17 s and the separating pie and soup at 56.88 s.
- The custom Python renderers use assets in their own folders. Running one replaces its named export. Copy the renderer and give the next version a fresh filename before experimenting. Use the three MP4s above for assembly. The app's generic scene plan has broader timings and omits the custom edits.

## Editorial decisions

The user chose blind sample B, Kokoro **Puck** (`am_puck`, US English, 0.98×, story delivery). Use `voice.json` and existing `voices/part 1.m4a` through `part 8.m4a`. Preserve Puck's timing and pauses. User prefers expressive storytelling. Clipchamp takes are alternatives. Local Python 3.12, OpenCV, NumPy, Pillow, FFmpeg and ffprobe are installed.

Choose visuals for the narration. The user liked smooth transitions and specifically objected to unnatural movement. Use brief dissolves of roughly 0.25–0.42 s across changes of idea, crisp cuts for reveals and humor. Inspect hands, fruit, props and facial reactions in motion. Use archival images with source and rights information for historical subjects, and identify AI reenactments. Keep AI illustrations distinct from primary evidence. Match the narration track and exclude generated clip audio from the edit.

## Next local task

Read `texts/script.md` and `output/plan.json` alongside `voices/part 4.m4a`. Create `output/part-04/` and use `output/part-03/render.py` as the editing reference. Change the narration path, cuts, source files, end time, fade and output name. The following times come from the plan. Fine-cut to Puck's pauses.

| Seconds | Beat | Suggested visuals |
| --- | --- | --- |
| 0–13.586 | Alfred Russel Wallace | A verified period portrait, then a map of Southeast Asia |
| 13.586–23.200 | Malacca to Borneo | Trace the journey and cut to a ripe fruit on the forest floor |
| 23.200–40.720 | Dayak preservation | Salt, jars, bamboo containers and rice. Verify cultural details and image provenance |
| 40.720–54.918 | Wallace's 1869 description | Book page, almond custard, then cream cheese |
| 54.918–77.300 | Onion sauce, sherry, the falling fruit | Quicker ingredient cuts, then hold on a durian hanging overhead to lead into Part 5 |

Check `documentary/` for research before presenting quotations or historical claims. Reuse existing orchard and fruit assets where they fit. If material is missing, mark the shot in a local rough cut and list the remaining needs. Deliver one chapter at a time with a playable link.

Remaining chapters are The Catch (69.7 s), Which One First? (75.3 s), The Second Bite (46.9 s), and The Last Piece (42.1 s). Target 1920×1080 H.264 with the source AAC narration. Parts 1 and 2 use 24 fps, Part 3 uses 30 fps. Normalize frame rates during final assembly and check synchronization at chapter boundaries. Part 3 currently fades to black. Review that transition when joining Part 4.

## Local checks

From the workspace root in PowerShell, inspect the next narration and verify every new export by replacing the example path with the rendered file.

```powershell
ffprobe -v error -show_entries stream=codec_name,duration -of compact "projects/Durian - Producer Cut/voices/part 4.m4a"
ffprobe -v error -show_entries stream=codec_name,width,height,duration,r_frame_rate -of compact "path/to/export.mp4"
ffmpeg -v error -xerror -i "path/to/export.mp4" -f null -
```

Inspect a contact sheet plus the actual transitions at playback speed. Check the narration against the source using `ffmpeg -v error -i "path/to/file" -map 0:a -c copy -f hash -` on both files when using stream copy. Report any missing material or unverified claims in the handoff back to the user.

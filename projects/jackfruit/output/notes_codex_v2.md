# Jackfruit re-edit notes

| Goal | Edit |
|---|---|
| 1. Introduce the two identities sooner | Kept the vampire as the first image. The original BBQ sandwich appears next to ripe pods at 00:14.4, labelled sweet and savoury. It then fills the frame so the pulled strands are easier to see before the narrated question at about 00:23.8. The later sandwich shot still illustrates the explicit BBQ line. |
| 2. Make young jackfruit immediately recognisable | Reduced the halved ripe fruit to 2.8 seconds, from 00:08 to 00:10.8. Cut to green rind and pale cross-sections as the voice-over introduces the fruit before ripening. |
| 3. Show real latex and preparation | At about 02:47, used a close-up of real white latex on a cut jackfruit stem beside a photo of someone cutting raw jackfruit. Held this view for 6.4 seconds, then gave the cutting photo its own frame. Kept both lines of the original callout, “Jackfruit Latex” and “Oil prevents sticky sap”. The sap is visible on the stem. The photos show the cutting step and the label explains the oiling step. |
| 4. Show the right laboratory subject | On “A food researcher” at about 03:24.3, introduced a labelled, five-second comparison of ripe golden pods and pale young jackfruit. A closer view of the young flesh leads into the existing plant-tissue explanation. The comparison uses photos of the actual fruit. |
| 5. Correct the American kitchen scene | At about 04:14.2, paired a labelled can-opening demonstration with the project’s photo of canned young jackfruit and the prepared pieces. This illustrates the action and ingredient with separate sources. The live clip shows a generic can, and there is no shot of a cook draining jackfruit. Returned to the original fork-and-pan shot on the next sentence at about 04:18.6. |
| 6. Break up the Bangladesh hold | Kept the dish and its location label for the introduction. At about 05:33.9, cut to a jackfruit market in Khulna, Bangladesh, just ahead of “People eat both its ripe flesh and young green fruit”. [Market photo and location](https://commons.wikimedia.org/wiki/File:Piles_of_fresh_jackfruits_at_roadside_wholesale_market_Khulna.jpg) |
| 7. Make the final comparison clear | Started the closing comparison section with golden pods around 08:20.2. Moved the hand-held pod onto “Taste the ripe golden flesh”. Cut to a young-jackfruit curry at 08:28.5, then showed the ripe pod and curry together on “One tree. Two very different experiences.” The original closing question and its curry image follow. |

## Editorial decisions

- Used clean cuts in the opening and kept the rhythm of the documentary elsewhere. After the new opening, the giant-fruit image at approximately 00:24 provides a distinct reveal. The chapter transitions and longer holds at 01:49, 04:46 and 06:17 serve the trade history, nutrition label and ripeness demonstration. Parts 02 and 03, the remaining Kerala sequence, the regional dishes, Hanoi and farming sequences retain their original visuals.
- Kept the existing ending composition and runtime. The closing question takes priority over a dedicated end-screen tail.
- Used spoken cues from the narration-only render to locate the edits. The rounded shot times in the brief can differ by about a second from those cues. Frame boundaries, media paths and edited intervals are in [the edit list](edit_codex_v2.json).

## Rights

- The vampire image `pics/p01_s01.jpg` is an existing upload listed as `pasted.png`. Its creator and monetised YouTube usage rights are unverified. The creator still needs to confirm clearance before publication. Existing images reused in the edit retain their project credits and rights status.
- The eight newly sourced assets use CC0 1.0 or CC BY-SA 3.0/4.0. Their credits, source pages, licence links and changes are appended to [credits.txt](credits.txt). The source licence terms apply to the corresponding adapted materials.

## Export checks

- The revised and original cuts are both 8:39.621. The revised file has 15,588 consecutive video frames at 1920×1080 and 30 fps, with H.264 video and AAC audio.
- All 24,343 AAC packet payloads and presentation timestamps match. The decoded PCM hashes match, with the same start and end samples. The last coded AAC packet is reported differently by the new MP4 container, while its discard padding and effective playback duration match. The unchanged mix includes the narration, pauses and music playlist.
- FFmpeg decoded the complete file. I reviewed a one-frame-per-second visual pass from the first frame through the end and closer grabs at the edits. The 81 timestamps in the brief and the edit boundary checks are covered by 151 grabs per version. The dark intervals still present were already in the original transitions. The new opening starts directly on the vampire image.
- Hashes matched for 183 protected files, including the source cut, plan, settings, script, voices and images. The render scripts, full-size revised grabs, original references and [verification report](../improve_codex/verification/report.json) are in `improve_codex/`.

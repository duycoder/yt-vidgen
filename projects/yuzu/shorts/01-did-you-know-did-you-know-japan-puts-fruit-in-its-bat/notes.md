# Production Notes — Did You Know Japan Puts Fruit in Its Bathtubs?

## Technical Overview
- **Output video:** `short.mp4` — `1080×1920` (9:16), `30 fps`, H.264 (`libx264`, `-pix_fmt yuv420p`, `-crf 19`), AAC stereo (`48 kHz`, `192 kbps`), `-movflags +faststart`.
- **Duration:** `53.80 s` (`1614` frames) — ends `0.545 s` after `voice.m4a` (`53.255 s`).
- **Voice-over:** `voice.m4a` (`bm_lewis`) used verbatim and untouched in timing, pitch, and level (padded with silence to `53.80 s`).
- **Background music:** `D:\Vibes\MMO\YT\vidgen\music\Ambient\Heartwarming.mp3` (Kevin MacLeod, CC BY 4.0) attenuated by `-24.4 dB` (bringing its `-19.9 dB` mean volume to `-44.3 dB`, exactly `-20.0 dB` below `voice.m4a`'s `-24.3 dB` mean volume), with a `0.8 s` fade-in and a `2.0 s` fade-out ending at `53.80 s`. Mixed with `amix=normalize=0` so voice loudness is never reduced.
- **Safe zones:** All key text stays strictly inside YouTube Shorts safe margins — top 15% (`0–288 px`) and bottom 20% (`1536–1920 px`) are completely free of headlines and subtitles, and horizontal text stays within `x = 120–960 px` to avoid edge clipping and YouTube's right-hand icon column.
- **Typography & subtitles:** Headlines rendered in `SourceSansPro-Black` with dark outlines, soft drop shadows, and Yuzu Gold (`#FFD83B`) emphasis; burned-in subtitles rendered in `Rubik-Bold` over a soft dark translucent pill backdrop, aligned verbatim to `timings.json` and waveform-detected clause pauses in `voice.m4a`.

---

## Asset & Licence Audit Summary
- Checked `D:\Vibes\MMO\YT\vidgen\projects\yuzu\pics\credits.json` first:
  - **75 of 79** files are marked `"unknown (licence unknown - check before publishing)"` and were avoided for monetized-channel safety.
  - **1 file reused:** `p06_s01_2.jpg` (*Pagoda and yuzu* by DocChewbacca, **CC BY-SA 2.0**) — cropped vertically to frame the Japanese pagoda eaves and ripe golden yuzu on leafy branches, subtly color-graded to match the warm palette, and used in Scene 2 (`9.95–12.45 s`).
  - **3 other CC files skipped** because they were off-topic for this Short (`p05_s02_4.jpg` grapefruit slice, `p08_s01_2.jpg` French Wikipedia exhibition, `p04_s02_4.jpg` beef tataki with green ponzu pearls).
  - **14 custom 9:16 photorealistic images** were generated for this Short (saved in `work/imgs/`), carefully prompted for authentic botanical yuzu appearance (small round-squat yellow fruit, thick rough bumpy peel, abundant plump seeds when halved) and zero embedded text.

---

## Scene-by-Scene Breakdown (16 Fast Cuts, Did You Know Style)

| Scene | Timecode | On-Screen Headline | Visual Cuts & Motion | Subtitles & Special Beats |
|---|---|---|---|---|
| **1** | `0.00–6.70s` *(voice 0.25–6.40s)* | `FRUIT... IN YOUR BATHTUB?!` *(eyebrow: DID YOU KNOW?)* | **1A** (`0.00–3.55s`): Close-up of 7 whole bumpy yellow yuzu floating in a steaming hinoki tub (`s01a_bathtub_hook.jpg`, slow zoom-in).<br>**1B** (`3.55–6.70s`): High-angle wide view of dozens of floating yuzu + wooden bath bucket (`s01b_bathtub_wide.jpg`, gentle zoom-out). | 3 pause-synced subtitle chunks verbatim from Scene 1. |
| **2** | `6.70–15.00s` *(voice 6.70–14.70s)* | `MEET THE FRUIT: YUZU` *(eyebrow: JAPANESE CITRUS)* | **2A** (`6.70–9.95s`): Macro basket of ripe bumpy yellow yuzu at a winter market (`s02a_market_basket.jpg`).<br>**2B** (`9.95–12.45s`): **Reused CC BY-SA 2.0 photo** `pics/p06_s01_2.jpg` (yuzu on tree before a Japanese pagoda).<br>**2C** (`12.45–15.00s`): Hand scratching bumpy yellow yuzu peel with backlit golden oil mist (`s02c_scratch_peel.jpg`). | 4 pause-synced subtitle chunks verbatim from Scene 2. |
| **3** | `15.00–21.62s` *(voice 15.00–21.32s)* | `A WINTER SOLSTICE TRADITION` *(eyebrow: JAPAN • YUZU-YU)* | **3A** (`15.00–18.45s`): Snowy December traditional Japanese wooden house at twilight with glowing shoji and drifting steam (`s03a_winter_home.jpg`).<br>**3B** (`18.45–21.62s`): Hands gently placing whole yuzu from a woven tray into a steaming hinoki tub (`s03b_placing_yuzu.jpg`). | 3 pause-synced subtitle chunks verbatim from Scene 3. |
| **4** | `21.62–29.00s` *(voice 21.62–28.70s)* | `WHOLE FRUITS. HOT BATHWATER.` *(eyebrow: HOW IT WORKS)* | **4A** (`21.62–25.15s`): Eye-level water-surface close-up of whole intact yuzu floating in hot bathwater (`s04a_floating_whole.jpg`).<br>**4B** (`25.15–29.00s`): High-speed freeze-frame of a whole yuzu plunging into steaming bathwater with a crown splash (`s04b_drop_splash.jpg`, subtle impact micro-shake at `27.38s`). | 5 punchy subtitle chunks + 3 rhythmic pop-in callout pills (`NO SQUEEZING`, `NO PEELING`, `JUST DROP THEM IN!`) timed to the voice beats. |
| **5** | `29.00–36.94s` *(voice 29.00–36.64s)* | `YOUR BATH BECOMES A CITRUS SPA` *(eyebrow: AROMATIC STEAM)* | **5A** (`29.00–33.45s`): Atmospheric backlit close-up of 3 yuzu floating beneath curling golden steam (`s05a_steam_aroma.jpg`).<br>**5B** (`33.45–36.94s`): Peaceful traditional Japanese cedar onsen overlooking snowy bamboo (`s05b_peaceful_onsen.jpg`). | 4 pause-synced subtitle chunks verbatim from Scene 5. |
| **6** | `36.94–44.70s` *(voice 36.94–44.40s)* | `THE SECRET IS IN THE PEEL!` *(eyebrow: THE TWIST)* | **6A** (`36.94–41.30s`): Extreme macro of fingertips pressing bumpy yellow peel, bursting golden oil mist (`s06a_peel_macro.jpg`).<br>**6B** (`41.30–44.70s`): Close-up of fresh yellow yuzu zest fluttering off a stainless steel microplane (`s06b_grating_zest.jpg`). | 3 pause-synced subtitle chunks verbatim from Scene 6. |
| **7** | `44.70–53.80s` *(voice 44.70–52.55s)* | `THE FULL STORY IS ON THE CHANNEL` *(eyebrow: WATCH THE FULL VIDEO)* | **7A** (`44.70–46.05s`): Brief callback to the steaming yuzu bath (`s01a_bathtub_hook.jpg`), transitioning via a **horizontal golden-seam wipe** right on *"to world-famous restaurant kitchens"*.<br>**7B** (`46.05–50.30s`): Fine-dining chef grating fresh yuzu zest over seared white fish & scallops (`s07b_chef_seafood.jpg`).<br>**7C** (`50.30–53.80s`): Editorial still-life finale showing whole bumpy yuzu and a halved yuzu with authentic pale flesh & plump seeds (`s07c_hero_finale.jpg`). | 4 pause-synced subtitle chunks verbatim from Scene 7; holds cleanly to `53.80s`. |

---

## Visual QA Pass (Fixes Applied After First Render)
1. **Scene 3 eyebrow:** Changed `DECEMBER 21 • YUZU-YU` → `JAPAN • YUZU-YU` so no single solstice calendar day is hardcoded (winter solstice falls on Dec 21 or 22 depending on the year).
2. **Scene 4 pill spacing:** Shifted beat callout pills down (`y = 590 → 624 px`) for clean breathing room below `HOT BATHWATER.`.
3. **Scene 5 framing & subtitle placement:** Adjusted subtitle vertical center (`y = 1405 → 1430 px`, remaining safely above the `1536 px` bottom-20% cutoff) and raised Scene 5A's Ken Burns framing so the three floating yuzu sit cleanly above the subtitle bar.
4. **Scene 7 layout declutter:** Removed a redundant second CTA pill under `ON THE CHANNEL` so the dark moody backdrop and rising steam above the hero halved yuzu remain unobstructed.

---

## What the Creator Should Check Before Uploading
1. **Listen through on phone speakers:** Confirm the quiet `Heartwarming.mp3` background bed (`-20 dB` under voice) feels right on mobile speakers and that every subtitle beat feels natural against `bm_lewis`.
2. **Related Video link in YouTube Studio:** Attach the channel's long-form yuzu video as the Short's "Related video" link so viewers following *"The full story is on the channel"* can tap straight through.
3. **Credits in description:** Keep both attribution lines from `caption.txt` (DocChewbacca CC BY-SA 2.0 for Scene 2's pagoda-and-yuzu photo, and Kevin MacLeod CC BY 4.0 for *Heartwarming*).
4. **Cover frame selection:** Upload or select `cover.png` (or frame ~1.5s) as the Short's thumbnail in the YouTube mobile app.

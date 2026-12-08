# Production Notes — Did You Know? Japan Has a Condiment With NO Pepper! 🌶️

## Technical Overview
- **Master file:** `short.mp4` — `1080×1920` (9:16), `30 fps`, H.264 (`libx264`, `-pix_fmt yuv420p`, `-crf 19`, BT.709), AAC stereo (`48 kHz`, `192 kbps`), `-movflags +faststart`.
- **Duration:** `59.30 s` (`1,779` frames) — ends `0.48 s` after `voice.m4a` (`58.823 s`) with live motion and closing question held cleanly to the final frame.
- **File size:** `23.57 MB` (`23,569,623` bytes).
- **Voice-over:** Supplied `voice.m4a` (`bm_lewis`, `mean_volume: -23.4 dB`) preserved verbatim with zero re-timing or pitch changes (`pan=stereo|c0=c0|c1=c0` maintains exact `-23.4 dB` mean / `-1.8 dB` peak with zero `-3 dB` mono-to-stereo pan loss).
- **Background music:** `Heartwarming.mp3` (Kevin MacLeod, CC BY 4.0) attenuated by `-23.2 dB` (to `-43.4 dB` mean, exactly `-20.0 dB` below voice), with a `0.8 s` fade-in and `2.0 s` fade-out ending at `59.30 s`, mixed via `amix=inputs=2:duration=first:normalize=0`.
- **Safe zones:** All headlines, callout pills, and burned-in captions stay strictly clear of the top 15% (`0–288 px`) and bottom 20% (`1536–1920 px`) YouTube Shorts UI zones, with subtle leftward offset (`x_center = 510 px`) to clear the right-hand icon column.
- **Typography & subtitles:** Condensed bold `impact.ttf` headlines in Ivory (`#fffaf0`) and Yuzu Gold (`#ffd83b`) with dark outline & shadow; `Rubik-Bold.ttf` word-highlighted burned-in captions inside a soft translucent dark pill, verified 100% verbatim against `timings.json` and anchored to measured speech pauses in `voice.m4a`.
- **Cover image:** `cover.png` captured at `1.80 s` of Scene 1 before subtitles are drawn — showing the `DID YOU KNOW?` badge, `JAPAN'S CONDIMENT WITH NO PEPPER?!` headline, emerald yuzu kosho bowl, and shocked green yuzu mascot.

---

## Scene-by-Scene Breakdown (7 Scenes, 25 Fast Cuts)

| Scene | Timecode (Voice) | On-Screen Headline | Cuts & Visual Treatment |
|---|---|---|---|
| **1** | `0.00–6.35 s` *(0.25–6.05 s)* | `JAPAN'S CONDIMENT WITH NO PEPPER?!` *(eyebrow: DID YOU KNOW?)* | **1A** (`0.00–3.45 s`): Quick dramatic zoom (`1.02→1.18`) into handmade ceramic bowl of bright green yuzu kosho paste (`s01a_kosho_bowl.jpg`) + original shocked **green yuzu mascot** bouncing from frame 0.<br>**1B** (`3.45–6.35 s`): Cut right on the `"pepper salt..."` pause to stoneware spoon lifting coarse green paste (`s01b_kosho_spoon.jpg`). |
| **2** | `6.35–12.59 s` *(6.35–12.29 s)* | `MEET YUZU KOSHO` *(eyebrow: JAPANESE CONDIMENT)* | **2A** (`6.35–9.65 s`): Rough-skinned fresh green yuzu fruits beside a glass jar of green paste in a traditional Japanese kitchen (`s02a_yuzu_and_jar.jpg`).<br>**2B** (`9.65–12.59 s`): **Reused Public Domain real photo** (`edit_codex/assets/green.jpg`) framed in a rounded editorial card (`FRESH GREEN YUZU`) right on *"starts with a strange little citrus fruit."* |
| **3** | `12.59–22.34 s` *(12.59–22.04 s)* | `THE SECRET IS IN THE PEEL` *(eyebrow: INTENSE AROMA)* | **3A** (`12.59–15.80 s`): Cook finely grating fresh green yuzu peel over a hinoki board (`s03a_grating_peel.jpg`) + animated falling green zest flecks.<br>**3B** (`15.80–18.80 s`): Halved green yuzu showing thick bumpy rind, cream pith, abundant seeds, and scarce juice (`s03b_halved_green_yuzu.jpg`).<br>**3C** (`18.80–22.34 s`): Extreme macro of pinched green yuzu peel spraying backlit essential oil mist (`s03c_peel_aroma_mist.jpg`) + sparkling aroma particles. |
| **4** | `22.34–30.32 s` *(22.34–30.02 s)* | `3 INGREDIENTS. ONE POWERFUL FLAVOUR.` *(eyebrow: SIMPLE RECIPE)* | **4A** (`22.34–24.75 s`): Fresh heap of grated green yuzu zest (`s04a_grated_zest.jpg`).<br>**4B** (`24.75–27.75 s`): Animated **3-panel triptych** (`1 • PEEL` · `2 • CHILLI` · `3 • SALT`) right on *"combines three simple ingredients:"*.<br>**4C–4E** (`27.75–30.32 s`): Rapid 1-2-3 beat montage synced to each named ingredient — `1 • YUZU PEEL` (`s04a`), `2 • CHILLI` (`s04b_slicing_chillies.jpg`), `3 • COARSE SALT` (`s04c_sprinkling_salt.jpg`). |
| **5** | `30.32–39.07 s` *(30.32–38.77 s)* | `NO BLACK PEPPER. IT'S CHILLI!` *(eyebrow: THE TWIST)* | **5A** (`30.32–34.00 s`): Cook grinding green yuzu peel, chilli, and salt in a Japanese *suribachi* mortar (`s05a_mortar_pestle.jpg`) + animated `X NO BLACK PEPPER` callout pill at `31.60 s`.<br>**5B** (`34.00–36.95 s`): Tight push-in on slicing chillies (`s04b_slicing_chillies.jpg`) + gold reveal pulse on `IT'S CHILLI!` & `KOSHO = CHILLI!` pill at `35.40 s`.<br>**5C** (`36.95–39.07 s`): **Reused CC BY-SA 3.0 real photo** (`edit_codex/assets/kosho.jpg`, tight crop & warm grade, `REAL YUZU KOSHO`). |
| **6** | `39.07–48.16 s` *(39.07–47.86 s)* | `CITRUS + SALT + CHILLI HEAT` *(eyebrow: HOW IT'S SERVED)* | **6A1** (`39.07–41.65 s`): Sizzling charcoal-grilled *yakitori* with bright green yuzu kosho (`s06a_yakitori_kosho.jpg`).<br>**6A2** (`41.65–44.20 s`): Tight macro paste shot (`s01b_kosho_spoon.jpg`) with rhythmic flavour pills (`CITRUS` · `SALT` · `CHILLI HEAT`).<br>**6A3–6D** (`44.20–48.16 s`): Fast culinary showcase synced word-for-word — `GRILLED CHICKEN` (`s06a`), `GRILLED FISH` (`s06b_grilled_fish.jpg`), `NOODLES` (**CC0 real photo** `edit_codex/assets/yuzu_dish.jpg`), `HOT POTS` (`s06d_steaming_hotpot.jpg`). |
| **7** | `48.16–59.30 s` *(48.16–58.12 s)* | `THE PEPPER WAS NEVER THERE!` *(eyebrow: YUZU KOSHO)* | **7A1–7A2** (`48.16–52.35 s`): Cinematic close-up + punch-in of ceramic spoonful of green yuzu kosho beside cut green yuzu (`s07a_spoon_and_yuzu.jpg`).<br>**7B** (`52.35–56.00 s`): Smooth **golden-seam horizontal wipe** (`0.38 s`) into fine-dining Japanese seared white fish dish (`s07b_restaurant_dish.jpg`).<br>**7C** (`56.00–59.30 s`): Warm hero finale (`s02a_yuzu_and_jar.jpg`) with cheerful green yuzu mascot and closing engagement pill `WOULD YOU TRY YUZU KOSHO?` held with motion to `59.30 s`. |

---

## QA Pass & Verification
1. **24-frame preview pass (`work/preview.jpg`):** Caught and fixed 4 layout details before final encode:
   - Shifted Scene 4 ingredient pills (`y = 745 → 818 px`) and triptych (`y = 740 → 778 px`) down for crisp clearance below the 3-line headline.
   - Adjusted Scene 6C `NOODLES` card (`y = 748 px`) and removed duplicate bottom label so the gold `NOODLES` pill sits cleanly above the frame.
   - Tightened zoom on `kosho.jpg` (`1.04 → 1.38–1.50`) so the authentic green yuzu kosho jar fills the card richly.
   - Repositioned the finale mascot to upper-right (`x = 725, y = 705`) so all three green yuzu fruits and the glass jar remain completely unobstructed.
2. **Audio pan-law QA:** Caught a `-3.0 dB` mono-to-stereo downmix drop on the initial encode and corrected `make_audio_mix()` with `pan=stereo|c0=c0|c1=c0`, restoring `short.mp4` mean volume to `-23.4 dB` (exact match to `voice.m4a`).
3. **Final `ffprobe` & 4-frame inspection (`0.50 s`, `20.20 s`, `36.10 s`, `58.20 s`):** Confirmed `1080×1920`, `30 fps`, `h264/yuv420p`, `aac 48 kHz stereo`, `59.30 s`, sharp readable text in safe areas, accurate green yuzu anatomy, and synchronized subtitles.

---

## Creator Checklist Before Uploading
1. **Replace `[LONG VIDEO LINK]`** in `caption.txt` with the published URL of *The History of Yuzu: The Citrus That Conquered Fine Dining*.
2. **Set "Related video"** in YouTube Studio to the long yuzu video so viewers hearing *"The full story is on the channel"* can tap straight through.
3. **Keep attribution credits** in the description (Kevin MacLeod CC BY 4.0 for *Heartwarming* + Wikimedia photo credits).
4. **Post & pin the comment** right after uploading, then reply to the first few comments:
   ```
   Would you try yuzu kosho? 🌶️🍋 Yes, love it / 👀 Want to try / 😅 Too spicy
   
   ▶ Watch the full story: [LONG VIDEO LINK]
   ```
5. **Phone speaker listen:** Quick sanity check that the `-20 dB` music bed sits gently under `bm_lewis` on mobile speakers.

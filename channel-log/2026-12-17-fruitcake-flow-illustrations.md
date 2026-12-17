# 2026-12-17: Fruitcake: illustrated with Google Flow instead of searched photos

## Why
- Fruitcake is a history video: a Roman soldier's ration, medieval bakers, the sugar trade, Victorian kitchens. Nobody photographed those, so the slideshow sources (Wikimedia, Pexels…) returned nothing usable.
- We chose to **illustrate the whole video in one fixed style**, made in Google Flow (Nano Banana Pro), with a few short **moving clips** made from those same pictures (Veo, image → video).

This is a deliberate exception to the "real photos first" rule. It holds because:
- every picture is clearly an illustration, not a fake photo, and nothing shows a real, named person;
- the style is the same in every shot, so it reads as an art choice, not "AI slop" (see the [sea buckthorn review](2026-12-02-sea-buckthorn-review.md)).

**Say it in the description:** "Illustrations made with AI (Google Flow) for this video."

## Style
- One **style anchor** image (`projects/fruitcake/output/style_anchor.jpg`) is attached as a reference to every picture: a vintage 1960s gouache poster look, with ink outlines, a cream, ochre and burnt-sienna palette, and paper texture.
- The style line is in `prompts.json → style` and is added to every prompt.
- **No text inside pictures:** the AI misspells words. Labels are drawn by the app (`callouts`).

## Keeping scenes consistent
- Each era has one fixed description, used word for word in every prompt for that era:
  - Roman legionary
  - Roman army cook
  - medieval baker and his kitchen
  - Victorian cook and her kitchen
  - modern woman and her kitchen
- The first good picture of each era (`output/era_*.jpg`) becomes a second reference for that era's later shots, so faces and costumes stay the same.
- Long narration is split into several shots, one per idea, timed to the voice (the 🧩 Chia ý format: `shots`, `shot_times`, `shot_text`).

## Moving clips
- The renderer now accepts a clip for any shot: put `pics/<shot>.mp4` next to `pics/<shot>.jpg`. The clip fills the frame. When the shot is longer than the clip, it plays up to 1.3× slower and then holds its last frame. With no clip, the shot renders exactly as before.
- Use them only for key moments (the hook, the start of a part, the ending), made from the shot's own picture so the style matches.

## Tooling changes
- **vidgen:** `vidgen.py` gained clip support (`find_clip`, `clip_filter`), and that is all. The app and the other projects are unchanged.
- **google-flow-browser-mcp:** Flow changed its interface in Dec 2026, so the tool was updated:
  - The ratio is now a dropdown.
  - The agent switch and side panel changed.
  - Media links are now `/asb/<token>`.
  - "New project" moved to the Projects tab.
  - A changelog dialog appears on project pages.
  - `flowHome` was resolved against the wrong folder.
- **Flow account setting:** "Sử dụng Tác nhân Flow mới" (use the new Flow agent) is **off**, because the tool drives the classic composer.

## Still open
- Watch the whole video for wrong-era details, extra fingers and stray text before upload.
- Decide whether every history video should use illustrations, or only those with no real photos.

## Result (2026-12-17)

- Rendered `projects/fruitcake/output/video.mp4`: 8:46, 1080p, 79 Flow illustrations + 10 Veo clips (5 credits each), music Heartwarming → Gymnopedie No 1 → Lasting Hope → Air on the G String.
- Flow download bug found and fixed in google-flow-browser-mcp: the `/asb/` image token is re-signed when the grid re-renders, so old tiles looked "new" and a job could save the previous job's (or an old) picture. Tiles are now keyed by `data-media-id` (images and videos). Always check a contact sheet after a batch: a shot that finished in ~14 s was a wrong download.
- Still held long (render warning): p10_s03_3 13 s at the ending question, a few 10 s holds; two of them are moving clips.

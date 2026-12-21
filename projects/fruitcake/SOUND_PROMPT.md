You are the sound designer for a YouTube history documentary. Work on your own until everything below is done.

PROJECT FOLDER: D:/MMO/social tools/yt-vidgen/projects/fruitcake  (cd there first; all paths below are relative to it)
Full background and rules: SOUND_BRIEF.md in that folder (read it first; it has every scene's narration and timing).

GOAL
Add background music per chapter and medium-density sound effects (about 3 per part) to "Fruitcake: The 2,000-Year
Journey". The narration must always stay clearly on top. Result: output/sound.json, checked and built with the tool.

==================================================================================================
STEP 1 - MUSIC (only tracks from the channel library: D:/MMO/social tools/yt-vidgen/music)
Use exactly this plan (change a track only if the file is missing, and say why):
  "opening"  (main title + part 1, the man fighting a rock-hard cake)  -> "Classical/Satie - Gnossienne No 1.mp3"   db -19
  chapter 1  The Roman Roots (parts 2-3)                               -> "Ambient/Long Note Two.mp3"               db -18
  chapter 2  Sugar and Status (parts 4-7, medieval trade, sugar)       -> "Classical/Bach - Cello Suite No 1 Prelude.mp3" db -20
  chapter 3  A Christmas Staple (parts 8-9, ships, Victorian Christmas)-> "Classical/Bach - Air on the G String.mp3" db -19
  chapter 4  A Cake Built to Last (parts 10-11, science, brandy)       -> "Classical/Satie - Gymnopedie No 1.mp3"   db -19
  chapter 5  More Than a Punchline (parts 12-15, joke, world, ending)  -> "Ambient/Lasting Hope.mp3"                db -18

==================================================================================================
STEP 2 - GET THE SOUND FILES into sounds/ (48 kHz WAV, silence trimmed; ambient 10-30 s, spot under 4 s)
Search in this order for each sound:
  a) Openverse audio API (no key):
     https://api.openverse.org/v1/audio/?q=<words>&license=cc0,by&page_size=20
  b) Wikimedia Commons audio (CC0 / public domain / CC BY only).
  c) If nothing fits after 2-3 searches: synthesize it with Python + numpy + soundfile. Example generator to learn
     from (read it, don't import it): D:/MMO/social tools/yt-vidgen/data/mango-upgrade/sfx_engine.py
Licence rule: ONLY CC0, public domain or CC BY. Never NC or ND. For each downloaded file add a line to "credits":
  "<title>" by <creator>, <licence>, <landing page URL>
No modern sounds in historic scenes (no cars, phones, electric hum). No music stings, laughter, voices or singing.

Files to make (names are fixed so the plan below works):
  sounds/knife_dense_cake.wav   spot     knife pressing into a dense cake / crumbly cut
  sounds/knife_scrape_plate.wav spot     knife scraping, cake set down on a plate
  sounds/hearth_fire.wav        ambient  wood fire crackling in an old kitchen
  sounds/roman_road.wav         ambient  footsteps on a gravel road, light wind, distant cart
  sounds/clay_pots_table.wav    spot     clay bowls / pottery set on a wooden table
  sounds/harbour.wav            ambient  old harbour: water lapping, gulls, wooden ship creaks, distant voices murmur
  sounds/coins.wav              spot     a few coins dropped on a table
  sounds/market_murmur.wav      ambient  busy market crowd, far away, no clear words
  sounds/sugar_pour.wav         spot     sugar or grains poured into a bowl
  sounds/syrup_simmer.wav       ambient  pot simmering / bubbling syrup
  sounds/orchard_dawn.wav       ambient  birds at dawn, light breeze in trees
  sounds/ship_sea.wav           ambient  open sea waves, rigging and creaking hull
  sounds/clock_room.wav         ambient  quiet room with a slow ticking clock, faint fire
  sounds/cupboard_open.wav      spot     old wooden cupboard door opening
  sounds/cloth_unwrap.wav       spot     cloth unwrapped / paper rustle
  sounds/liquid_pour.wav        spot     a little liquid (brandy) poured
  sounds/gift_paper.wav         spot     gift wrap paper torn and a box opened
  sounds/kitchen_spice.wav      ambient  warm home kitchen: soft clatter, simmering, no voices
  sounds/bells_far.wav          ambient  church bells far away, winter town
  sounds/soft_whoosh.wav        spot     soft airy whoosh / low swell (for every title card)

==================================================================================================
STEP 3 - PLACE THE EFFECTS (times = seconds inside each part; scene times are in SOUND_BRIEF.md)
Use this plan. Fine-tune "at" to the exact word (word time ~ scene start + word position / words x scene length).
  cards: sounds/soft_whoosh.wav  db -18
  Part 1  (man and the hard cake; farmhouse kitchen)
    spot    knife_dense_cake     at 1.2              db -12   "cuts into a Christmas fruitcake"
    spot    knife_scrape_plate   at 4.5              db -14   "He pushes harder"
    ambient hearth_fire          at 14.6  dur 20     db -24   18th-century farmhouse kitchen
  Part 2  (Roman journey)
    ambient roman_road           at 0.5   dur 20     db -22   journey across the Roman Empire
    spot    clay_pots_table      at 24.5             db -15   food called satura
  Part 3  (Roman household, celebration)
    ambient hearth_fire          at 0.5   dur 17     db -25   Roman household prepares food
    spot    clay_pots_table      at 3.5              db -14   "On the table are raisins, nuts, honey"
  Part 4  (medieval port, wealth)
    ambient harbour              at 0.3   dur 13     db -21   merchant unloads goods at a port
    ambient market_murmur        at 14.0  dur 12     db -26   expensive spices, rich households
    spot    coins                at 31.0             db -13   "showed status" / table of expensive fruit
  Part 5  (sugar, candied peel)
    spot    sugar_pour           at 10.5             db -14   "something increasingly valuable: sugar"
    ambient syrup_simmer         at 30.0  dur 12     db -24   fruit preserved in thick syrup
    (no effect under 14.5-29.6: enslaved labour is mentioned there; keep it respectful, music only)
  Part 6  (English Christmas pottage)
    ambient hearth_fire          at 0.5   dur 17     db -24   thick mixture slowly cooks on the stove
    spot    clay_pots_table      at 19.0             db -16   flour, eggs, butter, sugar
  Part 7  (citrus orchard, candied peel)
    ambient orchard_dawn         at 0.3   dur 13     db -22   farmer walks through an orchard at dawn
    ambient syrup_simmer         at 15.0  dur 12     db -24   peel boiled and cooked in syrup
  Part 8  (ship crosses the Atlantic)
    ambient ship_sea             at 0.3   dur 16     db -21   merchant ship reaches an American port
    ambient harbour              at 29.8  dur 13     db -26   local kitchens, trade routes
  Part 9  (Victorian Christmas)
    ambient bells_far            at 0.3   dur 12     db -25   family gets ready for Christmas
    ambient clock_room           at 12.5  dur 13     db -26   Victorian family life
  Part 10 (cake resting for weeks; science)
    spot    cupboard_open        at 1.5              db -13   "A baker opens a cupboard"
    spot    cloth_unwrap         at 3.5              db -15   cake wrapped in cloth
    ambient clock_room           at 4.5   dur 10     db -26   it's been resting for weeks
  Part 11 (feeding the cake with brandy)
    spot    cloth_unwrap         at 2.0              db -14   "a baker unwraps a Christmas fruitcake"
    spot    liquid_pour          at 4.5              db -12   "She pours a little brandy"
    ambient kitchen_spice        at 15.5  dur 13     db -25   flavour develops
  Part 12 (unwanted gift joke)
    spot    gift_paper           at 2.5              db -12   "Someone unwraps a heavy box"
    ambient clock_room           at 32.5  dur 14     db -27   lasted rather than tasted
  Part 13 (Caribbean, Germany, Italy)
    ambient kitchen_spice        at 0.3   dur 16     db -24   Caribbean kitchen, rum-soaked fruit
    ambient bells_far            at 17.2  dur 11     db -25   "Now travel to Germany" (stollen)
    ambient market_murmur        at 28.6  dur 13     db -27   Italy, panforte
  Part 14 (choosing a good fruitcake)
    spot    clay_pots_table      at 1.5              db -16   three fruitcakes placed on a wooden counter
    spot    knife_dense_cake     at 23.5             db -13   "When you cut it"
  Part 15 (ending, back to the man and the cake)
    spot    knife_dense_cake     at 3.0              db -13   "The knife barely moved"
    ambient hearth_fire          at 34.5  dur 12     db -25   cut a thin slice, let it warm

==================================================================================================
STEP 4 - WRITE output/sound.json in exactly this shape
{
  "music": [{"chapter": "opening", "track": "Classical/Satie - Gnossienne No 1.mp3", "db": -19},
            {"chapter": 1, "track": "Ambient/Long Note Two.mp3", "db": -18}, ...],
  "cards": {"file": "sounds/soft_whoosh.wav", "db": -18},
  "sfx": [{"part": 1, "at": 1.2, "file": "sounds/knife_dense_cake.wav", "kind": "spot", "db": -12,
           "why": "cuts into a Christmas fruitcake"},
          {"part": 1, "at": 14.6, "file": "sounds/hearth_fire.wav", "kind": "ambient", "dur": 20, "db": -24,
           "why": "farmhouse kitchen"}, ...],
  "credits": ["\"Harbour ambience\" by Someone, CC0, https://..."]
}

==================================================================================================
STEP 5 - CHECK, BUILD, LISTEN (use exactly this Python)
  PY="C:/Python312/python.exe"   (or the python that has numpy + soundfile)
  $PY "D:/MMO/social tools/yt-vidgen/sound.py" check   "D:/MMO/social tools/yt-vidgen/projects/fruitcake"
  $PY "D:/MMO/social tools/yt-vidgen/sound.py" build   "D:/MMO/social tools/yt-vidgen/projects/fruitcake"
  $PY "D:/MMO/social tools/yt-vidgen/sound.py" preview "D:/MMO/social tools/yt-vidgen/projects/fruitcake" 1
  (also preview parts 4, 8 and 11)
Each preview prints the voice loudness and the mix loudness in LUFS and the difference. The mix must be at most
+2 dB louder than the voice alone;
if it is louder, lower the loudest effect's db by 3 and preview again. Fix every error "check" reports.

DO NOT change or delete anything in texts/, voices/, pics/, prompts.json, output/plan.json, output/chapters.json
or the music library. Only add files in sounds/, output/sound.json, output/sound_notes.md.

REPLY with: the music per chapter, the list of sound files (downloaded with licence, or synthesized), number of
effects per part, the preview levels, and anything uncertain.

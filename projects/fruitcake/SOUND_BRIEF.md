# Sound brief: fruitcake

**Project folder:** `D:/MMO/social tools/yt-vidgen/projects/fruitcake`. Work inside it; every relative path in this brief is relative to it (`cd` there first if
your session started somewhere else). Work on your own: nobody can answer questions. When unsure, choose the quieter,
simpler option and write it in `output/sound_notes.md`.

## Your task
Give this documentary ("Fruitcake: The 2,000-Year Journey from Roman Soldiers to Christmas Tables") its sound: **background music for each story chapter** and **sound effects for
the scenes**, so it feels like a real history documentary. The narration stays the star: nothing may cover the voice.

## 1. Music: one track per chapter
- Pick from the channel's music library only (below; the files are licensed and credited). One track for the
  `opening` (the main title card + the hook) and one for every chapter. The track changes with a soft 3s crossfade
  when the chapter's title card appears; it loops if the chapter is longer.
- Match the chapter's mood and era: ancient/medieval chapters → calm, older-sounding pieces; festive chapters →
  warm; a mystery or turning point → more tension. Neighbouring chapters should not use the same track; a track may
  come back later (e.g. the ending echoes the opening).
- `db` (optional, default -18): music level under the voice, -30 to -10. The
  music is also pushed down automatically while the narrator speaks.

| Track (`track` value) | Length | Credit |
|---|---|---|
| `Ambient/Dreamy Flashback.mp3` | 2.1 min | "Dreamy Flashback" Kevin MacLeod (incompetech.com) |
| `Ambient/Healing.mp3` | 8.7 min | "Healing" Kevin MacLeod (incompetech.com) |
| `Ambient/Heartwarming.mp3` | 1.2 min | "Heartwarming" Kevin MacLeod (incompetech.com) |
| `Ambient/Lasting Hope.mp3` | 2.4 min | "Lasting Hope" Kevin MacLeod (incompetech.com) |
| `Ambient/Long Note Four.mp3` | 10.0 min | "Long Note Four" Kevin MacLeod (incompetech.com) |
| `Ambient/Long Note Two.mp3` | 7.7 min | "Long Note Two" Kevin MacLeod (incompetech.com) |
| `Classical/Bach - Air on the G String.mp3` | 4.3 min |  |
| `Classical/Bach - Cello Suite No 1 Prelude.mp3` | 2.5 min |  |
| `Classical/Chopin - Nocturne in C-sharp minor.mp3` | 4.2 min | "Chopin - Nocturne in C-sharp minor" via Wikimedia Commons |
| `Classical/Debussy - Clair de Lune.mp3` | 5.1 min |  |
| `Classical/Grieg - Morning Mood.mp3` | 3.8 min |  |
| `Classical/Grieg - The Death of Aase.mp3` | 4.6 min |  |
| `Classical/Satie - Gnossienne No 1.mp3` | 3.6 min |  |
| `Classical/Satie - Gymnopedie No 1.mp3` | 3.1 min |  |

## 2. Sound effects: medium density
About **3 effects per part** (2-5; the tool refuses more than 6). Not every scene: choose the moments where a
sound makes the picture feel real. Two kinds:
- `ambient`: a quiet bed under a whole scene or most of it (sea and creaking ship, busy market, crackling kitchen
  fire, wind, rain, church bells far away, a crowd at a feast). 6-20s, `dur` required, fades in and out by itself,
  `db` -32 to -12 (default -20).
- `spot`: one short sound on an action the narration or the picture shows (a knife cutting the cake, a door, coins,
  a pot lid, a horse, a cork, a page turning, a bell). Place `at` on the word or just after it; keep it under 3s;
  `db` -26 to -4 (default -12).
- `cards` (optional): one soft whoosh or low swell played on every title card, `db` -28 to -8.
- No cartoon sounds, no laughter, no music stings, nothing that sounds like speech or singing. Real-world sounds
  that fit the era (no cars or phones in Roman scenes).
- `at` is seconds inside the part (the "Seconds" column below is where each scene sits in its part).

## 3. Where the sound files come from (in this order)
1. **Real recordings with a free licence**, downloaded into `sounds/` (make the folder):
   - Openverse audio API, no key: `https://api.openverse.org/v1/audio/?q=ocean%20waves&license=cc0,by&page_size=20`
     (results have `url`, `title`, `creator`, `license`, `foreign_landing_url`).
   - Wikimedia Commons audio (`https://commons.wikimedia.org/w/api.php`, search in File: namespace, CC0 / public
     domain / CC BY only).
   Only **CC0, public domain or CC BY**: never NC (non-commercial) or ND. Listen to nothing you can't check: read the
   title and tags, and check the length. Convert to 48 kHz WAV with ffmpeg, cut silence and anything that doesn't fit,
   keep files short (ambient ≤ 30s, spot ≤ 5s). Name files by what they are (`sounds/ship_creak_waves.wav`).
   For every downloaded file add one line to `credits`: `"<title>" by <creator>, <licence>, <landing page URL>`.
2. **Made in code** when nothing fitting is found: synthesize it with Python + numpy (soundfile is installed), for
   example noise beds (wind, sea, fire, market murmur), whooshes, soft taps. A working example of such a generator:
   `D:/MMO/social tools/yt-vidgen/data/mango-upgrade/sfx_engine.py` (read it, copy what helps; don't import it).
   Made sounds need no credit.

## The story
| chapter | Title | Parts |
|---|---|---|
| opening | Fruitcake (main title card + the hook) | 1 |
| 1 | The Roman Roots | 2–3 |
| 2 | Sugar and Status | 4–7 |
| 3 | A Christmas Staple | 8–9 |
| 4 | A Cake Built to Last | 10–11 |
| 5 | More Than a Punchline | 12–15 |

### Part 1: The Cake That Refused to Die (50.8s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p01_s01 | 0.0–14.4 | A man cuts into a Christmas fruitcake. The knife barely moves. He pushes harder, takes a bite, and discovers something unexpected. The cake is dry, heavy, and strangely bitter. Honestly, it's not a promising start. | Extreme close-up of the hands and dark green knitted sleeves of an unnamed middle-aged English man, approximately 45 years old, with short d |
| p01_s02 | 14.4–35.7 | But here's the strange part. Somewhere in history, people deliberately made cakes like this. They packed them with dried fruit, soaked them in alcohol, and sometimes stored them for months. Some families even passed them down as Christmas gifts. So why would anyone make a cake that lasts longer than the holiday itself? | Wide interior shot of a modest English farmhouse kitchen during the eighteenth century. An unnamed English woman, approximately 40 years old |
| p01_s03 | 35.7–50.8 | The answer begins nearly two thousand years ago. Long before Christmas fruitcake existed, people were already combining grains, honey, nuts, and preserved fruit into filling foods. And the results were stranger than you might expect. | Wide establishing shot of an ancient Roman military settlement in the Mediterranean world during the first century AD. An unnamed Roman male |
### Part 2: What Romans Actually Ate on Long Journeys (55.8s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p02_s01 | 0.0–23.4 | Imagine preparing food for a journey across the Roman Empire. Fresh fruit won't last forever. Bread can go stale. And you can't carry an entire kitchen with you. Roman soldiers and travelers needed practical food. They relied on things like grain, bread, dried fruit, nuts, and other preserved supplies. These ingredients were easier to transport than fresh produce. | A Roman traveler preparing for a long journey across the Roman Empire, an unnamed adult Roman man, approximately 35 years old, with short da |
| p02_s02 | 23.4–44.2 | Roman writers also described a food called satura. It was a mixture of different ingredients, sometimes including grains, honey, and other foods. The word itself suggested something mixed or varied. But there's an important distinction. We don't have good evidence that Roman soldiers regularly carried satura as a standard military ration. | Close-up historical food reconstruction of an ancient Roman mixed preparation called satura, showing grains, nuts, dried fruit and small amo |
| p02_s03 | 44.2–55.8 | Still, Roman food traditions reveal something important: preserved ingredients were already part of everyday survival. And one combination would eventually inspire something much sweeter. | Medium shot inside a modest first-century Roman household kitchen. An unnamed Roman household cook, approximately 40 years old, with dark cu |
### Part 3: The Recipe Behind the Roman Legend (60.1s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p03_s01 | 0.0–18.7 | A Roman household prepares food for a celebration. On the table are raisins, nuts, honey, and grains. These aren't luxury decorations. They're ingredients people already knew how to store. Dried grapes were especially useful. Remove much of their water, and they become smaller, sweeter, and easier to carry. | Wide establishing shot of an ancient Roman household preparing a festive meal in the first century AD, inside a modest Roman domestic kitche |
| p03_s02 | 18.7–33.6 | Nuts added fat and texture. Honey brought sweetness and helped bind ingredients together. Some ancient Roman recipes included pomegranate seeds and pine nuts. The result was dense, sweet, and filling. | Medium close-up inside an ancient Roman kitchen in first-century Pompeii. The same Roman housewife, a woman about 35 years old with dark bro |
| p03_s03 | 33.6–47.8 | But was this really the ancestor of modern fruitcake? Not necessarily. Historians can't prove a direct connection between one Roman recipe and today's Christmas cake. Food traditions rarely follow such a neat family tree. | Medium shot of a rustic ancient Roman honey-and-fruit preparation on a terracotta plate in the foreground, with an ornate but authentic Vict |
| p03_s04 | 47.8–60.1 | What we can say is that Romans already understood something important: preserved fruit could transform ordinary ingredients into something special. And Europe would take that idea in new directions. | Wide shot of the same ancient Roman household kitchen in first-century Pompeii. The same Roman housewife, a woman about 35 years old with da |
### Part 4: When Dried Fruit Became a Luxury (54.0s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p04_s01 | 0.0–13.6 | A medieval merchant unloads his goods at a European port. Among the sacks are raisins, dates, figs, and spices brought through long trading routes. For ordinary families, these ingredients weren't everyday purchases. | Wide establishing shot of a busy medieval European trading port in the late Middle Ages. A medieval European merchant, a man in his early fo |
| p04_s02 | 13.6–27.1 | Fresh fruit was seasonal. Sugar was expensive. Imported spices cost even more. But wealthy households could afford them. Their cooks started adding dried fruits and spices to richer puddings, breads, and festive dishes. | Intimate close-up of a medieval European market stall displaying a small quantity of fresh seasonal apples and pears beside a precious woode |
| p04_s03 | 27.1–40.4 | Why spend so much on something you'd eat in just a few bites? Because these ingredients showed status. A table filled with expensive dried fruit told everyone its owner had money. | Wide interior shot of a wealthy late medieval European dining hall during an elaborate private feast. A richly dressed but unnamed medieval  |
| p04_s04 | 40.4–54.0 | Fruit became a sign of wealth, not just a source of sweetness. And this wasn't simply about taste. Every raisin and spice represented trade, distance, and money. Then one ingredient began changing the entire food industry: sugar. | Medium shot inside the wealthy late medieval European dining hall. A wealthy medieval European household owner, a man in his early fifties w |
### Part 5: Sugar Changes the Entire Recipe (56.7s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p05_s01 | 0.0–14.5 | A European cook stands beside a wooden table during the sixteenth century. In front of her are raisins, candied citrus peel, spices, and something increasingly valuable: sugar. But sugar didn't suddenly become cheap. | Medium-wide interior shot of a sixteenth-century European kitchen. A European cook, a woman around 40 years old with fair skin, dark brown h |
| p05_s02 | 14.5–29.6 | Its growing availability came from expanding trade networks and, increasingly, colonial plantations. European demand helped drive production on a much larger scale. And much of that production depended on the forced labour of enslaved Africans. | Wide establishing shot of a sixteenth-century Portuguese sugar plantation on São Tomé island in the Gulf of Guinea. Vast green sugarcane fie |
| p05_s03 | 29.6–42.8 | This changed what wealthy kitchens could make. Sugar could draw water out of fruit and help preserve it in thick syrup. Citrus peel became colorful, chewy pieces. Cherries and other fruits could get the same treatment. | Over-the-shoulder medium shot inside a sixteenth-century European kitchen. A European cook, a woman around 40 years old with fair skin, dark |
| p05_s04 | 42.8–56.7 | The difference was huge. Fruit wasn't just dried anymore. It could be transformed into something sweet, bright, and luxurious. And those colorful pieces would eventually become a familiar sight inside fruitcake. | Medium shot of a European cook proudly examining a shallow wooden tray of newly candied fruit. A European cook, a woman around 40 years old  |
### Part 6: From Porridge to Something You Could Slice (56.9s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p06_s01 | 0.0–18.2 | An English household prepares its Christmas meal. On the stove, a thick mixture of meat, grains, dried fruit, and spices slowly cooks. This sounds unusual today, but medieval English plum pottage combined ingredients that modern kitchens usually keep separate. Over time, some versions changed. | a medieval English cook, a woman with fair hair under a white linen wimple, dark blue wool gown and brown apron, and two helpers busy prepar |
| p06_s02 | 18.2–35.9 | Meat gradually disappeared from certain recipes. Others became sweeter, with more flour, eggs, butter, and sugar. There wasn't one universal recipe or a single moment when pudding became cake. Different households adapted their dishes in different ways. | a medieval English cook, a woman with fair hair under a white linen wimple, dark blue wool gown and brown apron, pushing aside a plate of ra |
| p06_s03 | 35.9–56.9 | And what about the word plum? Here's a small surprise. Plum didn't always mean fresh plums. In British cooking, it often referred to raisins and other dried fruits. So a plum cake could contain no actual plums. And as these recipes evolved, another ingredient was becoming essential: candied fruit. | a medieval English cook, a woman with fair hair under a white linen wimple, dark blue wool gown and brown apron, looking curiously at a wood |
### Part 7: The Fruit Behind the Colourful Pieces (56.5s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p07_s01 | 0.0–14.1 | A farmer walks through a citrus orchard at dawn. Orange trees stand in neat rows, their green leaves surrounding bright, fragrant fruit. Those oranges and lemons would eventually give fruitcake something important: candied peel. | an old Mediterranean citrus farmer with a grey moustache, straw hat, white linen shirt with rolled sleeves and a brown waistcoat, walking be |
| p07_s02 | 14.1–28.2 | Here's how it works. First, workers remove the outer peel. They boil it to reduce bitterness, then cook it repeatedly in sugar syrup. Slowly, it becomes sweet, translucent, and chewy. Grapes take a different journey. | a young confectioner woman with a black braid, red headscarf, white blouse and linen apron, peeling oranges and lemons in long strips with a |
| p07_s03 | 28.2–43.1 | They're dried in the sun or under controlled conditions until much of their water is gone. Two very different fruits, but both become long-lasting ingredients. And think about the journey involved. | an old Mediterranean citrus farmer with a grey moustache, straw hat, white linen shirt with rolled sleeves and a brown waistcoat, laying bun |
| p07_s04 | 43.1–56.5 | Citrus might grow in one region, be processed somewhere else, then travel hundreds or thousands of kilometres before reaching a kitchen. That's what made expanding trade so important. It connected orchards with Christmas tables around the world. | mule carts loaded with wooden crates and barrels winding down a dusty road from hillside orchards towards a harbour with sailing ships, Medi |
### Part 8: How Fruitcake Crossed the Oceans (57.7s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p08_s01 | 0.0–16.5 | A merchant ship reaches an American port. Its cargo includes flour, sugar, dried grapes, spices, and preserved citrus peel. European settlers brought their cooking traditions across the Atlantic. They also brought recipes for rich cakes filled with dried fruit. | a tall merchant sailing ship gliding up to the wharf in an eighteenth-century American colonial harbour with wooden wharves, red-brick wareh |
| p08_s02 | 16.5–29.8 | But things didn't stay exactly the same. Local nuts, available fruits, and regional tastes found their way into different recipes. In Britain, fruitcakes remained closely linked with celebrations and special occasions. | an eighteenth-century American colonial woman with brown hair under a white mob cap, grey linen dress and white apron, stirring pecans, blac |
| p08_s03 | 29.8–43.9 | In America, recipes developed their own character. Some used local nuts and different sweeteners. Think about what was happening. Ingredients that once travelled along expensive trade routes were becoming part of local kitchens. | close-up of the hands and grey linen sleeves of an eighteenth-century American colonial woman pouring dark molasses from a jug over a bowl o |
| p08_s04 | 43.9–57.7 | Fruitcake was no longer one fixed recipe. It was becoming a family of cakes shaped by migration, trade, and local tastes. But there was another question: why did this cake become so closely connected with Christmas? | a long wooden table with many different fruitcakes side by side: a light golden pecan cake, a dark British plum cake, a white-iced celebrati |
### Part 9: Queen Victoria and the Christmas Table (60.8s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p09_s01 | 0.0–12.1 | In nineteenth-century Britain, a family gets ready for Christmas. The dining table is carefully arranged. There are decorations, rich foods, and a cake packed with dried fruit. | Wide establishing shot inside a prosperous middle-class British home in the 1850s. An unnamed Victorian British woman, approximately 38 year |
| p09_s02 | 12.1–25.7 | During the Victorian era, Christmas celebrations became a bigger part of family life. Queen Victoria and Prince Albert helped popularize the decorated Christmas tree. Writers, new traditions, and changing family customs also shaped the holiday you know today. | Medium-wide interior shot of a Victorian Christmas celebration in an English middle-class family home during the 1850s. An unnamed Victorian |
| p09_s03 | 25.7–49.0 | But fruitcake didn't begin with Queen Victoria. Rich cakes containing dried fruit already existed long before her reign. The Victorian era helped strengthen its place at the Christmas table. It looked expensive, could be prepared ahead, and was suitable for sharing with guests. Some versions were covered with marzipan and white icing. Others had elaborate decorations. | Close-up historical food composition showing a substantial dark fruitcake on a simple wooden serving board in an English household during th |
| p09_s04 | 49.0–60.8 | And that image of a rich Christmas cake became familiar to generations. But its next reputation would be very different: the cake that could survive almost anything. | Wide, atmospheric composition of a traditional Victorian Christmas dining table in a prosperous middle-class British home in the late ninete |
### Part 10: The Science of a Cake That Lasts (60.5s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p10_s01 | 0.0–14.2 | A baker opens a cupboard and checks a fruitcake wrapped in cloth. It's been resting for weeks. The smell is rich, sweet, and slightly alcoholic. So how can a cake last that long? | Wide shot of a traditional English country kitchen in the late nineteenth century, with dark oak cupboards, a worn wooden worktable, stone w |
| p10_s02 | 14.2–28.8 | The answer involves something called water activity. It's not simply how much water a food contains. It's how much water is available for microorganisms to use. Sugar binds some of that water. Drying removes moisture from fruit. | Overhead close-up of a traditional English fruitcake cut cleanly in half on a worn wooden worktable. Beside it sits a small ceramic bowl of  |
| p10_s03 | 28.8–45.0 | Both can make it harder for many microbes to grow. Alcohol may also help limit microbial growth, depending on its concentration. But adding brandy doesn't automatically make a cake safe forever. A dense fruitcake can last longer than a moist sponge under suitable storage conditions. | Detailed scientific macro visualization of a dried raisin surrounded by concentrated sugar crystals. A small number of microscopic microorga |
| p10_s04 | 45.0–60.5 | But it can still spoil. Fruitcake isn't immortal. Moisture, contamination, and poor storage can all cause problems. So why do some recipes recommend aging it for weeks? Because preservation isn't the only reason. Time can change the flavour, too. | Tight macro close-up of an old fruitcake with a clearly visible patch of unwanted green and white mould growing across its dark crust. A few |
### Part 11: The Strange Tradition of Feeding a Cake (56.3s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p11_s01 | 0.0–15.2 | In an English kitchen, a baker unwraps a Christmas fruitcake. She pours a little brandy over its surface, then carefully wraps it again. This practice is called feeding the cake. Small amounts of alcohol are added over several weeks. | Medium wide interior shot of a traditional English country kitchen in the late nineteenth century, during the Christmas season. A woman bake |
| p11_s02 | 15.2–28.7 | The liquid soaks into the dense mixture and helps develop its flavour. Brandy became a popular choice, although recipes also use rum, whisky, or other spirits. The result can taste quite different from a freshly baked cake. | Extreme close-up macro view of a traditional English Christmas fruitcake in the late nineteenth century. Show a freshly cut thick slice on a |
| p11_s03 | 28.7–43.8 | The fruit becomes softer. The spices blend together. The alcohol adds warmth and a deep aroma. And here's something interesting. This process isn't just about making the cake last longer. It's also about changing its taste and texture. | Extreme macro close-up of a cut slice of aged English Christmas fruitcake in a late nineteenth-century kitchen. Focus on plump, softened rai |
| p11_s04 | 43.8–56.3 | Honestly, doesn't it sound like this cake gets better treatment than most houseplants? But remember: not every fruitcake contains alcohol. And modern versions can be surprisingly different. | Humorous medium-wide shot inside the same traditional English country kitchen in the late nineteenth century, with a heavy oak kitchen table |
### Part 12: Why Fruitcake Became a Joke (61.5s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p12_s01 | 0.0–16.7 | An American family opens its Christmas presents. Someone unwraps a heavy box. Inside is a fruitcake. There's a pause. Then someone jokes about giving it away next year. So how did an expensive celebration cake become an unwanted gift? | Wide interior shot of an American middle-class family living room during Christmas in the late twentieth century, around the nineteen eighti |
| p12_s02 | 16.7–32.5 | Part of the answer comes down to changing tastes. By the twentieth century, many people preferred lighter desserts. They wanted softer textures and less dried fruit. Commercial fruitcakes often relied heavily on candied fruit, sugar, and dense batter. | Wide interior shot of an American family dining room in the nineteen fifties. An unnamed American woman, a woman in her mid-thirties with ne |
| p12_s03 | 32.5–47.5 | Some became famous for how long they lasted, rather than how they tasted. And honestly, the joke practically wrote itself. Think about the contrast. Ingredients that once showed wealth and status were now making people laugh. | Medium close-up of a traditional American fruitcake sitting untouched inside an old cardboard gift box on a wooden kitchen shelf. The dark,  |
| p12_s04 | 47.5–61.5 | Still, millions of people kept making fruitcake. They didn't all give up on it. Some families treasured old recipes, while others developed completely different versions. And that's where the story gets interesting again. | Wide interior shot of a traditional American family kitchen during Christmas in the nineteen eighties. An unnamed American woman, a woman in |
### Part 13: Every Country Has Its Own Festive Cake (57.0s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p13_s01 | 0.0–17.0 | A baker in the Caribbean prepares a Christmas cake. The kitchen smells of cinnamon, nutmeg, and fruit that's been soaking in rum. This isn't exactly the British version. Caribbean black cake often uses deeply soaked dried fruits, blended into a dark mixture with spices and browning. | Medium-wide shot of an unnamed Caribbean woman baker, approximately 45 years old, with warm brown skin, dark curly hair tied back in a simpl |
| p13_s02 | 17.0–28.4 | Now travel to Germany. You'll find stollen, a festive bread filled with dried fruit and often marzipan. It has its own history and traditions. | Wide establishing shot inside a traditional German bakery during the Christmas season, late nineteenth century. An unnamed German male baker |
| p13_s03 | 28.4–42.9 | In Italy, panforte combines nuts, dried fruits, honey, and spices into a dense confection. Are all these foods fruitcakes? Not quite. They're related festive baking traditions, but each has its own identity, ingredients, and history. | Medium shot inside a traditional Italian bakery in Siena, Tuscany, during the late nineteenth century. An unnamed Italian woman baker, appro |
| p13_s04 | 42.9–57.0 | So why do they feel connected? Because different cultures found ways to celebrate with similar ingredients: dried fruit, nuts, spices, and sweetness. Fruitcake became a global idea, even when the recipes weren't the same. | Overhead close-up of a carefully arranged traditional festive baking preparation on a large rustic wooden table. Four distinct groups of ing |
### Part 14: Finding a Fruitcake Worth Eating (53.2s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p14_s01 | 0.0–13.2 | A baker places three fruitcakes on a wooden counter. One is pale and light. Another is dark and dense. The third is packed with colorful pieces of candied fruit. Which one would you choose? First, check the ingredients. | Medium-wide shot inside a traditional independent British bakery during the Christmas season, early twenty-first century. An adult male Brit |
| p14_s02 | 13.2–27.3 | Look for real dried fruit, nuts, and citrus peel. A good cake should smell of fruit and spices. It shouldn't smell like a mouthful of sugar. When you cut it, the texture should be moist, but not wet. | Extreme close-up of a freshly cut traditional British fruitcake on a dark wooden bakery counter. The exposed interior clearly reveals whole  |
| p14_s03 | 27.3–40.4 | The fruit should be spread throughout. You don't want it hiding in one sticky corner. You can find fruitcake in bakeries, specialty food stores, and supermarkets, especially around Christmas. Store it according to its packaging. | Extreme macro close-up of a thick slice of traditional British fruitcake standing upright on a wooden cutting board. Its cross-section shows |
| p14_s04 | 40.4–53.2 | Refrigerate homemade versions when needed. And here's a useful trick: let a slice reach room temperature before eating. Why? The flavours become easier to notice. Would you try one? | Medium shot inside a clean, modern British home kitchen during the Christmas season. An adult male home baker, approximately 40 years old, s |
### Part 15: Two Thousand Years in One Slice (47.5s)
| Scene | Seconds | Narration | Picture |
|---|---|---|---|
| p15_s01 | 0.0–22.0 | Remember that man struggling to cut his Christmas fruitcake? The knife barely moved. He expected a terrible dessert. But now you know what's inside that stubborn slice. Its story reaches back to Roman mixtures of grains, honey, nuts, and preserved fruit. It passed through medieval kitchens, wealthy European households, colonial trade routes, and Victorian Christmas celebrations. | Medium shot of an unnamed modern man, approximately 35 years old, with short dark brown hair, a slightly round clean-shaven face, wearing a  |
| p15_s02 | 22.0–34.1 | The modern version isn't exactly the same as any ancient recipe. It's the result of centuries of ingredients, migration, and changing tastes. So next time you meet a fruitcake, try one small thing. | Close-up three-quarter view of a contemporary traditional fruitcake freshly cut in half on a simple wooden kitchen table. Its interior clear |
| p15_s03 | 34.1–47.5 | Cut a thin slice, let it warm slightly, and notice the fruit before the sweetness. It's a piece of food history. Have you ever eaten fruitcake at Christmas? And did you actually enjoy it? Tell me in the comments. | Extreme close-up of the hands and dark green sleeves of an unnamed modern man, approximately 35 years old, with short dark brown hair, a sli |

## Output: `output/sound.json`
```json
{
  "music": [{"chapter": "opening", "track": "Ambient/Healing.mp3"},
            {"chapter": 1, "track": "Classical/Satie - Gnossienne No 1.mp3", "db": -19}],
  "cards": {"file": "sounds/soft_whoosh.wav", "db": -16},
  "sfx": [{"part": 2, "at": 3.2, "file": "sounds/sea_waves.wav", "kind": "ambient", "dur": 9, "db": -20,
           "why": "ship crossing the sea"},
          {"part": 2, "at": 14.6, "file": "sounds/knife_cut.wav", "kind": "spot", "db": -10, "why": "the knife"}],
  "credits": [""Sea waves" by Someone, CC0, https://openverse.org/audio/..."]
}
```

## Check, build and listen
```
"C:/Python312/python.exe" "D:/MMO/social tools/yt-vidgen/sound.py" check   "D:/MMO/social tools/yt-vidgen/projects/fruitcake"        # validates sound.json
"C:/Python312/python.exe" "D:/MMO/social tools/yt-vidgen/sound.py" build   "D:/MMO/social tools/yt-vidgen/projects/fruitcake"        # marks it ready for the render (must end without errors)
"C:/Python312/python.exe" "D:/MMO/social tools/yt-vidgen/sound.py" preview "D:/MMO/social tools/yt-vidgen/projects/fruitcake" 2      # output/sound/preview_p02.m4a: part 2 with its music + effects, and loudness numbers
```
Preview at least three parts with different kinds of sound. The mixed level should stay within about 1-2 dB of the
voice alone; if an effect pushes it higher, lower that effect's `db`. Do **not** change or delete anything in
`texts/`, `voices/`, `pics/`, `prompts.json`, `output/plan.json`, `output/chapters.json` or the music library.

## Reply
The music per chapter, how many effects per part, which sounds were downloaded vs made, and anything uncertain.

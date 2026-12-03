# Phase 2: rules for AI agents that edit our videos

You are editing one episode of a fruit-education YouTube channel. Our app has already written the script, made the
voice-over and chosen the pictures. Your job is the **edit**: turn those into a vivid, calm documentary with motion,
on-screen text and maps, instead of a slideshow of still photos.

These rules come from five YouTube reviews and viewer comments (persimmon, sea buckthorn, mango; see the other files in
this folder). Follow them for every episode. When a rule and your own taste disagree, the rule wins.

## 1. The channel
- **Purpose:** teach people something true and useful about a fruit. Trust matters more than flash.
- **Audience:** adults aged 25–34, mainly in the USA, also Southeast Asia. Many aren't native English speakers.
- **Look:** a calm, modern documentary. Steady movement, clean graphics, real photos. Not CapCut-style busy editing.
- **Horizon:** 5–10 years. Every episode should look like the same channel.

## 2. What you get (the project folder)
| File | What it is |
|---|---|
| `texts/script.md` | The narration: `## Part NN. Title` sections, with `[pause Xs]` marks |
| `voices/part N.m4a` | The finished voice-over, one file per part. **Final, don't change it** |
| `output/plan.json` | Timing: for every part its `duration` and `scenes` (`id`, `start`, `end` in seconds within that part's voice, `text`) |
| `pics/<slot>.jpg` | The chosen pictures; the slot id (`p03_s02_2`) says which part and scene it belongs to |
| `pics/credits.json` | Source, author and licence of every picture |
| `prompts.json` | `shot_text` (the words each picture goes with), `shot_times`, and `callouts` (proposed on-screen labels) |
| `render.json` | Music playlist (`o_music_list`) and music volume (`o_music_db`) |
| `channel-log/production-rules.md` | The current rules for every video; read it too |

The pictures, `shot_times` and `callouts` are a **starting point**, not a finished edit. Where they break these rules (for example one picture held for 30 seconds), these rules win: split that window with a clip, a map animation, another picture or a label.

## 3. Never
1. **Never change the voice-over**: no cuts, no speed change, no re-recording, no new narration.
2. **Never add a fact** that isn't in the script. Text on screen and maps only show what the voice says.
3. **Never use an AI-generated image or video of a real, named person**, and avoid AI imagery in general. Viewers call it "AI slop". Prefer real photos, historical artworks and clean graphics.
4. **Never use an asset without a known licence.** Allowed: CC0, public domain, CC BY, CC BY-SA, Pexels/Pixabay licence, or your own generated graphics. **Not allowed: NC or ND** (the channel is monetized). Log every new asset in the credits.
5. **No text in another language, no brands or logos** on screen.
6. **No whip-blurs, shakes, glitches, flashes, spinning or zoom punches.** No meme sound effects.
7. **Don't mention or promote other videos** in anything added to the audio; that's the end screen's job.

## 4. Pacing
- **Something must change on screen every 5–8 seconds**: a new picture, a cut to a clip, a label appearing, the map line advancing to a new place.
- **A slow push-in or pan is one beat, not continuous change.** It doesn't reset the clock: a shot longer than 6–8 seconds needs a second change inside it (a label fading in, the map line moving on, a cut to a closer view).
- **In the first 30 seconds (the hook), change every 3–5 seconds.** Viewers leave fastest here: persimmon lost viewers at 0:16–0:27 on slow fades between stills.
- **No picture stays on screen unchanged for more than 10 seconds** (6 in the hook). Mango held one map for 30 seconds; don't repeat that.
- **Cut on the narration**: when the voice names a new thing, the screen shows that thing. `[pause 1s]` marks in the script are natural cut points.
- **When the voice lists things** (cities, varieties, steps), show each one as it is said.

## 5. What to show for what is said
The question for every line: **what would a viewer expect to see if a real documentary crew had filmed this sentence?**
Show exactly the people, place, period and action the voice describes. When that doesn't exist, step down the list
for that kind of line, but never show something that *looks* right and is wrong.

### Order of preference (for every line)
1. **Real footage** of exactly that thing (a stock clip of mango harvest in India, archive film of a 1950s Florida grove).
2. **A real photo** of exactly that thing.
3. **A historical artwork, print or document** from that people, place and period (a Mughal miniature, a 1700s botanical plate, an old trade map).
4. **The place or the object**, when the people or event can't be shown: the landscape, the plant, a tool, a museum object, a map with the place marked.
5. **A clean graphic**: route map, card, diagram, label.
6. **Never**: an AI image of people or a historical event, or a picture from the wrong country, period or people.

### By type of line
| The voice talks about… | Best | Good fallback | Avoid |
|---|---|---|---|
| **A people or culture** ("The Cherokee ate pawpaw", "Ancient Hindus offered mangoes to the gods") | Real photos or footage of **that exact people**, ideally doing what's described (gathering, cooking, a ceremony); their own historical art | Their homeland on a map with their name; the fruit growing in their land today; museum objects they made | Another group standing in for them (Plains headdresses for Southeastern peoples, a Chinese scene for Japan); stereotypes and costumes; AI people. Name the group precisely: "Indian" can mean India or Native Americans, so match the script |
| **A named person** ("Captain Haden planted a seedling in 1910") | A real photo or portrait of that person | Their place, their time (the farm, the town, an object), a text label with name and year | Someone else's photo; an AI portrait; a random "farmer" photo presented as them |
| **A historical event or period** ("Portuguese traders reached Goa in 1510") | Artwork or archive photos from that event or period | A route map with the year; the place as it looks today, labelled "today" | Photos from the wrong century; modern scenes for old events without saying so |
| **A journey or spread** ("from India to the Philippines, then to Mexico") | **Animated route map**, with the line moving as each place is named | A sequence of the places, one per name, with labels | One static map held while many places are named |
| **A place** ("in the hills of Assam") | Footage or photo of that exact place (landscape, market, orchard) | A map pin plus a typical landscape of that region, labelled | A similar-looking place from another country |
| **A sensory moment** ("juice runs down your fingers") | Close-up real footage: cutting, biting, peeling, the texture | A close-up photo with slow movement | Wide, generic fruit-bowl photos |
| **How to pick, eat or store it** | Real hands doing it, step by step (footage) | Photos of each step plus short labels | Diagrams for something people can simply be shown |
| **Biology or chemistry** ("tannins bind to your saliva") | A simple diagram that builds in steps | A close-up or microscope image, with a label | Generic "science" stock photos (test tubes, lab coats) |
| **A number or comparison** ("three times the vitamin C of an orange") | A number or bar card in English | A label on a photo of the two things | Foreign-language charts, screenshots of web pages |
| **A legend or myth** ("the story goes that Buddha rested in a mango grove") | Traditional art of that legend, from that culture | The real place linked to the legend, labelled "legend" | Presenting legend as fact; AI fantasy scenes |
| **The modern trade or economy** ("most US mangoes come from Mexico") | Footage of the farm, packing house, ship or market in that country | A route or number card; a market photo from that country | Brand logos, supermarket signs with readable brands |
| **An idea with nothing to film** ("people couldn't stop growing it") | Something human and concrete: hands planting, a backyard tree, a busy market | A slow shot of the fruit or tree, with the key phrase as a label | Unrelated "pretty" filler |

### People shown respectfully
- Show people as they are: working, cooking, celebrating, in their own context. Not as exotic props.
- Prefer photos taken by or with the community, museum collections and documented archives. Read the caption to be sure who and where it is.
- Sacred or ceremonial images: only when the voice talks about that ceremony and the image is publicly shared by the community or a museum.
- If you can't find a real, correctly identified image of a people, show their land, their plants or a map. **A missing picture is better than a wrong one.**

## 6. The toolkit
Use only these building pieces, and keep their style the same in every episode. If you build them as reusable components (e.g. Remotion), keep them for the next episode.

| Piece | When | How it looks |
|---|---|---|
| **Moving photo** | The default | Slow push-in, pull-out or pan (5–15% over the shot); soft cross-fade of 0.5–1s between shots |
| **Text label** | The voice names a place, variety, year, number or list item | 1–4 words in English, optional second line up to 6 words; lower third, white bold serif on a dark semi-transparent box; fades in just after the word is spoken, on screen for at least 2s |
| **Route map** | Anything that travels: trade routes, spread across continents, voyages | Clean, muted base map; English place names; a dotted or drawn line that advances **in step with the narration**; a dot and label at each place as it is named; a year label if the voice gives one |
| **Number / comparison card** | Numbers, nutrients, comparisons (e.g. vitamin C in different fruits) | Simple bars or a few large numbers in English; one idea per card; appears in steps |
| **Simple diagram** | Biology or chemistry (tannins and saliva, starch turning to sugar, how a tree is grafted) | Flat 2D drawing that builds in steps as it is explained; same colours and line style every episode; clear and accurate, not cartoonish |
| **Real video clip** | Modern scenes: cutting fruit, markets, orchards, harvest | From Pexels / Pixabay (or another allowed licence); 3–8s; no visible brands; never for a historical moment it doesn't really show |
| **Chapter title** (optional) | Start of a part | The part's title, small and short (about 2s), never covering a key picture |

**Style:**
- Fonts: one serif for titles and labels (Georgia Bold today), one clean sans-serif for numbers.
- Colours: a warm, natural palette. Dark text boxes at about 55–60% opacity, cream or white text, and one accent colour (warm orange) for lines and highlights.
- Safe area: keep text away from the outer 5% of the frame. Keep labels **above the bottom 20%**, where YouTube shows captions (on phones too). In the end-screen tail, keep the frame free of text.

## 7. Accuracy (maps, diagrams, labels)
- **Every map route must match history and the script.** For example, the mango reached Mexico on Spanish galleons from Manila, not on Portuguese ships. When unsure, show less (the regions only, no line).
- Use modern country borders unless the voice is about an older empire. Label places in English.
- Diagrams must be scientifically right. Simplify, but never invent.
- Write a short **fact list** of everything you put on screen (each label, map stop, number) with the line of the script it comes from. A human checks it before upload.

## 8. Audio
- The voice is the star: keep it at its current level (about −18 LUFS).
- Music from the project's playlist, with no lyrics. Pick calm tracks without strong drums or big swells.
- **Duck the music under the voice** (about −18 dB while someone is speaking). It may rise a little (3–6 dB) in longer `[pause]` gaps, chapter changes and the closing tail, never over a sentence.
- **Part joins:** the 0.5s gap between parts gets a short audio crossfade (about 0.2–0.3s) so the voice's room tone never cuts out abruptly. The music keeps running across the join.
- Sound effects are optional and **quiet**: a knife slice, waves, market sounds, only where the picture shows that sound. Licensed (CC0 or royalty-free) only. No more than one every 30–60 seconds.

## 9. Ending
- The script ends on a question to the viewer. Hold a calm closing picture under it.
- After the question, leave a **10-second tail** for the YouTube end screen (it needs at least 5s; longer feels like dead air). Keep a calm, slowly moving closing picture (not black), the music rising slightly and then fading out, and no text.

## 10. Output
- **Video:** `output/video.mp4`, 1920×1080, 30 fps, H.264, AAC audio. Same length as the voice parts plus a 0.5s gap between parts, plus the 10s end-screen tail.
- **Edit list:** `output/edit.json` (or `.md`): every shot with start and end time, which toolkit piece, which asset, and any text shown.
- **Credits:** our app writes `output/credits.txt` from `pics/credits.json`. Add every new asset (clips, map base, sounds, fonts) to `output/credits.txt` **in the same format as the existing lines**, and give each one its source, author, licence and page link in the edit list too, so nothing has to be cleaned up by hand.
- **Fact list:** see section 7.
- **Notes:** anything you weren't sure about (a route, a picture match, a licence).

## 11. Checklist before you hand it back
- [ ] The voice-over is untouched and in sync from start to end.
- [ ] Nothing stays unchanged for more than 10s (6s in the first 30s); a slow zoom alone doesn't count as a change.
- [ ] Every label, map stop and number is in the script and in the fact list.
- [ ] Every picture matches the narration: same country, period and people (section 5).
- [ ] Every asset has an allowed licence and is in the credits.
- [ ] No AI images of real people, no foreign-language text, no brands, no flashy effects.
- [ ] Style matches earlier episodes (fonts, colours, label boxes, map look).
- [ ] The last 10 seconds are a calm closing picture with no text, ready for the end screen.
- [ ] Labels stay above the caption area; music never competes with the voice.
- [ ] You watched the whole video once with sound on.

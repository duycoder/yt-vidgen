# Cast of this film (Kurzgesagt Flat-Vector Edition)

One line per recurring character: name · who they are · the KZ call + options (kept in `shared.js`) · first part.

- George · Banana Explorer narrator (only character who lip-syncs) · `KZ.narrator(L, 'george', state)` · part01
- El Pulpo · United Fruit as a glowing lineless cosmic-purple octopus in a top hat · `KZ.octopus(L, 'pulpo', state)` · part01
- President · Guatemala's elected president (generic, sky-blue/white sash, deep navy suit) · `KZ.person(L, 'president', castOpts('president', state))` · part01
- Agents (L/R) · CIA agents (generic, slate-blue coats, fedoras, dark shades) · `KZ.person(L, 'agentL'|'agentR', castOpts('agentL'|'agentR', state))` · part01
- Ancient farmer · early banana farmer, terracotta tunic + golden headband · `KZ.person(L, 'ancientFarmer', castOpts('ancientFarmer', state))` · part01
- Ancient farmer 2 · companion early farmer, emerald tunic + bun · `KZ.person(L, 'ancientFarmer2', castOpts('ancientFarmer2', state))` · part02
- Villager · tropical community cook/farmer, coral shirt + bun · `KZ.person(L, 'villager', castOpts('villager', state))` · part03
- Trader · regional maritime/market trader, golden shirt + coral headband · `KZ.person(L, 'trader', castOpts('trader', state))` · part03
- Entrepreneur · 19th-century railway entrepreneur (generic, indigo coat + fedora + mustache) · `KZ.person(L, 'entrepreneur', castOpts('entrepreneur', state))` · part04
- Worker · plantation/railway laborer, warm cream shirt + straw hat · `KZ.person(L, 'worker', castOpts('worker', state))` · part04
- Worker 2 · companion laborer, sky-blue shirt + cap · `KZ.person(L, 'worker2', castOpts('worker2', state))` · part04
- Official · government official, slate suit + electric blue tie · `KZ.person(L, 'official', castOpts('official', state))` · part04
- Writer · early 1900s author (generic, plum tweed suit + gold tie + mustache) · `KZ.person(L, 'writer', castOpts('writer', state))` · part05
- Soldier · generic military soldier, forest-teal uniform + cap · `KZ.person(L, 'soldier', castOpts('soldier', state))` · part06
- Scientist · plant pathologist, crisp white lab coat + emerald tie + bun · `KZ.person(L, 'scientist', castOpts('scientist', state))` · part09

Shared Kurzgesagt library in `shared.js` (`window.KZ`): `KZ.backdrop`, `KZ.hills`, `KZ.ground`, `KZ.waves`, `KZ.orb`, `KZ.planet`, `KZ.pill`, `KZ.heroTag`, `KZ.card`, `KZ.bananaBunch`, `KZ.singleBanana`, `KZ.wildBanana`, `KZ.softBanana`, `KZ.palmTree`, `KZ.wiltedPalm`, `KZ.capitol`, `KZ.train`, `KZ.ship`, `KZ.crane`, `KZ.ufFlag`, `KZ.miniPulpo`, `KZ.spore`, `KZ.snowflake`, `KZ.clock`, `KZ.document`, `KZ.box`, `KZ.voucher`, `KZ.openBook`, `KZ.radioTower`, `KZ.moneyBag`, `KZ.magGlass`, `KZ.rhizome`, `KZ.dnaSpark`, `KZ.canoe`, `KZ.caravel`, `KZ.cookPot`, `KZ.shack`, `KZ.mapCA`, `KZ.mapSEAsia`, `KZ.mapWorld`, `KZ.captions`.

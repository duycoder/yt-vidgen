"""_step1_plan_and_voice.py - Creates all 7 standalone Pomegranate YouTube Shorts folders,
writes short.json + script.md, records untouched Kokoro Onyx (0.94x) voice.m4a + timings.json,
and generates synced word-level timings (work/word-observations.json) for karaoke captions.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(r"d:\Vibes\MMO\YT\vidgen")
PROJ = REPO / "projects" / "pomegranate"
SHORTS_DIR = PROJ / "shorts"
SHORTS_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO))

import studio
import vidgen

SR = 24000

SHORTS_SPEC = [
    {
        "slug": "01-did-you-know-king-tuts-silver-pomegranate",
        "style": "did-you-know",
        "title": "Why Was a Silver Pomegranate Found in King Tut’s Tomb?",
        "music": "Healing.mp3",
        "caption": (
            "In 1927, Howard Carter’s team catalogued Object 469 inside Tutankhamun’s tomb — a hammered silver vase shaped just like a pomegranate. "
            "Full 13-minute documentary on the channel!\n\n"
            "Music: “Healing” by Kevin MacLeod (incompetech.com) CC BY 4.0.\n"
            "#pomegranate #kingtut #ancientegypt #foodhistory #shorts"
        ),
        "sources": [
            "Griffith Institute, University of Oxford — Tutankhamun Object 469 (JE 62192 / GEM 4939; height 13.4 cm, bowl 10.8 cm, neck 4.9 cm)",
            "Howard Carter, The Tomb of Tut.ankh.Amen, vol. III, p. 130 & plate LXXIII A",
        ],
        "scenes": [
            {
                "voice": "Inside King Tutankhamun's tomb, archaeologists found something sitting on every modern grocery shelf.",
                "text": "FOUND IN KING TUT'S TOMB",
                "visual": "Valley of the Kings limestone hills near Luxor, Egypt",
            },
            {
                "voice": "Catalogued in nineteen twenty-seven as Object four hundred and sixty-nine, it sat inside a small side room called the Annexe.",
                "text": "CARTER OBJECT 469 · 1927",
                "visual": "Tutankhamun's tomb chamber",
            },
            {
                "voice": "It was a hammered silver vase shaped like a pomegranate — just thirteen point four centimeters tall, nearly the size of a real fruit.",
                "text": "13.4 CM HAMMERED SILVER",
                "visual": "Photorealistic reconstruction of Carter 469 hammered silver pomegranate vessel",
            },
            {
                "voice": "Around the bowl, the silversmith chased a band of flowers and olive leaves, and flared the rim into a pointed crown.",
                "text": "FLORAL BAND & STAR CROWN",
                "visual": "Silverwork callouts showing Floral band and Crown",
            },
            {
                "voice": "We can't prove what the vase held — yet that exact flared crown still tops every fresh pomegranate you buy today.",
                "text": "3,300 YEARS · SAME OUTLINE",
                "visual": "Side-by-side silver vessel and fresh ripe pomegranate",
            },
            {
                "voice": "Next time you bring one home, check the crown. The full story is on the channel.",
                "text": "CHECK THE CROWN AT HOME",
                "visual": "Fresh pomegranate on sunlit wooden kitchen board",
            },
        ],
    },
    {
        "slug": "02-history-3000-year-old-pomegranates-on-a-sunken-ship",
        "style": "history",
        "title": "3,000-Year-Old Pomegranate Seeds Found 44 Meters Underwater",
        "music": "Healing.mp3",
        "caption": (
            "Off southwestern Türkiye, divers spent 11 summers mapping the Late Bronze Age Uluburun shipwreck — and found real pomegranate seeds 44 meters down. "
            "Watch the full journey on the channel.\n\n"
            "Music: “Healing” by Kevin MacLeod (incompetech.com) CC BY 4.0.\n"
            "#uluburun #shipwreck #pomegranate #archaeology #shorts"
        ),
        "sources": [
            "Institute of Nautical Archaeology — Uluburun Late Bronze Age Shipwreck Excavation (1984–1994, dir. Cemal Pulak)",
            "Cemal Pulak, The Uluburun Shipwreck and Late Bronze Age Trade (2008) — 44–51 m depth, ~10 tons copper (~354 oxhide ingots), preserved pomegranate seeds & rind",
        ],
        "scenes": [
            {
                "voice": "More than three thousand years ago, a merchant ship sank off the rocky coast of southern Turkey.",
                "text": "SUNKEN BRONZE AGE SHIP",
                "visual": "Late Bronze Age wooden sailing ship model (Uluburun)",
            },
            {
                "voice": "Starting in nineteen eighty-four, divers spent eleven summers mapping the wreck forty-four to fifty-one meters down on a steep rocky slope.",
                "text": "44 TO 51 METERS DEEP",
                "visual": "Uluburun steep seabed depth profile diagram",
            },
            {
                "voice": "Most of the hull held raw metal — roughly ten tons of copper cast into more than three hundred and fifty four-handled oxhide ingots.",
                "text": "10 TONS OF COPPER INGOTS",
                "visual": "Copper oxhide ingots from the Uluburun shipwreck",
            },
            {
                "voice": "Tucked among the cargo, archaeobotanists also identified almonds, figs, and real pomegranate seeds and rind fragments.",
                "text": "REAL POMEGRANATE SEEDS",
                "visual": "Side-by-side copper ingots and ruby pomegranate seeds",
            },
            {
                "voice": "It doesn't prove a route to Tutankhamun's tomb — it proves the real fruit was physically sailing the Bronze Age Mediterranean.",
                "text": "TWO SEPARATE FINDS",
                "visual": "Eastern Mediterranean Natural Earth II atlas locating Luxor and Uluburun",
            },
            {
                "voice": "Its tough leathery rind worked like a natural shipping crate. The full story is on the channel.",
                "text": "BUILT FOR SEA VOYAGES",
                "visual": "Macro close-up of ruby pomegranate seeds",
            },
        ],
    },
    {
        "slug": "03-history-the-3000-year-journey-of-the-pomegranate",
        "style": "history",
        "title": "How the Pomegranate Traveled 3,000 Years Across Three Continents",
        "music": "Healing.mp3",
        "caption": (
            "From wild hillsides on the Iranian Plateau to Carthage, Han China, Mexico, and California — trace the pomegranate’s 3,000-year journey in 40 seconds. "
            "Full documentary on the channel!\n\n"
            "Music: “Healing” by Kevin MacLeod (incompetech.com) CC BY 4.0.\n"
            "#pomegranate #history #silkroad #foodhistory #shorts"
        ),
        "sources": [
            "Archaeobotanical records of Punica granatum (Iranian Plateau / Caucasus origins; Early Bronze Age Jericho)",
            "Al-Andalus & Roman etymology (malum punicum -> Punica granatum -> granada); Han dynasty China (anshiliu, ~2nd c. BCE)",
            "UC ANR / UC Davis — Spanish introduction to Mexico (1500s), California missions (1769), and 'Wonderful' (1896)",
        ],
        "scenes": [
            {
                "voice": "Neither Egypt nor California is where the pomegranate began.",
                "text": "WHERE IT REALLY BEGAN",
                "visual": "Rocky sunlit pomegranate orchards in Arasbaran, Iran",
            },
            {
                "voice": "Botanists trace wild pomegranates to highlands from the Iranian plateau and the Caucasus toward northern India, spreading west by five thousand years ago.",
                "text": "IRANIAN PLATEAU · 3000 BCE",
                "visual": "Animated Natural Earth II origins map with Bronze Age pack cart",
            },
            {
                "voice": "Phoenician and Roman ships carried trees across the Mediterranean through Carthage — giving botany the name Punica granatum.",
                "text": "CARTHAGE & AL-ANDALUS",
                "visual": "Animated Mediterranean map with Phoenician sailing galley",
            },
            {
                "voice": "Eastward along Central Asian oases, the fruit reached Han dynasty China around the second century BCE, named after ancient Parthia.",
                "text": "SILK ROAD TO HAN CHINA",
                "visual": "Animated Silk Road map with Bactrian camel",
            },
            {
                "voice": "More than a thousand years later, Spanish ships brought cuttings to Mexico in the fifteen hundreds and California missions in seventeen sixty-nine.",
                "text": "SPAIN TO CALIFORNIA · 1769",
                "visual": "Animated Atlantic map with Spanish galleon and mission wagon",
            },
            {
                "voice": "Three continents and three millennia, ending in your fruit bowl. The full story is on the channel.",
                "text": "3,000 YEARS TO YOUR TABLE",
                "visual": "Fresh pomegranates stacked at a local market",
            },
        ],
    },
    {
        "slug": "04-did-you-know-the-crown-is-still-the-flower",
        "style": "did-you-know",
        "title": "That Crown on a Pomegranate Is Actually Still the Flower",
        "music": "Lasting Hope.mp3",
        "caption": (
            "The dry star-shaped crown on a ripe pomegranate isn’t a stem — it’s the exact same leathery flower calyx that held the petals in spring. "
            "Full botanical & historical documentary on the channel!\n\n"
            "Music: “Lasting Hope” by Kevin MacLeod (incompetech.com) CC BY 4.0.\n"
            "#pomegranate #botany #science #didyouknow #shorts"
        ),
        "sources": [
            "UF/IFAS Extension (MG056) — The Pomegranate: floral dimorphism & persistent calyx",
            "Horticulturae 9(1):117 — Floral biology of Punica granatum (bell-shaped male vs. vase-shaped bisexual flowers)",
        ],
        "scenes": [
            {
                "voice": "Look at the dry star-shaped crown on a pomegranate — it isn't a stem at all.",
                "text": "NOT A STEM — IT'S A FLOWER",
                "visual": "Close-up of a ripe pomegranate crown",
            },
            {
                "voice": "Each spring, glossy red buds open into crinkled orange-red petals backed by a thick, leathery red cup of five to eight pointed sepals.",
                "text": "5 TO 8 POINTED SEPALS",
                "visual": "Glossy red pomegranate flower buds opening",
            },
            {
                "voice": "Look closer and you'll spot two flower shapes on one tree: narrow bell-shaped male flowers drop off, while fuller vase-shaped blossoms set fruit.",
                "text": "TWO FLOWERS ON ONE TREE",
                "visual": "Side-by-side bell-shaped male flower and vase-shaped bisexual flower",
            },
            {
                "voice": "Once pollinated, the delicate petals fall away — leaving the swollen ovary anchored underneath that tough star-shaped calyx.",
                "text": "PETALS DROP · CALYX STAYS",
                "visual": "Young pomegranate fruit setting with flared calyx crown",
            },
            {
                "voice": "Months later, that exact flower cup becomes the dry crown — the same outline hammered into Tutankhamun's silver vase.",
                "text": "FLOWER · FRUIT · SILVER RIM",
                "visual": "Three-stage triptych comparing flower calyx, fresh crown, and silver vase rim",
            },
            {
                "voice": "Every ripe fruit still wears its spring flower. The full story is on the channel.",
                "text": "STILL WEARING ITS FLOWER",
                "visual": "Fresh whole crimson pomegranate showing crown",
            },
        ],
    },
    {
        "slug": "05-myth-fact-why-some-pomegranates-have-soft-seeds",
        "style": "myth-fact",
        "title": "Myth vs Fact: Why Some Pomegranates Have Soft Seeds",
        "music": "Lasting Hope.mp3",
        "caption": (
            "Think crunchy pomegranate seeds mean the fruit wasn’t ripe? Ripeness has almost nothing to do with it — seed crunch is pure cultivar genetics. "
            "Full documentary on the channel!\n\n"
            "Music: “Lasting Hope” by Kevin MacLeod (incompetech.com) CC BY 4.0.\n"
            "#pomegranate #mythvsfact #foodscience #cultivars #shorts"
        ),
        "sources": [
            "The Plant Journal (doi:10.1111/tpj.13625) — Pomegranate sarcotesta & lignified inner seed coat anatomy",
            "Horticulturae 11(1):38 & UC Davis — Seed hardness variation across Wonderful, Mollar de Elche (DOP), and Parfianka",
        ],
        "scenes": [
            {
                "voice": "Myth: if a pomegranate has hard, crunchy seeds, it was picked too early.",
                "text": "MYTH: CRUNCHY = UNRIPE?",
                "visual": "Macro close-up of sparkling ruby pomegranate beads",
            },
            {
                "voice": "Fact: seed crunch has almost nothing to do with ripeness — it comes down to genetics.",
                "text": "FACT: IT'S PURE GENETICS",
                "visual": "Opened pomegranate showing stacked chambers of ruby beads",
            },
            {
                "voice": "Each ruby bead has a juicy outer coat called a sarcotesta, wrapped around a firmer woody inner seed coat strengthened with lignin.",
                "text": "JUICY COAT + WOODY CORE",
                "visual": "Close-up of translucent ruby sarcotesta surrounding inner seed",
            },
            {
                "voice": "Growers have bred huge differences: California's Wonderful has crisp tart juice and firmer cores, while Spain's Mollar de Elche stays pale, sweet, and remarkably soft-seeded.",
                "voice_tts": "Growers have bred huge differences: California's Wonderful has crisp tart juice and firmer cores, while Spain's Mollar de Elchay stays pale, sweet, and remarkably soft-seeded.",
                "text": "WONDERFUL VS MOLLAR",
                "visual": "Three-cultivar comparison card with US, Spain, and Turkmenistan flags",
            },
            {
                "voice": "And Parfianka, bred in Turkmenistan, balances bright ruby sweetness with a gentle, easy-to-chew crunch.",
                "text": "PARFIANKA · TENDER CRUNCH",
                "visual": "Side-by-side Wonderful deep red vs pale blush Mollar de Elche",
            },
            {
                "voice": "So if you hate woody seeds, don't wait — switch varieties. The full story is on the channel.",
                "text": "SWITCH THE VARIETY",
                "visual": "Bowl of fresh glossy ruby pomegranate seeds",
            },
        ],
    },
    {
        "slug": "06-myth-fact-pomegranates-never-ripen-on-your-counter",
        "style": "myth-fact",
        "title": "Why Pomegranates Never Ripen on Your Kitchen Counter",
        "music": "Lasting Hope.mp3",
        "caption": (
            "Unlike bananas or pears, pomegranates are non-climacteric — they gain zero extra sugar after harvest! Here’s how growers time the exact window before late rain splits the rind.\n\n"
            "Music: “Lasting Hope” by Kevin MacLeod (incompetech.com) CC BY 4.0.\n"
            "#pomegranate #kitchenfacts #foodscience #mythvsfact #shorts"
        ),
        "sources": [
            "UC Davis Postharvest Technology Center — Pomegranate Produce Facts (non-climacteric biology, 15–17° Brix maturity, late-season rain cracking)",
        ],
        "scenes": [
            {
                "voice": "Myth: leave a sour pomegranate on your counter for a week and it will finish ripening.",
                "text": "MYTH: IT RIPENS AT HOME?",
                "visual": "Whole ripe crimson pomegranate on studio surface",
            },
            {
                "voice": "Fact: pomegranates are non-climacteric — unlike a banana or a pear, they gain zero extra sugar once picked.",
                "text": "FACT: ZERO EXTRA SUGAR",
                "visual": "Sunlit autumn pomegranate orchard ready for harvest",
            },
            {
                "voice": "That means growers have to wait until the rounded sides flatten slightly and juice tests reach fifteen to seventeen degrees Brix.",
                "text": "15 TO 17 DEGREES BRIX",
                "visual": "Ripe deep-red pomegranates hanging heavy on tree branch",
            },
            {
                "voice": "Wait too long, though, and dry late-summer soil hit by sudden rain swells the juicy seeds faster than the tough skin can stretch.",
                "text": "TOO MUCH RAIN = SPLIT RIND",
                "visual": "Ripe pomegranate cracked open right on the tree branch",
            },
            {
                "voice": "At the market, pick fruit that feels heavy for its size with flat-sided curves — that's as sweet as it will ever get.",
                "text": "PICK HEAVY & FLAT-SIDED",
                "visual": "Stacked pomegranates at a local market",
            },
            {
                "voice": "Now you know what to look for next time you shop. The full story is on the channel.",
                "text": "PICK RIGHT THE FIRST TIME",
                "visual": "Cut ripe pomegranate on warm wooden kitchen board",
            },
        ],
    },
    {
        "slug": "07-people-open-a-pomegranate-with-zero-mess",
        "style": "people",
        "title": "How to Open a Pomegranate With Zero Red Juice Spray",
        "music": "Healing.mp3",
        "caption": (
            "Stop cutting straight through the middle of a pomegranate. Follow its hidden outer ridges, pry it open like a flower, and let cold water float the bitter pith away!\n\n"
            "Music: “Healing” by Kevin MacLeod (incompetech.com) CC BY 4.0.\n"
            "#pomegranate #kitchentips #cookinghack #foodscience #shorts"
        ),
        "sources": [
            "University of Illinois Extension — Cut pomegranates with confidence (scoring ridges & cold-water density separation)",
            "UC Master Food Preserver Program — Gentle juicing & 4:1 pomegranate molasses reduction",
        ],
        "scenes": [
            {
                "voice": "If opening a pomegranate sprays red juice across your kitchen, you're cutting against its architecture.",
                "text": "STOP SPRAYING RED JUICE",
                "visual": "Fresh cut pomegranate on wooden kitchen cutting board",
            },
            {
                "voice": "First, look around the crown — subtle outer ridges line up directly over the pale white membranes inside.",
                "text": "STEP 1 · SCORE THE RIDGES",
                "visual": "Top-down pomegranate crown with shallow scoring guides",
            },
            {
                "voice": "Lift a shallow circle around the crown, slice only through the leathery rind down each ridge, and pry the wedges apart like a flower.",
                "text": "STEP 2 · PRY LIKE A FLOWER",
                "visual": "Pomegranate pried open into clean flower-like wedges",
            },
            {
                "voice": "Drop the loosened beads into cold water: airy white pith floats to the top while dense, juicy seeds sink cleanly to the bottom.",
                "text": "STEP 3 · FLOAT THE PITH",
                "visual": "Animated cold-water bowl separating floating white pith from sinking ruby seeds",
            },
            {
                "voice": "Skim the pith away, drain through a sieve, and you have bright ruby beads — or simmer four cups of strained juice down into glossy pomegranate molasses.",
                "text": "4 CUPS -> 1 CUP MOLASSES",
                "visual": "Slow reduction from backlit ruby juice to dark glossy pomegranate molasses",
            },
            {
                "voice": "Zero stained countertops, and every drop stays inside the bead. The full story is on the channel.",
                "text": "CLEAN CUT · ZERO MESS",
                "visual": "Glossy pomegranate molasses on porcelain spoon",
            },
        ],
    },
]


def _word_timings(text: str, start: float, end: float) -> list[dict]:
    """Compute smooth weighted word-level timestamps spanning [start, end] for karaoke captions."""
    words = text.strip().split()
    if not words:
        return []
    # Weight each word by character length + small pause weight for punctuation
    weights = []
    for w in words:
        clean = re.sub(r"[^A-Za-z0-9]", "", w)
        wt = max(2.0, float(len(clean))) + (2.5 if w.endswith((".", "!", "?", "—")) else 1.2 if w.endswith((",", ":", ";")) else 0.0)
        weights.append(wt)
    tot = sum(weights)
    dur = max(0.2, end - start)
    t = start
    out = []
    for w, wt in zip(words, weights):
        d = dur * (wt / tot)
        out.append({"text": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def main():
    t0 = time.time()
    cfg_base = json.loads((PROJ / "output" / "Onyx" / "voice.json").read_text(encoding="utf-8"))
    cfg = {**cfg_base, "pad_start": 0.0, "pad_end": 0.0}
    studio.kokoro(print)

    for spec in SHORTS_SPEC:
        sd = SHORTS_DIR / spec["slug"]
        (sd / "work").mkdir(parents=True, exist_ok=True)
        print(f"\n=== VOICE: {spec['slug']} ===", flush=True)

        pieces = [np.zeros(int(SR * 0.25), dtype=np.float32)]
        times = []
        words_per_scene = []
        t = 0.25
        gap = 0.30

        for idx, sc in enumerate(spec["scenes"], 1):
            spoken = sc.get("voice_tts", sc["voice"]).strip()
            wav, sr = studio.synth([(spoken, 0.0)], cfg)
            assert sr == SR
            dur = len(wav) / SR
            st, en = t, t + dur
            times.append({"scene": idx, "start": round(st, 3), "end": round(en, 3), "voice": sc["voice"]})
            words_per_scene.append(_word_timings(sc["voice"], st, en))
            pieces += [wav.astype(np.float32), np.zeros(int(SR * gap), dtype=np.float32)]
            t += dur + gap
            print(f"  scene {idx}: {dur:4.2f}s ({st:5.2f}–{en:5.2f}s)", flush=True)

        pieces.append(np.zeros(int(SR * 0.40), dtype=np.float32))
        voice_m4a = sd / "voice.m4a"
        studio.write_m4a(np.concatenate(pieces), SR, voice_m4a, cfg["loudness"], constant_level=cfg.get("delivery") == "story")
        (sd / "timings.json").write_text(json.dumps(times, indent=2), encoding="utf-8")
        (sd / "work" / "word-observations.json").write_text(json.dumps(words_per_scene, indent=2), encoding="utf-8")

        short_data = {
            "id": spec["slug"],
            "style": spec["style"],
            "title": spec["title"],
            "music": spec["music"],
            "caption": spec["caption"],
            "sources": spec["sources"],
            "voice": cfg["voice"],
            "voice_name": cfg["voice"],
            "speed": cfg["speed"],
            "created": time.strftime("%Y-%m-%d %H:%M"),
            "scenes": [{"voice": s["voice"], "text": s["text"], "visual": s["visual"]} for s in spec["scenes"]],
        }
        (sd / "short.json").write_text(json.dumps(short_data, ensure_ascii=False, indent=2), encoding="utf-8")

        md_lines = [f"# {spec['title']}", "", f"Style: {spec['style']}", ""]
        for i, s in enumerate(spec["scenes"], 1):
            md_lines += [f"## Scene {i}", f"- Voice: {s['voice']}", f"- On screen: {s['text']}", f"- Visual: {s['visual']}", ""]
        md_lines += ["## Caption", spec["caption"], "", "## Sources"] + [f"- {x}" for x in spec["sources"]]
        (sd / "script.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

        tot_s = vidgen.duration(voice_m4a)
        print(f"  [OK] {voice_m4a.name}: {tot_s:.2f}s", flush=True)

    print(f"\n=== ALL 7 VOICES SYNTHESIZED in {time.time() - t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()

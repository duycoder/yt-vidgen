"""
_step1_create_voices.py - Create all 7 Durian YouTube Short folders, record clean buzz-free
Kokoro am_puck voices (via shorts.make_voice), and compute energy-aligned word timings for
3-word karaoke captions.
"""
from __future__ import annotations

import json
import math
import re
import subprocess as sp
import sys
from pathlib import Path

import numpy as np

REPO = Path(r"d:\MMO\social tools\yt-vidgen")
PROJ = REPO / "projects" / "Durian - Producer Cut"
sys.path.insert(0, str(REPO))

import shorts  # noqa: E402

LONG_TITLE = "Why Do People Love a Fruit That Smells Like Onions?"

SHORTS_SPEC = [
    {
        "slug_override": "01-did-you-know-the-fruit-that-evacuated-a-library",
        "style": "did-you-know",
        "title": "The Fruit That Evacuated a Library",
        "upload_title": "A Single Fruit Evacuated an Entire Library 🤯 #shorts",
        "hook": "In twenty eighteen, a suspected gas leak emptied an entire university library in Melbourne.",
        "idea": "In 2018, a rotting durian left in a cupboard triggered a suspected gas leak evacuation at RMIT's library in Melbourne—yet across Southeast Asia, travelers cross borders just to eat it at peak ripeness.",
        "caption": (
            "In 2018, hundreds of people evacuated a university library in Melbourne over a suspected gas leak—and "
            "firefighters tracked the smell straight to one rotting durian in a cupboard. Yet people fly across Asia just to eat it!\n\n"
            "▶ Watch the full story: [LONG VIDEO LINK]\n\n"
            "#Durian #DidYouKnow #FoodScience #StrangeFood #Shorts"
        ),
        "pinned_comment": "Would you evacuate the room—or pull up a chair? 🏃‍♂️ vs 🍽️\n▶ Watch the full story: [LONG VIDEO LINK]",
        "music": "Classical/Satie - Gnossienne No 1.mp3",
        "scenes": [
            {
                "voice": "In twenty eighteen, a suspected gas leak forced hundreds of people out of a university library in Melbourne.",
                "text": "GAS LEAK AT A LIBRARY?!",
                "visual": "University library evacuation in Melbourne with fire truck parked outside.",
            },
            {
                "voice": "Firefighters walked down the aisles and tracked the smell straight to a closed cupboard.",
                "text": "FIREFIGHTERS FOUND THIS",
                "visual": "Firefighter in full gear opening a wooden cupboard inside a quiet library.",
            },
            {
                "voice": "Inside wasn't a broken pipe at all. It was a single rotting durian.",
                "text": "ONE ROTTING DURIAN",
                "visual": "Spiky rotting durian resting inside a dark wooden cupboard beside old books.",
            },
            {
                "voice": "Yet across Southeast Asia, people happily book flights just to eat the exact same fruit.",
                "text": "YET PEOPLE FLY FOR IT",
                "visual": "Misty green tropical hills of Penang, Malaysia at dawn.",
            },
            {
                "voice": "Freshly opened in Penang, its golden pods fold like rich custard—sweet, bitter, and intensely savory.",
                "text": "FRESH AT PEAK RIPENESS",
                "visual": "Bare hands splitting open a fresh spiky durian to reveal glossy golden pods.",
            },
            {
                "voice": "Same fruit, same spiky shell—completely different reputation. Would you try it? The full story is on the channel.",
                "text": "WOULD YOU TRY IT?",
                "visual": "Whole spiky ripe durian resting on weathered orchard wood in warm sunlight.",
            },
        ],
        "sources": [
            "TIME (2018) — Rotting durian in a cupboard triggered a suspected gas leak evacuation at RMIT University library in Melbourne (https://time.com/5259241/rotting-durian-gas-leak-scare-rmit-library/).",
            "Long video script (texts/script.md), Part 01 & Part 02 — Fresh Penang durian pods open into soft, custard-like flesh people travel across Southeast Asia to taste.",
        ],
    },
    {
        "slug_override": "02-did-you-know-two-chemicals-recreated-durians-smell",
        "style": "did-you-know",
        "title": "Two Chemicals Recreated Durian's Smell",
        "upload_title": "Scientists Recreated Durian's Smell With 2 Chemicals 🧪 #shorts",
        "hook": "How many chemicals does it take to recreate the smell of durian in a lab?",
        "idea": "In a 2017 food-chemistry study on Monthong durian (Li, Schieberle & Steinhaus, PubMed 28024392), just two key odorants—one fruity ester and one roasted-onion sulfur compound—reproduced the fruit's overall aroma.",
        "caption": (
            "Durian's smell sounds impossible to explain until you check the chemistry: researchers testing Monthong durian "
            "reproduced its overall aroma with just TWO key compounds—sweet fruit and roasted onion.\n\n"
            "▶ Watch the full story: [LONG VIDEO LINK]\n\n"
            "#Durian #FoodScience #Chemistry #DidYouKnow #Shorts"
        ),
        "pinned_comment": "Apple pie + French onion soup in one fruit: genius or chaos? 🥧🧅\n▶ Watch the full story: [LONG VIDEO LINK]",
        "music": "Classical/Bach - Cello Suite No 1 Prelude.mp3",
        "scenes": [
            {
                "voice": "How many chemicals does it take to recreate the smell of durian in a lab?",
                "text": "RECREATING DURIAN'S SMELL",
                "visual": "Golden Monthong durian pods beside a spiky shell wedge on dark slate.",
            },
            {
                "voice": "Food chemists took a popular variety called Monthong and broke down every scent molecule inside its flesh.",
                "text": "A WALL OF SCENT BOTTLES",
                "visual": "Rows of amber laboratory scent vials lined across illuminated shelves.",
            },
            {
                "voice": "Out of a whole wall of bottles, how many did they need for its overall aroma? Just two.",
                "text": "THE ANSWER: JUST TWO",
                "visual": "Two small clear laboratory glass vials standing side by side on a bench.",
            },
            {
                "voice": "One smelled like sweet tropical fruit. The other was a sulfur compound that smelled like roasted onions.",
                "text": "SWEET FRUIT + ROASTED ONION",
                "visual": "Split view of tropical fruits beside a caramelized roasted onion in a cast-iron skillet.",
            },
            {
                "voice": "Real durian holds many more compounds, yet picture an apple pie cooling right next to simmering French onion soup.",
                "text": "APPLE PIE + ONION SOUP",
                "visual": "Split view of a golden lattice apple pie beside dark caramelized onions simmering in a Dutch oven.",
            },
            {
                "voice": "Both smells are delicious—just maybe in separate rooms. Would you take a bite? The full story is on the channel.",
                "text": "SEPARATE ROOMS PLEASE",
                "visual": "Laboratory glass pipette dropping golden extract onto durian flesh in a petri dish.",
            },
        ],
        "sources": [
            "Li, Schieberle & Steinhaus (2017), Journal of Agricultural and Food Chemistry — Characterization of the major odor-active compounds in Thai Monthong durian pulp; mixing the fruity ester and roasted-onion sulfur compound at natural concentrations reproduced the overall aroma (https://pubmed.ncbi.nlm.nih.gov/28024392/).",
            "Long video script (texts/script.md), Part 03 — Real Monthong contains many additional aroma compounds beyond those two primary odorants.",
        ],
    },
    {
        "slug_override": "03-myth-fact-why-your-brain-flips-on-durian",
        "style": "myth-fact",
        "title": "Why Your Brain Flips on Durian",
        "upload_title": "Why Durian Smells Awful—Then Tastes Like Custard 🧠 #shorts",
        "hook": "Myth: if a fruit smells like onions, it has to taste awful too.",
        "idea": "Psychologist Paul Rozin's 1982 olfactory duality paper (PubMed 7110896) explains why foods like Limburger cheese and durian smell alarming when sniffed from outside (orthonasal) yet flip to deep, rich flavor inside the mouth (retronasal).",
        "caption": (
            "Why do millions of people crave a fruit that makes newcomers step back? In 1982, psychologist Paul Rozin "
            "showed that your nose actually smells in TWO directions—and your brain flips the signal once you chew.\n\n"
            "▶ Watch the full story: [LONG VIDEO LINK]\n\n"
            "#Durian #MythVsFact #FoodScience #BrainScience #Shorts"
        ),
        "pinned_comment": "Have you ever loved a pungent food once it hit your mouth? 🧀🍈\n▶ Watch the full story: [LONG VIDEO LINK]",
        "music": "Ambient/Long Note Two.mp3",
        "scenes": [
            {
                "voice": "Myth: if a fruit smells like sharp onions, it has to taste awful too.",
                "text": "MYTH: BAD SMELL = BAD TASTE",
                "visual": "Fingers lifting a glossy golden pod of creamy durian flesh from its shell.",
            },
            {
                "voice": "In nineteen eighty-two, psychologist Paul Rozin pointed out that humans actually smell in two directions.",
                "text": "YOUR NOSE SMELLS TWO WAYS",
                "visual": "Scientific profile diagram showing orthonasal outside-air pathway vs retronasal mouth-up pathway.",
            },
            {
                "voice": "Sniffing outside air—just like smelling Limburger cheese across a table—can trigger a quick warning.",
                "text": "THE LIMBURGER EFFECT",
                "visual": "Washed-rind Limburger cheese resting on a wooden board.",
            },
            {
                "voice": "Fact: put durian in your mouth, and the exact same aroma rises from behind your throat, now blended with sweet cream.",
                "text": "FACT: MOUTH FLIPS THE SIGNAL",
                "visual": "Split cream puff overflowing with rich golden custard.",
            },
            {
                "voice": "Your brain flips the very same molecules from stay back to deep, layered flavor.",
                "text": "STAY BACK → DEEP FLAVOR",
                "visual": "Diagram contrasting outside warning signal flipping into rich layered retronasal flavor.",
            },
            {
                "voice": "Once you get past your own nose, that flip can happen fast. Would you trust your mouth? The full story is on the channel.",
                "text": "TRUST YOUR MOUTH?",
                "visual": "Opened ripe durian resting on a wooden orchard table overlooking green hills.",
            },
        ],
        "sources": [
            "Paul Rozin (1982), 'Taste-smell confusions' and the duality of the olfactory sense, Perception & Psychophysics 31(4):397–401 (https://pubmed.ncbi.nlm.nih.gov/7110896/).",
            "Part 03b script & fact sheet — Contrasts orthonasal outside sniffing (using Rozin's Limburger cheese example) with retronasal aroma rising from the mouth blended with sweetness and cream.",
        ],
    },
    {
        "slug_override": "04-history-the-1869-explorer-who-changed-his-mind",
        "style": "history",
        "title": "The 1869 Explorer Who Changed His Mind",
        "upload_title": "The 1869 Explorer Who Called Durian 'Worth the Voyage' 🧭 #shorts",
        "hook": "In the eighteen hundreds, a British explorer couldn't stand the smell of durian.",
        "idea": "British naturalist Alfred Russel Wallace refused durian in Malacca, finally tried a ripe fallen fruit outdoors in Borneo, documented Dayak salted durian in jars and bamboo, and in 1869 called eating it 'worth the voyage.'",
        "caption": (
            "In the 1800s, naturalist Alfred Russel Wallace couldn't get past durian's smell in Malacca—until he tried a fresh "
            "fallen fruit in Borneo. His 1869 tasting notes still sound wild today.\n\n"
            "▶ Watch the full story: [LONG VIDEO LINK]\n\n"
            "#Durian #FoodHistory #Borneo #HistoryShorts #Shorts"
        ),
        "pinned_comment": "Custard, almonds, cream cheese, onion sauce, and sherry—would you order Wallace's dessert? 🍨🧅\n▶ Watch the full story: [LONG VIDEO LINK]",
        "music": "Classical/Chopin - Nocturne in C-sharp minor.mp3",
        "scenes": [
            {
                "voice": "In the eighteen hundreds, British naturalist Alfred Russel Wallace couldn't bring himself to eat durian in Malacca.",
                "text": "1869: HE REFUSED TO EAT IT",
                "visual": "Archival 1869 portrait of naturalist Alfred Russel Wallace.",
            },
            {
                "voice": "Then in Borneo, he found a ripe one on the ground outdoors, took a bite, and was completely sold.",
                "text": "ONE BITE IN BORNEO",
                "visual": "Marianne North's 1876 oil painting of a durian tree in Sarawak, Borneo.",
            },
            {
                "voice": "He also saw Borneo's Dayak people salting durian in jars and bamboo to enjoy with rice past harvest season.",
                "text": "DAYAK SALTED DURIAN",
                "visual": "1861 historical lithograph of a Dayak riverside village on the coast of Borneo.",
            },
            {
                "voice": "In eighteen sixty-nine, he described fresh durian as rich almond custard, cream cheese, onion sauce, and sherry.",
                "text": "CUSTARD + ONION SAUCE?!",
                "visual": "Four-panel tasting board showing golden custard, cream cheese, caramelized onion sauce, and amber sherry.",
            },
            {
                "voice": "His verdict for readers back home? Eating durian was worth a voyage across the world.",
                "text": "WORTH THE VOYAGE",
                "visual": "Alfred Russel Wallace's 1869 fold-out map of the Malay Archipelago.",
            },
            {
                "voice": "Just one rule: you had to be there when it fell. Would you make the trip? The full story is on the channel.",
                "text": "WOULD YOU MAKE THE TRIP?",
                "visual": "Spiky durians hanging high overhead in a tropical orchard canopy.",
            },
        ],
        "sources": [
            "Alfred Russel Wallace (1869), The Malay Archipelago, Project Gutenberg #2530 (https://www.gutenberg.org/cache/epub/2530/pg2530-images.html).",
            "Long video script (texts/script.md), Part 04 — Wallace's Malacca hesitation, Borneo conversion, Dayak salted durian in jars and bamboo eaten with rice, tasting description, and 'worth the voyage' verdict.",
        ],
    },
    {
        "slug_override": "05-people-why-growers-put-seat-belts-on-durians",
        "style": "people",
        "title": "Why Growers Put Seat Belts on Durians",
        "upload_title": "Why Durian Farmers Put 'Seat Belts' on Fruit 🪢 #shorts",
        "hook": "Look up in a Penang durian orchard, and you'll spot strings tied to the fruit.",
        "idea": "On steep Penang hills, growers stretch catch nets beneath trees and tie strings from prized durian stems over branches so naturally ripe fruit drops and hangs safely—because cutting early loses flavor and quality.",
        "caption": (
            "Why would someone climb a tall tree just to tie a 'seat belt' onto a single spiky fruit? In Penang's hillside "
            "orchards, waiting for natural ripeness is everything.\n\n"
            "▶ Watch the full story: [LONG VIDEO LINK]\n\n"
            "#Durian #Penang #Farming #FoodCraft #Shorts"
        ),
        "pinned_comment": "Would you wait for a naturally dropped orchard durian? 🌳🍈\n▶ Watch the full story: [LONG VIDEO LINK]",
        "music": "Classical/Grieg - Morning Mood.mp3",
        "scenes": [
            {
                "voice": "Look under the trees in Penang's hillside orchards, and you'll see nets stretched across the slope.",
                "text": "NETS UNDER EVERY TREE",
                "visual": "Misty Penang hillside orchard with dark catching nets stretched beneath tall durian trees.",
            },
            {
                "voice": "When a ripe durian drops on a steep hill, it can bounce and roll downhill before things get expensive.",
                "text": "CATCHING FALLING FRUIT",
                "visual": "Animated hillside orchard diagram showing a ripe durian falling, rolling, and landing in a flexing catch net.",
            },
            {
                "voice": "For prized fruit, growers even tie a string from the stem over the branch—a tiny seat belt so it hangs safely.",
                "text": "SEAT BELTS FOR DURIANS",
                "visual": "Animated botanical stem-tie diagram showing a golden tether holding a detached durian mid-air.",
            },
            {
                "voice": "Sure, you could cut durians down early. Plenty do—but pick too soon, and you lose flavor and quality.",
                "text": "PICK EARLY = LOST FLAVOR",
                "visual": "Mature spiky green durian hanging naturally from a high orchard branch.",
            },
            {
                "voice": "That's why fans fly in from Singapore and Hong Kong just to eat fruit that fell on its own.",
                "text": "DROPPED AT PEAK RIPENESS",
                "visual": "Freshly opened ripe Penang durian halves showing rich golden pods.",
            },
            {
                "voice": "All that climbing for one perfect morning basket. Worth the effort? The full story is on the channel.",
                "text": "WORTH THE CLIMB?",
                "visual": "Woven morning harvest basket brimming with freshly gathered durians.",
            },
        ],
        "sources": [
            "Leo Mariani, Penang durian orchard ethnography, Revue d'ethnoecologie (https://journals.openedition.org/ethnoecologie/pdf/3869).",
            "Chulalongkorn University — Durian harvest timing and flavor/quality loss when cut too early (https://www.chula.ac.th/en/highlight/50923/).",
            "Long video script (texts/script.md), Part 05 — Penang hillside nets, stem-to-branch ties ('seat belt'), and travelers arriving from Singapore and Hong Kong.",
        ],
    },
    {
        "slug_override": "06-people-how-a-durian-expert-reads-the-shell",
        "style": "people",
        "title": "How a Durian Expert Reads the Shell",
        "upload_title": "How a Penang Grower Reads a Durian Before Opening It 🎧 #shorts",
        "hook": "Before making a single cut, a Penang durian grower already knows what's inside.",
        "idea": "In Leo Mariani's Penang orchard ethnography, grower Tim reads spike spacing, stem sap, weight, shakes for loose flesh inside padded rooms, taps for a hollow sound, and matches eaters to varieties like D11 or Musang King.",
        "caption": (
            "How do you judge a fruit locked inside spiky armor without cutting it open? Penang grower Tim checks the spikes, "
            "shakes the shell, taps for a hollow note, and matches every palate from sweet D11 to creamy Musang King.\n\n"
            "▶ Watch the full story: [LONG VIDEO LINK]\n\n"
            "#Durian #MusangKing #Penang #FoodExpert #Shorts"
        ),
        "pinned_comment": "Team sweet D11 🍯 or Team creamy-bitter Musang King 👑?\n▶ Watch the full story: [LONG VIDEO LINK]",
        "music": "Ambient/Heartwarming.mp3",
        "scenes": [
            {
                "voice": "Before making a single cut, a skilled Penang grower already knows what's hiding inside a durian.",
                "text": "READING A SPIKY SHELL",
                "visual": "Orchard grower tapping a spiky green durian with a wooden stick in morning light.",
            },
            {
                "voice": "He reads the spacing between the spikes, checks the sap on the stem, and weighs the fruit in his hands.",
                "text": "SPIKES, SAP & WEIGHT",
                "visual": "Close-up of sunlit whole spiky durian shells stacked fresh from the orchard.",
            },
            {
                "voice": "Then he gives it a shake—listening as ripe flesh pulls gently away from its padded rooms.",
                "text": "FEEL THE FLESH MOVE",
                "visual": "Durian split open into tidy white padded pockets cradling golden pods.",
            },
            {
                "voice": "Next comes the tap. A dull thud waits for later; he's listening for a clean hollow sound, then sniffing the shell.",
                "text": "DULL THUD VS HOLLOW TAP",
                "visual": "Grower's hands holding and tapping the spiky shell closely.",
            },
            {
                "voice": "At a stand, you can even pick your style—soft, sweet D eleven, or creamy, slightly bitter Musang King.",
                "text": "D11 VS MUSANG KING",
                "visual": "Side-by-side tasting card comparing D11 (soft, sticky, sweet) with Musang King (creamy, bitter edge).",
            },
            {
                "voice": "Every shell tells a different story. Which variety would you choose first? The full story is on the channel.",
                "text": "WHICH ONE FIRST?",
                "visual": "Busy Southeast Asian durian fruit stand displaying baskets and Musang King signage.",
            },
        ],
        "sources": [
            "Leo Mariani, Penang durian orchard ethnography, Revue d'ethnoecologie — Grower Tim checking spike spacing, stem sap, weight, shaking for loosened flesh, tapping for hollow vs. dull sound, and smelling the shell (https://journals.openedition.org/ethnoecologie/pdf/3869).",
            "Penang Global Tourism, Durian Variety Guide — D11 (soft, sticky, sweet) and Musang King (creamy with bitter edge) profiles (https://mypenang.gov.my/uploads/downloads/DurianBrochure.pdf).",
        ],
    },
    {
        "slug_override": "07-myth-fact-why-durian-is-banned-on-singapore-trains",
        "style": "myth-fact",
        "title": "Why Durian Is Banned on Singapore Trains",
        "upload_title": "Why Durian Is Banned on Singapore Subways 🚫🚇 #shorts",
        "hook": "In Singapore, durian sits right beside flammable goods on the subway rules sign.",
        "idea": "Singapore's MRT posts a famous No Durians symbol and individual hotels like Orchid Hotel disallow it indoors—not because people hate it, but because its aroma clings so fiercely while open-air durian stands stay packed every night.",
        "caption": (
            "On Singapore's subway, a red-crossed durian sits right alongside smoking and flammable goods—and some hotels "
            "bar it indoors too. Yet step outside at night and durian tables are packed! Here's why.\n\n"
            "▶ Watch the full story: [LONG VIDEO LINK]\n\n"
            "#Durian #Singapore #MythVsFact #TravelFacts #Shorts"
        ),
        "pinned_comment": "When you slide the last durian piece to your friend—are you secretly hoping they say no? 👀\n▶ Watch the full story: [LONG VIDEO LINK]",
        "music": "Ambient/Healing.mp3",
        "scenes": [
            {
                "voice": "In Singapore's subway, a little picture of a durian sits right next to no smoking and no flammable goods.",
                "text": "BANNED ON SINGAPORE TRAINS",
                "visual": "Singapore MRT wall sign displaying the red-crossed No Durians icon alongside train rules.",
            },
            {
                "voice": "Myth: those train bans and hotel rules—like at Orchid Hotel—exist because locals hate the fruit.",
                "text": "MYTH: LOCALS HATE DURIAN",
                "visual": "Modern Singapore hotel district towers at dusk.",
            },
            {
                "voice": "Fact: durian is wildly loved—its smell just clings to closed air, so fans gather at open-air night stands instead.",
                "text": "FACT: OPEN-AIR NIGHT STANDS",
                "visual": "Glowing Singapore night durian stall piled high with spiky fruits and diners at outdoor tables.",
            },
            {
                "voice": "And once you start eating, growers say a second bite from the same shell can taste richer than the first.",
                "text": "THE SECOND-BITE SHIFT",
                "visual": "Grower tasting a golden pod of durian thoughtfully at an orchard table.",
            },
            {
                "voice": "So imagine you've got a train to catch, a hotel to reach, and one golden piece left on the plate.",
                "text": "ONE LAST PIECE LEFT",
                "visual": "Hand sliding a white plate holding one glossy golden piece of durian across a dark table.",
            },
            {
                "voice": "You offer it to your friend—be honest, are you hoping they say no? The full story is on the channel.",
                "text": "HOPING THEY SAY NO?",
                "visual": "Creamy golden durian pieces glowing on a dark evening table.",
            },
        ],
        "sources": [
            "Singapore MRT prohibition signage (Wikimedia Commons, CC BY-SA 4.0) — No Durians icon alongside no smoking, no eating/drinking, and no flammable goods.",
            "Orchid Hotel Singapore official hotel policies — Durian not permitted inside hotel premises (https://www.orchidhotel.com.sg/hotel-policies).",
            "Long video script (texts/script.md), Part 07 & Part 08 — Second-bite flavor shift and Singapore night stand finale.",
        ],
    },
]


def _syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(groups))


def decode_mono_pcm(audio_path: Path, sr: int = 16000) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(audio_path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    raw = sp.check_output(cmd)
    return np.frombuffer(raw, dtype=np.float32)


def align_scene_words(pcm: np.ndarray, sr: int, start_s: float, end_s: float, text: str) -> list[dict]:
    """
    Compute tightly synced word timestamps inside [start_s, end_s] using actual voice RMS activity
    (trims leading/trailing silence and snaps clause boundaries to real audio pauses + syllable weights).
    """
    tokens = [w for w in text.strip().split() if w]
    if not tokens:
        return []

    i0 = max(0, int(round(start_s * sr)))
    i1 = min(len(pcm), int(round(end_s * sr)))
    seg = pcm[i0:i1]

    # 10ms RMS envelope
    hop = sr // 100
    n_hops = max(1, len(seg) // hop)
    rms = np.array([float(np.sqrt(np.mean(seg[k * hop:(k + 1) * hop] ** 2))) for k in range(n_hops)], dtype=np.float32)
    peak = float(np.max(rms)) if len(rms) else 0.0
    thr = max(0.008, peak * 0.08)

    active = np.where(rms >= thr)[0]
    if len(active) >= 2:
        t0 = start_s + (int(active[0]) * 0.01)
        t1 = start_s + ((int(active[-1]) + 1) * 0.01)
        t1 = min(end_s, max(t0 + 0.15, t1))
    else:
        t0, t1 = start_s, end_s

    # Assign phonetic duration weight per word + punctuation breath weight
    weights = []
    for idx, tok in enumerate(tokens):
        syl = _syllables(tok)
        base = 0.85 + 0.95 * syl
        # Add realistic pause weight AFTER punctuation
        pause = 0.0
        if idx < len(tokens) - 1:
            if tok.endswith((".", "!", "?")):
                pause = 2.6
            elif tok.endswith(("—", ":", ";")):
                pause = 1.8
            elif tok.endswith(","):
                pause = 1.2
        weights.append((base, pause))

    tot_w = sum(b + p for b, p in weights)
    span = max(0.15, t1 - t0)
    cur = t0
    out = []
    for tok, (b, p) in zip(tokens, weights):
        w_dur = span * (b / tot_w)
        p_dur = span * (p / tot_w)
        w_start = round(cur, 3)
        w_end = round(cur + w_dur, 3)
        out.append({"text": tok, "start": w_start, "end": w_end})
        cur += w_dur + p_dur
    if out:
        out[-1]["end"] = round(t1, 3)
    return out


def main():
    sroot = PROJ / "shorts"
    sroot.mkdir(exist_ok=True)
    summary = []
    for idx, spec in enumerate(SHORTS_SPEC, 1):
        sd = sroot / spec["slug_override"]
        sd.mkdir(exist_ok=True)
        (sd / "work").mkdir(exist_ok=True)
        data = {
            "id": sd.name,
            "style": spec["style"],
            "title": spec["title"],
            "upload_title": spec["upload_title"],
            "caption": spec["caption"],
            "pinned_comment": spec["pinned_comment"],
            "idea": spec["idea"],
            "hook": spec["hook"],
            "music": spec["music"],
            "voice": "am_puck",
            "speed": 0.98,
            "scenes": spec["scenes"],
            "sources": spec["sources"],
        }
        shorts.save(sd, data)
        print(f"\n=== [{idx}/7] Recording voice: {sd.name} ===", flush=True)
        dur = shorts.make_voice(PROJ, sd, log=print)
        # Re-save metadata fields preserved alongside voice_name
        saved = shorts.load(sd)
        for k in ("upload_title", "pinned_comment", "music"):
            saved[k] = data[k]
        shorts.save(sd, saved)

        # Energy-aligned word observations
        pcm = decode_mono_pcm(sd / "voice.m4a")
        times = json.loads((sd / "timings.json").read_text(encoding="utf-8"))
        words_all = [
            align_scene_words(pcm, 16000, t["start"], t["end"], t["voice"])
            for t in times
        ]
        (sd / "work" / "word-observations.json").write_text(
            json.dumps(words_all, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        summary.append((sd.name, round(dur, 2), len(times)))

    print("\n=== ALL 7 VOICES RECORDED ===", flush=True)
    for name, dur, n_sc in summary:
        print(f"  {name}: {dur:.2f}s ({n_sc} scenes)", flush=True)


if __name__ == "__main__":
    main()

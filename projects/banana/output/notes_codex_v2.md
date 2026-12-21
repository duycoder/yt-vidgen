# The Banana Wars re-edit

The revised master runs **14:33.621** at 1920 × 1080 and 30 fps, with H.264 video and the source AAC narration.

## Opening · 0:00–0:14

The opening keeps the original newspaper, archival photograph, “Guatemala, 1952” and “Guatemala, 1954” cards, fades, and cut timing. All 420 opening frames match the source pixel for pixel.

## Railway title · 3:23–3:27

The title now reads “Central Valley → Limón.” The right arrow uses Times New Roman Bold. The surrounding lettering stays in Georgia Bold with the original placement and fade. The corrected master decoded through the final frame, and all 40,941 AAC packets matched the previous export. The follow-up verification log is `improve_codex/banana-wars-reedit/railway-title/verification.json`.

## United Fruit transport · 4:58–5:16

The Turrialba railway postcard carries the first part of the requested window. At **4:59.900**, the edit cuts to an 1894 photograph of bananas being transported in Jamaica and carries over the “Harvested Green” card. At **5:04.800**, it cuts to a circa-1903 New Orleans photograph showing a banana steamer, a freight car, and workers on the dock. The photographs show transport practices either side of the company’s 1899 formation. Each scan has a restrained push-in. [1894 photograph and publication record](https://commons.wikimedia.org/wiki/File:1894_banana_transport1_Jamaica.png) · [Library of Congress scan and date](https://blogs.loc.gov/inside_adams/2018/10/sam-the-banana-man/)

The local master’s outgoing dissolve still showed the modern container at 5:16. The replacement therefore runs to **5:16.333**, where the source “United Fruit / From Plantation to Port” shot resumes. The modern Hapag-Lloyd container already appears in the Cavendish transport passage around **12:05**. Both archival scans are credited in `output/credits.txt`.

## Supply-chain recap · 13:28–13:49

The packing worker introduces the recap for about six seconds. At **13:36.300**, the cut widens to an existing aerial plantation image as the narration moves from supermarket distance to where bananas are grown. At **13:42.733**, it cuts to the refrigerated container just ahead of the shipping line. At **13:47.033**, the original image of banana export workers resumes under the line about companies moving fruit across oceans. The new holds are 6.4 and 4.3 seconds. The shorter shipping hold lands the return to the archive after the trade list and keeps the sequence moving toward the discussion of workers, power, and disease.

The other long holds were reviewed against the supplied timeline and visual audit. The edit stays with the two sequences that serve this brief. The question “What other everyday fruit hides an extraordinary history?” begins around **14:26.3**, followed by the invitation to comment and the original closing fade. A ten-second end-screen tail remains a creator decision.

## Playback check

FFmpeg decoded the entire export from the first frame through the closing fade. Visual review covered the complete timeline through the brief’s shot timestamps, with denser sampling at both changed sequences. The full-length video review upload exceeded the service’s size limit. This pass used local image inspection, full-stream decoding, and a time-aligned transcript of the narration.

## Frame check

Source and revised FFmpeg grabs cover every timestamp in the brief and the frame before, first frame, middle, last frame, and frame after each replacement. The frame pairs and the close-ups of both sequences are under `improve_codex/banana-wars-reedit/`. The 4:58–5:13 review shows the archival railway postcard, pack transport and dockside photographs. The closing review shows distinct packing, plantation, refrigerated shipping, and archival export images before the source disease sequence.

## Runtime and narration check

The frame count and presentation timestamps match across all 26,208 frames. The AAC payloads, timestamps, and durations match across all 40,941 packets. The master has a zero-second runtime change. The first re-edit verified all 24,870 frames copied directly from the source against the original, including the opening and closing. The title correction verified the video packets outside its local splice against that master. Short stretches next to the replacement shots were re-encoded at the original timings to join the surrounding H.264 keyframes. The verification log is `improve_codex/banana-wars-reedit/verification.json`.

## Image-rights review

The 12 flagged entries are the `pasted.png` uploads with blank license fields. The findings below use the available project scans and archive records. The underlying 1929 map has documented publication, and the archive has a separate rights field for its digital copy. The filtered project timeline also includes other web images with undetermined rights. Confirm the remaining uses or approve replacements before monetized publication.

| Shot | Identified image and rights finding |
|---|---|
| `p05_s01_2` | H. Wimmer’s photograph of loading a steamer at Port Limón matches the February 1922 issue of *National Geographic*, p. 202, in the project comparison. Documented U.S. public-domain publication. [Digitized issue](https://archive.org/details/nationalgeograp411922nati/page/202/mode/1up) |
| `p05_s01_3` | The United Fruit steamship map matches the 1929 map cataloged by UW–Milwaukee. The digital record names the Board of Regents in its rights field. Clearance for the supplied scan remains open. [Archive record](https://collections.lib.uwm.edu/digital/collection/agdm/id/32990) |
| `p05_s05_2` | Plantation settlement at the forest edge. Photographer, publication and source remain open. |
| `p05_s06` | O. Henry portrait matches the image published in *The Critic* by 1904. Documented U.S. public-domain publication. [Publication and scan record](https://commons.wikimedia.org/wiki/File:O._Henry%27s_Picture.jpg) |
| `p06_s03_2` | Hand-tinted banana-loading postcard. Original publisher, date, and rights remain open. |
| `p06_s04` | Ciénaga town square postcard. The printed title identifies the location. Its publication, photographer and rights remain open. |
| `p06_s04_3` | The group portrait matches image 1250 in the Jorge Eliécer Gaitán fonds, reproduced by the Colombian Truth Commission. The site’s noncommercial license leaves commercial use unresolved. [Truth Commission source](https://comisiondelaverdad.co/los-peones-bananeros) |
| `p07_s01_3` | Workers on a hillside. A dated archive record and rights remain open. |
| `p07_s02` | Aerial fields, print marked “503-20.” The collection and photographer remain open. |
| `p08_s06` | Banana handling under a shed. The supplied file has no identified archive or rights record. |
| `p08_s06_2` | Railway and trucks at a wharf. Photographer and publication remain open. |
| `p09_s01_3` | Worker inspecting harvested bunches. Photographer, publication and rights remain open. |

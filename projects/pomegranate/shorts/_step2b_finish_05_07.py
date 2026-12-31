"""Finish shorts 05-07 after the interrupted run, then rebuild the combined QA sheets for all 7.
Imports _step2_render_shorts unchanged; does not touch 01-04."""
import sys, time
from pathlib import Path
import cv2, numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _step2_render_shorts as r

TODO = [
    "05-myth-fact-why-some-pomegranates-have-soft-seeds",
    "06-myth-fact-pomegranates-never-ripen-on-your-counter",
    "07-people-open-a-pomegranate-with-zero-mess",
]

def main():
    broken = r.SHORTS_DIR / TODO[0] / "short.mp4"
    if broken.exists():
        broken.unlink()
    for slug in TODO:
        r.render_one_short(slug)

    summaries = []
    for slug in r.VISUAL_PLANS:
        mp4 = r.SHORTS_DIR / slug / "short.mp4"
        dur = float(r.ffprobe_info(mp4)["format"]["duration"])
        summaries.append({"slug": slug, "dur": dur, "mb": mp4.stat().st_size / 2**20})

    covs = [cv2.resize(cv2.imread(str(r.SHORTS_DIR / s["slug"] / "cover.png")), (360, 640), interpolation=cv2.INTER_AREA) for s in summaries]
    cv2.imwrite(str(r.SHORTS_DIR / "shorts_covers_all.jpg"), np.hstack(covs), [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    qa_rows = []
    for s in summaries:
        strip = cv2.imread(str(r.SHORTS_DIR / s["slug"] / "work" / "qa-contact.jpg"))
        bar = np.full((34, strip.shape[1], 3), (18, 22, 18), dtype=np.uint8)
        cv2.putText(bar, f"{s['slug']}  ({s['dur']:.1f}s)", (14, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 224, 102), 2, cv2.LINE_AA)
        qa_rows.append(np.vstack([bar, strip]))
    cv2.imwrite(str(r.SHORTS_DIR / "shorts_qa_all.jpg"), np.vstack(qa_rows), [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    for s in summaries:
        print(f"  - {s['slug']}: {s['dur']:.2f}s ({s['mb']:.1f} MB)")
    print("DONE")

if __name__ == "__main__":
    main()

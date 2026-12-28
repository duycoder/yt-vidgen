"""render_v2.py - Part 3 upgraded: replaces penang16 & cook duplicates with fresh Monthong still + caramelized onions Flow clip."""
from pathlib import Path
import os, cv2, numpy as np, subprocess as sp
from PIL import Image, ImageDraw, ImageFont

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)
W, H = 1920, 1080


def art(name):
    if name == "monthong_fresh":
        return "../flow_upgrade/frames/p3_monthong_still.jpg"
    if name.startswith("penang"):
        return "../part-02/asset" + name[6:] + ".jpg"
    return "asset" + name + ".jpg"


def crop(src, z=1.0, x=0.5, y=0.5, w=W, h=H):
    ih, iw = src.shape[:2]
    scale = max(w / iw, h / ih) * z
    return cv2.warpAffine(src, np.float32([[scale, 0, w / 2 - iw * x * scale], [0, scale, h / 2 - ih * y * scale]]), (w, h), borderMode=cv2.BORDER_REPLICATE)


def screen(left, right, t, apart=False):
    gap = round(6 + (max(0, min(1, (t - 0.12) * 1.35)) ** 2 * 215 if apart else 0))
    frame = np.full((H, W, 3), (19, 26, 18), dtype=np.uint8)
    w = W // 2 - gap
    frame[:, :w] = crop(left, 1.07 + 0.06 * t, 0.49, 0.5, w, H)
    frame[:, W - w:] = crop(right, 1.14 - 0.07 * t, 0.5, 0.5, w, H)
    if not apart:
        frame[:, W // 2 - 3:W // 2 + 3] = (92, 198, 245)
    return frame


def typecard(head, body, big=False):
    im = Image.new("RGBA", (W, 320))
    draw = ImageDraw.Draw(im)
    for y in range(320):
        draw.line((0, y, W, y), fill=(8, 14, 16, int(201 * (y / 320) ** 0.65)))
    draw.rectangle((107, 91, 179, 97), fill="#ffcc54")
    draw.text((104, 116), head, font=ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 68), fill="#fff9eb")
    draw.text((108, 211), body, font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 27), fill="#ffda7d")
    return np.asarray(im)


def build():
    # Replaced duplicate 'penang16' -> 'monthong_fresh', and 'cook' (old wok raw8) -> fresh Flow p3_french_onions.mp4!
    shots = [
        (0, "wok"), (1.38, "28"), (5.48, "29"), (8.88, "30"), (12.93, "31"), (16.82, "32"),
        (20.10, "shelf"), (23.62, "guess"), (26.17, "33"), (27.45, "34"), (28.87, "35"),
        (31.78, "mix"), (35.39, "monthong_fresh"), (37.74, "bottles"), (41.93, "pair"),
        (44.68, "duo"), (47.02, "36"), (49.8, "cook"), (51.94, "37"), (53.62, "breathe"),
        (55.62, "both"), (56.88, "rooms"),
    ]
    fades = {1: 3, 3: 4, 4: 3, 5: 5, 10: 3, 11: 4, 12: 4, 13: 4, 14: 3, 15: 5, 16: 4, 18: 3, 19: 4, 20: 3}
    titles = {"29": typecard("Two Smells", "FOOD CHEMISTRY"), "30": typecard("Monthong", "DURIAN")}
    stills = {"shelf": "32", "guess": "32", "bottles": "32", "pair": "33"}
    motion = {
        "wok": ("../part-02/raw8", 4.5),
        "cook": ("../flow_upgrade/clips/p3_french_onions", 1.50),
        "mix": ("raw11", 0.18),
        "breathe": ("raw10", 0.25),
    }
    pairs = {"duo": ("34", "35"), "both": ("36", "37"), "rooms": ("36", "37")}
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
        "-i", "../../voices/part 3.m4a",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", "work_v2.mp4",
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    tail = []
    for j, (start, key) in enumerate(shots):
        end = shots[j + 1][0] if j + 1 < len(shots) else 59.4
        a, b = round(start * 30), round(end * 30)
        print(f"P3 v2 shot {j+1}/{len(shots)}: {key} [{start:.2f}-{end:.2f}s]", flush=True)
        cap = None
        if key in motion:
            name, offset = motion[key]
            cap = cv2.VideoCapture(name + ".mp4")
            rate = cap.get(5)
            count = int(cap.get(7))
            assert rate and count
            ix = -1
        elif key in pairs:
            left, right = [cv2.imread(art(s)) for s in pairs[key]]
        else:
            src = cv2.imread(art(stills.get(key, key)))
            assert src is not None, key
        before, after = fades.get(j, 0), fades.get(j + 1, 0)
        for k in range(a - before, b + after):
            t = (k - a) / (b - a)
            if cap:
                target = max(0, min(count - 1, round((offset + (k - a) / 30) * rate)))
                while ix < target:
                    ok, raw = cap.read()
                    assert ok
                    ix += 1
                frame = cv2.resize(raw, (W, H), interpolation=cv2.INTER_CUBIC)
            elif key in pairs:
                frame = screen(left, right, t, key == "rooms")
            else:
                z = 1.025 + 0.095 * (t if j % 2 == 0 else 1 - t)
                x, y = 0.5, 0.5
                if key == "shelf":   z = 1.61; x = 0.35 + 0.28 * t
                if key == "guess":   z = 1.22 + 0.08 * t
                if key == "bottles": z = 1.79 - 0.77 * t
                if key == "pair":    z = 1.42 - 0.19 * t
                if key == "33":      z = 1.0 + 0.065 * t
                frame = crop(src, z, x, y)
            if key == "guess":
                cv2.rectangle(frame, (740, 943), (1180, 951), (26, 32, 30), -1)
                cv2.rectangle(frame, (740, 943), (740 + int(440 * min(1, t)), 951), (90, 210, 255), -1)
            if key == "mix":
                cv2.rectangle(frame, (100, 902), (516, 967), (19, 28, 22), -1)
                cv2.putText(frame, "AROMA MODEL  /  ILLUSTRATION", (122, 944), cv2.FONT_HERSHEY_SIMPLEX, 0.73, (141, 222, 255), 2, cv2.LINE_AA)
            if key in titles:
                title = titles[key]
                mask = title[:, :, 3:4].astype("float32") * (max(0, min(1, t * 7, (1 - t) * 7)) / 255)
                frame[-320:] = frame[-320:] * (1 - mask) + title[:, :, 2::-1] * mask
            if k > 1764:
                frame = cv2.convertScaleAbs(frame, alpha=(1781 - k) / 17)
            if k >= b - after:
                tail.append(frame)
                continue
            if k < a + before:
                u = (k - a + before + 0.5) / (2 * before)
                alpha = u * u * (3 - 2 * u)
                frame = cv2.addWeighted(tail.pop(0), 1 - alpha, frame, alpha, 0)
            proc.stdin.write(frame.tobytes())
        if cap:
            cap.release()
    proc.stdin.close()
    assert proc.wait() == 0
    os.replace("work_v2.mp4", "Durian-Part-03-Two-Smells-v2.mp4")
    print("SUCCESS -> Durian-Part-03-Two-Smells-v2.mp4", flush=True)


if __name__ == "__main__":
    build()

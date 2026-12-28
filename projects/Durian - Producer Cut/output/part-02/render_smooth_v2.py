"""render_smooth_v2.py - Part 2 upgraded: replaces duplicate split (../pilot/3.mp4) with fresh Flow clip p2_shell_split.mp4."""
from pathlib import Path
import os, cv2, numpy as np, subprocess as sp
from PIL import Image, ImageDraw, ImageFont

os.chdir(Path(__file__).resolve().parent)
cv2.setNumThreads(3)
W, H = 1920, 1080


def location():
    im = Image.new("RGBA", (W, 360))
    d = ImageDraw.Draw(im)
    for i in range(360):
        d.line((0, i, W, i), fill=(11, 21, 17, int(180 * (i / 360) ** 0.75)))
    d.rectangle((100, 116, 171, 122), fill="#FFCD56")
    d.text((98, 141), "Penang", font=ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 74), fill="#fff9ea")
    d.text((102, 242), "M A L A Y S I A", font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26), fill="#ffda7d")
    return np.asarray(im)


def build():
    cuts = [
        (0, "14"), (3.63, "15"), (6.04, "seam"), (8.27, "split"), (12.10, "16"), (16.36, "25"),
        (21.05, "17"), (24.18, "22"), (25.50, "lean"), (26.69, "23"), (28.73, "18"), (31.91, "24"),
        (33.47, "19"), (34.71, "26"), (37.51, "20"), (39.49, "27"), (42, "puff"), (44.52, "onion"),
    ]
    # Fresh bare-hands Flow clip p2_shell_split.mp4 (offset 3.50s -> smooth spread open, zero overlap with Part 1!)
    videos = {
        "split": ("../flow_upgrade/clips/p2_shell_split", 3.50),
        "lift": ("lift", 0),
        "taste": ("taste", 0),
        "reaction": ("taste", 4.65),
        "onion": ("raw8", 1.65),
    }
    stills = {"seam": "15", "puff": "20", "lean": "22"}
    title = location()
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
        "-i", "../../voices/part 2.m4a",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", "work_v2.mp4",
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    fades = {1: 4, 4: 3, 5: 4, 6: 5, 10: 4, 11: 3, 13: 3, 14: 4, 16: 4}
    tail = []
    for j, (start, key) in enumerate(cuts):
        end = cuts[j + 1][0] if j + 1 < len(cuts) else 47
        a, b = round(24 * start), round(24 * end)
        print(f"P2 v2 shot {j+1}/{len(cuts)}: {key} [{start:.2f}-{end:.2f}s]", flush=True)
        cap = None
        if key in videos:
            name, offset = videos[key]
            cap = cv2.VideoCapture(name + ".mp4")
            rate = cap.get(5)
            count = int(cap.get(7))
            assert rate and count
            ix = -1
        else:
            src = cv2.imread("asset" + stills.get(key, key) + ".jpg")
            ih, iw = src.shape[:2]
        before, after = fades.get(j, 0), fades.get(j + 1, 0)
        for k in range(a - before, b + after):
            t = (k - a) / (b - a)
            if cap:
                target = max(0, min(count - 1, round((offset + (k - a) / 24) * rate)))
                while ix < target:
                    ok, raw = cap.read()
                    assert ok
                    ix += 1
                frame = cv2.resize(raw, (W, H), interpolation=cv2.INTER_CUBIC)
            else:
                zoom = 1.015 + 0.095 * (t if j % 2 == 0 else 1 - t)
                x, y = 0.5, 0.5
                if key == "seam":
                    zoom = 1.68 + 0.16 * t
                    x, y = 0.51, 0.48
                    pts = np.array([(241, 132), (266, 145), (292, 157), (313, 171), (334, 184), (347, 191)], np.float32)
                    pts *= iw / 640
                    src = cv2.imread("asset15.jpg")
                    for i in range(0, 32, 2):
                        f = min(1, t * 1.85)
                        if i / 32 >= f:
                            break
                        def point(av):
                            q = min(4, int(av * 5))
                            return tuple(np.rint(pts[q] + (pts[q + 1] - pts[q]) * (av * 5 - q)).astype(int))
                        cv2.line(src, point(i / 32), point(min(f, (i + 1) / 32)), (73, 239, 255), 3, cv2.LINE_AA)
                if key == "puff": zoom = 1.35 + 0.09 * t; x = 0.49; y = 0.56
                if key == "23":   zoom = 1.25 - 0.22 * t
                if key == "18":   zoom = 1.29 - 0.22 * t; x = 0.42 + 0.08 * t; y = 0.59 - 0.09 * t
                if key == "19":   zoom = 1.38 + 0.10 * t; x = 0.55; y = 0.57
                if key == "25":   zoom = 1.26 - 0.24 * t
                if key == "lean": zoom = 1.67 + 0.13 * t; x = 0.59; y = 0.65
                if key == "27":   zoom = 1.03 + 0.12 * t
                if key == "16":   zoom = 1.00 + 0.19 * t; y = 0.50 + 0.04 * t
                z = max(W / iw, H / ih) * zoom
                frame = cv2.warpAffine(src, np.float32([[z, 0, W / 2 - iw * x * z], [0, z, H / 2 - ih * y * z]]), (W, H))
            if j == 0:
                mask = title[:, :, 3:4].astype("float32") * (max(0, min(1, t * 7, (1 - t) * 7)) / 255)
                frame[-360:] = frame[-360:] * (1 - mask) + title[:, :, 2::-1] * mask
            if k < 6 or k > 1115:
                frame = cv2.convertScaleAbs(frame, alpha=min(k / 6, (1127 - k) / 12))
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
    os.replace("work_v2.mp4", "Durian-Part-02-Smooth-v2.mp4")
    print("SUCCESS -> Durian-Part-02-Smooth-v2.mp4", flush=True)


if __name__ == "__main__":
    build()

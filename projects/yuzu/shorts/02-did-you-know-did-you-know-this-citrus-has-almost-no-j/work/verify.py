from pathlib import Path
import json
import struct
import subprocess

from PIL import Image, ImageDraw

folder = Path(".")
work = folder / "work"
ffprobe = (work / "ffprobe.exe").resolve()
ffmpeg = next(Path("../../edit_codex/vendor/imageio_ffmpeg/binaries").glob("*.exe")).resolve()
master = folder / "short.mp4"

def run(tool, args):
    return subprocess.check_output([str(tool), "-v", "error", *map(str, args)], text=True)

def probe(file, args):
    return json.loads(run(ffprobe, [*args, "-of", "json", file]))

master_info = probe(master, ["-show_streams", "-show_format"])
video, audio = master_info["streams"]
duration = float(master_info["format"]["duration"])
assert (video["codec_name"], video["width"], video["height"], video["pix_fmt"]) == ("h264", 1080, 1920, "yuv420p")
assert video["avg_frame_rate"] == video["r_frame_rate"] == "30/1"
assert int(video["nb_frames"]) == 1671
assert audio["codec_name"] == "aac" and audio["start_pts"] == 0
assert 55 <= duration <= 56 and abs(duration-55.7) < .04
assert Image.open("cover.png").size == (1080, 1920)

packet_args = ["-select_streams", "a", "-show_packets", "-show_data_hash", "SHA256",
               "-show_entries", "packet=pts,dts,duration,size,data_hash"]
source_packets = probe("voice.m4a", packet_args)["packets"]
output_packets = probe(master, packet_args)["packets"]
assert source_packets == output_packets

boxes = []
with master.open("rb") as stream:
    while header := stream.read(8):
        count, name = struct.unpack(">I4s",header)
        boxes.append(name.decode("ascii"))
        if count == 0:
            break
        if count == 1:
            count, = struct.unpack(">Q",stream.read(8))
            stream.seek(count-16,1)
        else:
            stream.seek(count-8,1)
assert boxes.index("moov") < boxes.index("mdat")
run(ffmpeg, ["-xerror", "-i", master, "-map", "0:v", "-map", "0:a", "-f", "null", "-"])

samples = [(0, "start"), (16.9, "seeds"), (34.333333, "oil-glands"), (55.666667, "end")]
contact = Image.new("RGB", (1280, 602), "#142019")
pen = ImageDraw.Draw(contact)
for i, (time, label) in enumerate(samples):
    file = work / f"check-{label}.png"
    subprocess.run([str(ffmpeg), "-v", "error", "-y", "-ss", f"{time:.6f}", "-i", str(master),
                    "-frames:v", "1", str(file)], check=True)
    with Image.open(file) as im:
        contact.paste(im.resize((315,560),Image.Resampling.LANCZOS),(i*320,0))
    pen.text((i*320+10,570),f"{time:.2f} s  |  {label}",fill="#fff9eb")
contact.save(work/"check-frames.jpg",quality=95)

report = {"video": {"size": [1080,1920], "fps": 30, "codec": "h264", "pixel_format": "yuv420p",
                    "duration_seconds": duration, "frames": 1671},
          "audio": {"codec": audio["codec_name"], "duration_seconds": float(audio["duration"]),
                    "packet_count": len(source_packets), "packet_hashes_and_timestamps_match_voice": True},
          "faststart": True, "full_decode": "passed", "frames_sampled": [list(item) for item in samples]}
(work/"verification.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,indent=2))

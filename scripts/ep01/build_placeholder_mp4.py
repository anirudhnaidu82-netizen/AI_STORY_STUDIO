"""Render a 1080x1920 placeholder MP4 for Episode 1 directly from episodes/ep01/episode.json.
Placeholder: coloured scene cards + timed dialogue subtitles + silent audio. NOT final art."""
import json, subprocess, pathlib, tempfile, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
ep = json.loads((ROOT / "episodes/ep01/episode.json").read_text(encoding="utf-8"))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
OUT = ROOT / "episodes/ep01/renders/ep01_placeholder_1080x1920.mp4"
COLORS = {"private_study": "0xD9C7E8", "hospital_room": "0xCFE8F3", "living_room": "0xF6E3C4", "location_4": "0xDDEBD0"}
names = {c["id"]: c["name"] for c in ep["characters"]}
tmp = pathlib.Path(tempfile.mkdtemp(prefix="ep01_"))
clips = []
for i, s in enumerate(ep["scenes"], 1):
    dur = s["duration_seconds"]
    col = COLORS.get(s["location_id"], "0xEEEEEE")
    # scene title + location card
    parts = [f"drawtext=fontfile={FONT}:textfile={tmp/f'title{i}.txt'}:fontsize=64:fontcolor=0x222222:x=(w-text_w)/2:y=300",
             f"drawtext=fontfile={FONT}:textfile={tmp/f'loc{i}.txt'}:fontsize=44:fontcolor=0x444444:x=(w-text_w)/2:y=390"]
    (tmp/f"title{i}.txt").write_text(f"SCENE {i} - {s['title']}", encoding="utf-8")
    (tmp/f"loc{i}.txt").write_text("Location: " + s["location_id"].replace("_", " ").title() + "\n[PLACEHOLDER - art not approved]", encoding="utf-8")
    for j, d in enumerate(s.get("dialogue", [])):
        tf = tmp / f"d{i}_{j}.txt"
        tf.write_text(f"{names.get(d['speaker_id'], d['speaker_id'])}: {d['text']}", encoding="utf-8")
        parts.append(f"drawtext=fontfile={FONT}:textfile={tf}:fontsize=52:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=24:x=(w-text_w)/2:y=1500:enable='between(t,{d['start_seconds']},{d['end_seconds']})'")
    clip = tmp / f"scene{i}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={col}:s=1080x1920:d={dur}:r=30",
                    "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", str(dur), "-vf", ",".join(parts),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clip)], check=True)
    clips.append(clip)
lst = tmp / "list.txt"
lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
OUT.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(OUT)], check=True)
print("wrote", OUT)

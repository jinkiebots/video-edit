"""Render single frames of a face_fx plan without encoding the whole clip.

Usage: .venv/bin/python -I scripts/preview_frames.py PLAN.json OUT.jpg 3.6 4.0 5.6 ...
Writes one contact sheet (3 per row, 360 px wide tiles) with each time labelled.
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import face_fx  # noqa: E402


def main() -> None:
    plan = json.loads(Path(sys.argv[1]).read_text())
    track = json.loads(Path(plan["track"]).read_text())
    times = [float(v) for v in sys.argv[3:]]
    segments = [(seg["t_start"], seg["t_end"], json.loads(Path(seg["track"]).read_text())["transforms"])
                for seg in plan.get("track_segments", [])]
    camera = face_fx.build_camera(plan, track["fps"], len(track["transforms"]))
    tiles = []
    for t in times:
        index = round(t * track["fps"])
        frozen = face_fx.freeze_at(plan, t)
        source_index = round(frozen["source_time"] * track["fps"]) if frozen else index
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", plan["source"], "-vf",
             f"fps={track['fps']},scale={face_fx.WIDTH}:{face_fx.HEIGHT}{face_fx.grade_suffix(plan)},select=eq(n\\,{source_index})",
             "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True).stdout
        frame = numpy.frombuffer(raw, numpy.uint8).reshape(face_fx.HEIGHT, face_fx.WIDTH, 3)
        transform = face_fx.transform_at(track["transforms"], segments, source_index, track["fps"])
        view = camera[min(source_index, len(camera) - 1)] if camera else None
        tiles.append(face_fx.render_frame(frame, t, transform, plan, view).resize((360, 640)))
    cols = min(3, len(tiles))
    sheet = Image.new("RGB", (360 * cols, 640 * ((len(tiles) + cols - 1) // cols)), "black")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 24)
    for i, (t, tile) in enumerate(zip(times, tiles)):
        x, y = (i % cols) * 360, (i // cols) * 640
        sheet.paste(tile, (x, y))
        draw.text((x + 6, y + 6), f"{t:.2f}s", font=font, fill="yellow", stroke_width=2, stroke_fill="black")
    sheet.save(sys.argv[2], quality=90)
    print(sys.argv[2])


if __name__ == "__main__":
    main()

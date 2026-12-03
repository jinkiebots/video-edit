"""Overlay tracked anchor-frame landmarks on sampled frames to eyeball tracking quality.

Usage: .venv/bin/python -I scripts/check_track.py VIDEO TRACK.json OUT.jpg "x,y;x,y;..." t1,t2,...
"""
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

video, track_path, out, points_arg, times_arg = sys.argv[1:6]
track = json.load(open(track_path))
points = [tuple(float(v) for v in p.split(",")) for p in points_arg.split(";")]
font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 40)
tiles = []
for t in [float(v) for v in times_arg.split(",")]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    from io import BytesIO
    im = Image.open(BytesIO(raw)).convert("RGB")
    a, b, tx, c, d, ty = track["transforms"][min(round(t * track["fps"]), len(track["transforms"]) - 1)]
    draw = ImageDraw.Draw(im)
    for x, y in points:
        X, Y = a * x + b * y + tx, c * x + d * y + ty
        draw.ellipse((X - 12, Y - 12, X + 12, Y + 12), outline=(0, 255, 0), width=5)
    draw.text((20, 20), f"{t}s", font=font, fill="yellow")
    tiles.append(im.crop((140, 300, 1040, 1400)).resize((300, 367)))
cols = 6
sheet = Image.new("RGB", (300 * cols, 367 * ((len(tiles) + cols - 1) // cols)))
for i, tile in enumerate(tiles):
    sheet.paste(tile, (300 * (i % cols), 367 * (i // cols)))
sheet.save(out, quality=85)

"""Side-by-side frames: reference reel (left) vs our render (right), one row per beat.

Usage: .venv/bin/python -I scripts/compare_pairs.py REF.mp4 OURS.mp4 OUT.jpg "ref_t:our_t:label" ...
Each tile is 432x768 so fine line work is visible. Used to self-check an edit against a reference.
"""

import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 432, 768
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)


def frame(video, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1",
                          "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return Image.frombytes("RGB", (W, H), raw)


def main() -> None:
    ref, ours, out = sys.argv[1:4]
    beats = [b.split(":", 2) for b in sys.argv[4:]]
    sheet = Image.new("RGB", (W * 2 + 10, H * len(beats)), "white")
    draw = ImageDraw.Draw(sheet)
    for row, (rt, ot, label) in enumerate(beats):
        sheet.paste(frame(ref, float(rt)), (0, row * H))
        sheet.paste(frame(ours, float(ot)), (W + 10, row * H))
        for x, text in ((4, f"REF {rt}s"), (W + 14, f"OURS {ot}s  {label}")):
            draw.text((x, row * H + 4), text, font=FONT, fill="yellow", stroke_width=2, stroke_fill="black")
    sheet.save(out, quality=90)
    print(out)


if __name__ == "__main__":
    main()

"""Timestamped contact sheets for frame-by-frame review of a video.

Usage:
  .venv/bin/python -I scripts/frame_sheets.py VIDEO OUT_DIR [--fps 2] [--cols 4] [--rows 3]
                                              [--width 270] [--start S] [--end E]

Writes OUT_DIR/<video-id>_<start>-<end>_NN.jpg sheets. Each tile is labelled with its
timestamp (seconds, 2 decimals) so findings can cite exact times. Use a high --fps with
--start/--end to inspect a short moment (an animation, a transition, a drawing appearing),
and --width 540 --cols 2 to see fine detail such as lines drawn on a face.
"""

import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def extract(video: Path, folder: Path, fps: float, width: int, start: float | None, end: float | None) -> list[Path]:
    command = ["ffmpeg", "-v", "error"]
    if start is not None:
        command += ["-ss", str(start)]
    if end is not None:
        command += ["-to", str(end)] if start is None else ["-t", str(end - start)]
    command += ["-i", str(video), "-vf", f"fps={fps},scale={width}:-2", str(folder / "f_%05d.jpg")]
    subprocess.run(command, check=True)
    return sorted(folder.glob("f_*.jpg"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--fps", type=float, default=2)
    parser.add_argument("--cols", type=int, default=4)
    parser.add_argument("--rows", type=int, default=3)
    parser.add_argument("--width", type=int, default=270)
    parser.add_argument("--start", type=float)
    parser.add_argument("--end", type=float)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    offset = args.start or 0.0
    font = ImageFont.truetype(FONT, max(14, args.width // 14))
    per_sheet = args.cols * args.rows
    with tempfile.TemporaryDirectory() as temporary:
        frames = extract(args.video, Path(temporary), args.fps, args.width, args.start, args.end)
        if not frames:
            print("no frames")
            return
        tile_w, tile_h = Image.open(frames[0]).size
        written = []
        for sheet_index in range(0, len(frames), per_sheet):
            batch = frames[sheet_index:sheet_index + per_sheet]
            sheet = Image.new("RGB", (tile_w * args.cols, tile_h * args.rows), "black")
            draw = ImageDraw.Draw(sheet)
            for position, frame in enumerate(batch):
                index = sheet_index + position
                x, y = (position % args.cols) * tile_w, (position // args.cols) * tile_h
                sheet.paste(Image.open(frame), (x, y))
                label = f"{offset + index / args.fps:.2f}s"
                box = draw.textbbox((x + 4, y + 4), label, font=font)
                draw.rectangle((box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2), fill="black")
                draw.text((x + 4, y + 4), label, font=font, fill="yellow")
            first = offset + sheet_index / args.fps
            last = offset + (sheet_index + len(batch) - 1) / args.fps
            path = args.out_dir / f"{args.video.stem}_{first:06.2f}-{last:06.2f}.jpg"
            sheet.save(path, quality=85)
            written.append(path)
    print("\n".join(str(p) for p in written))


if __name__ == "__main__":
    main()

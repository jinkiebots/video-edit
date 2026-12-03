"""Tone statistics of video frames, to match a grade to a reference objectively.

Usage: .venv/bin/python -I scripts/image_stats.py VIDEO [--times 1,2,3] [--face x0,y0,x1,y1]
Prints per-frame and mean: luma p2/p50/p98, luma std (contrast), mean saturation, warmth (R-B),
for the whole frame and an optional face box (fractions of width/height).
"""

import argparse
import subprocess

import cv2
import numpy


def frame(video, t, width=540, height=960):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1",
                          "-vf", f"scale={width}:{height}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return numpy.frombuffer(raw, numpy.uint8).reshape(height, width, 3)


def stats(rgb):
    luma = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(float)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(float)
    p2, p50, p98 = numpy.percentile(luma, [2, 50, 98])
    r, g, b = (rgb[..., i].astype(float).mean() for i in range(3))
    return dict(p2=p2, p50=p50, p98=p98, std=luma.std(), sat=hsv[..., 1].mean(), warm=r - b, tint=g - (r + b) / 2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video")
    parser.add_argument("--times", default="1,3,5,7")
    parser.add_argument("--face", default="0.25,0.2,0.75,0.55")
    args = parser.parse_args()
    fx0, fy0, fx1, fy1 = (float(v) for v in args.face.split(","))
    rows = []
    for t in (float(v) for v in args.times.split(",")):
        rgb = frame(args.video, t)
        h, w = rgb.shape[:2]
        face = rgb[int(fy0 * h):int(fy1 * h), int(fx0 * w):int(fx1 * w)]
        rows.append((t, stats(rgb), stats(face)))
    keys = ["p2", "p50", "p98", "std", "sat", "warm", "tint"]
    print("t      | frame " + " ".join(f"{k:>6}" for k in keys) + " | face " + " ".join(f"{k:>6}" for k in keys))
    for t, whole, face in rows:
        print(f"{t:6.2f} |       " + " ".join(f"{whole[k]:6.1f}" for k in keys) + " |      " + " ".join(f"{face[k]:6.1f}" for k in keys))
    mean_whole = {k: numpy.mean([r[1][k] for r in rows]) for k in keys}
    mean_face = {k: numpy.mean([r[2][k] for r in rows]) for k in keys}
    print("MEAN   |       " + " ".join(f"{mean_whole[k]:6.1f}" for k in keys) + " |      " + " ".join(f"{mean_face[k]:6.1f}" for k in keys))


if __name__ == "__main__":
    main()

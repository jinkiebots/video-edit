"""Track a face region through a clip without a face model, using OpenCV optical flow.

Features are detected inside a face box on an anchor frame and tracked forward and backward
with pyramidal Lucas-Kanade. Each frame gets a similarity transform (rotation, uniform scale,
translation) mapping anchor-frame coordinates to that frame, fitted with RANSAC so a hand
passing over part of the face doesn't drag the fit. Features are re-detected when too few
survive. Exclusion boxes keep features off regions where hands will be (e.g. the cheek that
the speaker points at).

Usage:
  .venv/bin/python -I scripts/face_track.py VIDEO OUT.json --anchor 4.75 \
      --box 420,600,960,1100 [--exclude 300,500,560,1300] [--fps 30]

OUT.json: {"fps": 30, "anchor_frame": N, "transforms": [[a, b, tx, c, d, ty], ...]}, one
2x3 matrix per frame; apply as x' = a*x + b*y + tx, y' = c*x + d*y + ty.
"""

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy

MIN_FEATURES = 40


def read_frames(video: Path, fps: int, width: int, height: int):
    command = [
        "ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps},scale={width}:{height}",
        "-pix_fmt", "gray", "-f", "rawvideo", "-",
    ]
    raw = subprocess.run(command, capture_output=True, check=True).stdout
    frame_size = width * height
    return [numpy.frombuffer(raw[i:i + frame_size], numpy.uint8).reshape(height, width)
            for i in range(0, len(raw) - frame_size + 1, frame_size)]


def feature_mask(shape, box, excludes):
    mask = numpy.zeros(shape, numpy.uint8)
    x0, y0, x1, y1 = box
    mask[y0:y1, x0:x1] = 255
    for ex0, ey0, ex1, ey1 in excludes:
        mask[ey0:ey1, ex0:ex1] = 0
    return mask


def track_direction(frames, order, anchor_points, box, excludes):
    """Walk frames in `order` (starting at the anchor); return {frame: 2x3 anchor->frame}."""
    results = {order[0]: numpy.array([[1, 0, 0], [0, 1, 0]], float)}
    previous = frames[order[0]]
    # Each tracked point carries its anchor-frame coordinate so fits are always anchor->current.
    current_points = anchor_points.copy()
    anchor_coords = anchor_points.copy()
    for index in order[1:]:
        frame = frames[index]
        moved, status, _ = cv2.calcOpticalFlowPyrLK(
            previous, frame, current_points, None, winSize=(31, 31), maxLevel=4,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
        back, back_status, _ = cv2.calcOpticalFlowPyrLK(frame, previous, moved, None, winSize=(31, 31), maxLevel=4)
        forward_backward_error = numpy.linalg.norm(back - current_points, axis=2).ravel()
        good = (status.ravel() == 1) & (back_status.ravel() == 1) & (forward_backward_error < 1.5)
        transform, inliers = cv2.estimateAffinePartial2D(
            anchor_coords[good], moved[good], method=cv2.RANSAC, ransacReprojThreshold=3.0)
        if transform is None:
            transform = results[order[order.index(index) - 1]]
        results[index] = transform
        keep = good.copy()
        if inliers is not None:
            keep[numpy.where(good)[0][inliers.ravel() == 0]] = False
        current_points, anchor_coords = moved[keep], anchor_coords[keep]
        if len(current_points) < MIN_FEATURES:
            # Re-seed: detect new features in the current frame inside the transformed face box,
            # and map them back to anchor coordinates with the inverse transform.
            corners = numpy.array([[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]], float)
            moved_corners = corners @ transform[:, :2].T + transform[:, 2]
            x0, y0 = moved_corners.min(axis=0).astype(int)
            x1, y1 = moved_corners.max(axis=0).astype(int)
            moved_excludes = []
            for ex in excludes:
                ec = numpy.array([[ex[0], ex[1]], [ex[2], ex[3]]], float) @ transform[:, :2].T + transform[:, 2]
                moved_excludes.append((*ec.min(axis=0).astype(int), *ec.max(axis=0).astype(int)))
            mask = feature_mask(frame.shape, (max(x0, 0), max(y0, 0), x1, y1), moved_excludes)
            fresh = cv2.goodFeaturesToTrack(frame, 300, 0.01, 8, mask=mask)
            if fresh is not None:
                inverse = cv2.invertAffineTransform(transform)
                fresh_anchor = fresh @ inverse[:, :2].T + inverse[:, 2]
                current_points = numpy.concatenate([current_points, fresh]).astype(numpy.float32)
                anchor_coords = numpy.concatenate([anchor_coords, fresh_anchor]).astype(numpy.float32)
        previous = frame
    return results


def smooth(transforms, window=5):
    array = numpy.array([t.ravel() for t in transforms])
    kernel = numpy.ones(window) / window
    padded = numpy.pad(array, ((window // 2, window // 2), (0, 0)), mode="edge")
    return [numpy.convolve(padded[:, k], kernel, mode="valid") for k in range(6)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--anchor", type=float, required=True)
    parser.add_argument("--box", required=True)
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    args = parser.parse_args()

    box = tuple(int(v) for v in args.box.split(","))
    excludes = [tuple(int(v) for v in e.split(",")) for e in args.exclude]
    frames = read_frames(args.video, args.fps, args.width, args.height)
    anchor = min(round(args.anchor * args.fps), len(frames) - 1)
    points = cv2.goodFeaturesToTrack(frames[anchor], 400, 0.01, 8, mask=feature_mask(frames[anchor].shape, box, excludes))
    points = points.astype(numpy.float32)
    forward = track_direction(frames, list(range(anchor, len(frames))), points, box, excludes)
    backward = track_direction(frames, list(range(anchor, -1, -1)), points, box, excludes)
    ordered = [forward.get(i, backward.get(i)) for i in range(len(frames))]
    columns = smooth(ordered)
    transforms = [[round(float(columns[k][i]), 5) for k in range(6)] for i in range(len(frames))]
    args.out.write_text(json.dumps({"fps": args.fps, "anchor_frame": anchor, "transforms": transforms}))
    scales = [numpy.hypot(t[0], t[3]) for t in transforms]
    print(f"{len(frames)} frames, anchor {anchor}, features {len(points)}, scale range {min(scales):.2f}-{max(scales):.2f}")


if __name__ == "__main__":
    main()

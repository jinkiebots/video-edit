"""Fit a parametric colour grade so a clip's tone statistics match a reference reel.

Grade (applied to RGB in 0-1): per-channel gains (white balance) -> gamma -> contrast around a pivot
-> global saturation -> extra skin-hue saturation. Statistics matched: frame luma p2/p50/p98, frame
saturation, warmth (R-B), face saturation and warmth. Prints the fitted parameters as JSON for
plan["grade_params"] (scripts/face_fx.py applies them with apply_grade()).

Usage: .venv/bin/python -I scripts/fit_grade.py REF.mp4 "t,t,..." SOURCE "t,t,..." [--face x0,y0,x1,y1]
"""

import json
import sys

import cv2
import numpy

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from image_stats import frame, stats  # noqa: E402

FACE = (0.25, 0.2, 0.75, 0.55)


def apply_grade(rgb, p):
    x = rgb.astype(numpy.float32) / 255
    x = x * numpy.array([p["r"], p.get("g", 1.0), p["b"]], numpy.float32) * p.get("exposure", 1.0)
    x = numpy.clip(x, 0, 1) ** p["gamma"]
    x = p["pivot"] + (x - p["pivot"]) * p["contrast"]
    x = numpy.clip(x, 0, 1)
    lum = (x * numpy.array([0.299, 0.587, 0.114], numpy.float32)).sum(axis=2, keepdims=True)
    x = lum + (x - lum) * p["sat"]
    if p.get("skin_sat", 1.0) != 1.0 or p.get("skin_hue") or p.get("skin_rgb"):
        hsv = cv2.cvtColor((numpy.clip(x, 0, 1) * 255).astype(numpy.uint8), cv2.COLOR_RGB2HSV).astype(numpy.float32)
        skin = ((hsv[..., 0] < 25) | (hsv[..., 0] > 170)) & (hsv[..., 1] > 40) & (hsv[..., 2] > 70)
        skin = cv2.GaussianBlur(skin.astype(numpy.float32), (0, 0), 3)
        factor = 1 + (p.get("skin_sat", 1.0) - 1) * skin
        hsv[..., 1] = numpy.clip(hsv[..., 1] * factor, 0, 255)
        if p.get("skin_hue"):  # OpenCV hue units (degrees / 2); negative rotates orange toward pink
            hsv[..., 0] = (hsv[..., 0] + p["skin_hue"] * skin) % 180
        x = cv2.cvtColor(hsv.astype(numpy.uint8), cv2.COLOR_HSV2RGB).astype(numpy.float32) / 255
        if p.get("skin_rgb"):
            x = x + numpy.array(p["skin_rgb"], numpy.float32)[None, None, :] / 255 * skin[..., None]
    if p.get("black_floor"):
        x = p["black_floor"] + numpy.clip(x, 0, 1) * (1 - p["black_floor"])
    return (numpy.clip(x, 0, 1) * 255).astype(numpy.uint8)


def summary(frames, face=FACE):
    keys = ["p2", "p50", "p98", "std", "sat", "warm", "tint"]
    whole, faces = [], []
    for rgb in frames:
        h, w = rgb.shape[:2]
        whole.append(stats(rgb))
        faces.append(stats(rgb[int(face[1] * h):int(face[3] * h), int(face[0] * w):int(face[2] * w)]))
    return ({k: float(numpy.mean([s[k] for s in whole])) for k in keys},
            {k: float(numpy.mean([s[k] for s in faces])) for k in keys})


NAMES = ["r", "g", "b", "gamma", "contrast", "sat", "skin_sat", "exposure"]


def main() -> None:
    ref, ref_times, source, source_times = sys.argv[1:5]
    ref_frames = [frame(ref, float(t), 270, 480) for t in ref_times.split(",")]
    src_frames = [frame(source, float(t), 270, 480) for t in source_times.split(",")]
    target_whole, target_face = summary(ref_frames)
    print("target frame", {k: round(v, 1) for k, v in target_whole.items()})
    print("target face ", {k: round(v, 1) for k, v in target_face.items()})

    def params(vector):
        p = dict(zip(NAMES, vector))
        p["pivot"] = 0.45
        return p

    def loss(vector):
        p = params(vector)
        whole, face = summary([apply_grade(f, p) for f in src_frames])
        terms = [
            (whole["p2"] - target_whole["p2"]) / 6, (whole["p50"] - target_whole["p50"]) / 6,
            (whole["p98"] - target_whole["p98"]) / 5, (whole["sat"] - target_whole["sat"]) / 6,
            (whole["warm"] - target_whole["warm"]) / 5, (face["sat"] - target_face["sat"]) / 6,
            (face["warm"] - target_face["warm"]) / 5, (whole["std"] - target_whole["std"]) / 6,
            (whole["tint"] - target_whole["tint"]) / 2, (face["tint"] - target_face["tint"]) / 2,
        ]
        return float(sum(t * t for t in terms))

    vector = numpy.array([0.9, 0.9, 0.9, 1.3, 0.96, 0.7, 0.8, 1.1])
    steps = numpy.array([0.04, 0.04, 0.04, 0.1, 0.1, 0.08, 0.1, 0.06])
    current = loss(vector)
    for _ in range(6):  # coordinate descent with shrinking steps (no scipy in this venv)
        improved = True
        while improved:
            improved = False
            for i in range(len(vector)):
                for sign in (1, -1):
                    trial = vector.copy()
                    trial[i] += sign * steps[i]
                    value = loss(trial)
                    if value < current:
                        vector, current, improved = trial, value, True
        steps /= 2
    best = params(vector)

    class Result:
        fun = current
    result = Result()
    whole, face = summary([apply_grade(f, best) for f in src_frames])
    print("fitted frame", {k: round(v, 1) for k, v in whole.items()})
    print("fitted face ", {k: round(v, 1) for k, v in face.items()})
    print("loss", round(result.fun, 3))
    print(json.dumps({k: round(float(v), 4) for k, v in best.items()}))


if __name__ == "__main__":
    main()

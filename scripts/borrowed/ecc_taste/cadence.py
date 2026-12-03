# Borrowed code. Origin: https://github.com/affaan-m/everything-claude-code
# Commit: 4adeee6732a12d1540f49a4d50a38ce8c97f9a53
# Original path: skills/taste-application/scripts/taste/cadence.py
# License: MIT, Copyright (c) 2026 Affaan Mustafa (full text in LICENSE next to this folder's files)
# Modified: PySceneDetect made optional: added an OpenCV single-decode HSV content-delta detector (_sweep_detector_opencv) used when scenedetect is not installed; removed the fal/Seedance generation helpers (GEN_DURATIONS, quantize_gen_duration, plan_takes); added a script bootstrap and a CLI
"""Edit-rhythm distillation: where a reference cuts, and how often.

Cut rhythm is the half of "taste" that never survives a text prompt. A VLM
asked to describe a reference will happily say "fast-paced editing", which is
useless downstream. Actual shot boundaries give a distribution you can
generate against: how long shots run, how much that varies, where cuts land.

The output drives two things:

* how many shots ``apply.py`` asks the video model for, and how long each
  one should be;
* the timeline emitted for Resolve, so the finished cut inherits the
  reference's pacing instead of a default 5-seconds-per-clip layout.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict, field
from pathlib import Path

import numpy as np

if __package__ in (None, ""):  # run as a script: make the package importable
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "ecc_taste"

from .frames import probe


@dataclass
class Shot:
    index: int
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "start": round(self.start, 4),
            "end": round(self.end, 4),
            "duration": round(self.duration, 4),
        }


@dataclass
class Cadence:
    """Distilled pacing of a reference set."""

    shots: list[dict] = field(default_factory=list)
    mean_shot: float = 0.0
    median_shot: float = 0.0
    p25_shot: float = 0.0
    p75_shot: float = 0.0
    min_shot: float = 0.0
    max_shot: float = 0.0
    cuts_per_min: float = 0.0
    rhythm_variance: float = 0.0  # std/mean; low = metronomic, high = jazzy
    total_duration: float = 0.0
    fps: float = 24.0
    n_shots: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Cadence":
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def plan_shots(self, target_duration: float) -> list[float]:
        """Propose shot durations filling ``target_duration`` at this cadence.

        Samples from the reference's own shot-length distribution rather than
        using the mean, so the result inherits its rhythm variance instead of
        flattening into evenly spaced clips.
        """
        durations = [s["duration"] for s in self.shots if s.get("duration", 0) > 0.05]
        if not durations:
            durations = [max(self.mean_shot, 1.0)]

        rng = np.random.default_rng(7)
        pool = np.asarray(durations, dtype=float)
        out: list[float] = []
        acc = 0.0
        while acc < target_duration:
            d = float(rng.choice(pool))
            remaining = target_duration - acc
            if remaining < d * 0.5:
                break
            d = min(d, remaining)
            out.append(round(d, 3))
            acc += d
        if not out:
            out = [round(target_duration, 3)]
        return out


_SWEEP = (30.0, 24.0, 19.0, 15.0, 12.0, 9.0)
_MAX_CUTS_PER_MIN = 100.0


def _sweep_detector(path: str | Path, thresholds, min_len_frames: int) -> dict:
    """Use PySceneDetect when installed, else the OpenCV equivalent below."""
    try:
        import scenedetect  # noqa: F401
    except ImportError:
        return _sweep_detector_opencv(path, thresholds, min_len_frames)
    return _sweep_detector_scenedetect(path, thresholds, min_len_frames)


class _Timecode:
    """Stand-in for scenedetect's FrameTimecode (only get_seconds() is used)."""

    def __init__(self, seconds: float):
        self._s = float(seconds)

    def get_seconds(self) -> float:
        return self._s


def _content_scores(path: str | Path, max_edge: int = 480) -> tuple[np.ndarray, float, int]:
    """Per-frame HSV content delta, as PySceneDetect's ContentDetector computes it.

    Score of frame i = mean of |dH|, |dS|, |dV| against frame i-1 on the 0-255
    scale (ContentDetector's default weights 1,1,1,0 - edges off). Decoded once.
    """
    import cv2

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open video: {path}")
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 24.0
    scores = [0.0]
    prev = None
    n = 0
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        n += 1
        h, w = bgr.shape[:2]
        scale = max_edge / max(h, w)
        if scale < 1.0:
            bgr = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.int16)
        if prev is not None:
            scores.append(float(np.abs(hsv - prev).reshape(-1, 3).mean(axis=0).mean()))
        prev = hsv
    cap.release()
    return np.asarray(scores[:n], dtype=float), fps, n


def _sweep_detector_opencv(path: str | Path, thresholds, min_len_frames: int) -> dict:
    scores, fps, n = _content_scores(path)
    out: dict[float, list] = {}
    for t in thresholds:
        cuts = [0]
        for i in range(1, n):
            if scores[i] >= t and i - cuts[-1] >= min_len_frames:
                cuts.append(i)
        bounds = cuts + [n]
        out[t] = [(_Timecode(a / fps), _Timecode(b / fps)) for a, b in zip(bounds, bounds[1:])]
    return out


def _sweep_detector_scenedetect(path: str | Path, thresholds, min_len_frames: int) -> dict:
    """Run the whole threshold sweep with a single decode pass.

    The naive version calls scenedetect once per threshold, which re-decodes
    the file every time - on 60fps source that is the difference between
    seconds and minutes. A shared StatsManager caches the per-frame content
    metric, so only the first pass computes it and the rest just re-threshold
    the cached values. Frames are also downscaled before analysis: shot
    boundaries are a global-content signal and survive it intact.
    """
    from scenedetect import open_video, SceneManager, StatsManager, ContentDetector

    stats = StatsManager()
    out: dict[float, list] = {}
    for t in thresholds:
        video = open_video(str(path))
        # Cap the long edge around 480px for the detector; large frames cost
        # decode time without improving boundary detection.
        try:
            video.set_downscale_factor()  # auto
        except Exception:
            pass
        sm = SceneManager(stats_manager=stats)
        sm.auto_downscale = True
        sm.add_detector(
            ContentDetector(threshold=t, min_scene_len=min_len_frames)
        )
        sm.detect_scenes(video, show_progress=False)
        out[t] = sm.get_scene_list()
    return out


def _run_detector(path: str | Path, threshold: float, min_len_frames: int) -> list[tuple]:
    return _sweep_detector(path, [threshold], min_len_frames)[threshold]


def detect(
    path: str | Path,
    threshold: float | None = None,
    min_scene_len: float = 0.25,
) -> Cadence:
    """Detect shot boundaries with PySceneDetect's content detector.

    ``threshold`` is HSV content delta. Passing ``None`` (the default) runs an
    adaptive sweep instead of trusting one fixed number, because the right
    value is material-dependent: a high-contrast action reference cuts hard
    enough for 30 to work, while a moody low-contrast one hides its cuts under
    it entirely. On a six-cut test reference, the library default of 27 found
    only five; the sweep finds all six.

    The sweep picks the *highest* (most conservative) threshold that still
    recovers at least 90% of the shots the most sensitive setting finds. That
    biases toward real cuts over noise-triggered false positives.
    """
    info = probe(path)
    fps = info.fps or 24.0
    min_len_frames = max(1, int(min_scene_len * fps))

    if threshold is not None:
        scenes = _run_detector(path, threshold, min_len_frames)
    else:
        counts = _sweep_detector(path, _SWEEP, min_len_frames)

        dur = max(info.duration, 1e-3)

        def rate(t: float) -> float:
            return 60.0 * len(counts[t]) / dur

        # Continuous camera moves (a slow push-in, a morph, a whip pan) can
        # trip the content detector on every frame. Thresholds implying an
        # absurd cut rate are treated as noise rather than as ground truth.
        plausible = [t for t in _SWEEP if rate(t) <= _MAX_CUTS_PER_MIN]
        pool = plausible or [_SWEEP[0]]

        best_n = max(len(counts[t]) for t in pool)
        chosen = pool[-1]
        for t in pool:  # descending sensitivity order
            if len(counts[t]) >= 0.9 * best_n:
                chosen = t
                break
        scenes = counts[chosen]

    shots: list[Shot] = []
    for i, (start, end) in enumerate(scenes):
        shots.append(Shot(index=i, start=start.get_seconds(), end=end.get_seconds()))

    # A single-shot reference (or a detector miss) still deserves valid output.
    if not shots:
        shots = [Shot(index=0, start=0.0, end=info.duration)]

    return _summarize(shots, fps=fps, total=info.duration)


def _summarize(shots: list[Shot], fps: float, total: float) -> Cadence:
    durs = np.asarray([s.duration for s in shots], dtype=float)
    durs = durs[durs > 0]
    if len(durs) == 0:
        durs = np.asarray([total or 1.0])

    mean = float(durs.mean())
    return Cadence(
        shots=[s.to_dict() for s in shots],
        mean_shot=round(mean, 4),
        median_shot=round(float(np.median(durs)), 4),
        p25_shot=round(float(np.percentile(durs, 25)), 4),
        p75_shot=round(float(np.percentile(durs, 75)), 4),
        min_shot=round(float(durs.min()), 4),
        max_shot=round(float(durs.max()), 4),
        cuts_per_min=round(60.0 * len(shots) / total, 3) if total > 0 else 0.0,
        rhythm_variance=round(float(durs.std() / mean), 4) if mean > 0 else 0.0,
        total_duration=round(total, 3),
        fps=round(fps, 4),
        n_shots=len(shots),
    )


def merge(cadences: list[Cadence]) -> Cadence:
    """Pool several references into one cadence profile.

    Shot lists are concatenated with times offset so the pooled *distribution*
    is meaningful; absolute timings across different references are not.
    """
    if not cadences:
        return Cadence()
    if len(cadences) == 1:
        return cadences[0]

    shots: list[Shot] = []
    offset = 0.0
    for c in cadences:
        for s in c.shots:
            shots.append(
                Shot(index=len(shots), start=s["start"] + offset, end=s["end"] + offset)
            )
        offset += c.total_duration

    fps = float(np.median([c.fps for c in cadences]))
    return _summarize(shots, fps=fps, total=offset)


def keyframe_timestamps(cadence: Cadence, per_shot: float = 0.5, limit: int = 12) -> list[float]:
    """Representative timestamps: a point ``per_shot`` of the way through each shot.

    Longest shots first, because those establish the look, whereas short ones
    are often motion-blurred transition frames.
    """
    ranked = sorted(cadence.shots, key=lambda s: -s.get("duration", 0.0))
    out = [round(s["start"] + s.get("duration", 0.0) * per_shot, 3) for s in ranked[:limit]]
    return sorted(out)


def save(cadence: Cadence, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cadence.to_dict(), indent=2), encoding="utf-8")
    return path


def load(path: str | Path) -> Cadence:
    return Cadence.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def _main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Measure a reference's cut cadence.")
    ap.add_argument("videos", nargs="+", help="one or more reference videos (pooled)")
    ap.add_argument("--out", help="write cadence.json here")
    ap.add_argument("--plan", type=float, help="also print a shot plan for this many seconds")
    ap.add_argument("--threshold", type=float, help="fixed content threshold (default: adaptive sweep)")
    a = ap.parse_args()
    cad = merge([detect(v, threshold=a.threshold) for v in a.videos])
    summary = {k: v for k, v in cad.to_dict().items() if k != "shots"}
    print(json.dumps(summary, indent=2))
    if a.plan:
        print("plan:", cad.plan_shots(a.plan))
    if a.out:
        save(cad, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())

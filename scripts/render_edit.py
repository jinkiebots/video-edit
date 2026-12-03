"""Scriptable render engine for vertical short-form edits (Reels / TikTok).

Takes an edit plan (what to cut, say and show) and a style (how it looks) and renders a
1080x1920 30 fps H.264/AAC mp4 normalised to about -14 LUFS.

Pipeline:
  1. Each plan segment is trimmed (optionally silence-trimmed into sub-segments),
     reframed to 9:16 (center / blur / face / fit), punch-in zoomed and encoded to a
     high-quality intermediate. "macro_insert" segments are a 2-3x crop of a face
     region of the same source.
  2. Intermediates are concatenated into one body clip.
  3. faster-whisper transcribes the body for word-level timestamps.
  4. Text (word captions or two-tier caption beats, hook title, series title, macro
     labels and arrows) is drawn with Pillow into a per-frame transparent PNG
     sequence (repeated frames are hard links to one file) and overlaid in one
     ffmpeg pass. This Homebrew ffmpeg has no libass, freetype or drawtext, so text
     never goes through ffmpeg. An .ass sidecar with the same timing is written for
     inspection or other tools. Emphasis cut-zooms are applied in the same pass.
  5. Voice + optional music bed (ducked with sidechaincompress) are mixed and
     loudness-normalised with two-pass loudnorm.

All visual choices come from the style JSON (styles/default.json documents every
key). Sizes are 1080x1920 reference pixels and scale with --preview. Times in the plan
for captions/overlays are on the output timeline (after cuts and silence trim).

Usage:
  .venv/bin/python -I scripts/render_edit.py PLAN.json --style styles/default.json \
      [--output renders/out.mp4] [--preview] [--snapshots 0.5,2,6] [--transcript t.json]
"""

from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCE_WIDTH = 1080
VERBOSE = False


# --------------------------------------------------------------------------- utils


def log(message: str) -> None:
    print(f"[render] {message}", file=sys.stderr, flush=True)


def run(command: list[str], capture: bool = False) -> str:
    if VERBOSE:
        log(" ".join(command))
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        tail = "\n".join((result.stderr or "").strip().splitlines()[-25:])
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(command[:6])} ...\n{tail}")
    return (result.stdout or "") + (result.stderr or "") if capture else ""


def deep_merge(base: dict, override: dict) -> dict:
    merged = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def load_style(path: Path, seen: set | None = None) -> dict:
    seen = seen or set()
    path = path.resolve()
    if path in seen:
        raise ValueError(f"style 'extends' cycle at {path}")
    seen.add(path)
    style = json.loads(path.read_text())
    parent = style.pop("extends", None)
    if parent:
        style = deep_merge(load_style(path.parent / parent, seen), style)
    return style


def resolve_path(value: str, plan_dir: Path) -> Path:
    candidate = Path(os.path.expanduser(value))
    if candidate.is_absolute():
        return candidate
    for base in (Path.cwd(), plan_dir, REPO_ROOT):
        if (base / candidate).exists():
            return (base / candidate).resolve()
    return (Path.cwd() / candidate).resolve()


def parse_color(value: str) -> tuple[int, int, int, int]:
    text = value.lstrip("#")
    if len(text) == 6:
        text += "FF"
    if len(text) != 8:
        raise ValueError(f"colour must be #RRGGBB or #RRGGBBAA, got {value!r}")
    return tuple(int(text[i : i + 2], 16) for i in range(0, 8, 2))  # type: ignore[return-value]


def snap(seconds: float, fps: int) -> float:
    return round(seconds * fps) / fps


def even(value: float) -> int:
    return max(2, int(round(value / 2)) * 2)


def probe(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(path)
    output = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)], capture=True)
    data = json.loads(output[output.index("{") :])
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    info = {"duration": float(data["format"].get("duration", 0)), "audio_streams": audio}
    if not video:
        raise ValueError(f"{path} has no video stream")
    width, height = video["width"], video["height"]
    for side in video.get("side_data_list", []) or []:
        if abs(int(side.get("rotation", 0))) % 180 == 90:
            width, height = height, width
    info.update(width=width, height=height)
    return info


# --------------------------------------------------------------------------- silence trim


def detect_kept_ranges(source: Path, start: float, end: float, audio_index: int, params: dict) -> list[tuple[float, float]]:
    """Return absolute (start, end) ranges of the segment that are not dead air."""
    output = run(
        ["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(source),
         "-map", f"0:a:{audio_index}", "-af", f"silencedetect=noise={params['threshold_db']}dB:duration={params['min_silence']}",
         "-f", "null", "-"],
        capture=True,
    )
    length = end - start
    silences: list[list[float]] = []
    for line in output.splitlines():
        if "silence_start:" in line:
            silences.append([max(0.0, float(line.split("silence_start:")[1].split()[0])), length])
        elif "silence_end:" in line and silences:
            silences[-1][1] = min(length, float(line.split("silence_end:")[1].split()[0]))
    kept: list[tuple[float, float]] = []
    cursor = 0.0
    for silence_start, silence_end in silences:
        if silence_start > cursor:
            kept.append((cursor, silence_start))
        cursor = max(cursor, silence_end)
    if cursor < length:
        kept.append((cursor, length))
    pad = params["padding"]
    merged: list[list[float]] = []
    for a, b in ((max(0.0, a - pad), min(length, b + pad)) for a, b in kept):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    result = [(start + a, start + b) for a, b in merged if b - a >= params["min_keep"]]
    return result or [(start, end)]


# --------------------------------------------------------------------------- face detection


def find_face_detector(face_style: dict):
    """Return callable(bgr) -> list of faces {cx, cy, w, h, score, landmarks}, or None.

    YuNet (cv2.FaceDetectorYN, needs reframe.face.yunet_model .onnx) also returns eye and
    mouth landmarks. Haar works only on OpenCV builds that still ship CascadeClassifier.
    """
    import cv2

    model = face_style.get("yunet_model")
    if model and Path(os.path.expanduser(model)).exists():
        detector = cv2.FaceDetectorYN.create(os.path.expanduser(model), "", (320, 320), face_style.get("min_confidence", 0.6))

        def detect_yunet(image):
            detector.setInputSize((image.shape[1], image.shape[0]))
            _, faces = detector.detect(image)
            result = []
            for f in faces if faces is not None else []:
                landmarks = {"right_eye": (f[4], f[5]), "left_eye": (f[6], f[7]), "nose": (f[8], f[9]),
                             "mouth_right": (f[10], f[11]), "mouth_left": (f[12], f[13])}
                result.append({"cx": f[0] + f[2] / 2, "cy": f[1] + f[3] / 2, "w": f[2], "h": f[3], "score": float(f[-1]),
                               "landmarks": landmarks})
            return result

        return detect_yunet
    data_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
    candidates = [face_style.get("haar_cascade")] + ([os.path.join(data_dir, "haarcascade_frontalface_default.xml")] if data_dir else [])
    for cascade_path in candidates:
        if cascade_path and Path(os.path.expanduser(cascade_path)).exists() and hasattr(cv2, "CascadeClassifier"):
            cascade = cv2.CascadeClassifier(os.path.expanduser(cascade_path))

            def detect_haar(image):
                gray = cv2.equalizeHist(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
                side = int(min(image.shape[:2]) * face_style.get("min_face_frac", 0.06))
                return [{"cx": x + w / 2, "cy": y + h / 2, "w": w, "h": h, "score": float(w * h), "landmarks": None}
                        for x, y, w, h in cascade.detectMultiScale(gray, 1.1, 5, minSize=(side, side))]

            return detect_haar
    return None


def sample_frames(source: Path, start: float, end: float, interval: float, sample_width: int = 480):
    info = probe(source)
    sample_height = even(info["height"] * sample_width / info["width"])
    raw = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(source),
         "-map", "0:v:0", "-vf", f"fps=1/{interval},scale={sample_width}:{sample_height}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        capture_output=True, check=True,
    ).stdout
    size = sample_width * sample_height * 3
    return [np.frombuffer(raw[i * size : (i + 1) * size], np.uint8).reshape(sample_height, sample_width, 3)
            for i in range(len(raw) // size)]


def face_track(source: Path, start: float, end: float, face_style: dict) -> list[tuple[float, float]] | None:
    """Sample every ~interval s and return smoothed (t, center_x_fraction) keys."""
    detector = find_face_detector(face_style)
    if detector is None:
        log("face reframe: no detector model (set reframe.face.yunet_model or haar_cascade); using center crop")
        return None
    interval = face_style.get("sample_interval", 0.5)
    frames = sample_frames(source, start, end, interval)
    centers = []
    for image in frames:
        faces = detector(image)
        centers.append(max(faces, key=lambda f: f["score"])["cx"] / image.shape[1] if faces else None)
    known = [i for i, c in enumerate(centers) if c is not None]
    if not known:
        log("face reframe: no faces found; using center crop")
        return None
    values = np.interp(range(len(centers)), known, [centers[i] for i in known])
    if len(values) >= 3:  # median-of-3 rejects single-sample false positives
        values = np.array([np.median(values[max(0, i - 1) : i + 2]) for i in range(len(values))])
    alpha = face_style.get("smoothing", 0.35)  # EMA weight of the new sample; lower is smoother
    forward = values.copy()
    for i in range(1, len(forward)):
        forward[i] = alpha * values[i] + (1 - alpha) * forward[i - 1]
    smoothed = forward.copy()
    for i in range(len(smoothed) - 2, -1, -1):  # backward pass cancels the EMA lag
        smoothed[i] = alpha * forward[i] + (1 - alpha) * smoothed[i + 1]
    return [(i * interval + interval / 2, float(v)) for i, v in enumerate(smoothed)]


def locate_feature(source: Path, start: float, end: float, target, style: dict) -> tuple[float, float]:
    """Normalised (x, y) of a face feature ('eyes', 'lips', 'left_eye', ...) or explicit {x, y}."""
    if isinstance(target, dict):
        return float(target["x"]), float(target["y"])
    if isinstance(target, (list, tuple)):
        return float(target[0]), float(target[1])
    macro_style = style.get("macro", {})
    detector = find_face_detector(style["reframe"].get("face", {}))
    if detector:
        points = []
        for image in sample_frames(source, start, end, max(0.2, (end - start) / 3)):
            faces = detector(image)
            if not faces:
                continue
            face = max(faces, key=lambda f: f["score"])
            h, w = image.shape[:2]
            marks = face.get("landmarks")
            if marks:
                eyes = ((marks["left_eye"][0] + marks["right_eye"][0]) / 2, (marks["left_eye"][1] + marks["right_eye"][1]) / 2)
                lips = ((marks["mouth_left"][0] + marks["mouth_right"][0]) / 2, (marks["mouth_left"][1] + marks["mouth_right"][1]) / 2)
                lookup = {"eyes": eyes, "lips": lips, "left_eye": marks["left_eye"], "right_eye": marks["right_eye"], "nose": marks["nose"]}
                if target in lookup:
                    points.append((lookup[target][0] / w, lookup[target][1] / h))
                    continue
            ratios = macro_style.get("face_ratios", {}).get(target, [0.0, -0.12])  # offset from face centre in face sizes
            points.append(((face["cx"] + ratios[0] * face["w"]) / w, (face["cy"] + ratios[1] * face["h"]) / h))
        if points:
            return float(np.median([p[0] for p in points])), float(np.median([p[1] for p in points]))
    fallback = macro_style.get("fallback_targets", {}).get(target)
    if not fallback:
        raise ValueError(f"macro_insert target {target!r}: no face detector available and no fallback; give {{'x':..,'y':..}}")
    log(f"macro_insert: no face detector model; using fallback position for {target!r} {fallback} (set an explicit target to be exact)")
    return float(fallback[0]), float(fallback[1])


def piecewise_expression(keys: list[tuple[float, float]], var: str = "t") -> str:
    """ffmpeg expression that linearly interpolates (time, value) keys, holding the ends."""
    if len(keys) == 1:
        return f"{keys[0][1]:.3f}"
    terms = [f"lt({var},{keys[0][0]:.3f})*{keys[0][1]:.3f}"]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        slope = (v1 - v0) / (t1 - t0)
        terms.append(f"between({var},{t0:.3f},{t1:.3f})*({v0:.3f}+{slope:.4f}*({var}-{t0:.3f}))")
    terms.append(f"gt({var},{keys[-1][0]:.3f})*{keys[-1][1]:.3f}")
    return "+".join(terms)


# --------------------------------------------------------------------------- segments


def zoom_spec(segment: dict, style: dict) -> dict:
    defaults = style["zoom"]
    raw = segment.get("zoom", defaults.get("default_scale", 1.0))
    spec = {"from": 1.0, "to": 1.0, "mode": defaults.get("mode", "cut"), "duration": defaults.get("ramp_duration", 0.6),
            "easing": defaults.get("easing", "ease_in_out"), "anchor_x": defaults.get("anchor_x", 0.5),
            "anchor_y": defaults.get("anchor_y", 0.5)}
    if isinstance(raw, (int, float)):
        spec.update({"from": float(raw), "to": float(raw), "mode": "cut"})
    else:
        spec.update(raw)
        spec.setdefault("from", spec["to"])
    return spec


def macro_geometry(part: dict, style: dict, width: int, height: int) -> dict:
    """Crop rectangle (source px) for a macro insert and where the feature lands on screen."""
    info, segment = part["info"], part["segment"]
    macro_style = style.get("macro", {})
    zoom = float(segment.get("zoom", macro_style.get("zoom", 2.5)))
    tx, ty = locate_feature(part["source_path"], part["start"], part["end"], segment.get("target", "eyes"), style)
    src_w, src_h = info["width"], info["height"]
    cover = max(width / src_w, height / src_h)
    crop_w, crop_h = width / (cover * zoom), height / (cover * zoom)
    focus_y = macro_style.get("feature_screen_y", 0.5)  # where on screen the feature should sit
    x0 = min(max(tx * src_w - crop_w / 2, 0), src_w - crop_w)
    y0 = min(max(ty * src_h - crop_h * focus_y, 0), src_h - crop_h)
    return {"crop": (crop_w, crop_h, x0, y0),
            "feature": ((tx * src_w - x0) / crop_w * width, (ty * src_h - y0) / crop_h * height)}


def video_filter(part: dict, style: dict, width: int, height: int, fps: int, face_keys) -> str:
    segment, info = part["segment"], part["info"]
    reframe = segment.get("reframe", style["reframe"]["mode"])
    chain = ["setpts=PTS-STARTPTS", f"fps={fps}", "setsar=1"]
    src_w, src_h = info["width"], info["height"]
    if segment.get("type") == "macro_insert":
        crop_w, crop_h, x0, y0 = part["macro"]["crop"]
        chain.append(f"crop={crop_w:.1f}:{crop_h:.1f}:{x0:.1f}:{y0:.1f},scale={width}:{height}:flags=lanczos")
        return f"[0:v]{','.join(chain)},format=yuv420p[v]"
    if abs(src_w / src_h - width / height) < 0.01:
        reframe = "fit"  # already 9:16, reframing would be a no-op
    if reframe == "fit":
        base = ",".join(chain + [f"scale={width}:{height}:flags=lanczos"])
    elif reframe == "blur":
        blur = style["reframe"]
        quarter_w, quarter_h = even(width / 4), even(height / 4)
        base = (
            ",".join(chain) + ",split=2[bgsrc][fgsrc];"
            f"[bgsrc]scale={quarter_w}:{quarter_h}:force_original_aspect_ratio=increase,crop={quarter_w}:{quarter_h},"
            f"gblur=sigma={blur.get('blur_sigma', 40) * width / REFERENCE_WIDTH / 4:.2f},"
            f"eq=brightness={blur.get('blur_brightness', -0.05)}:saturation={blur.get('blur_saturation', 1.0)},scale={width}:{height}[bg];"
            f"[fgsrc]scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)*{blur.get('foreground_y', 0.5)}"
        )
    else:
        cover = max(width / src_w, height / src_h)
        scaled_w, scaled_h = even(src_w * cover), even(src_h * cover)
        chain.append(f"scale={scaled_w}:{scaled_h}:flags=lanczos")
        if reframe == "face" and face_keys:
            pixel_keys = [(t, min(max(cx * scaled_w - width / 2, 0), scaled_w - width)) for t, cx in face_keys]
            chain.append(f"crop={width}:{height}:'{piecewise_expression(pixel_keys)}':(ih-{height})/2")
        else:
            chain.append(f"crop={width}:{height}:(iw-{width})*{style['reframe'].get('center_anchor_x', 0.5)}:(ih-{height})/2")
        base = ",".join(chain)

    zoom = zoom_spec(segment, style)
    ax, ay = zoom["anchor_x"], zoom["anchor_y"]
    if zoom["mode"] == "ramp" and abs(zoom["to"] - zoom["from"]) > 1e-3:
        frames = max(1, round(zoom["duration"] * fps))
        progress = f"min(on/{frames},1)"
        if zoom["easing"] == "ease_in_out":
            progress = f"(0.5-0.5*cos(PI*{progress}))"
        elif zoom["easing"] == "ease_out":
            progress = f"(1-pow(1-{progress},3))"
        supersample = style["zoom"].get("supersample", 2)  # reduces zoompan's integer-crop jitter
        pre = f"scale={width * supersample}:{height * supersample}:flags=lanczos," if supersample > 1 else ""
        base += (f",{pre}zoompan=z='{zoom['from']}+({zoom['to']}-{zoom['from']})*{progress}'"
                 f":x='(iw-iw/zoom)*{ax}':y='(ih-ih/zoom)*{ay}':d=1:s={width}x{height}:fps={fps}")
    elif zoom["to"] > 1.0 + 1e-3:
        base += (f",scale={even(width * zoom['to'])}:{even(height * zoom['to'])}:flags=lanczos,"
                 f"crop={width}:{height}:(iw-{width})*{ax}:(ih-{height})*{ay}")
    return f"[0:v]{base},format=yuv420p[v]"


def render_segment(part: dict, style: dict, out: Path, width: int, height: int, fps: int, encoder: dict) -> float:
    source, start, end, info, segment = part["source_path"], part["start"], part["end"], part["info"], part["segment"]
    duration = snap(end - start, fps)
    face_keys = None
    if segment.get("type") != "macro_insert" and segment.get("reframe", style["reframe"]["mode"]) == "face":
        face_keys = face_track(source, start, end, style["reframe"].get("face", {}))
    graph = video_filter(part, style, width, height, fps, face_keys)
    audio_index = segment.get("audio_stream", 0)
    has_audio = len(info["audio_streams"]) > audio_index and not segment.get("mute", False)
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-i", str(source)]
    fade = min(0.012, duration / 4)
    if has_audio:
        graph += (f";[0:a:{audio_index}]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                  f"afade=t=in:d={fade},afade=t=out:st={duration - fade:.3f}:d={fade}[a]")
    else:
        command += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        graph += ";[1:a]anull[a]"
    command += ["-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-t", f"{duration:.4f}",
                "-c:v", "libx264", "-preset", encoder["intermediate_preset"], "-crf", str(encoder["intermediate_crf"]),
                "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "pcm_s16le", "-ar", "48000", str(out)]
    run(command)
    return duration


# --------------------------------------------------------------------------- transcription


def transcribe(audio_wav: Path, caption_style: dict, cache: Path) -> list[dict]:
    digest = hashlib.sha1(audio_wav.read_bytes()).hexdigest()[:16]
    key = f"{digest}-{caption_style.get('model', 'small')}-{caption_style.get('language')}-{caption_style.get('initial_prompt')}"
    if cache.exists():
        cached = json.loads(cache.read_text())
        if cached.get("key") == key:
            return cached["words"]
    from faster_whisper import WhisperModel  # lazy: slow import

    log(f"transcribing with faster-whisper {caption_style.get('model', 'small')} ({caption_style.get('compute_type', 'int8')}, CPU)")
    model = WhisperModel(caption_style.get("model", "small"), device="cpu", compute_type=caption_style.get("compute_type", "int8"))
    # faster-whisper's own file decoder breaks with the installed PyAV, so decode with ffmpeg.
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio_wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    segments, _ = model.transcribe(
        np.frombuffer(raw, dtype=np.float32), word_timestamps=True, language=caption_style.get("language"),
        vad_filter=caption_style.get("vad_filter", False), beam_size=caption_style.get("beam_size", 5),
        initial_prompt=caption_style.get("initial_prompt"),
    )
    words = [{"word": w.word.strip(), "start": w.start, "end": w.end} for s in segments for w in (s.words or []) if w.word.strip()]
    cache.write_text(json.dumps({"key": key, "words": words}, indent=1))
    return words


def normalise(text: str) -> str:
    return re.sub(r"[^\w']", "", text.lower().replace("’", "'"))


def apply_case(text: str, case: str) -> str:
    return text.upper() if case == "upper" else text.lower() if case == "lower" else text


def clean_word(text: str, caption_style: dict, replacements: dict) -> str:
    bare = re.sub(r"^[^\w']+|[^\w']+$", "", text)
    for source_word, target in replacements.items():
        if bare.lower() == source_word.lower():
            text, bare = text.replace(bare, target), target
    if caption_style.get("strip_punctuation", True):
        text = bare
    return apply_case(text, caption_style.get("text_case", "none"))


def chunk_words(words: list[dict], caption_style: dict, total: float, fps: int) -> list[dict]:
    """Group words into on-screen chunks of N words; each word gets its active span."""
    size, max_gap, hold = caption_style.get("words_per_chunk", 3), caption_style.get("max_chunk_gap", 0.6), caption_style.get("hold_after", 0.3)
    chunks: list[list[dict]] = []
    for index, word in enumerate(words):
        previous = words[index - 1] if index else None
        if (not chunks or len(chunks[-1]) >= size or (previous and word["start"] - previous["end"] > max_gap)
                or (previous and caption_style.get("break_on_punctuation", True) and re.search(r"[.,!?;:]$", previous["raw"]))):
            chunks.append([])
        chunks[-1].append(word)
    result = []
    for index, chunk in enumerate(chunks):
        start = snap(chunk[0]["start"], fps)
        next_start = chunks[index + 1][0]["start"] if index + 1 < len(chunks) else total
        end = max(snap(min(next_start, chunk[-1]["end"] + hold, total), fps), start + 1 / fps)
        spans = []
        for w_index, word in enumerate(chunk):
            w_start = snap(word["start"], fps) if w_index else start
            w_end = snap(chunk[w_index + 1]["start"], fps) if w_index + 1 < len(chunk) else end
            spans.append((w_start, max(w_end, w_start)))
        result.append({"words": [w["text"] for w in chunk], "start": start, "end": end, "spans": spans, "first": chunk[0]["index"],
                       "last": chunk[-1]["index"]})
    return result


def similar(a: str, b: str) -> float:
    return 1.0 if a == b else difflib.SequenceMatcher(None, a, b).ratio()


def match_tokens(tokens: list[str], words: list[dict], cursor: int, lookahead: int = 4) -> list[int | None] | None:
    """Align beat tokens to transcript words in order. Returns word index per token (None = unmatched)."""
    best = None
    for anchor in range(cursor, len(words)):
        assignment: list[int | None] = []
        position = anchor
        for token in tokens:
            found = next((k for k in range(position, min(len(words), position + lookahead))
                          if similar(token, normalise(words[k]["raw"])) >= 0.72), None)
            assignment.append(found)
            if found is not None:
                position = found + 1
        hits = sum(a is not None for a in assignment)
        if assignment and assignment[0] is not None and hits >= math.ceil(0.6 * len(tokens)):
            return assignment
        if best is None or hits > best[0]:
            best = (hits, assignment)
    if best and best[0] >= math.ceil(0.6 * len(tokens)):
        return best[1]
    return None


def build_beats(plan_beats: list[dict], words: list[dict], two_tier: dict, total: float, fps: int, caption_style: dict) -> list[dict]:
    """Turn plan beats (lead / emphasis / sub text) into timed beats, auto-filling uncaptioned speech."""
    timed = []
    cursor = 0
    consumed: set[int] = set()
    for beat_index, beat in enumerate(plan_beats):
        tiers = [(name, beat[name]) for name in ("lead", "emphasis", "sub") if beat.get(name)]
        display = [(name, word) for name, text in tiers for word in text.split()]
        tokens = [normalise(word) for _, word in display]
        if "start" in beat:
            cursor = next((i for i, w in enumerate(words) if w["start"] >= beat["start"] - 0.3), len(words))
        assignment = match_tokens(tokens, words, cursor) if words else None
        times: list[float | None] = [words[a]["start"] if a is not None else None for a in (assignment or [None] * len(tokens))]
        if assignment:
            matched = [a for a in assignment if a is not None]
            consumed.update(range(min(matched), max(matched) + 1))
            cursor = max(matched) + 1
        if all(t is None for t in times):
            if "start" not in beat:
                log(f"beat {beat_index}: could not find {' '.join(tokens)!r} in the transcript and no 'start' given; skipped")
                continue
            times = [beat["start"]] * len(tokens)
        known = [i for i, t in enumerate(times) if t is not None]
        filled = np.interp(range(len(times)), known, [times[i] for i in known]).tolist()
        if "start" in beat:
            filled = [max(t, beat["start"]) for t in filled]
        last_word_end = max((words[a]["end"] for a in (assignment or []) if a is not None), default=filled[-1] + 0.4)
        timed.append({"plan": beat, "display": display, "times": [snap(t, fps) for t in filled],
                      "start": snap(beat.get("start", filled[0]), fps), "explicit_end": beat.get("end"), "last_end": last_word_end})
    if two_tier.get("fill_gaps", True) and words:
        free = [w for i, w in enumerate(words) if i not in consumed]
        for chunk in chunk_words(free, caption_style | {"words_per_chunk": two_tier.get("auto_words_per_chunk", 4)}, total, fps):
            tier = two_tier.get("auto_tier", "lead")
            emphasis_set = {normalise(w) for w in two_tier.get("_emphasis_words", [])}
            display, times = [], []
            seen_emphasis = False
            for index in range(chunk["first"], chunk["last"] + 1):
                word = words[index]
                if index in consumed:
                    continue
                if normalise(word["raw"]) in emphasis_set and not seen_emphasis:
                    name, seen_emphasis = "emphasis", True
                else:
                    name = "sub" if seen_emphasis else tier
                display.append((name, word["text"]))
                times.append(snap(word["start"], fps))
            if display:
                timed.append({"plan": {"auto": True}, "display": display, "times": times, "start": times[0],
                              "explicit_end": None, "last_end": words[chunk["last"]]["end"]})
    timed.sort(key=lambda b: b["start"])
    hold = two_tier.get("hold_after", 0.25)
    for index, beat in enumerate(timed):
        next_start = timed[index + 1]["start"] if index + 1 < len(timed) else total
        end = beat["explicit_end"] if beat["explicit_end"] is not None else min(next_start, beat["last_end"] + hold)
        beat["end"] = max(snap(min(end, total), fps), beat["start"] + 1 / fps)
        if beat["end"] > next_start and beat["explicit_end"] is None:
            beat["end"] = next_start
    return timed


# --------------------------------------------------------------------------- text rendering


def resolve_font(spec, index: int = 0) -> tuple[str, int]:
    """A font spec is a path, [path, index], {path, index}, or a list of those (first that exists wins)."""
    options = spec if isinstance(spec, list) and spec and not isinstance(spec[1] if len(spec) > 1 else None, int) else [spec]
    for option in options:
        if isinstance(option, dict):
            path, face = option["path"], option.get("index", 0)
        elif isinstance(option, (list, tuple)):
            path, face = option[0], int(option[1])
        else:
            path, face = option, index
        if Path(os.path.expanduser(path)).exists():
            return os.path.expanduser(path), face
    raise FileNotFoundError(f"none of the fonts exist: {spec}")


class FontCache:
    def __init__(self) -> None:
        self.fonts: dict = {}

    def get(self, spec, index: int, size: float) -> ImageFont.FreeTypeFont:
        path, face = resolve_font(spec, index)
        key = (path, face, max(4, int(round(size))))
        if key not in self.fonts:
            self.fonts[key] = ImageFont.truetype(path, key[2], index=face)
        return self.fonts[key]


FONTS = FontCache()


def anim_scales(pop: dict) -> list[float]:
    """Per-frame scale values for a pop-in: start_scale -> overshoot -> 1.0."""
    frames = int(pop.get("frames", 4))
    start, overshoot = pop.get("start_scale", 0.8), pop.get("overshoot", 1.06)
    return [float(np.interp(i / frames, [0, 0.6, 1.0], [start, overshoot, 1.0])) for i in range(frames)]


class TextBlock:
    """A laid-out block of words (multi-line) that can be drawn with per-word effects."""

    def __init__(self, words: list[dict], text_style: dict, scale: float, max_width: float, max_lines: int,
                 forced_breaks: set[int] = frozenset(), fixed_size: float | None = None):
        self.style = text_style
        self.scale = scale
        size = fixed_size or text_style["size"] * scale
        for _ in range(40):
            self.lines = self._layout(words, size, max_width, forced_breaks)
            if fixed_size or (max(line["width"] for line in self.lines) <= max_width and len(self.lines) <= max_lines):
                break
            size *= 0.95
        self.size = size
        self.height = sum(line["height"] for line in self.lines)
        self.width = max(line["width"] for line in self.lines)

    def _font_for(self, word: dict, size: float) -> ImageFont.FreeTypeFont:
        style = self.style
        if word.get("keyword"):
            return FONTS.get(style.get("keyword_font", style["font"]), style.get("keyword_font_index", style.get("font_index", 0)),
                             size * style.get("keyword_size_scale", 1.0))
        return FONTS.get(style["font"], style.get("font_index", 0), size)

    def _layout(self, words: list[dict], size: float, max_width: float, forced_breaks) -> list[dict]:
        space = FONTS.get(self.style["font"], self.style.get("font_index", 0), size).getlength(" ") * self.style.get("word_spacing", 1.0)
        lines: list[list[dict]] = [[]]
        width = 0.0
        for index, word in enumerate(words):
            font = self._font_for(word, size)
            advance = font.getlength(word["text"]) + font.size * self.style.get("letter_spacing", 0) * max(0, len(word["text"]) - 1)
            if lines[-1] and (index in forced_breaks or width + space + advance > max_width):
                lines.append([])
                width = 0.0
            width += (space if lines[-1] else 0) + advance
            lines[-1].append(dict(word, font=font, advance=advance, index=index))
        laid_out = []
        for line in lines:
            ascent = max(item["font"].getmetrics()[0] for item in line)
            descent = max(item["font"].getmetrics()[1] for item in line)
            laid_out.append({"items": line, "width": sum(i["advance"] for i in line) + space * (len(line) - 1), "ascent": ascent,
                             "descent": descent, "height": (ascent + descent) * self.style.get("line_spacing", 1.05), "space": space})
        return laid_out

    def render(self, highlight: int | None = None, word_scale: dict | None = None, block_scale: float = 1.0,
               alpha: float = 1.0) -> tuple[Image.Image, float, float]:
        """Return (image, content_center_x, content_center_y) in image pixels."""
        style, scale = self.style, self.scale
        word_scale = word_scale or {}
        stroke = int(round(style.get("outline_width", 0) * scale))
        margin = int(self.size * 0.6 + stroke + style.get("shadow", {}).get("blur", 0) * scale * 3 + 20)
        canvas_w, canvas_h = int(self.width + 2 * margin), int(self.height + 2 * margin)
        boxes = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        text = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        box_draw = ImageDraw.Draw(boxes)
        line_box, word_box = style.get("line_box", {}), style.get("highlight_box", {})
        y = margin
        for line in self.lines:
            baseline = y + line["ascent"] + (line["height"] - line["ascent"] - line["descent"]) / 2
            x = margin + (self.width - line["width"]) / 2
            if line_box.get("enabled"):
                pad_x, pad_y = (v * scale for v in line_box.get("padding", [24, 10]))
                box_draw.rounded_rectangle([x - pad_x, baseline - line["ascent"] - pad_y, x + line["width"] + pad_x, baseline + line["descent"] + pad_y],
                                           radius=line_box.get("radius", 16) * scale, fill=parse_color(line_box.get("color", "#000000B0")))
            for item in line["items"]:
                is_active = highlight is not None and item["index"] == highlight
                fill = style.get("keyword_color", style["color"]) if item.get("keyword") else style["color"]
                if is_active:
                    fill = style.get("highlight_color", fill)
                factor = word_scale.get(item["index"], 1.0)
                center_x, center_y = x + item["advance"] / 2, baseline - line["ascent"] * 0.35
                if is_active and word_box.get("enabled"):
                    pad_x, pad_y = (v * scale * factor for v in word_box.get("padding", [14, 6]))
                    half_w, half_h = item["advance"] * factor / 2 + pad_x, line["ascent"] * 0.62 * factor + pad_y
                    box_draw.rounded_rectangle([center_x - half_w, center_y - half_h, center_x + half_w, center_y + half_h],
                                               radius=word_box.get("radius", 14) * scale, fill=parse_color(word_box["color"]))
                    fill = word_box.get("text_color", fill)
                self._draw_word(text, item, x, baseline, parse_color(fill), stroke, factor, center_x, center_y)
                x += item["advance"] + line["space"]
            y += line["height"]
        block = apply_shadow(Image.alpha_composite(boxes, text), style.get("shadow", {}), scale)
        center = (canvas_w / 2, canvas_h / 2)
        if abs(block_scale - 1.0) > 1e-3:
            scaled = block.resize((max(1, int(canvas_w * block_scale)), max(1, int(canvas_h * block_scale))), Image.LANCZOS)
            framed = Image.new("RGBA", block.size, (0, 0, 0, 0))
            framed.paste(scaled, (int(center[0] - scaled.width / 2), int(center[1] - scaled.height / 2)), scaled)
            block = framed
        if alpha < 1.0:
            block.putalpha(block.getchannel("A").point(lambda v: int(v * alpha)))
        return block, center[0], center[1]

    def _draw_word(self, canvas, item, x, baseline, fill, stroke, factor, center_x, center_y) -> None:
        scaled = abs(factor - 1) >= 1e-3
        font = FONTS.get(item["font"].path, item["font"].index, item["font"].size * factor) if scaled else item["font"]
        if scaled:  # keep the word's visual center fixed while it grows or shrinks
            x = center_x - (item["advance"] * factor) / 2
            baseline = center_y + (baseline - center_y) * factor
        stroke_width = int(round(stroke * factor))
        outline = parse_color(self.style.get("outline_color", "#000000"))
        letter_spacing = font.size * self.style.get("letter_spacing", 0)
        draw = ImageDraw.Draw(canvas)
        if not letter_spacing:
            draw.text((x, baseline), item["text"], font=font, fill=fill, anchor="ls", stroke_width=stroke_width, stroke_fill=outline)
            return
        for char in item["text"]:
            draw.text((x, baseline), char, font=font, fill=fill, anchor="ls", stroke_width=stroke_width, stroke_fill=outline)
            x += font.getlength(char) + letter_spacing


def apply_shadow(image: Image.Image, shadow_style: dict, scale: float) -> Image.Image:
    if not shadow_style.get("enabled"):
        return image
    color = parse_color(shadow_style.get("color", "#00000099"))
    mask = image.getchannel("A").point(lambda v: v * color[3] // 255)
    if shadow_style.get("blur"):
        mask = mask.filter(ImageFilter.GaussianBlur(shadow_style["blur"] * scale))
    shadow = Image.new("RGBA", image.size, color[:3] + (0,))
    shadow.putalpha(mask)
    offset_x, offset_y = (int(round(v * scale)) for v in shadow_style.get("offset", [0, 4]))
    under = Image.new("RGBA", image.size, (0, 0, 0, 0))
    under.paste(shadow, (offset_x, offset_y), shadow)
    return Image.alpha_composite(under, image)


def safe_rect(style: dict, width: int, height: int) -> tuple[float, float, float, float]:
    zone = style["safe_zone"]
    return zone["left"] * width, zone["top"] * height, width * (1 - zone["right"]), height * (1 - zone["bottom"])


def clamp_center(box_w: float, box_h: float, x: float, y: float, style: dict, width: int, height: int) -> tuple[float, float]:
    """Clamp a content box centre so the whole box stays inside the safe zone."""
    left, top, right, bottom = safe_rect(style, width, height)
    pad = style["safe_zone"].get("inner_padding", 0) * width / REFERENCE_WIDTH
    x = min(max(x, left + box_w / 2 + pad), right - box_w / 2 - pad)
    y = min(max(y, top + box_h / 2 + pad), bottom - box_h / 2 - pad)
    return x, y


def place(block_w: float, block_h: float, position: dict, style: dict, width: int, height: int) -> tuple[float, float]:
    anchor = position.get("anchor", "center")
    raw_y = position.get("y", 0.5) * height
    y = raw_y + block_h / 2 if anchor == "top" else raw_y - block_h / 2 if anchor == "bottom" else raw_y
    return clamp_center(block_w, block_h, position.get("x", 0.5) * width, y, style, width, height)


def parse_title(title: dict) -> tuple[list[dict], set[int]]:
    """'how to draw your\\n*aegyosal*' -> words with keyword flags, plus the authored line breaks."""
    lines = title["lines"] if "lines" in title else title["text"].split("\n")
    words, breaks = [], set()
    for line_index, line in enumerate(lines):
        if line_index:
            breaks.add(len(words))
        for keyword, plain in re.findall(r"\*([^*]+)\*|([^*]+)", line):
            for token in (keyword or plain).split():
                words.append({"text": apply_case(token, title.get("text_case", "none")), "keyword": bool(keyword)})
    return words, breaks


def draw_sparkles(canvas: Image.Image, box: tuple[float, float, float, float], sparkle_style: dict, scale: float, seed: int) -> None:
    """Small four-point stars and plus signs around a box (x0, y0, x1, y1)."""
    if not sparkle_style.get("enabled"):
        return
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    color = parse_color(sparkle_style.get("color", "#FFFFFF"))
    x0, y0, x1, y1 = box
    for fx, fy, size_scale, shape in sparkle_style.get("placements", []):
        cx, cy = x0 + fx * (x1 - x0), y0 + fy * (y1 - y0)
        radius = sparkle_style.get("size", 26) * scale * size_scale
        if shape == "plus":
            line = max(2, int(radius * 0.22))
            draw.line([(cx - radius, cy), (cx + radius, cy)], fill=color, width=line)
            draw.line([(cx, cy - radius), (cx, cy + radius)], fill=color, width=line)
        else:
            inner = radius * sparkle_style.get("inner_ratio", 0.26)
            points = [(cx + (radius if i % 2 == 0 else inner) * math.cos(i * math.pi / 4 - math.pi / 2),
                       cy + (radius if i % 2 == 0 else inner) * math.sin(i * math.pi / 4 - math.pi / 2)) for i in range(8)]
            draw.polygon(points, fill=color)
    canvas.alpha_composite(apply_shadow(layer, sparkle_style.get("shadow", {}), scale))


def draw_arrow(canvas: Image.Image, start: tuple[float, float], end: tuple[float, float], arrow_style: dict, scale: float, seed: int,
               progress: float = 1.0) -> None:
    """Hand-drawn curved arrow: a slightly wobbly quadratic curve with an open arrowhead at `end`."""
    color = parse_color(arrow_style.get("color", "#FFFFFF"))
    width = max(2, int(arrow_style.get("width", 9) * scale))
    (sx, sy), (ex, ey) = start, end
    length = math.hypot(ex - sx, ey - sy) or 1.0
    normal = (-(ey - sy) / length, (ex - sx) / length)
    bend = arrow_style.get("curve", 0.3) * length * (1 if arrow_style.get("bend", "right") == "right" else -1)
    control = ((sx + ex) / 2 + normal[0] * bend, (sy + ey) / 2 + normal[1] * bend)
    rng = random.Random(seed)
    wobble = arrow_style.get("wobble", 2.5) * scale
    phase = rng.random() * math.tau
    points = []
    steps = 48
    for i in range(int(steps * progress) + 1):
        t = i / steps
        px = (1 - t) ** 2 * sx + 2 * (1 - t) * t * control[0] + t ** 2 * ex
        py = (1 - t) ** 2 * sy + 2 * (1 - t) * t * control[1] + t ** 2 * ey
        jitter = math.sin(t * 9 + phase) * wobble * math.sin(math.pi * t)
        points.append((px + normal[0] * jitter, py + normal[1] * jitter))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.line(points, fill=color, width=width, joint="curve")
    for px, py in (points[0], points[-1]):
        draw.ellipse([px - width / 2, py - width / 2, px + width / 2, py + width / 2], fill=color)
    if progress >= 1.0:
        tx, ty = points[-1][0] - points[-4][0], points[-1][1] - points[-4][1]
        angle = math.atan2(ty, tx)
        head = arrow_style.get("head", 34) * scale
        spread = math.radians(arrow_style.get("head_angle", 32))
        for side in (-1, 1):
            hx = ex - head * math.cos(angle + side * spread)
            hy = ey - head * math.sin(angle + side * spread)
            draw.line([(ex, ey), (hx, hy)], fill=color, width=width)
            draw.ellipse([hx - width / 2, hy - width / 2, hx + width / 2, hy + width / 2], fill=color)
    canvas.alpha_composite(apply_shadow(layer, arrow_style.get("shadow", {}), scale))


# --------------------------------------------------------------------------- overlay layers
# Each layer maps an output frame to a hashable state key (or None) and draws a key onto a
# full-frame canvas. Frames whose combined keys repeat reuse one PNG.


class Context:
    def __init__(self, style: dict, width: int, height: int, fps: int):
        self.style, self.width, self.height, self.fps = style, width, height, fps
        self.scale = width / REFERENCE_WIDTH
        left, _, right, _ = safe_rect(style, width, height)
        self.safe_width = right - left


def pop_factor(frame: int, start_frame: int, scales: list[float]) -> float:
    k = frame - start_frame
    return scales[k] if 0 <= k < len(scales) else 1.0


class ChunkCaptionLayer:
    """Classic word captions: chunks of N words with the active word highlighted."""

    def __init__(self, chunks: list[dict], ctx: Context):
        self.ctx, self.chunks = ctx, chunks
        self.style = ctx.style["captions"]
        self.blocks = [TextBlock([{"text": w} for w in c["words"]], self.style, ctx.scale, ctx.safe_width * self.style.get("max_width_frac", 1.0),
                                 self.style.get("max_lines", 2)) for c in chunks]
        pop = self.style.get("pop_in", {})
        self.pop_mode = pop.get("mode", "word")
        self.pop = anim_scales(pop) if pop.get("enabled") else []

    def key(self, frame: int):
        t = frame / self.ctx.fps + 1e-6
        for index, chunk in enumerate(self.chunks):
            if chunk["start"] <= t < chunk["end"]:
                active = next((i for i, (a, b) in enumerate(chunk["spans"]) if a <= t < b), len(chunk["spans"]) - 1)
                reference = chunk["spans"][active][0] if self.pop_mode == "word" else chunk["start"]
                factor = pop_factor(frame, round(reference * self.ctx.fps), self.pop)
                highlight = active if self.style.get("highlight_active", True) else None
                return (index, highlight, round(factor, 3) if self.pop_mode == "word" else 1.0, round(factor, 3) if self.pop_mode != "word" else 1.0)
        return None

    def draw(self, canvas: Image.Image, key) -> None:
        index, highlight, word_factor, block_factor = key
        block = self.blocks[index]
        image, cx, cy = block.render(highlight, {highlight: word_factor} if highlight is not None else {}, block_factor)
        px, py = place(block.width, block.height, self.style.get("position", {}), self.ctx.style, self.ctx.width, self.ctx.height)
        canvas.alpha_composite(image, (int(round(px - cx)), int(round(py - cy))))


class TitleLayer:
    """Hook title: multi-line, *keyword* runs in a second font/colour, pop and fades."""

    def __init__(self, title: dict, ctx: Context):
        self.ctx = ctx
        self.style = deep_merge(ctx.style["title"], {k: v for k, v in title.items() if k not in ("text", "lines")})
        words, breaks = parse_title(self.style | {k: title[k] for k in ("text", "lines") if k in title})
        max_lines = len(breaks) + 1 if self.style.get("keep_lines", True) else self.style.get("max_lines", 4)
        self.block = TextBlock(words, self.style, ctx.scale, ctx.safe_width * self.style.get("max_width_frac", 1.0), max_lines, breaks)
        fps = ctx.fps
        self.start, self.end = round(self.style.get("start", 0) * fps), round(self.style.get("end", 2.5) * fps)
        animation = self.style.get("animation", {})
        self.pop = anim_scales(animation) if animation.get("type") == "pop" else []
        self.fade_in, self.fade_out = round(animation.get("fade_in", 0) * fps), round(animation.get("fade_out", 0.15) * fps)

    def key(self, frame: int):
        if not self.start <= frame < self.end:
            return None
        k = frame - self.start
        alpha = 1.0
        if self.fade_in and k < self.fade_in:
            alpha = (k + 1) / (self.fade_in + 1)
        if self.fade_out and frame >= self.end - self.fade_out:
            alpha = min(alpha, (self.end - frame) / (self.fade_out + 1))
        return (round(pop_factor(frame, self.start, self.pop), 3), round(alpha, 3))

    def draw(self, canvas: Image.Image, key) -> None:
        image, cx, cy = self.block.render(None, None, key[0], key[1])
        px, py = place(self.block.width, self.block.height, self.style.get("position", {}), self.ctx.style, self.ctx.width, self.ctx.height)
        canvas.alpha_composite(image, (int(round(px - cx)), int(round(py - cy))))


class StackLayer:
    """Vertically stacked text tiers (lead / emphasis / sub) shown over a time window.

    Used for two-tier caption beats, the series title and macro-insert labels. Each tier
    reveals word by word at given times; a tier can pop in when it first appears.
    """

    def __init__(self, ctx: Context, items: list[dict], suppress: list[tuple[float, float]] = ()):
        # item: {start, end, tiers: [{style, words, times, pop, gap}], position {x, y, anchor}, extras}
        self.ctx, self.items = ctx, []
        self.suppress = [(round(a * ctx.fps), round(b * ctx.fps)) for a, b in suppress]
        for item in items:
            prepared = []
            for tier in item["tiers"]:
                max_width = ctx.safe_width * tier["style"].get("max_width_frac", 1.0)
                full = TextBlock([{"text": w} for w in tier["words"]], tier["style"], ctx.scale, max_width, tier["style"].get("max_lines", 2))
                prepared.append(dict(tier, full=full, max_width=max_width, frames=[round(t * ctx.fps) for t in tier["times"]],
                                     scales=anim_scales(tier["pop"]) if tier.get("pop", {}).get("enabled") else [], cache={}))
            gaps = [t.get("gap", 0) * ctx.scale for t in prepared]
            total_h = sum(t["full"].height for t in prepared) + sum(gaps[1:])
            total_w = max(t["full"].width for t in prepared)
            cx, cy = place(total_w, total_h, item["position"], ctx.style, ctx.width, ctx.height)
            y = cy - total_h / 2
            for index, tier in enumerate(prepared):
                y += gaps[index] if index else 0
                tier["center_y"] = y + tier["full"].height / 2
                tier["box"] = (cx - tier["full"].width / 2, y, cx + tier["full"].width / 2, y + tier["full"].height)
                y += tier["full"].height
            self.items.append(dict(item, tiers=prepared, center_x=cx, box=(cx - total_w / 2, cy - total_h / 2, cx + total_w / 2, cy + total_h / 2),
                                   start_frame=round(item["start"] * ctx.fps), end_frame=round(item["end"] * ctx.fps)))

    def key(self, frame: int):
        if any(a <= frame < b for a, b in self.suppress):
            return None
        for index, item in enumerate(self.items):
            if item["start_frame"] <= frame < item["end_frame"]:
                tier_keys = []
                for tier in item["tiers"]:
                    visible = sum(1 for f in tier["frames"] if f <= frame)
                    first = min(tier["frames"]) if tier["frames"] else item["start_frame"]
                    tier_keys.append((visible, round(pop_factor(frame, first, tier["scales"]), 3) if visible else 1.0))
                alpha = 1.0
                fade_out = round(item.get("fade_out", 0) * self.ctx.fps)
                if fade_out and frame >= item["end_frame"] - fade_out:
                    alpha = round((item["end_frame"] - frame) / (fade_out + 1), 3)
                extras_progress = round(min(1.0, (frame - item["start_frame"] + 1) / max(1, item.get("extras_frames", 1))), 3)
                return (index, tuple(tier_keys), alpha, extras_progress)
        return None

    def draw(self, canvas: Image.Image, key) -> None:
        index, tier_keys, alpha, extras_progress = key
        item = self.items[index]
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        for tier, (visible, factor) in zip(item["tiers"], tier_keys):
            if not visible:
                continue
            if visible not in tier["cache"]:
                tier["cache"][visible] = tier["full"] if visible == len(tier["words"]) else TextBlock(
                    [{"text": w} for w in tier["words"][:visible]], tier["style"], self.ctx.scale, tier["max_width"],
                    tier["style"].get("max_lines", 2), fixed_size=tier["full"].size)
            image, cx, cy = tier["cache"][visible].render(None, None, factor)
            layer.alpha_composite(image, (int(round(item["center_x"] - cx)), int(round(tier["center_y"] - cy))))
        if item.get("sparkles"):
            draw_sparkles(layer, item["tiers"][-1]["box"], item["sparkles"], self.ctx.scale, index)
        if item.get("arrow"):
            arrow = item["arrow"]
            draw_arrow(layer, arrow["start"], arrow["end"], arrow["style"], self.ctx.scale, index, extras_progress)
        if alpha < 1.0:
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
        canvas.alpha_composite(layer)


def resolve_position(value, named: dict, default: str) -> dict:
    value = default if value is None else value
    if isinstance(value, str):
        if value not in named:
            raise ValueError(f"unknown position {value!r}; style defines {sorted(named)}")
        return dict(named[value])
    if isinstance(value, (int, float)):
        return {"x": 0.5, "y": float(value)}
    return dict(value)


def two_tier_items(beats: list[dict], style: dict) -> tuple[list[dict], list[tuple[float, float, float]]]:
    """Stack items for caption beats, plus (start, end, scale) emphasis cut-zoom windows."""
    two_tier = style["two_tier"]
    items, zooms = [], []
    for beat in beats:
        plan = beat["plan"]
        tiers = []
        for name in ("lead", "emphasis", "sub"):
            entries = [(word, t) for (tier_name, word), t in zip(beat["display"], beat["times"]) if tier_name == name]
            if not entries:
                continue
            tier_style = copy.deepcopy(two_tier[name])
            if name == "emphasis":
                variant = plan.get("variant", two_tier.get("default_variant"))
                if variant:
                    tier_style = deep_merge(tier_style, two_tier.get("variants", {}).get(variant, {}))
            case = tier_style.get("text_case", "none")
            if two_tier.get("build", "word") == "word" and not (name == "emphasis" and two_tier.get("emphasis_as_unit", True)):
                times = [t for _, t in entries]
            else:
                times = [entries[0][1]] * len(entries)
            tiers.append({"name": name, "style": tier_style, "words": [apply_case(w, case) for w, _ in entries], "times": times,
                          "pop": tier_style.get("pop", {}), "gap": tier_style.get("gap", 0)})
        if not tiers:
            continue
        position = resolve_position(plan.get("position"), two_tier.get("positions", {}), two_tier.get("default_position", "lower"))
        items.append({"start": beat["start"], "end": beat["end"], "tiers": tiers, "position": position, "fade_out": two_tier.get("fade_out", 0)})
        zoom = plan.get("zoom", two_tier.get("emphasis_zoom") if any(t["name"] == "emphasis" for t in tiers) and not plan.get("auto") else None)
        if zoom and zoom != 1.0:
            emphasis = next((t for t in tiers if t["name"] == "emphasis"), tiers[0])
            zooms.append((emphasis["times"][0], beat["end"], float(zoom)))
    return items, zooms


def series_items(overlays: list[dict], style: dict) -> list[dict]:
    items = []
    for overlay in overlays:
        if overlay.get("type", "series_title") != "series_title":
            raise ValueError(f"unknown overlay type {overlay.get('type')!r}")
        series = deep_merge(style["series_title"], overlay.get("style", {}))
        start, end = float(overlay.get("start", 0)), float(overlay.get("end", series.get("duration", 2.5)))
        tiers = []
        if overlay.get("lead"):
            tiers.append({"style": series["lead"], "words": apply_case(overlay["lead"], series["lead"].get("text_case", "none")).split(),
                          "pop": {}, "gap": 0})
        tiers.append({"style": series["main"], "words": overlay["text"].split(), "pop": series["main"].get("pop", {}),
                      "gap": series["main"].get("gap", 0)})
        for tier in tiers:
            tier["times"] = [start] * len(tier["words"])
        position = resolve_position(overlay.get("position"), series.get("positions", {}), series.get("default_position", "top"))
        items.append({"start": start, "end": end, "tiers": tiers, "position": position, "sparkles": series.get("sparkles"),
                      "fade_out": series.get("fade_out", 0)})
    return items


def macro_items(macros: list[dict], style: dict, ctx: Context) -> list[dict]:
    """Label (emphasis style) + curved arrow pointing at the feature for each macro insert."""
    items = []
    macro_style = style.get("macro", {})
    for macro in macros:
        segment = macro["segment"]
        label = segment.get("label")
        arrow_option = segment.get("arrow", macro_style.get("arrow", {}).get("enabled", True))
        if not label and not arrow_option:
            continue
        label_style = copy.deepcopy(style["two_tier"]["emphasis"])
        variant = segment.get("label_variant", style["two_tier"].get("default_variant"))
        if variant:
            label_style = deep_merge(label_style, style["two_tier"].get("variants", {}).get(variant, {}))
        label_style = deep_merge(label_style, macro_style.get("label", {}))
        feature_x, feature_y = macro["feature"]
        default_position = "top" if feature_y > ctx.height * 0.45 else "lower"
        position = resolve_position(segment.get("label_position"), style["two_tier"].get("positions", {}), default_position)
        words = apply_case(label or "", label_style.get("text_case", "none")).split()
        tiers = [{"style": label_style, "words": words, "times": [macro["start"]] * len(words), "pop": label_style.get("pop", {}), "gap": 0}] if words else []
        item = {"start": macro["start"], "end": macro["end"], "tiers": tiers, "position": position}
        if arrow_option:
            arrow_style = deep_merge(macro_style.get("arrow", {}), arrow_option if isinstance(arrow_option, dict) else {})
            item["arrow"] = {"style": arrow_style, "feature": (feature_x, feature_y)}
            item["extras_frames"] = round(arrow_style.get("draw_on", 0.2) * ctx.fps)
        if not tiers:  # arrow only: anchor the arrow start at the label position
            item["tiers"] = [{"style": label_style, "words": [" "], "times": [macro["start"]], "pop": {}, "gap": 0}]
        items.append(item)
    layer = StackLayer(ctx, items)
    for item in layer.items:
        if not item.get("arrow"):
            continue
        x0, y0, x1, y1 = item["box"]
        fx, fy = item["arrow"]["feature"]
        arrow_style = item["arrow"]["style"]
        side = 1 if fx >= (x0 + x1) / 2 else -1
        gap_start, gap_end = arrow_style.get("start_gap", 24) * ctx.scale, arrow_style.get("end_gap", 70) * ctx.scale
        start_x = (x0 + x1) / 2 + side * (x1 - x0) * arrow_style.get("start_offset", 0.25)
        start_y = y1 + gap_start if fy > y1 else y0 - gap_start
        distance = math.hypot(fx - start_x, fy - start_y) or 1
        end = (fx - (fx - start_x) / distance * gap_end, fy - (fy - start_y) / distance * gap_end)
        item["arrow"]["start"], item["arrow"]["end"] = (start_x, start_y), end
        item["arrow"]["style"] = dict(arrow_style, bend="right" if side * (1 if fy > y1 else -1) < 0 else "left")
    return [layer]


def build_overlay(layers: list, total_frames: int, width: int, height: int, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: dict[tuple, Path] = {}
    for frame in range(total_frames):
        state = tuple(layer.key(frame) for layer in layers)
        if state not in rendered:
            canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            for layer, key in zip(layers, state):
                if key is not None:
                    layer.draw(canvas, key)
            path = out_dir / f"state_{len(rendered):05d}.png"
            canvas.save(path, compress_level=1)
            rendered[state] = path
        os.link(rendered[state], out_dir / f"f_{frame:06d}.png")
    log(f"overlay: {total_frames} frames, {len(rendered)} unique text states")


# --------------------------------------------------------------------------- .ass sidecar


def ass_time(seconds: float) -> str:
    centis = int(round(seconds * 100))
    return f"{centis // 360000}:{centis // 6000 % 60:02d}:{centis // 100 % 60:02d}.{centis % 100:02d}"


def ass_color(value: str) -> str:
    r, g, b, a = parse_color(value)
    return f"&H{255 - a:02X}{b:02X}{g:02X}{r:02X}"


def write_ass(chunks: list[dict], stack_items: list[dict], title: dict | None, style: dict, path: Path) -> None:
    """Sidecar .ass with the same timing. Not burned in (this ffmpeg has no libass)."""
    zone = style["safe_zone"]
    styles = {"Caption": style["captions"], "Title": style["title"], "Lead": style["two_tier"]["lead"], "Emphasis": style["two_tier"]["emphasis"]}
    lines = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
             "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"]
    for name, text_style in styles.items():
        font_name = FONTS.get(text_style["font"], text_style.get("font_index", 0), 20).getname()[0]
        lines.append(f"Style: {name},{font_name},{text_style['size']},{ass_color(text_style['color'])},"
                     f"{ass_color(text_style.get('highlight_color', text_style['color']))},{ass_color(text_style.get('outline_color', '#000000'))},"
                     f"&H80000000,-1,0,0,0,100,100,0,0,1,{text_style.get('outline_width', 0)},{2 if text_style.get('shadow', {}).get('enabled') else 0},"
                     f"5,{int(zone['left'] * 1080)},{int(zone['right'] * 1080)},{int(zone['bottom'] * 1920)},1")
    lines += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    position = style["captions"].get("position", {})
    pos = f"{{\\pos({int(position.get('x', 0.5) * 1080)},{int(position.get('y', 0.6) * 1920)})}}"
    highlight = ass_color(style["captions"].get("highlight_color", style["captions"]["color"]))
    for chunk in chunks:
        for active, (start, end) in enumerate(chunk["spans"]):
            text = " ".join(f"{{\\c{highlight}}}{w}{{\\r}}" if i == active else w for i, w in enumerate(chunk["words"]))
            lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Caption,,0,0,0,,{pos}{text}")
    for item in stack_items:
        y = int(item["position"].get("y", 0.5) * 1920)
        for tier in item["tiers"]:
            name = "Emphasis" if tier.get("name") == "emphasis" else "Lead"
            lines.append(f"Dialogue: 0,{ass_time(min(tier['times']))},{ass_time(item['end'])},{name},,0,0,0,,{{\\pos(540,{y})}}{' '.join(tier['words'])}")
            y += int(tier["style"]["size"] * 1.1)
    if title:
        merged = deep_merge(style["title"], title)
        title_pos = merged.get("position", {})
        text = "\\N".join(title["lines"]) if "lines" in title else title["text"].replace("\n", "\\N")
        text = re.sub(r"\*([^*]+)\*", lambda m: f"{{\\c{ass_color(merged.get('keyword_color', merged['color']))}}}{m.group(1)}{{\\r}}", text)
        lines.append(f"Dialogue: 1,{ass_time(merged.get('start', 0))},{ass_time(merged.get('end', 2.5))},Title,,0,0,0,,"
                     f"{{\\pos({int(title_pos.get('x', 0.5) * 1080)},{int(title_pos.get('y', 0.2) * 1920)})}}{text}")
    path.write_text("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- audio


def loudnorm_measure(path: Path, audio_style: dict) -> dict:
    output = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                  f"loudnorm=I={audio_style['target_lufs']}:TP={audio_style['true_peak']}:LRA={audio_style['lra']}:print_format=json",
                  "-f", "null", "-"], capture=True)
    return json.loads(output[output.rindex("{") : output.rindex("}") + 1])


def build_audio(body: Path, plan: dict, plan_dir: Path, style: dict, duration: float, out_wav: Path, preview: bool) -> str:
    """Mix voice (+ ducked music) to a WAV and return the loudnorm filter for the final encode."""
    audio_style = style["audio"]
    music = plan.get("music")
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(body)]
    voice = "[0:a]" + (f"highpass=f={audio_style['voice_highpass']}," if audio_style.get("voice_highpass") else "")
    if music and music.get("source"):
        music_style = deep_merge(audio_style.get("music", {}), music)
        command += ["-stream_loop", "-1", "-i", str(resolve_path(music["source"], plan_dir))]
        duck = music_style.get("duck", {})
        fade_out = music_style.get("fade_out", 1.0)
        graph = (f"{voice}asplit=2[voice][sidechain];"
                 f"[1:a]atrim=start={music_style.get('start', 0)}:duration={duration:.3f},asetpts=PTS-STARTPTS,aresample=48000,"
                 f"aformat=channel_layouts=stereo,volume={music_style.get('volume_db', -16)}dB,"
                 f"afade=t=in:d={music_style.get('fade_in', 0.5)},afade=t=out:st={max(0, duration - fade_out):.3f}:d={fade_out}[music];")
        if duck.get("enabled", True):
            graph += (f"[music][sidechain]sidechaincompress=threshold={duck.get('threshold', 0.03)}:ratio={duck.get('ratio', 8)}:"
                      f"attack={duck.get('attack', 20)}:release={duck.get('release', 350)}:makeup={duck.get('makeup', 1)}[ducked];")
        else:
            graph += "[sidechain]anullsink;[music]anull[ducked];"
        graph += "[voice][ducked]amix=inputs=2:duration=first:normalize=0[mix]"
    else:
        graph = f"{voice}anull[mix]"
    run(command + ["-filter_complex", graph, "-map", "[mix]", "-t", f"{duration:.4f}", "-c:a", "pcm_s24le", "-ar", "48000", str(out_wav)])
    target = f"I={audio_style['target_lufs']}:TP={audio_style['true_peak']}"
    if preview:
        return f"loudnorm={target}:LRA={audio_style['lra']},aresample=48000"
    measured = loudnorm_measure(out_wav, audio_style)
    gain = audio_style["target_lufs"] - float(measured["input_i"])
    if float(measured["input_tp"]) + gain > audio_style["true_peak"] - 0.1:
        # Linear gain to the target would clip the true-peak ceiling: apply the gain into a
        # brickwall limiter first so loudnorm can stay linear (no pumping) and still hit target.
        limited = out_wav.with_name(out_wav.stem + "_limited.wav")
        ceiling = 10 ** ((audio_style["true_peak"] - 1.0) / 20)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(out_wav), "-af",
             f"volume={gain:.2f}dB,alimiter=limit={ceiling:.4f}:attack=3:release=60:level=disabled",
             "-c:a", "pcm_s24le", "-ar", "48000", str(limited)])
        shutil.move(limited, out_wav)
        measured = loudnorm_measure(out_wav, audio_style)
    lra = min(50, max(audio_style["lra"], float(measured["input_lra"]) + 1))  # keeps loudnorm in linear mode
    return (f"loudnorm={target}:LRA={lra}:measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:"
            f"measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}:offset={measured['target_offset']}:"
            f"linear=true,aresample=48000")


# --------------------------------------------------------------------------- main


def validate_plan(plan: dict) -> None:
    if not isinstance(plan.get("segments"), list) or not plan["segments"]:
        raise ValueError("plan.segments must be a non-empty list")
    for index, segment in enumerate(plan["segments"]):
        if "source" not in segment:
            raise ValueError(f"segment {index}: 'source' is required")
        if "in" in segment and "out" in segment and segment["out"] <= segment["in"]:
            raise ValueError(f"segment {index}: 'out' must be greater than 'in'")
        if segment.get("reframe") not in (None, "center", "blur", "face", "fit"):
            raise ValueError(f"segment {index}: reframe must be center, blur, face or fit")
        if segment.get("type", "clip") not in ("clip", "macro_insert"):
            raise ValueError(f"segment {index}: type must be clip or macro_insert")
    for index, beat in enumerate(plan.get("captions", {}).get("beats", [])):
        if not any(beat.get(k) for k in ("lead", "emphasis", "sub")):
            raise ValueError(f"captions.beats[{index}]: needs lead, emphasis or sub text")


def main() -> int:
    global VERBOSE
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", type=Path, help="edit plan JSON (see styles/edit_plan.schema.json)")
    parser.add_argument("--style", type=Path, default=REPO_ROOT / "styles/default.json", help="style JSON")
    parser.add_argument("--output", type=Path, help="output mp4 (default: plan.output or renders/<plan>.mp4)")
    parser.add_argument("--preview", action="store_true", help="fast low-res render (style.output.preview_scale)")
    parser.add_argument("--transcript", type=Path, help="word-timestamp JSON to use instead of running whisper")
    parser.add_argument("--snapshots", help="comma-separated output times (s) to export as JPGs next to the output")
    parser.add_argument("--workdir", type=Path, help="intermediate directory (default: <output>.work)")
    parser.add_argument("--keep-work", action="store_true", help="keep intermediates after a successful render")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    VERBOSE = args.verbose
    started = time.time()

    plan = json.loads(args.plan.read_text())
    validate_plan(plan)
    plan_dir = args.plan.resolve().parent
    style = deep_merge(load_style(args.style), plan.get("style_overrides", {}))
    output_style = style["output"]
    fps = int(output_style.get("fps", 30))
    scale = output_style.get("preview_scale", 0.5) if args.preview else 1.0
    width, height = even(output_style.get("width", 1080) * scale), even(output_style.get("height", 1920) * scale)
    encoder = {"intermediate_preset": "ultrafast" if args.preview else output_style.get("intermediate_preset", "veryfast"),
               "intermediate_crf": 23 if args.preview else output_style.get("intermediate_crf", 12)}
    output = args.output or (Path(plan["output"]) if plan.get("output") else REPO_ROOT / "renders" / f"{args.plan.stem}.mp4")
    if args.preview and not args.output:
        output = output.with_name(output.stem + "_preview.mp4")
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    work = (args.workdir or output.with_suffix(".work")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    for child in work.iterdir():
        if child.name != "transcript.json":
            shutil.rmtree(child) if child.is_dir() else child.unlink()

    # 1. segments -> parts (silence-trimmed), rendered and concatenated
    parts = []
    for segment in plan["segments"]:
        source_path = resolve_path(segment["source"], plan_dir)
        info = probe(source_path)
        start = float(segment.get("in", 0))
        end = min(float(segment.get("out", info["duration"])), info["duration"])
        is_macro = segment.get("type") == "macro_insert"
        if is_macro and "out" not in segment:
            end = min(info["duration"], start + style.get("macro", {}).get("duration", 1.2))
        trim_default = style["silence_trim"].get("enabled", False) and not is_macro
        trim = deep_merge(style["silence_trim"], segment["silence_trim"]) if isinstance(segment.get("silence_trim"), dict) else \
            dict(style["silence_trim"], enabled=segment.get("silence_trim", trim_default))
        ranges = [(start, end)]
        audio_index = segment.get("audio_stream", 0)
        if trim.get("enabled", True) and len(info["audio_streams"]) > audio_index:
            ranges = detect_kept_ranges(source_path, start, end, audio_index, trim)
            log(f"silence trim {source_path.name} {start:.2f}-{end:.2f}: kept {[(round(a, 2), round(b, 2)) for a, b in ranges]}")
        for range_start, range_end in ranges:
            part = {"segment": segment, "source_path": source_path, "info": info, "start": range_start, "end": range_end}
            if is_macro:
                part["macro"] = macro_geometry(part, style, width, height)
            parts.append(part)

    clips, total, macros = [], 0.0, []
    for index, part in enumerate(parts):
        clip = work / f"part_{index:03d}.mov"
        duration = render_segment(part, style, clip, width, height, fps, encoder)
        if "macro" in part:
            macros.append({"segment": part["segment"], "start": total, "end": total + duration, "feature": part["macro"]["feature"]})
        total += duration
        clips.append(clip)
    concat_list = work / "concat.txt"
    concat_list.write_text("".join(f"file '{clip}'\n" for clip in clips))
    body = work / "body.mov"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(body)])
    total_frames = round(total * fps)
    log(f"body: {len(parts)} parts, {total:.2f}s at {width}x{height}")

    # 2. text layers
    ctx = Context(style, width, height, fps)
    caption_style = deep_merge(style["captions"], {k: plan["captions"][k] for k in ("initial_prompt", "language") if k in plan.get("captions", {})})
    caption_plan = plan.get("captions", {})
    mode = caption_plan.get("mode", caption_style.get("mode", "chunks"))
    layers, chunks, stack_items, emphasis_zooms = [], [], [], []
    if caption_style.get("enabled", True) and caption_plan.get("enabled", True):
        if args.transcript or caption_plan.get("transcript"):
            words = json.loads(resolve_path(str(args.transcript or caption_plan["transcript"]), plan_dir).read_text())
            words = words["words"] if isinstance(words, dict) else words
        else:
            speech = work / "speech.wav"
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(body), "-ac", "1", "-ar", "16000", str(speech)])
            words = transcribe(speech, caption_style, work / "transcript.json")
        replacements = caption_plan.get("replacements", {})
        prepared = [{"raw": w["word"], "text": clean_word(w["word"], caption_style, replacements), "start": w["start"], "end": w["end"]} for w in words]
        prepared = [dict(w, index=i) for i, w in enumerate(w for w in prepared if w["text"])]
        if mode == "two_tier":
            two_tier = dict(style["two_tier"], _emphasis_words=caption_plan.get("emphasis_words", []))
            beats = build_beats(caption_plan.get("beats", []), prepared, two_tier, total, fps, caption_style)
            stack_items, emphasis_zooms = two_tier_items(beats, style)
            suppress = [(m["start"], m["end"]) for m in macros
                        if m["segment"].get("label") and m["segment"].get("suppress_captions", style.get("macro", {}).get("suppress_captions", True))]
            layers.append(StackLayer(ctx, stack_items, suppress))
            log(f"captions: {len(prepared)} words in {len(beats)} two-tier beats ({len(caption_plan.get('beats', []))} from plan)")
        else:
            chunks = chunk_words(prepared, caption_style, total, fps)
            layers.append(ChunkCaptionLayer(chunks, ctx))
            log(f"captions: {len(prepared)} words in {len(chunks)} chunks")
    if macros:
        layers += macro_items(macros, style, ctx)
    if plan.get("overlays"):
        layers.append(StackLayer(ctx, series_items(plan["overlays"], style)))
    title = plan.get("title") if style["title"].get("enabled", True) and plan.get("title") else None
    if title:
        layers.append(TitleLayer(title, ctx))
    write_ass(chunks, stack_items, title, style, output.with_suffix(".ass"))
    overlay_dir = work / "overlay"
    build_overlay(layers, total_frames, width, height, overlay_dir)

    # 3. audio
    mix = work / "mix.wav"
    audio_filter = build_audio(body, plan, plan_dir, style, total, mix, args.preview)

    # 4. final composite (+ emphasis cut-zooms)
    video = "[0:v]"
    if emphasis_zooms:
        zoom_style = style["two_tier"].get("emphasis_zoom_anchor", {"x": 0.5, "y": 0.42})
        expression = "1" + "".join(f"+{scale_ - 1:.3f}*between(on,{round(a * fps)},{round(b * fps) - 1})" for a, b, scale_ in emphasis_zooms)
        video += (f"zoompan=z='{expression}':x='(iw-iw/zoom)*{zoom_style['x']}':y='(ih-ih/zoom)*{zoom_style['y']}'"
                  f":d=1:s={width}x{height}:fps={fps}[zoomed];[zoomed]")
        log(f"emphasis cut-zooms: {[(round(a, 2), round(b, 2), s) for a, b, s in emphasis_zooms]}")
    preset = output_style.get("preview_preset", "ultrafast") if args.preview else output_style.get("preset", "medium")
    crf = output_style.get("preview_crf", 30) if args.preview else output_style.get("crf", 18)
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(body),
         "-framerate", str(fps), "-start_number", "0", "-i", str(overlay_dir / "f_%06d.png"), "-i", str(mix),
         "-filter_complex", f"{video}[1:v]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[v];[2:a]{audio_filter}[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{total:.4f}", "-r", str(fps),
         "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-c:a", "aac", "-b:a", output_style.get("audio_bitrate", "192k"), "-ar", "48000", "-movflags", "+faststart", str(output)])

    loudness = loudnorm_measure(output, style["audio"])
    log(f"wrote {output} ({total:.2f}s, {width}x{height}@{fps}, {loudness['input_i']} LUFS, TP {loudness['input_tp']} dBTP) "
        f"in {time.time() - started:.1f}s")
    if args.snapshots:
        for moment in args.snapshots.split(","):
            snapshot = output.with_name(f"{output.stem}_t{float(moment):05.2f}.jpg")
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", moment, "-i", str(output), "-frames:v", "1", "-q:v", "3", str(snapshot)])
            log(f"snapshot {snapshot}")
    if not args.keep_work:
        for child in work.iterdir():
            if child.name != "transcript.json":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main())

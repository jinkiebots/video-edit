"""Shared helpers for the borrowed modules (our code, not borrowed).

The borrowed tools each expected a different transcript shape (ElevenLabs Scribe,
openai-whisper segments, jsath's [{"w","s","e"}]). load_words() accepts all of
them plus ours (scripts/analyze_reference.py writes {"words": [{"start","end","word"}]}),
and load_audio() is the ffmpeg-decode workaround for faster-whisper.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path


def normalize_words(data) -> list[dict]:
    """Return [{"text", "start", "end"}] sorted by start, from any supported shape."""
    if isinstance(data, dict):
        if "segments" in data and not data.get("words"):
            raw = [w for seg in data["segments"] for w in seg.get("words", [])]
        else:
            raw = data.get("words", [])
    else:
        raw = data
    out = []
    for w in raw:
        if w.get("type", "word") not in ("word", "audio_event"):
            continue  # Scribe "spacing" entries
        text = (w.get("text") or w.get("word") or w.get("w") or "").strip()
        start = w.get("start", w.get("s"))
        end = w.get("end", w.get("e", start))
        if not text or start is None:
            continue
        out.append({"text": text, "start": float(start), "end": float(end)})
    out.sort(key=lambda w: w["start"])
    return out


def load_words(path: str | Path) -> list[dict]:
    return normalize_words(json.loads(Path(path).read_text(encoding="utf-8")))


def load_audio(path: str | Path, sample_rate: int = 16000):
    """Decode the first audio stream to mono float32 numpy with ffmpeg.

    faster-whisper's own decoder (PyAV) is broken in this venv, so pass this array
    to WhisperModel.transcribe() instead of a file path.
    """
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
         "-ac", "1", "-ar", str(sample_rate), "-f", "f32le", "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32)


def has_ffmpeg_filter(name: str) -> bool:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return any(line.split()[1:2] == [name] for line in out.splitlines() if line.strip())

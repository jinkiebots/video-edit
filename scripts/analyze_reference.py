"""Analyze reference short-form videos to extract editing-style signals.

For each video in a folder it writes, under <folder>/analysis/<video-id>/:
  meta.json      duration, resolution, fps, cut timestamps, shot lengths, loudness
  sheet.jpg      contact sheet: one frame every 0.5 s for the first 6 s, then 1 per second
  hook.jpg       first 3 seconds at 4 fps (the hook is where most editing effort goes)
  transcript.json  word-level timestamps from faster-whisper (if speech present)

And a summary.json across all videos (median shot length, cuts in first 3 s, etc.).

Usage: .venv/bin/python -I scripts/analyze_reference.py reference/style/videos
"""

import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

SCENE_THRESHOLD = 0.25


def run(command: list[str]) -> str:
    result = subprocess.run(command, capture_output=True, text=True)
    return result.stdout + result.stderr


def probe(video: Path) -> dict:
    output = run([
        "ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(video),
    ])
    data = json.loads(output)
    video_stream = next(s for s in data["streams"] if s["codec_type"] == "video")
    numerator, denominator = video_stream["r_frame_rate"].split("/")
    return {
        "duration": float(data["format"]["duration"]),
        "width": video_stream["width"],
        "height": video_stream["height"],
        "fps": round(int(numerator) / int(denominator), 2),
        "has_audio": any(s["codec_type"] == "audio" for s in data["streams"]),
    }


def detect_cuts(video: Path) -> list[float]:
    output = run([
        "ffmpeg", "-hide_banner", "-i", str(video),
        "-vf", f"select='gt(scene,{SCENE_THRESHOLD})',showinfo", "-an", "-f", "null", "-",
    ])
    return [round(float(t), 2) for t in re.findall(r"pts_time:([0-9.]+)", output)]


def loudness(video: Path) -> float | None:
    output = run(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "ebur128", "-f", "null", "-"])
    matches = re.findall(r"I:\s+(-?[0-9.]+) LUFS", output)
    return float(matches[-1]) if matches else None


def contact_sheet(video: Path, out: Path, duration: float) -> None:
    # Dense sampling early (hook), sparser later.
    select = "if(lt(t,6),not(mod(n,round(0.5*FR))),not(mod(n,round(FR))))".replace("FR", "30")
    frames = min(int(12 + max(duration - 6, 0)), 60)
    columns = 8
    rows = (frames + columns - 1) // columns
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video),
        "-vf", f"fps=30,select='{select}',scale=180:-1,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=14:fontcolor=yellow:box=1:boxcolor=black@0.6,tile={columns}x{rows}",
        "-frames:v", "1", "-vsync", "vfr", str(out / "sheet.jpg"),
    ])
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-t", "3", "-i", str(video),
        "-vf", "fps=4,scale=270:-1,drawtext=text='%{pts\\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=6x2",
        "-frames:v", "1", str(out / "hook.jpg"),
    ])


def load_audio(video: Path):
    # faster-whisper's own decoder breaks with the installed PyAV, so decode with ffmpeg.
    import numpy
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
    ).stdout
    return numpy.frombuffer(raw, dtype=numpy.float32)


def transcribe(video: Path, out: Path, model) -> dict:
    segments, info = model.transcribe(load_audio(video), word_timestamps=True, vad_filter=True)
    words = []
    for segment in segments:
        for word in segment.words or []:
            words.append({"start": round(word.start, 2), "end": round(word.end, 2), "word": word.word})
    result = {"language": info.language, "words": words, "text": "".join(w["word"] for w in words).strip()}
    (out / "transcript.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def main(folder: Path) -> None:
    videos = sorted(folder.glob("*.mp4"))
    analysis_root = folder.parent / "analysis"
    model = None
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception as error:  # transcription is optional
        print(f"transcription disabled: {error}")

    summaries = []
    for video in videos:
        out = analysis_root / video.stem
        out.mkdir(parents=True, exist_ok=True)
        meta = probe(video)
        cuts = detect_cuts(video)
        boundaries = [0.0, *cuts, meta["duration"]]
        shots = [round(b - a, 2) for a, b in zip(boundaries, boundaries[1:]) if b - a > 0.05]
        meta.update({
            "id": video.stem,
            "cuts": cuts,
            "shot_lengths": shots,
            "median_shot": round(statistics.median(shots), 2) if shots else None,
            "cuts_first_3s": sum(1 for c in cuts if c < 3),
            "loudness_lufs": loudness(video),
        })
        contact_sheet(video, out, meta["duration"])
        if model and meta["has_audio"]:
            transcript = transcribe(video, out, model)
            meta["words_per_second"] = round(len(transcript["words"]) / meta["duration"], 2)
            meta["first_words"] = " ".join(w["word"].strip() for w in transcript["words"][:15])
        (out / "meta.json").write_text(json.dumps(meta, indent=2))
        summaries.append(meta)
        print(f"{video.stem}: {meta['duration']:.1f}s, {len(cuts)} cuts, median shot {meta['median_shot']}s")

    durations = [m["duration"] for m in summaries]
    medians = [m["median_shot"] for m in summaries if m["median_shot"]]
    summary = {
        "videos": len(summaries),
        "duration_median": round(statistics.median(durations), 1),
        "duration_range": [round(min(durations), 1), round(max(durations), 1)],
        "median_shot_length": round(statistics.median(medians), 2),
        "cuts_first_3s_median": statistics.median(m["cuts_first_3s"] for m in summaries),
        "loudness_median": statistics.median(m["loudness_lufs"] for m in summaries if m["loudness_lufs"] is not None),
        "resolutions": sorted({f"{m['width']}x{m['height']}" for m in summaries}),
    }
    (analysis_root / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

# Borrowed code. Origin: https://github.com/louisedesadeleer/clipify
# Commit: 5f6b75e6c0bfdce3cc9c78b850a67e23d65d9783
# Original path: scripts/build_ass.py
# License: MIT, Copyright (c) 2026 Louise de Sadeleer (full text in LICENSE next to this folder's files)
# Modified: CLI flags override the presets (font, size, chunk, highlight, outline, shadow, margin-v, play-res, caps); words read through _words.normalize_words. Output cannot be burned with this machine's ffmpeg (no libass)
"""Generate opus-clips style ASS subtitles from whisper word timestamps.

Usage: build_ass.py WORDS.json OUT.ass [STYLE] [--font F] [--size N] [--chunk N]
                    [--highlight &H0000FFFF&|none] [--outline N] [--shadow N] [--margin-v N]
                    [--play-res 1080x1920] [--caps]
STYLE: 'opus' (default), 'karaoke', 'minimal'; any flag overrides the preset, so an
extracted reference caption style can drive it.

NOTE: this machine's ffmpeg has no libass, so the .ass cannot be burned here with
`-vf subtitles=`/`ass=`. Use it as an interchange file (CapCut import via
capcut-cli's ASS bridge, or a libass-enabled ffmpeg elsewhere). For burning locally,
use jsath_edit_style/burn_captions.py.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from _words import normalize_words  # noqa: E402

PRESETS = {
    "opus":     dict(font="Arial Black", size=100, chunk=3, highlight="&H0000FFFF&", outline=8, shadow=3),
    "karaoke":  dict(font="Arial Black", size=110, chunk=4, highlight="&H0000FF00&", outline=6, shadow=2),
    "minimal":  dict(font="Helvetica",   size=70,  chunk=6, highlight=None,          outline=4, shadow=1),
}
WHITE = "&H00FFFFFF&"
OUTLINE = "&H00000000&"

ap = argparse.ArgumentParser()
ap.add_argument("words"); ap.add_argument("out"); ap.add_argument("style", nargs="?", default="opus")
ap.add_argument("--font"); ap.add_argument("--size", type=int); ap.add_argument("--chunk", type=int)
ap.add_argument("--highlight"); ap.add_argument("--outline", type=int); ap.add_argument("--shadow", type=int)
ap.add_argument("--margin-v", type=int, default=280); ap.add_argument("--play-res", default="1080x1920")
ap.add_argument("--caps", action="store_true")
args = ap.parse_args()
WHISPER_JSON, OUT_ASS = args.words, args.out
P = dict(PRESETS.get(args.style, PRESETS["opus"]))
for k in ("font", "size", "chunk", "highlight", "outline", "shadow"):
    if getattr(args, k) is not None:
        P[k] = None if getattr(args, k) == "none" else getattr(args, k)
PLAY_W, PLAY_H = (int(x) for x in args.play_res.split("x"))

def fmt_time(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t - h*3600 - m*60
    return f"{h}:{m:02d}:{s:05.2f}"

words = normalize_words(json.load(open(WHISPER_JSON)))
if args.caps:
    for w in words:
        w["text"] = w["text"].upper()

chunks = [words[i:i+P["chunk"]] for i in range(0, len(words), P["chunk"])]

header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {PLAY_W}
PlayResY: {PLAY_H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{P["font"]},{P["size"]},{WHITE},&H000000FF,{OUTLINE},&H00000000,1,0,0,0,100,100,0,0,1,{P["outline"]},{P["shadow"]},2,60,60,{args.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

events = []
for chunk in chunks:
    chunk_end = chunk[-1]["end"]
    for i, w in enumerate(chunk):
        seg_start = w["start"]
        seg_end = chunk[i+1]["start"] if i+1 < len(chunk) else chunk_end
        if seg_end <= seg_start: seg_end = seg_start + 0.05
        if P["highlight"]:
            parts = []
            for j, ww in enumerate(chunk):
                if j == i:
                    parts.append(f"{{\\c{P['highlight']}}}{ww['text']}{{\\c{WHITE}}}")
                else:
                    parts.append(ww["text"])
            line = " ".join(parts)
        else:
            line = " ".join(ww["text"] for ww in chunk)
        events.append(f"Dialogue: 0,{fmt_time(seg_start)},{fmt_time(seg_end)},Default,,0,0,0,,{line}")

with open(OUT_ASS, "w") as f:
    f.write(header + "\n".join(events) + "\n")

print(f"wrote {OUT_ASS}: {len(chunks)} chunks, {len(events)} events", file=sys.stderr)

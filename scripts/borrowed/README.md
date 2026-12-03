# Borrowed modules

Code copied from MIT-licensed repositories reviewed in `reference/oss-review.md`. Each folder
holds the upstream `LICENSE` verbatim, and each file starts with a header naming the origin
repository, commit SHA, original path, and what we changed. Run everything from the repo root
with `.venv/bin/python -I`. The modules put their own parent folder on `sys.path`, because `-I`
leaves the script directory off it.

`_words.py` is our own code, not borrowed. It provides:

- `normalize_words()` / `load_words()`: read any transcript shape (ours from
  `scripts/analyze_reference.py`, jsath `[{"w","s","e"}]`, whisper `segments`, ElevenLabs Scribe)
  into `[{"text","start","end"}]`.
- `load_audio()`: ffmpeg decode to float32 16 kHz mono. This is the workaround for
  faster-whisper's broken PyAV decoding in this venv.
- `has_ffmpeg_filter()`: checks whether the local ffmpeg has a given filter.

Every module was smoke-tested on 2026-12-01 against `sources/IMG_4214.MOV` or a
`reference/style/videos/*.mp4` reel. The results are under "Status" below.

## ecc_taste/: affaan-m/everything-claude-code (MIT)

| File | What it does | Call |
|---|---|---|
| `cadence.py` | Shot boundaries via an adaptive threshold sweep, giving median/p25/p75 shot length, cuts per minute and rhythm variance, plus `plan_shots()` sampled from the reference distribution. It uses PySceneDetect if installed (it isn't here). Otherwise it uses an OpenCV equivalent with one decode pass. | `cadence.py ref1.mp4 [ref2.mp4 ...] [--plan 9] [--out cadence.json]` |
| `frames.py` | `probe`, `sample_frames`, `ui_safe_crop` (strips baked-in TikTok/IG chrome and letterbox), `reject_outliers`, `export_stills`. | library |
| `grade.py` | Lab grade statistics by luminance zone, and `bake_cube` to a `.cube` LUT for ffmpeg `lut3d`. `grade_clip*` apply it. | `grade.py ref.mp4 [--ui-crop] [--stats grade.json] [--source src.mov] [--cube look.cube]` |

Status: cadence **PASS**. Its cut list on `R08` matched `analyze_reference.py`'s 19 cuts
and added one more (at 7.63 s). grade **PASS**: the LUT was baked and applied with `lut3d`.

Not taken: `distill.py`, `falapi.py` (fal.ai upload), and `tasteforge/media/capcut.py`, which
imports the unlicensed pycapcut. Its refuse-to-overwrite guardrail is in `reference/guardrails.md`.

## jsath_edit_style/: jsath/claude-skills `skills/video/edit-style` + `use-local-whisper` (MIT)

| File | What it does | Call |
|---|---|---|
| `transcribe.py` | Local word timestamps (mlx, faster-whisper or whisper.cpp). The faster-whisper path uses ffmpeg-decoded audio and the cached `small` model. | `transcribe.py in.mp4 --backend faster-whisper --out DIR` gives `<stem>.words.json/.txt/.srt` |
| `tighten.py` | Silence cutter that keeps a pause remainder. Picture follows audio. | `tighten.py in.mov out.mp4 [--db -50] [--min-pause 0.18] [--keep 0.12] [--dry-run]` |
| `make_cues.py` | Caption text from the script, timing from whisper. Writes `cues.json` + `captions.json`. | `make_cues.py script.txt words.json --out DIR [--per-cue 2]` |
| `burn_captions.py` | Renders each cue to a PNG with Pillow and overlays it, so it **works without libass/drawtext**. | `burn_captions.py in.mp4 cues.json out.mp4 [--caps] [--size 64] [--y 0.72]` |
| `caption_sync_gate.py` | Re-transcribes the final render. Gate: median ≤ 0.12 s, p95 ≤ 0.25 s drift. | `caption_sync_gate.py captions.json final.words.json chapters.json` |
| `face_box.py` | YuNet framing gate + crop solver (head-top 13%, chin 85%). | `face_box.py video --model face_detection_yunet_2023mar.onnx [--solve full]` |
| `final_gates.sh` | A/V length, -14 LUFS / ≤ -1.5 dBTP, black frames, BT.709 tags, contact sheet. | `sh final_gates.sh final.mp4 [contact.png]` |

Status: transcribe **PASS**. tighten **PASS** (`IMG_4214` 8.97 s to 8.67 s at `--db -38`. At the
default -50 dB this quiet take had no qualifying pauses). make_cues **PASS** (28/28 words matched).
burn_captions **PASS** (checked visually). caption_sync_gate **PASS** (it ran end to end. On a
burn-only render the drift is trivially 0). final_gates **PASS** (the tool works, and it correctly
FAILED the `video_use/render.py` output, see below). face_box **NOT RUN**: the YuNet model isn't on
disk. It must be fetched deliberately from
`https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx`
(Apache-2.0, about 230 KB). Haar cascades are not bundled with opencv 5 headless, so there is no
local fallback.

## video_use/: browser-use/video-use (MIT)

| File | What it does | Call |
|---|---|---|
| `render.py` | EDL to per-segment extracts (30 ms audio fades) to lossless concat to overlays, then two-pass loudnorm. `--build-subtitles` writes an output-timeline `master.srt`. | `render.py edl.json -o out.mp4 --no-subtitles [--build-subtitles] [--draft]` |
| `pack_transcripts.py` | Packs transcripts into phrase-level `[start-end] text` lines. Much cheaper to read than raw JSON. | `pack_transcripts.py --transcript words.json [-o packed.md]` |
| `timeline_view.py` | Filmstrip + waveform + word labels PNG, for checking cut points. | `timeline_view.py video START END --transcript words.json -o out.png` |

EDL shape: `{"sources": {"name": "/abs/path"}, "grade": "<ffmpeg filter>|auto", "ranges":
[{"source","start","end","beat"}], "overlays": [...]}`. Outputs land next to the EDL.

This machine's ffmpeg has no libass and no zscale. So `render.py` refuses to burn the SRT (burn
cues with `burn_captions.py` instead), and it refuses HDR (HLG/PQ) sources with a clear message.

Status: pack_transcripts, timeline_view **PASS**. render **PASS with findings**: the render works,
but `final_gates.sh` flagged A/V drift of 0.099 s after a two-segment concat and a true peak of
-0.9 dBTP. video-use targets -1 dBTP, while jsath gates at ≤ -1.5. Reconcile the two before relying
on either.

Hard rules from video-use `SKILL.md` worth keeping (paraphrased):
1. Subtitles go last in the filter chain. 2. Extract per segment, then losslessly concat.
3. Apply a 30 ms audio fade at every cut. 4. Shift overlays with `setpts=PTS-STARTPTS+T/TB`.
5. Caption times are output-timeline offsets. 6. Never cut inside a word. 7. Pad cut edges by 30 to 200 ms.
8. Use word-level verbatim ASR only. 9. Cache transcripts per source.

## clipify/: louisedesadeleer/clipify (MIT)

| File | What it does | Call |
|---|---|---|
| `build_ass.py` | Opus-style ASS with active-word highlight. Flags override the presets so an extracted style can drive it. **The .ass cannot be burned here (no libass).** Use it as interchange (CapCut import, or a libass ffmpeg elsewhere). | `build_ass.py words.json out.ass [opus] [--size 90 --chunk 3 --highlight '&H0000FFFF&' --caps]` |
| `detect_transients.py` | Spectral-flux onset detection in a frequency band, for cutting on hits. Accepts any media. | `detect_transients.py media [--band 1000:6000] [--top N]` |

Status: both **PASS**.

## claude_shorts/: AgriciDaniel/claude-shorts (MIT)

| File | What it does | Call |
|---|---|---|
| `snap_boundaries.py` | Snaps proposed segment edges to word, sentence and silence boundaries. | `snap_boundaries.py --segments seg.json --transcript words.json --input-video src --output out.json [--min-dur 1]` |

Status: **PASS** (1.6–6.2 snapped to 1.700–6.886).

## capcut_cli/reference/: renezander030/capcut-cli (MIT), reference only

`ass.ts` (ASS parse/render, `assStyleFromMaterial`), `draft.ts`, and `store.ts` (multi-file
timeline sync across `draft_content.json`, `draft_info.json`, and `Timelines/<id>/`). These are
**not wired up, built, or run**. Read them as the schema reference for CapCut drafts. The cloud
ASR and translate modules were deliberately not copied.

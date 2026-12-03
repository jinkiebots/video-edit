# OSS review: short-form editing skills and CapCut automation

Reviewed 2026-12-01. Shallow clones are in `vendor/research/<repo>/`. Nothing was installed or run.
Star counts and push dates come from the GitHub API on the review date. "HEAD" is the date of the cloned commit.

Our target: analyze a reference creator's editing style (cut pacing, caption style, framing, grade), then edit a source video in that style and output a CapCut draft plus an ffmpeg-rendered mp4.

## Summary table

| Repo | License | HEAD | Stars | Fit | Verdict |
|---|---|---|---|---|---|
| affaan-m/ECC (`everything-claude-code`), taste-* skills | MIT | 2026-11-19 | ~314k (whole monorepo) | **Reference analysis** (cadence, grade, UI-crop) | **Reuse** the offline `taste/` modules |
| jsath/claude-skills, `edit-style` | MIT | 2026-12-01 | ~24 | Reel editing craft and QA gates | **Reuse** the tools and the gate design |
| renezander030/capcut-cli | MIT | 2026-11-29 | ~1.3k | CapCut draft read/write, ASS to CapCut | **Reuse** as the CapCut writer or as a schema reference. Avoid `--cloud` |
| browser-use/video-use | MIT | 2026-10-08 | ~31.8k | Editing rules, EDL to render, self-eval | **Borrow** the hard rules, `render.py`, and `pack_transcripts.py`. Replace its ASR |
| louisedesadeleer/clipify | MIT | 2026-08-24 | ~710 | Small, clean helpers | **Borrow** `build_ass.py` and `detect_transients.py` |
| AgriciDaniel/claude-shorts | MIT | 2026-04-10 | ~655 | Shorts pipeline, boundary snapping, reframing | **Borrow** `snap_boundaries.py` and the structure of the rubric and SKILL.md |
| AgriciDaniel/claude-video | MIT | 2026-04-06 | ~41 | Broad suite with shallow depth | Low value. A few ideas only |
| Hommy-master/capcut-mate | Apache-2.0 | 2026-11-29 | ~2.2k | JianYing HTTP server | **Avoid** as a dependency. Its effect and font metadata tables are useful only as data |
| sun-guannan/VectCutAPI | Apache-2.0 | 2026-12-01 | ~2.4k | CapCut/JianYing HTTP and MCP server, cloud-first | **Avoid** as a dependency |
| GuanYixuan/pyCapCut | **No LICENSE file** | 2026-10-16 | ~790 | Python CapCut draft library | **Do not vendor or copy** until it has a license. Use pyJianYingDraft (Apache-2.0) instead |
| remotion-dev/skills | **No LICENSE file**. Remotion has its own source-available license | 2026-11-30 | ~8.5k | Caption display patterns | Reference only. Remotion license risk |
| GVCLab/CutClaw | **No LICENSE file** | 2026-04-17 | ~1k | Music-synced montage research code | Ideas only (madmom beat grid). Cannot reuse the code |

---

## 1. ECC: `taste-distillation`, `taste-application`, `tasteforge-video`, `video-editing`

Path: `vendor/research/everything-claude-code/skills/`

- **License:** MIT. `skills/taste-application/scripts/LICENSE` is also MIT, with the same author.
- **Claims vs. reality:** `video-editing/SKILL.md` is a generic prose guide: ffmpeg one-liners, a Remotion example, and ElevenLabs and fal.ai snippets. It also says CapCut and Descript are manual and "not automatable". It contains no code worth taking. The value is in the **taste skills**, which do real measured reference analysis. This is the only "style transfer" implementation found.
- **Code quality:** Good. Docstrings explain the measured reasons behind each choice (for example, an adaptive threshold sweep because PySceneDetect's default threshold of 27 missed cuts). It uses dataclasses and has a large test suite. `SOURCE.md` says the code was "recovered from a zip attachment to a Claude conversation", so its provenance is AI-assisted and its tests cover the `tasteforge` package, not artistic quality.
- **Worth reusing** (all offline, needing only numpy, opencv-headless, and scenedetect):
  - `taste-application/scripts/taste/cadence.py`. `detect()` runs an adaptive PySceneDetect sweep with a single decode pass (`_sweep_detector`) and rejects implausible cut rates. `Cadence` holds the median, p25, p75, cuts per minute, and `rhythm_variance`. `plan_shots(target_duration)` samples from the reference's shot-length distribution instead of using the mean. **This is the core of "match the creator's pacing".**
  - `taste/frames.py`. `ui_safe_crop()` uses a temporal median plus Sobel edge energy to strip TikTok and IG interface chrome and letterboxing from downloaded reference videos before analysis. We need this for reference clips scraped from Reels or TikTok. `reject_outliers()` and `sample_frames()` are also useful.
  - `taste/grade.py`. `analyze()` takes Lab chroma by luminance zone using median and MAD, `transfer()` and `bake_cube()` produce a `.cube` LUT, and `grade_clip()` applies it. Use it if we match the creator's color grade. An ffmpeg `lut3d` filter consumes the `.cube` directly.
  - `taste-distillation/scripts/mint.py`. The orchestration pattern: an offline, deterministic, byte-reproducible pack of `grade.json`, `cadence.json`, `look.cube`, and stills. This makes a good model for our `style.json`.
  - `tasteforge/media/capcut.py`. A tiny, safe pattern for writing a draft through pycapcut: it refuses to overwrite and validates the draft name. Copy the guardrails, not the dependency (see pyCapCut below).
  - SKILL.md structure: the rule "Local deterministic ops vs provider generation, fail closed".
- **Security:** `distill.py` and `falapi.py` upload stills to fal.ai and need `FAL_KEY`. They are gated behind `TASTE_FORGE_ALLOW_LIVE=1`. **Do not take `distill.py` or `falapi.py`**. Take only the `mint.py` path. `video-editing` mentions ElevenLabs, fal, and VideoDB, all of which are paid third-party services.

## 2. jsath/claude-skills: `skills/video/edit-style` (plus `use-local-whisper` and `footage-ingest`)

Path: `vendor/research/claude-skills/skills/video/`

- **License:** MIT. Last commit 2026-12-01. Stars are low (~24), but the code is high quality and built for reels.
- **What it does:** A raw talking-head take becomes a 1080x1920 reel with FULL, GFX, and PIP layouts that switch every 2 to 5 s, word-level captions, and -14 LUFS audio. **Measured QA gates** check the final file. It matches its claims, and everything runs locally.
- **Worth reusing:**
  - `edit-style/tools/tighten.py`. A silence cutter that keeps a pause remainder (`--keep 0.12`) and uses a -50 dB threshold, with the reason why -38 dB sounds choppy. It renders with one `filter_complex_script`. Best silence-cut implementation reviewed.
  - `edit-style/tools/make_cues.py` and `burn_captions.py`. Caption text comes from the script while timing comes from Whisper. Each cue is rendered with Pillow as a PNG and overlaid, which works on ffmpeg builds without libass. Long words auto-shrink to fit.
  - `edit-style/tools/caption_sync_gate.py`. It re-transcribes the final render and gates on median ≤ 0.12 s and p95 ≤ 0.25 s caption drift. **Adopt this gate.**
  - `edit-style/tools/face_box.py`. A YuNet (OpenCV zoo) crop solver that puts head-top and chin at 13% and 85%, plus a framing gate.
  - `edit-style/tools/final_gates.sh`, `reel_qa.py`, and `skin_luma_check.sh`. Loudness, A/V length, encode tags, and a contact sheet.
  - `edit-style/references/edit-craft.md`. Layout cadence rules and the "open on the face from frame 1" rule. Good source material for our hook heuristics.
  - SKILL.md structure: a pipeline section, a layout table, a QA-gates table, and a requirements table with install commands.
- **Security:** The skill makes no network calls. `face_box.py` documents a `curl` of the YuNet ONNX model from `github.com/opencv/opencv_zoo`, which is a trusted source but must be fetched deliberately.

## 3. renezander030/capcut-cli

Path: `vendor/research/capcut-cli/`

- **License:** MIT. Active (v0.38.0, 2026-11-29). Node ≥ 18 with zero runtime dependencies. Stars ~1.3k.
- **What it does:** Reads and writes CapCut and JianYing drafts in place, with atomic writes, a `.bak`, write guards when the editor is open, and version detection. Commands cover building drafts, captions via local Whisper, ASS import, templates, keyframes, and cut-to-shorts. It ships a Claude skill at `skills/capcut-edit/`. Its claims are honest: `docs/version-support.md` is an unusually candid evidence matrix.
- **Code quality:** High. TypeScript, a large test suite, fixture-based schema tests, and transactional batch writes.
- **Worth reusing:**
  - As **our CapCut writer** (call it through the CLI or `lib.js`), or as the schema reference for writing our own. See `src/draft.ts`, `src/store.ts` (multi-file timeline sync across `draft_content.json`, `draft_info.json`, `draft_meta_info.json`, `template-2.tmp`, and `Timelines/<id>/`), and `src/compile.ts`.
  - `src/ass.ts`. ASS parsing and rendering, plus `assStyleFromMaterial()` (a CapCut text material converted to ASS). This is the bridge that lets one style definition drive **both** the CapCut draft captions and the ffmpeg mp4.
  - `templates/caption-pop.json` and `hook-question.json`. Example text-style templates.
  - `skills/capcut-edit/SKILL.md`. Good skill pattern: "any multi-step recipe must be a script", progressive disclosure, never dump the full JSON. It lists the macOS draft path `~/Movies/CapCut/User Data/Projects/com.lveditor.draft/`.
- **Critical compatibility finding:** per `docs/version-support.md`, **CapCut 10.x reportedly rejects tool-written drafts as corrupted**, and capcut-cli write-guards it. On 9.2.8+ macOS the app reads `Timelines/<id>/draft_info.json`, so a root-only write is silently ignored. The most reliable recipe is to seed from a real app-created project (`init --template`). **Check the installed CapCut version before designing around draft output.** JianYing 6+ encrypts drafts, while CapCut International does not.
- **Security, avoid:** `caption --cloud` and `translate --cloud` (`src/capcut-cloud-asr.ts`, `capcut-cloud-headers.ts`) upload audio to ByteDance's `editor-api-sg.capcutapi.com` using **request headers and signatures captured from a desktop install**. This impersonates the app and likely violates CapCut's terms. `translate` sends text to Anthropic and needs `ANTHROPIC_API_KEY`. The README warns that fixture bundles from ≤ 0.17.2 contain device identifiers. Use local Whisper only.

## 4. browser-use/video-use

Path: `vendor/research/video-use/`

- **License:** MIT. ~31.8k stars. Last commit 2026-10-08.
- **What it does:** A conversational editor built from a transcript, an EDL, and an ffmpeg render, with self-evaluation and persistent `project.md` memory. It works as claimed.
- **Worth reusing:**
  - SKILL.md "Hard Rules" (lines ~17–32). Subtitles go last in the filter chain. Use per-segment extraction followed by a lossless concat. Apply a 30 ms audio fade at every cut. Use `setpts=PTS-STARTPTS+T/TB` for overlays. Offset captions on the output timeline. Pad cuts by 30–200 ms. Never cut inside a word. **Copy these nearly verbatim.**
  - `helpers/render.py`. The EDL-to-segments-to-concat path, `chunk_words()` (grow a chunk rather than flash a cue shorter than 0.35 s), `build_master_srt()`, two-pass loudnorm, and HDR and portrait detection.
  - `helpers/pack_transcripts.py`. A phrase-level packed transcript (`[start-end] text`, breaking on silences ≥ 0.5 s) that cuts tokens about 10x compared with raw JSON. It is ideal for Claude to read.
  - `helpers/timeline_view.py`. A filmstrip-plus-waveform PNG for visual checks at cut points, used in the self-eval step.
  - The self-eval and critic sub-agent loop (process step 7) and the EDL JSON schema (`source`, `start`, `end`, `beat`, `quote`, `reason`).
- **Security:** `helpers/transcribe.py` **uploads full audio to ElevenLabs Scribe** (`api.elevenlabs.io`). That needs a paid `ELEVENLABS_API_KEY` and writes it to `.env` in the repo. Replace it with local faster-whisper or whisper.cpp that emits the same JSON shape. Optional HyperFrames and Remotion use is fetched via `npx`.

## 5. louisedesadeleer/clipify

Path: `vendor/research/clipify/`

- **License:** MIT. Stars ~710. Small: five scripts of 18–97 lines each.
- **Worth reusing:**
  - `scripts/build_ass.py`. Opus-style ASS with an active-word color highlight, implemented as one Dialogue event per word with the chunk re-rendered. It uses the correct `PlayResX/Y` of 1080x1920 and `ScaledBorderAndShadow`. It is the cleanest minimal ASS generator, though its presets are hardcoded. Generalize it so parameters come from our extracted style.
  - `scripts/detect_transients.py`. Spectral-flux onset detection in a frequency band, numpy only. Use it to align cuts to beats or impacts, for example a creator who cuts on music hits.
  - `scripts/analyze.py` and `build_pan.py`. Detect the active speaker from ROI motion energy, then generate an ffmpeg crop x-expression with hard cuts. This reframes a two-person 16:9 source to 9:16 without ML.
  - SKILL.md "Step 1.5: verify each candidate is in frame" and the "Pitfalls" section. Good lessons learned.
- **Security:** None found. It uses the local `whisper` CLI.

## 6. AgriciDaniel/claude-shorts

Path: `vendor/research/claude-shorts/`

- **License:** MIT. Stars ~655. HEAD 2026-04-10, with a push on 2026-07-11.
- **What it does:** Long-form video becomes shorts: faster-whisper, Claude scoring, user picks, Remotion captions, then ffmpeg export. The "hook detection" is **an LLM rubric** (`references/scoring-rubric.md`: hook 0.30, coherence 0.25, emotion 0.20, value 0.15, payoff 0.10), not code.
- **Worth reusing:**
  - `scripts/snap_boundaries.py`. `snap_start` prefers sentence starts, `snap_end` extends to the next `.?!` within a window plus 300 ms of padding, and both then snap to an `ffmpeg silencedetect` point. Small and directly reusable.
  - `scripts/transcribe.py`. Emits two outputs: segments with word timings, plus a Remotion-style `{text, startMs, endMs}`.
  - `references/caption-styles.md`. Caption-preset spec tables (font, size, words per page, combine window, active color, spring config). Use it as a **template for our extracted caption style schema**.
  - `references/scoring-rubric.md` and the SKILL.md flow: a 10-step interactive pipeline with AskUserQuestion checkpoints.
  - `scripts/compute_reframe.py`. Face, cursor, and podcast reframe strategies that output crop keyframes as JSON.
- **Caveats:** It uses `mediapipe.solutions.face_detection`, the legacy API that is removed in recent mediapipe releases, so pin the version or use YuNet. Captions require Remotion (see the license note under remotion-dev/skills). `setup.sh` pulls PyTorch wheels.
- **Security:** None beyond installing large ML dependencies. No telemetry.

## 7. AgriciDaniel/claude-video

Path: `vendor/research/claude-video/`

- **License:** MIT. Stars ~41. HEAD 2026-04-06.
- **What it does:** A wide suite of 15+ sub-skills covering transcode, Veo generation, Real-ESRGAN, and stock footage. It is broad and shallow.
- **Worth borrowing:**
  - `hooks/preflight-check.sh`. A PreToolUse hook that blocks ffmpeg overwriting its input, missing `-n`, and `rm -rf` on media folders. A good idea for our skill.
  - `scripts/face_tracker.py`. A per-frame face crop with exponential smoothing (`smoothing=0.1`). The idea is fine, but it writes `mp4v` through OpenCV, which is lossy and double-encoded.
- **Bugs:** `caption_pipeline.sh` hardcodes `PlayResX 1920 / PlayResY 1080` even for vertical output, and its `\kf` karaoke uses a red SecondaryColour.
- **Security:** `scripts/frame_analyzer.py` and `topic_segmenter.py` send frames to **Google Gemini**. Stock search uses Pixabay and Pexels keys, and Veo needs a paid key. `PRIVACY.md` discloses all of this.

## 8. Hommy-master/capcut-mate

Path: `vendor/research/capcut-mate/`

- **License:** Apache-2.0. `NOTICE` credits pyJianYingDraft (Apache-2.0). Stars ~2.2k. Active.
- **What it does:** A FastAPI server for **JianYing** (China edition) drafts with Coze and n8n integrations. Media is added **by URL**, and the server downloads it (`src/utils/download.py`). "Cloud rendering" drives the Windows JianYing GUI through UI automation (`jianying_controller.py`).
- **Avoid:**
  - Defaults point at the vendor's hosted service: `DRAFT_URL` and `DOWNLOAD_URL` default to `https://capcut-mate.jcaigc.cn`, and `config.py` also references Tencent COS and Aliyun OSS credentials. Misconfiguration could leak media.
  - `tools/ffprobe` is a **bundled 75 MB prebuilt static Linux ELF binary**. Do not execute it.
  - The project targets JianYing on Windows, not CapCut International on macOS.
- **Possibly useful as data:** `src/pyJianYingDraft/metadata/*` effect, font, and transition tables (Apache-2.0, with attribution), and `src/service/add_captions.py` for how caption text materials are styled.

## 9. sun-guannan/VectCutAPI

Path: `vendor/research/VectCutAPI/`

- **License:** Apache-2.0. Stars ~2.4k. Active. It is the open-source front for a commercial cloud service (vectcut.com).
- **What it does:** HTTP and MCP servers on top of a pyJianYingDraft fork, with `draft_profiles.py` for `capcut_legacy`, `jianying_legacy`, and `jianying_pro_10`. Materials are URLs.
- **Avoid:** `settings/local.py` defaults `DRAFT_DOMAIN` to `https://www.install-ai-guider.top`, and `mcp_server.py` returns draft URLs on that domain. Examples and `pattern/*` call `open.capcutapi.top`. `config.json.example` includes OSS upload configuration. For a local-only skill this is too much surface area with unclear remote endpoints.
- **Possibly useful:** `examples/build_perfect_916_project.py` as a reference 9:16 draft build, and `vectcut-skill/skill/SKILL.md` for comparing skill structure (Chinese).

## 10. GuanYixuan/pyCapCut

Path: `vendor/research/pyCapCut/`

- **License:** **None**. The repo has no LICENSE file, `setup.py` declares no license classifier, and the GitHub API reports none. Legally that means all rights are reserved. **Blocks copying or vendoring**, and even depending on the PyPI package is ambiguous. The sibling project **pyJianYingDraft is Apache-2.0** (~5.1k stars) and shares the same origin.
- **What it does:** A clean Python API for CapCut International drafts: tracks, segments, text styles, keyframes, masks, transitions, and template mode (load a real draft and replace segments). Validated against CapCut 8.2.0 and 9.5.0.4050. The README says to "open drafts in CapCut **for Windows**", so macOS is untested. It carries a 0.1.0 breaking-API warning.
- **Recommendation:** Ask the author to add a license, or use pyJianYingDraft (Apache-2.0) or capcut-cli (MIT). ECC's `tasteforge/media/capcut.py` imports pycapcut, so the same caveat applies there.

## 11. remotion-dev/skills

Path: `vendor/research/skills/`

- **License:** The repo has **no LICENSE file**. Remotion itself is **source-available, not OSS**. The free license covers individuals and organizations of up to 3 people; companies with more need a paid Company License, and eligibility depends on total headcount. Client-side rendering has mandatory telemetry (source: remotion.dev/docs/license/faq). If this skill is ever used for work at a company, Remotion needs a license decision.
- **Worth reading:** `skills/remotion-captions/display-captions.md` and `createTikTokStyleCaptions()` (`combineTokensWithinMilliseconds`, used by claude-shorts' `useCaptionPages.ts`). Use these as the conceptual model for chunking captions into pages. We can do the same in Python and ASS without Remotion.

## 12. GVCLab/CutClaw (found via search)

Path: `vendor/research/CutClaw/`

- **License:** **None** in the repo. The arXiv paper is CC BY-NC-SA. **The code cannot be reused.**
- **What it does:** Research code that cuts hours of footage into music-synced montages with a multi-agent LiteLLM pipeline. Uses madmom and aubio beat tracking, PySceneDetect, and pyannote. Heavy dependencies (torch 2.8, decord).
- **Idea only:** a beat-grid-aligned shot plan (`src/audio/audio_Madmom.py`). Reimplement the concept with librosa or madmom, or with clipify's transient detector.

## Others considered, not cloned

- **Google "Automatic Non-Linear Video Editing Transfer"** (arXiv 2105.06988): the closest academic match for editing style transfer from a reference. No public code, and a related patent exists. Treat it as a method reference only.
- **Kapwing shorts-editor skill** and **OpusClip skill**: tied to vendor services.
- **ReelMimic**: claims reference-style replication, but the only source is an aggregator page. Unverified.
- **theghostrat/ai-video-editor**: caption-style config is on the roadmap only.

---

## Gaps nobody fills (we build these)

1. **Caption style extraction from a reference.** No repo measures a creator's caption font size, position, case, words per chunk, highlight color, or stroke. Approach: sample frames, run local OCR (Apple Vision via a Swift CLI, or tesseract) to get text boxes, measure the y-centroid, height (a proxy for size), and color (k-means on the glyph mask), and get on/off timing from OCR diffs. Feed the result into a style JSON shaped like claude-shorts' `caption-styles.md` tables. Render it with a generalized clipify `build_ass.py`, and map it to CapCut through capcut-cli's `assStyleFromMaterial` in reverse.
2. **Hook analysis of the reference.** Combine the first-3-second cut count from ECC `cadence.py`, the time to first word, and on-screen text presence from OCR. Then let Claude classify the hook type using claude-shorts' rubric.
3. **A single style schema** that drives both outputs: `cadence` (ECC), `captions` (ours), `framing` (YuNet targets from jsath), and `grade` (an optional ECC LUT).

## Process note

`vendor/research/` is **not** ignored by the current `.gitignore`. The un-anchored `!README.md`, `!SKILL.md`, and `!requirements.txt` rules match at any depth, and each clone has its own `.git`, so `git add .` would stage them as embedded repos. Add `vendor/` (and `reference/**/videos/`, if not covered) explicitly before the first commit. This review file is itself ignored by the allowlist (only `urls.txt` and `style-notes.md` under `reference/` are allowed). Allowlist it if it should be committed.

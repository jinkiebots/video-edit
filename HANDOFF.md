# Handoff: short-form skill, the reference creator style (2026-12-03)

Start here in a new conversation: read `SKILL.md`, then this file, then
`reference/style/style-notes.md`.

## What the user wants

- Reels and TikToks of their beauty clips in **the reference creator's** editing style: her text, her CapCut sounds, her editing rhythm, and her pauses and freeze frames on the face (✗/✓, lines, ovals, arrows, pulled-in insets).
- The reference creator is the only style reference. RedNote is only an image source.
- **No filters.** The user rejected v6 as washed out and v8/v9 as too dark. Keep the original colour.
- The user prefers a workflow where they approve or reject each change. That is why the **reel-editor** skill (github.com/nicolapocock/claude-reel-editor) was installed.

## Current state

### Test clip

- The clip is `sources/IMG_4214.MOV`: a 9 s selfie saying "This is a test video... blush placement... right here, it makes your face smaller."
- The best effects render is `renders/fx/IMG_4214_fx_v11.mp4`, built from `templates/plans/IMG_4214_fx_v11.json`. It is voice only and has no captions. It contains:
  - Original colour.
  - A face-follow punch-in.
  - A hook frozen on 1.83 s from 0.7 s, with the dashed centre line, the split blush and ✗/✓.
  - A dotted oval and the "blush" leader.
  - The "right here" close-up frozen on 5.87 s, with the oval and a pink blend arrow.
  - A cream lift arrow and ✓.
  - At 6.8 s, the RedNote inset `reference/rednote/blush_5kg_cover.png` with ✗/✓. Credit 煎妮妮 before posting.

### CapCut web project "202612011816"

- URL: https://www.capcut.com/editor/134F10CD-D71E-4790-9816-E8C402BB70EF
- v11 is on the main track.
- The reference creator's two-tier captions are on two text tracks, plus a pink "blush" label at 4.62–5.3 s.
- Seven kit sounds are placed, with their volumes set (see the SKILL.md table).
- Nothing has been exported or listened to yet. Exporting is a download, so it needs the user's OK.

### reel-editor

- It is installed in `~/.claude/skills/reel-editor`, with the HyperFrames skills in `~/.agents/skills`.
- The doctor check says **READY WITH LIMITS**: CapCut helper scripts are missing, the CapCut connector isn't added, and deepfilternet is absent.
- The reference-style brand file is in `~/reels/brand.md` and `brand.json`, with the fonts in `~/reels/fonts/` (Poppins, Jellee; both OFL).
- The reel folder is `~/reels/2026-12-03-blush-placement/raw.mp4`, which is v11.
- **Next step:** say "edit this into a reel" with that file. The skill transcribes, cleans the audio, then opens the **Reel Review** page through the Artifact and ArtifactData tools. The user approves cuts, captions and sounds, then says "build preview", then "final".

### CapCut connector (optional)

The user is outside the US and India and wants CapCut. They still need to:
1. Run `claude mcp add --transport http --scope user capcut_creation https://www.capcut.com/api/external_mcp`.
2. Sign in via `/mcp`.
3. Download the CapCut plugin from capcut.com/tools/capcut-x-codex, unzip it, and give the path for `CAPCUT_SKILLS_DIR`.
4. Optionally, add Jellee and Poppins to their CapCut brand kit.

## Self-check scores (independent reviewer vs R26)

The scores went v3 4/10 → v4 5.5 → v5 6 → v6 6.5. v6 was the graded version; the remaining gap was the footage (light, makeup, room).
v11 drops the grade at the user's request and adds freezes, the RedNote inset and the CapCut sounds. It hasn't been re-scored yet.

## Open items

- Export the CapCut edit (with the user's OK), then check loudness (about −14 LUFS) and listen to how the sounds sit under the voice.
- Run the reel-editor review flow on `~/reels/2026-12-03-blush-placement/raw.mp4` and compare its output with the CapCut web version.
- Re-score v11 and the reel-editor output against R26 with a fresh reviewer agent (`scripts/compare_pairs.py`).
- Nothing in `~/short-form-skill` is committed. Commit only when asked, after secret checks and a `.gitignore` review.
- Installed but unused:
  - capcut-cli 0.38.0 in `tools/`: CapCut desktop 9.7.1 drafts are untested, and testing needs one empty project made in the app.
  - MediaPipe face landmarker and selfie segmenter in `models/`.
  - torch and transformers for CLAP.

## Update 2026-12-03 (later): folder-driven projects

- The skill is now generic: `SKILL.md` describes a **reel project** folder (raw videos, editing style, inspiration,
  output videos, plus `.reel-project.json` and `.work/`). `scripts/project.py` handles init, status, analyze, setup, next,
  transcribe, cut, qa, pagehash and deliver. A duplicated folder is an independent project. This was tested with a
  Finder-style copy.
- `~/Desktop/videos` is the first project. The inspiration videos are in `inspiration/`, the style brief is
  `editing style/STYLE.md`, and the analysis is in `editing style/_generated/`.
- Fixes built in: the ffmpeg 9 cut fallback, sheets without `drawtext`, local Whisper only (no `npx` model download),
  and the review-page hash computed on sorted keys.
- `scripts/export_repo.py` rebuilds the scrubbed private-repo copy. Nothing has been pushed since the first commit.

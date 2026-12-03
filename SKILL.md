---
name: short-form-skill
description: Edit raw talking-head clips into Reels, TikToks and Shorts in whatever style a reel project folder defines. A project is a folder you can duplicate, with raw videos (input), editing style (notes, rules, brand, fonts), inspiration (videos to analyse and copy the style of) and output videos (finished reels). Covers analysing the inspiration, face-tracked effects (freeze-frames, drawn marks, lines, ovals, arrows, insets), the approve/reject Reel Review page, captions, sounds, and delivery to the output folder. Use when the user says "edit this into a reel", "edit the new clip", "use my inspiration folder", "make a new project", or drops a clip into a reel project.
---

# Short-form skill: folder-driven reel editing

**The project folder is the brief.** Nothing about the look is hard-coded here. Every edit follows what's in the
project's `editing style/` folder and the analysis of its `inspiration/` videos. A duplicated folder is an independent
project with the same rules.

```
<project>/
  raw videos/      input clips                       editing style/   STYLE.md, brand.md/.json, fonts, notes, images
  inspiration/     videos to learn the style from    output videos/   finished reels ("final" puts them here)
  ideas/ sounds/   optional                          .reel-project.json  (role -> folder name)   .work/  (working files)
```

Tool: `.venv/bin/python -I scripts/project.py <command>` (run it from this skill's folder; `--help` lists commands).

## Which project?
- The folder the user names or drops a clip from. Otherwise the most recently used one (memory).
  Otherwise `~/Desktop/videos`. If none exists, offer `project.py init <dir>`.
- Any folder containing `.reel-project.json`, or the default subfolder names, is a project. A Finder duplicate is a new project.

## The edit, in order

1. **Status.** Run `project.py status <dir>`. It lists the style files, new or analysed inspiration, raw clips (new,
   in progress or done) and outputs.
2. **Inspiration.** If any inspiration video is new, run `project.py analyze <dir>`. It writes per-video stats, contact
   sheets, a hook sheet and a transcript to `editing style/_generated/inspiration/`.
   - Then **look** at each `sheet.jpg` and `hook.jpg`, read each transcript, and write or update
     `editing style/_generated/inspiration-style.md`.
   - Cover: captions (fonts, colours, position, timing), drawings and annotations, inserts and insets, cuts and pacing,
     zooms, transitions, sounds and music, the hook formula, voice and phrases, and the CTA.
   - Cite times. For deeper detail, use `scripts/frame_sheets.py` on a moment.
   - Several creators in one folder: describe what they share, and note the differences.
3. **Read the style.** Read, in this order:
   1. `editing style/STYLE.md` (the user's brief; it always wins)
   2. `brand.md` and `brand.json`
   3. any other notes or images in `editing style/`
   4. `_generated/inspiration-style.md`

   No STYLE.md? Summarise what you'll do in five lines and confirm with the user. Never borrow another project's style.
4. **Start the reel.** Run `project.py next <dir>` (or `--clip <name>`). It copies the newest unedited raw clip into
   `.work/<date>-<name>/raw.*`, builds `.work/brand.json` from the editing style (with `deliver_dir` set to the output
   folder), and prints `REEL=` and `REELS_HOME=`. **Prefix every reel-editor command with `REELS_HOME=<printed path>`.**
5. **Effects pass (only if the style uses face effects).**
   - Track the face: `scripts/face_track.py` per stable stretch, verified with `scripts/check_track.py`.
   - Write a plan from `templates/plans/` (`IMG_4214_fx_v11.json` shows every effect type). It covers camera, freezes,
     macros, arrows, skin colour, marks, dotted ovals, labels and insets.
   - Check it with `scripts/preview_frames.py`, then render with `scripts/face_fx.py PLAN` (voice only).
   - The render replaces `raw.*` in the reel folder. Keep the original as `raw_source.*`.
   - Note the freeze and inset windows: the cut must never fall inside them.
   - Compare against the inspiration with `scripts/compare_pairs.py REF OURS out.jpg "ref_t:our_t:label" ...`. For an
     unanchored score, send the sheets to a fresh reviewer agent.
6. **Transcribe and clean.**
   - `project.py transcribe <reel> raw.<ext> transcript.json --fillers`. It uses the local cached Whisper and never
     downloads. reel-editor's own `transcribe.py` and `tighten.py --detect` call `npx hyperframes transcribe`, which
     downloads a model, so ask first.
   - `bash ~/.claude/skills/reel-editor/scripts/clean_audio.sh <reel>/raw.<ext> <reel>/voice.wav`
   - Check the word times against the audio before relying on them; Whisper drifts.
7. **Review (the user's call).** Follow `~/.claude/skills/reel-editor/references/review.md`.
   - Write `proposal.json`, export it, upload the assets and write `reel/current`.
   - Reuse the review page URL stored in `.reel-project.json` under `review_page`; publish it once if it's missing.
   - Media goes to the private page only with the user's OK.
   - Sounds belong to graphics on that page. For a beat that's already baked into the effects render, add a `sticker`
     card with a transparent PNG, so it plays a sound without drawing anything.
8. **Build preview** (when they say so).
   - `review_sync.py import`, then remove `punch` from `edit.json` if the style has no zooms.
   - `project.py cut <reel>` (it has the ffmpeg 9 fallback), then `REEL_PREVIEW=1 bash .../render.sh <reel>`.
   - Check frames at every caption and graphic, and run `project.py qa <reel>`. Don't use reel-editor's `qa.py`, which downloads.
   - Upload a 540p proxy, then set `builds/latest` with the hash from **`project.py pagehash <reel>`**. The page sorts
     keys, so reel-editor's own hash shows "outdated".
9. **Final** (when they say "final" or "done"): `project.py deliver <dir> <reel>`. The MP4 lands in the project's
   output folder and the clip is marked done.
10. **Style changes the user asks for** go into `editing style/STYLE.md` (or `brand.md`) of *that* project, never into this file.

## Guardrails
- **Downloads and installs:** ask before downloading anything not already approved (models, fonts, sounds, third-party images).
- **Other people's media:** inspiration videos, their sound clips and pulled-in images stay local. They're for
  analysis, not reposting. Credit pulled-in images, and never put them in a public repo. CapCut library sounds are for
  use inside CapCut.
- **Publishing:** don't commit, push or publish without the user asking. Run secret checks first. `scripts/export_repo.py`
  builds the scrubbed GitHub copy.
- **Code reuse:** copy code only from MIT, Apache or BSD repos, with a provenance header (`reference/guardrails.md`).

## CapCut web quirks (if a project finishes in CapCut)
- **Uploading media:** an upload from the media panel auto-adds the clip on a *new top track at the playhead*. Delete
  that copy, delete the old main clip, then drag the media item onto the empty main track while it's visible without
  scrolling. Use a 1512-wide window with the timeline unscrolled; the main track is at y ≈ 790–795.
- **Text clips:** selecting one can open the Animation panel instead of Basic. Open Basic first.
- **Numeric fields:** click, `cmd+a`, type, Return. Volume is in dB.
- **Sound effects:** search by the exact title. To capture title + `preview_url`, hook `fetch` and XHR in the page and
  read the `music/search/songs` responses. Favourites are cached, so search their titles to get their links.
- **Timeline scale:** it changes with window size. Read the ruler before placing anything.
- **Custom hex colours:** behind the rainbow swatch in Recents.
- **The connector route:** needs the user's login, and doesn't work from the US or India.

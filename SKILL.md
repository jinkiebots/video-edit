---
name: short-form-skill
description: Edit a talking-head beauty or makeup clip into an Instagram Reel or TikTok in the reference creator's editing style. Covers freeze-frame pauses on the face with ✗/✓, dashed lines, dotted ovals with tiny labels, thin arrows, pulled-in face-chart insets, two-tier captions and her CapCut sound kit. The result is finished in CapCut web, or through the reel-editor review page if the user wants to approve each change. Use when the user drops a selfie or tutorial clip and wants it "in the reference creator's style", "like reference creator", or as a beauty reel.
---

# Short-form editing in the reference creator's style

**The muse is the reference creator only.** Every decision is measured against her reels:
`reference/style/`, with **R26**, her blush placement tutorial, as the main model.

- RedNote (Xiaohongshu) is not a style reference. It is only a place to find pull-in images, like her face charts.
- **No filters.** Keep the original footage colour: no grade, background blur, darkening or grain. Framing, punch-ins and crops are fine.
- The look comes from structure: freezes, drawings, captions and sounds.

Read before editing:
- `reference/style/style-notes.md`: the full style guide, including the R26 breakdown, the restraint rules and the CapCut sound kit.
- `reference/guardrails.md`: what may leave the machine and the licence rules.

## Her grammar (what makes it look like the reference creator)

1. **Freeze-frame pauses on the face.**
   - Cut to a close-up and hold one sharp, composed frame (mouth closed) for 0.7–2.5 s while the voice keeps going.
   - Graphics draw on step by step during the hold, then cut back to live video.
   - In R26 she does this at 0.5–2.9, 14.5–17.1, 22.2–23.5 and 38.0–39.3 s.
   - Pick the held frame by sharpness (Laplacian variance), not by eye.
2. **Hook.**
   - A split face: a thin white dashed centre line draws down the nose in about 0.25 s.
   - A pink ✗ (#F28BA8) appears on the wrong side, then a mint ✓ (#9FE3C8) on the right side, both at lower-cheek height.
   - The wrong vs right difference is visible: low vs lifted blush, multiplied onto the skin.
3. **Zone ovals with tiny labels.** A dotted pink oval (#EE8FB0, ~6 px dots) sits on the zone. A thin leader line runs to a small lowercase label in the caption font ("blush", "light"), placed off the face.
4. **Thin arrows.**
   - Pink blend-out arrows on close-ups, about 3–5 px, with small heads.
   - A cream arrow (#FFE9A8) for "lifted", plus a ✓.
5. **Pulled-in inset.**
   - A square face chart or photo over the chest, about 0.44 of frame width, with a white border, rounded corners and a soft shadow.
   - Add ✗ under the wrong side and ✓ under the right side.
   - Source it from RedNote when the user picks one: ask them, credit the creator, and record the source in `reference/rednote/SOURCE.md`.
6. **Two-tier captions.**
   - A small white lowercase lead line in Poppins Bold, plus a big keyword in Jellee Bold caps.
   - Keyword colour: cream #FFF1A8 for positive or neutral words, pink #F7C3D7 for blush words.
   - Captions go at the top on medium shots and lower-middle on close-ups, and never cover the face.
   - Smooth fade, about 0.2 s, on the spoken word. Leave headroom: top of the head at y ≥ ~400.
7. **Sounds: her CapCut kit.** She uses no music in tutorials and puts no sound on ✗/✓. Expect about 3 sounds in a 3 s hook, then roughly one every 3.5 s. Search CapCut by the exact title:

| Beat | CapCut sound (exact title) | Volume vs clip |
|---|---|---|
| hook text, frame 0 | Simple notification sound _ 01 | −19 dB |
| cut to a frozen close-up while a line draws | Magic reveal | −9 dB |
| dots or oval appear | Picking (Blowout, pop-up, adsorption) 3 | −20 dB |
| keyword caption, inset pop | Pop (lower) telop sound etc (near-identical to her bloop) | −22 dB |
| arrow or line draw-on | Sparkle,Metal,Shooting Star,Telop,Magic effect | −22 dB |
| payoff word | [Sound effect] Correct answer good! | −10 dB |

Recompute the volumes for each clip: (voice p90 RMS + her gain) − the sound's loudest-10 ms RMS. The kit gains and features are in `reference/style/sfx/`.

## Workflow

1. **Ingest.**
   - Copy the clip to `sources/` and transcribe locally (`scripts/analyze_reference.py` has the working faster-whisper `load_audio`).
   - Write a beat sheet: gestures, words and their times.
2. **Track the face.**
   - Run `scripts/face_track.py` once per stable stretch: `--anchor` is a sharp frontal time, `--box` is the face, and `--exclude` covers the gesturing hand.
   - Verify with `scripts/check_track.py`.
   - Use a separate track (`track_segments`) for a hook that moves.
3. **Plan the effects.** Copy `templates/plans/IMG_4214_fx_v11.json` (the current best). It contains:
   - `camera`: a smoothed face-follow punch-in at 1.35×, with headroom.
   - `freezes`: `{t_start, t_end, source_time}`.
   - `macro` close-ups.
   - `arrow` (dashed or solid), `skin_blush`, `mark` (x/check), `dotted_oval`, `label` (leader only; the text goes in CapCut).
   - `inset`, with `image` for a pulled-in picture.
   - No `grade`, `background`, `grain` or `tame` (no-filters rule).
4. **Preview and self-check.**
   - `scripts/preview_frames.py PLAN out.jpg t1 t2 ...` renders single frames.
   - `scripts/compare_pairs.py REF OURS out.jpg "ref_t:our_t:label" ...` makes side-by-side sheets against R26.
   - For an unanchored critique, send the sheets to a fresh reviewer agent. It should score them against the reference, and must not see your conclusions.
5. **Render.**
   - `scripts/face_fx.py PLAN` renders voice only (`"sfx": []`). The sounds go in CapCut.
   - Encode an upload copy under 10 MB (CRF 23).
6. **Finish.** Pick one of two routes:
   - **CapCut web.** Browser-driven; the quirks are below.
     1. Put the video on the main track.
     2. Add the captions in her two-tier style.
     3. Add the kit sounds at the beats, with volumes in dB.
     4. Add the label text, for example "blush" in Poppins pink.
     5. Scrub every beat in the preview.
   - **The reel-editor review page.** Use this when the user wants to approve or reject each change. The skill is installed at `~/.claude/skills/reel-editor`, and the brand file is `~/reels/brand.md` / `brand.json`, already reference-style.
     - Feed it the rendered effects video as `~/reels/<date>-<name>/raw.mp4`.
     - It proposes cuts, captions and sounds, and the user approves them on the review page.
     - Its captions allow one accent colour, and it can't draw on the face. That's why it's fed the face_fx render.
     - The CapCut connector needs the user's login, and doesn't work from the US or India.
7. **Export.** Only with the user's OK, since it's a download. Then measure the loudness of the final file (about −14 LUFS).

## CapCut web quirks (learned the hard way)

- **Uploading media:**
  - An upload from the media panel auto-adds the clip on a *new top track at the playhead*.
  - Delete that copy, delete the old main clip, then drag the media item onto the empty main track while it's visible without scrolling. Use a 1512-wide window with the timeline unscrolled; the main track is at y ≈ 790–795.
  - Right-click → Replace sometimes doesn't take the file.
  - Cut and paste onto an empty track creates a new top track and covers the captions.
- **Selecting and editing clips:**
  - Selecting a text clip can open the **Animation** panel instead of Basic, and a click meant for a colour swatch can then apply an animation. Open Basic first (find "Basic" in the right rail), then click.
  - After "Add to timeline", the settings panel closes, so `cmd+a` selects *all clips*. Click the new clip first, then open Basic.
  - Numeric fields: click, `cmd+a`, type, Return. Volume is in dB.
- **Sound library:**
  - Sound-effect search results change order between sessions, so search by the exact title.
  - The search responses (title + `preview_url`) can be captured with an in-page fetch/XHR hook.
  - Audio can be measured inside the page with `OfflineAudioContext`, so nothing is saved locally. Keep JS calls under 45 s, and run long sweeps as background promises.
- **Timeline and colour:**
  - The timeline scale changes with window size. Read the ruler (0 s and 3 s marks) before placing anything.
  - Colours: the custom hex picker sits behind the rainbow swatch in Recents.

## Guardrails (short)

- **Downloads and installs:** ask before downloading anything not already approved (models, fonts, third-party images).
- **Third-party images:** they need the user's pick and a credit line.
- **Privacy:** never upload creator media anywhere except CapCut web when the user chooses it.
- **Code reuse:** copy code only from MIT, Apache or BSD repos, with a provenance header. See `reference/guardrails.md`.
- **Publishing:** don't commit, push or publish without the user asking. Before any commit, run secret checks and review `.gitignore`.

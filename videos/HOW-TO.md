# Editing style: the reference creator (copied 2026-12-03)

This folder is a **copy** of everything used to edit reels in the reference creator's style. The working versions that
Claude actually runs stay where they are:

- `~/short-form-skill`: the reference-style skill (face effects renderer, plans, style guide)
- `~/.claude/skills/reel-editor`: the approve/reject review skill
- `~/reels/brand.md`, `brand.json`, `fonts/`: your brand file

If you change something here, it won't affect the next edit unless you copy it back.

## What's in here

| Folder | What it is |
|---|---|
| `reference-creator/videos/` | Her 33 downloaded reels (+ `.info.json`). **Main model: `R26.mp4`** (blush placement) |
| `reference-creator/style-notes.md` | The full style guide: captions, drawings, inserts, sounds, pacing, do/don't |
| `reference-creator/sfx/` | Her sound effects catalogue and the matching CapCut sound titles (`README.md`) |
| `reference-creator/effects/`, `analysis/` | Per-reel effect logs and transcripts the guide was built from |
| `rednote-pull-in-images/` | Face charts for insets (credit the creator, see `SOURCE.md`) |
| `skills/short-form-skill/` | Copy of the reference-style skill: `SKILL.md` (the playbook), `HANDOFF.md`, `scripts/`, `templates/plans/` (v11 is the current best) |
| `skills/reel-editor/` | Copy of the approve/reject review skill |
| `skills/brand/` | Copy of your brand file and fonts (Poppins, Jellee) |

The reference creator's reels and the RedNote images belong to their creators. Keep them for reference only, and don't repost them.

## How to edit a new clip next time

1. **Drop the raw clip** into `~/Desktop/videos/raw videos/`.
2. **Open Claude Code in `~/short-form-skill`** and say something like:
   > Edit `~/Desktop/videos/raw videos/<clip>.MOV` into a reel in the reference creator's style. Use the short-form skill for the
   > face effects, then the reel-editor review page so I can approve each change.
3. **Effects pass (short-form skill).** Claude tracks your face and plans the freezes, ✗/✓, dashed line, dotted
   oval, arrows and inset (starting from `templates/plans/IMG_4214_fx_v11.json`). It then shows preview frames next
   to the reference creator's. Say what to change. There are no filters: your original colour is kept.
   - To use a pulled-in face chart, send the image or a RedNote link and say which one.
4. **Review page (reel-editor).** Claude copies the effects render to `~/reels/<date>-<name>/raw.mp4`, transcribes
   and cleans the audio, and loads it into **the same Reel Review page every time**:
   https://claude.ai/artifact/KrXD42B7BYTzXFkjDVJ8JC
   - **Cuts** tab: tap words to cut them, and tap the ⏸ chips to keep or trim pauses.
   - **Captions** tab: tap a word to make it the keyword. **edit** fixes the wording, ±0.1 nudges the timing.
   - **Sound & colour** tab: play or switch off each sound cue.
   - **Graphics** tab: Keep / Change (with a note) / Drop.
   - Then say **"build preview"** in chat. Watch the draft on the **Preview** tab, add notes at exact moments,
     say "build preview" again, and say **"final"** when you're happy.
5. **Output.** When you type **final** in Claude Code (the page has no final button), the finished MP4 goes to
   `~/Desktop/videos/output videos/`. Claude doesn't watch the raw videos folder on its own: you always start by
   telling Claude which clip to edit.
6. **Optional, CapCut:** if you finish the CapCut connector setup (see `skills/short-form-skill/HANDOFF.md`),
   say "send it to CapCut" for an editable draft with the reference creator's exact CapCut sounds.
7. **Cover:** say "open my thumbnail studio" to pick a cover frame and add a headline.

### Handy phrases

- "compare it with the reference creator's R26" → side-by-side sheets with `scripts/compare_pairs.py`
- "re-score it with a fresh reviewer" → an independent score against her reel
- "add this rule to my brand: …" → saved to `~/reels/brand.md` so every future edit follows it

## Things to know

- Claude asks before any download, export or install, and only uploads to your private review page (or CapCut) with your OK.
- There is no ElevenLabs key, so transcription runs locally with Whisper. Word times can drift about 0.3 s, and Claude checks them against the audio.
- Without DeepFilterNet, noise removal uses ffmpeg's denoiser. Record somewhere quiet, facing a window, against a plain wall: that closes most of the gap to the reference creator's footage.
- ffmpeg 9 dropped a flag that reel-editor's `cut.py` uses (`-filter_complex_script`). Claude runs the cut with the new form (`-/filter_complex`) until the skill is updated.
- reel-editor's captions are a single line with one accent colour and a small bounce. The reference creator stacks a lead line over a keyword, fades it in, and uses pink for blush words. For her exact look, finish the captions in CapCut.

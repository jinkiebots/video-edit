# short-form-skill

A Claude Code skill and toolkit for editing talking-head beauty clips into Reels and TikToks: freeze-frame pauses on
the face with drawn x/check marks, dashed lines, dotted ovals and arrows, a pulled-in face-chart inset, two-tier
captions and a light sound kit. No colour filters.

| Folder | What it is |
|---|---|
| `SKILL.md` | The editing playbook Claude follows |
| `HANDOFF.md` | Current state and open items |
| `scripts/` | Face tracking and the effects renderer (`face_fx.py`), previews, comparisons, `export_repo.py` (builds this repo) |
| `templates/plans/` | Effect plans; `IMG_4214_fx_v11.json` is the current best |
| `styles/`, `reference/style/` | The style guide and sound-kit notes the edits are measured against |
| `assets/sfx/` | Synthesised sound effects (original, safe to use) |
| `brand/` | Brand file for the reel-editor review flow, plus fonts (Poppins and Jellee, SIL OFL) |
| `videos/ideas/` | Reel ideas (living notes), voice guide and scripts |
| `videos/output videos/` | Finished reels |
| `videos/` | An example reel project (`README.md`, `.reel-project.json`, `editing style/STYLE.md`). Duplicate the pattern with `scripts/project.py init` |

Reference reels, transcripts, sound clips, third-party images and CapCut library audio are kept locally and are not
in this repo. The approve/reject review step uses the reel-editor skill:
https://github.com/nicolapocock/claude-reel-editor

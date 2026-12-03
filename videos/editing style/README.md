# Editing style

Everything in this folder decides how this project's reels look. Claude reads it before every edit:

1. `STYLE.md`: the main brief (rules, the effects grammar, captions, sounds). Edit it to change the style.
2. `brand.md` / `brand.json` / `fonts/`: caption fonts, colours, pacing and sounds for the review and render step.
3. `_generated/`: written by Claude from the `../inspiration/` videos (per-video stats, sheets, transcripts, and
   `inspiration-style.md`). Don't edit it by hand; add or remove inspiration videos and Claude re-analyses them.
4. Anything else you drop in (notes, screenshots, a face chart) is read too.

- `reference-creator/`: her sound catalogue and the original style notes.
- `rednote-pull-in-images/`: credited face charts for insets.
- `skills/`: an old snapshot copy of the skills. It isn't used: the live skill is the `short-form-skill` shortcut one folder up.

# Style brief for this project

This is the main style file for the project. Claude reads it first, then `brand.md`, then
`_generated/inspiration-style.md` (the full analysis of the videos in `../inspiration/`).
Edit any of it: whatever is in this folder decides how the reels look.

**Inspiration:** the reference creator (`../inspiration/reference creator/`), with `R26` (her blush placement tutorial) as the main model.
RedNote is only a place to find pull-in images, like face charts (`rednote-pull-in-images/`, always credited).

## Rules
- **No filters.** Keep the original footage colour: no grade, background blur, darkening or grain. Framing, punch-ins
  and crops are fine.
- The look comes from structure: freezes, drawings, captions and sounds.
- Captions never cover the face. Don't cut inside a freeze-frame or an inset.

## The grammar (what makes it look like the inspiration)
1. **Freeze-frame pauses on the face.** Cut to a close-up and hold one sharp frame (mouth closed) for 0.7–2.5 s while
   the voice keeps going. Graphics draw on step by step during the hold, then it cuts back to live video. Pick the held
   frame by sharpness.
2. **Hook.** A split face: a thin white dashed centre line draws down the nose in about 0.25 s, with a pink ✗ (#F28BA8) on
   the wrong side and a mint ✓ (#9FE3C8) on the right side, at lower-cheek height. The wrong vs right difference is visible.
3. **Zone ovals with tiny labels.** A dotted pink oval (#EE8FB0, ~6 px dots) on the zone, with a thin leader line to a small
   lowercase label placed off the face.
4. **Thin arrows.** Pink blend-out arrows on close-ups (3–5 px, small heads). A cream arrow (#FFE9A8) for "lifted", plus a ✓.
5. **Pulled-in inset.** A square face chart or photo over the chest, about 0.44 of the frame width, with a white border,
   rounded corners and a soft shadow, and ✗/✓ under each side.
6. **Two-tier captions.** A small white lowercase lead line (Poppins Bold) and a big keyword stacked under it (Jellee,
   not italic): cream #FFF1A8 for positive or neutral words, pink #F7C3D7 for blush words. At the top on medium shots,
   lower-middle on close-ups. A ~0.2 s fade on the spoken word.
7. **Sounds (CapCut kit, see `../sounds/SOUNDS.md`).** No music in tutorials, and no sound on ✗/✓. About 3 sounds in a
   3 s hook, then roughly one every 3.5 s.

| Beat | CapCut sound (exact title) | Volume vs clip |
|---|---|---|
| hook text, frame 0 | Simple notification sound _ 01 | −19 dB |
| cut to a frozen close-up while a line draws | Magic reveal | −9 dB |
| dots or oval appear | Picking (Blowout, pop-up, adsorption) 3 | −20 dB |
| keyword caption, inset pop | Pop (lower) telop sound etc | −22 dB |
| arrow or line draw-on | Sparkle,Metal,Shooting Star,Telop,Magic effect | −22 dB |
| payoff word | [Sound effect] Correct answer good! | −10 dB |

## Voice (for scripts)
See `../ideas/voice-guide.md`: "Listen up. If your X looks Y, it's not the X, it's where you put it", three steps
with "Why? Because…", a cheat-sheet CTA, then "That's it."

## Starting plan
`~/short-form-skill/templates/plans/IMG_4214_fx_v11.json` is the best effects plan so far for this style.

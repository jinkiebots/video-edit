# reference creator SFX catalogue

This catalogue lists the sound effects in her tutorial reels, measured from the audio, so the
same or nearest sounds can be found in CapCut's sound-effects library. Full data:
[`catalog.json`](catalog.json) (85 events plus clusters).

## How it was measured

Her voice is recorded mono. The stereo side channel `(L-R)/2` is therefore digitally silent
except where a stereo sound effect sits, which gives each SFX without the voice. Candidates were
found as side-channel bursts, fingerprinted, clustered, pitch-tracked (for the pops), checked on
spectrograms, and matched to frames pulled at each onset.

Limits:

- The audio is Instagram AAC at about 60 kbps, so nothing above about 17 kHz survives.
- AAC stereo coding also leaks side energy on her "s" sounds. Those false hits are left out
  (see `uncatalogued_candidates_per_reel`).
- Any SFX that is mixed perfectly mono is invisible to this method.
- Levels are approximate (±6 dB). See `method.level_note`.

Reels: `R26` (all events checked by hand), `R25`, `R27`, `R29`,
`R28` and `R32` (kit events checked against frames), plus the clearest events in
`R20` and `R21`, whose stereo voice makes detection unreliable.

## The kit

"Gain" is the loudest 50 ms of the effect against her speech level (90th percentile). The first
number is the median estimate and the bracket is the side-only lower bound. The CapCut column
gives a level to start from.

| Sound | Uses (reels) | Beats | Timbre | CapCut search | Gain vs voice | Start at |
| --- | --- | --- | --- | --- | --- | --- |
| **bloop** | 26 (4) | keyword caption pop-in, inset/cutout pop, CTA, cut with new caption | sine "bloop" gliding up ~580 → ~770 Hz in 80-100 ms, no click | bubble, bloop, pop, boop, water drop | ~-9 to -20 dB (≥-24) | -15 dB |
| **glitter_sparkle** | 25 (6) | keyword caption (R25: nearly every one), line/arrow draw-on, card/cheat-sheet pop-in, step titles | 0.25-0.5 s granular twinkle in two bands, 5.7-9 and 11.5-14 kHz | sparkle, twinkle, glitter, shine, magic | ~-24 dB (≥-33) | -22 dB |
| **soft_pop** | 9 (4) | graphic appearing ("3 STEPS", triangle fill, dot), keyword, face inset | round "plop" ~400 → 450 Hz, 90 ms | pop, soft pop, plop, bubble pop | ~-24 dB (≥-37) | -22 dB |
| **tok_pop** | 7 (3) | arrow/dots appear, cut, hook text (R28), end-CTA word | click plus short ~0.9-1.3 kHz "tok", 0.15-0.3 s | pop, click, tap, button, cork | ~-16 dB (≥-29) | -16 dB |
| **opener_ding** | 6 (6) | hook text on frame 0 (R25: on "UP!" at 0.28 s) | bell chord arpeggio G5-D6-G6 (~775 / 1160 / 1550 Hz, B5 ~975 sometimes), overtones 4.6 / 6.15 kHz, ~0.5 s | ding, notification, bling, chime, cute ding | ~-17 dB (≥-31) | -18 dB |
| **bell_chime** | 6 (4) | keyword reveal on a cut to a glam close-up, outro under the last line | bright major "bling": partials 1.57 / 2.10 / 2.65 / 3.15 / 4.20 / 5.29 / 6.28 kHz, two strikes, rings 0.7-1.5 s | bling, chime, sparkle chime, success, correct, shine | ~-13 dB (≥-19) | -12 dB |
| **glitter_swish** | 2 (1) | cut into an extreme close-up as a guide line draws | noisy onset then shimmering 6-16 kHz swish, ~0.4 s | swoosh, whoosh, swish, magic whoosh | ~-19 dB (≥-29) | -18 dB |
| **shimmer_riser** | 2 (2) | cut to the "matte HIGHLIGHT" title | 1.5 s harp/glitter glissando rising 4.5 → 15 kHz | magic, shimmer, harp, glissando, fairy | ~-10 dB (≥-14) | -10 dB |
| sparkle_ting_weak | 2 (2), low confidence | sparkle stars twinkling | one or two tiny 6-16 kHz grains | twinkle, ting | ~-25 dB | -24 dB |

All of these are probably stock CapCut library sounds, but nothing here identifies the exact
library item. The same clip clearly repeats across reels. The bell_chime spectra in R26, R27,
R21 and R20 correlate at 0.7-0.9. The opener_ding is identical in R29, R27, R25 and R32.
The shimmer_riser in R29 and R27 matches to the Hz. A/B the WAVs against CapCut candidates by
ear and by spectrogram.

The bloop and the soft_pop are separate sounds. Pitch tracking puts them about 300 Hz apart, and
each reel uses only one of them: bloop in R26, R32, R25 and R27; soft_pop in R28, R29 and
R21.

## R26 timeline

| t (s) | Sound | On screen | Confidence |
| --- | --- | --- | --- |
| 0.00 | opener_ding | "Listen UP!" hook text, frame 0 | high |
| 0.52 | glitter_swish | cut to close-up "SAME BLUSH", centre dotted line draws | medium (may overlap the ding's tail) |
| 3.03 | tok_pop | arrow appears at the cheek ("this placement looks WIDER") | high |
| 10.30 | sparkle_ting_weak | sparkle stars twinkle ("10 YEARS") | low |
| 11.44 | bell_chime | cut to "the BEST WAY I've found" close-up with stars | high |
| 14.46 | glitter_swish | cut to close-up, pencil guide, "THIS LINE" | high |
| 17.16 | bloop | cut to "this area catches LIGHT" plus photo inset | high |
| 23.03 | tok_pop | "OUTER CORNER" pink guide line/arrow (trigger unclear) | medium |
| 25.99 | bloop | cut to "how far out? IT DEPENDS..." | medium (faint ~15 kHz tone follows, unidentified) |
| 28.64 | glitter_sparkle | cheat-sheet cards pop in | high |
| 34.29 | glitter_sparkle | caption swap to "TURNS BACK" | high |
| 36.18 | tok_pop | dotted contour line appears ("CONTOUR") | medium |
| 37.81 | bloop | "BEFORE THIS LINE" close-up (exact trigger unclear) | medium |
| 40.22 | bloop | caption swap to "on the cheek BLUSH" | high |
| 42.83 | bloop | CTA "FOLLOW for more MAKEUP made EASY" | high |
| 43.47 | bell_chime | under "make it easy", outro to the end | high |

These beats have no sound effect:

- the x mark (~1.0 s) and the check mark (~2.8 s)
- the step titles ("Step one / two / three")
- the comment CTA at 30 s
- long talking stretches (17.3-22.9 s, 29-34 s)

Density: 3 effects in the 3.3 s hook, 11 in the 39 s body (about one per 3.6 s), and 2 in the
final 1.7 s. Every effect overlaps speech.

## Music

- **R26:** none. The side channel is digitally silent 86% of the time, and the speech gaps
  hold no notes or beat.
- **Other voice-led tutorials (R25, R27, R29, R28, R32):** none either. R20 and R21 show
  no clear bed.
- **Elsewhere in the corpus:** music appears only in short trend reels (licensed songs, music
  only) and as soft pad or bass beds under story reels (R15, R16, R30,
  R33, R07).

## Files

- `kit/<sound>__<reel>_<t>_side.wav`: the cleanest isolate of each kit sound, voice-free but thin
  (the centred part is missing and AAC smears it).
- `kit/<sound>__<reel>_<t>_mix.wav`: the same window with the voice in it.
- `events/R26/<t>_<sound>_{side,mix}.wav`: every R26 event.
- `spectrograms/<sound>.png`: side and mid spectrograms of the exemplars.
- `spectrograms/R26_overview_*.png`: the whole reel, with words marked in cyan.

Compared with `assets/sfx/`, the synthesised kit already covers bloop, pop (=soft_pop),
ding_open (=opener_ding), chime (≈bell_chime) and shimmer (≈shimmer_riser). It has no close
match for glitter_sparkle, which is the most used sound after bloop (`ting.wav` is the nearest),
for tok_pop, or for glitter_swish.

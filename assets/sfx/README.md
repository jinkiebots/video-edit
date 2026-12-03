# SFX kit

Thirteen short sound effects that imitate the ones in the reference reels
(`reference/style/effects/*.json`, category `audio_sfx`). They are synthesised by
`scripts/sfx_kit.py` from sines and shaped noise, with no samples and no downloads, so
they are safe to commit and reuse. Regenerate them with:

```bash
.venv/bin/python -I scripts/sfx_kit.py            # all WAVs, deterministic (seeded)
.venv/bin/python -I scripts/sfx_kit.py --list     # length, level, suggested gain
.venv/bin/python -I scripts/sfx_kit.py --compare  # reference vs synth spectrograms in renders/sfx-ref/
```

All files are 48 kHz, 16-bit, mono, peak -6 dBFS, with raised-cosine edges. Every sound
starts on its first sample, so put the file's start exactly on the cue frame. Each
function's docstring in the script lists the reel moments it was measured from.

## Sounds and where she uses them

"Under voice" is how far the effect's loudest 50 ms sits below her speech level
(90th-percentile 50 ms RMS) in the reels. "Gain" is the `volume=` to apply to the WAV so it
lands there against a voice track normalised to about -14 LUFS, which is what
`render_edit.py` outputs. In CapCut, set the clip's volume to the same dB value. These are
starting points. Her effects sit under speech; only the bass hit and the bleep come close
to voice level.

| File | Sound | Where she uses it | Under voice | Gain |
| --- | --- | --- | --- | --- |
| `bloop.wav` | 75 ms sine gliding ~560 to 790 Hz | Every big keyword or sticker reveal and product pop-in: 17 in R32 (1.13, 1.93, 2.73 pencil pop-ins, 5.81 FOR YOU, 10.08 LIGHTEST ... 58.7), R14 11.34, 42.31 | -22 dB | -19 dB |
| `tick.wav` | 9 ms ping at 6.3 and 12.5 kHz | The frame an arrow starts drawing on the skin (R32 4.42) | -32 dB | -18 dB |
| `pop.wav` | 50 ms soft ~400 Hz pop | Graphic appearances in tutorial reels: '3 STEPS', triangle dots, labels (R28 8.33, 13.54, 30.22, 40.49) | -32 dB | -30 dB |
| `click.wav` | 15 ms tap with modes at 0.93 to 11.2 kHz | Each photo or screenshot insert landing (R14 5.80, 6.58, 12.94, 13.64) | -25 dB | -12 dB |
| `ding.wav` | Glitter flick, then bell partials 4.6 / 6.1 / 10.8 kHz | The stressed caption word, mostly in the hook ('UP!' R24 0.29, R11 0.26); emphasis words and CTA reveals later | -15 dB | -12 dB |
| `ding_open.wav` | G-major spread 775 / 979 / 1158 / 1543 Hz | Frame 0, under her first word (R29, R17, R12, R27) | -20 dB | -19 dB |
| `chime.wav` | 0.25 s glitter cascade into a ringing D7-E7-F7-G7 cluster | Title cards and reveal cuts ('MISSING A STEP' R31 3.55, 'Ballet collection' R04 4.45, numbered product titles in R05) | -13 dB | -9 dB |
| `twinkle_rise.wav` | E7, G#7, A7, B7 (2.64 / 3.32 / 3.52 / 3.95 kHz), 75 ms apart | Sticker pop-ins, series titles and end cards (R04 57.45, 62.55; R25 4.85) | -12 dB | -10 dB |
| `ting.wav` | 5.66 / 7.56 / 8.48 kHz, then 8.4 / 10.2 / 11.5 kHz | Each sparkle or star sticker appearing (R17 22.6, 32.4, 40.0, 58.3; R29 3.3, 11.7, 50.8) | -22 dB | -20 dB |
| `shimmer.wav` | 1.7 s rising harp-like ladder, ~4.4 to 14.5 kHz | Reveals and hero shots ('matte HIGHLIGHT' R29 3.9; R16 76.8; R31 6.7) | -14 dB | -10 dB |
| `whoosh.wav` | 0.7 s grainy 2.5 to 13 kHz swish | Cuts into B-roll and underline or stroke wipes (R32 54.77, R21 27.5, R20 9.4) | -24 dB | -17 dB |
| `bass_hit.wav` | 115 to 36 Hz sub drop, ~0.5 s | Transformation match cuts (R02 2.27, where it sits on the music's hit), the rhetorical 'why?' card (R14 15.1), 'WORST' (R18 2.0) | -6 dB | -10 dB |
| `censor_bleep.wav` | Flat 1 kHz sine, 0.5 s | A muted swear or word, with the speech under it set to silence (R16 35.0, R30 4.6, R33 6.6) | -4 dB | -8 dB |

Timing rules from the reels:

- Put the effect on the frame where the thing appears, not where the word is spoken.
- Keep one sound per role within a reel, as she does: the same bloop on every keyword in
  R32, the same chime on every numbered title in R05.
- Effects cluster in the hook (first 3 to 5 s) and at reveals and the CTA. A talking stretch
  usually has none.
- Pair `ting` with sparkle stickers, `twinkle_rise` with stickers and end cards, and `shimmer`
  under the hero shot that follows a reveal cut.

## Placing with ffmpeg

Delay each effect to its cue time with `adelay` (milliseconds, `all=1` for every channel),
set its gain with `volume`, and sum everything with `amix=normalize=0`, so the voice level
is left as it is. Use `asplit` to reuse one file at several times. Do this before loudness
normalisation, so the relative levels hold.

```bash
ffmpeg -i voice.wav -i assets/sfx/ding_open.wav -i assets/sfx/bloop.wav -i assets/sfx/twinkle_rise.wav \
  -filter_complex "\
[1]volume=-19dB[open];\
[2]volume=-19dB,asplit=2[b1][b2];\
[b1]adelay=1130:all=1[bloop1];\
[b2]adelay=5810:all=1[bloop2];\
[3]volume=-10dB,adelay=57450:all=1[endcard];\
[0][open][bloop1][bloop2][endcard]amix=inputs=5:normalize=0:duration=first[out]" \
  -map "[out]" -c:a pcm_s16le voice_sfx.wav
```

To mix into a finished video, add `-map 0:v -c:v copy` with the video as input 0 and use
`[0:a]` in place of `[0]`.

Censor bleep: mute the voice over the word and put a bleep of the same length on top.
For an exact length, trim the file or generate the tone directly:

```bash
ffmpeg -i voice.wav -i assets/sfx/censor_bleep.wav -filter_complex "\
[0]volume=enable='between(t,4.60,4.97)':volume=0[v];\
[1]atrim=0:0.37,afade=t=out:st=0.36:d=0.01,volume=-8dB,adelay=4600:all=1[bleep];\
[v][bleep]amix=inputs=2:normalize=0:duration=first[out]" -map "[out]" out.wav

# or any length: 1 kHz sine with 8 ms edges
ffmpeg -f lavfi -i "sine=frequency=1000:duration=0.37:sample_rate=48000" \
  -af "afade=t=in:d=0.008,afade=t=out:st=0.362:d=0.008" bleep_0.37s.wav
```

## Placing in CapCut

1. Import the WAV from `assets/sfx/` (desktop: Media > Import; mobile: Audio > Sounds,
   then the tab for files on your device).
2. Drag the clip onto an audio track so its left edge sits on the cue frame. Zoom the
   timeline in and step frame by frame with the arrow keys; the sound starts on its first
   sample.
3. Select the clip and set Volume to the Gain column's dB value. Raise it a few dB if it is
   inaudible on phone speakers, but keep it below the voice.
4. For a reused sound, copy and paste the clip (Cmd/Ctrl+C, V at the playhead) at each cue.
5. Censor bleep: split the voice clip around the word and set that piece's volume to 0
   (or delete it), then place `censor_bleep.wav` over the gap and trim it to the same
   length.

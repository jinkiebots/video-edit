# the reference creator editing style guide

Source: 32 effect logs (`effects/<id>.json`, 1,040 events), `analysis/<id>/meta.json` and
`transcript.json` for 22 reels, and cuts plus loudness measured for the other 10 with the same ffmpeg
scene threshold (0.25). The numbers come from `.venv/bin/python -I scripts/summarize_effects.py
reference/style`. I checked the key claims myself on five evidence sheets (R11 24-29.5,
R28 dense/a 14.4-15.4, R31 6-11.5, R17 0-5.5, R25 dense/i 19.8-20.9).
I also took pixel samples from 16 frames to confirm the colours and sizes. Citations read `reel-id time-in-seconds`.

**Target the current style.** Her captions changed on 2026-10-27 (R11, 339k likes, her
best-performing reel by far). The five talking reels before that date (R07, R04,
R05, R12, R14) use one-word-at-a-time white captions and thin serif titles.
Every talking reel since then uses the two-tier lockup described in section 3. New reels should follow
the post-10-27 system, and the older one is listed only so you can recognise it.

Frame conventions: positions are fractions of the frame (x from the left, y from the top) on a
1080x1920 canvas. Sizes are fractions of frame **width** (W). 0.01 W is about 11 px at 1080 wide.

---

## 1. Reel archetypes

| Archetype | Reels | Median length | Speech rate | Reels |
|---|---|---|---|---|
| Talking tutorial (incl. product round-ups) | 13 | 53.1 s | 4.2 words/s | R07, R12, R11, R24, R25, R27, R28, R29, R17; round-ups R05, R14, R20, R32 |
| Product launch (her brand her brand) | 6 | 76.0 s | 3.6 words/s | R15, R16, R18, R30, R31, R33 |
| Sponsored | 2 | 49.6 s | 4.3 words/s | R04 (Moody lenses), R21 (MOFT case) |
| Music-only (transition, pose, dance, wordless) | 11 | 14.8 s | 0 | R01, R02, R09, R10, R22 (transitions); R06, R23 (pose); R13, R19 (dance, single take); R03, R08 (wordless tutorials) |

The archetype assignment is my editorial call, made from the topic, the voice versus music and the CTA
type. R18 and R31 ("Inner Corner 101") are built like tutorials but sell her
pre-order, so they count as launches. R17 carries a discount code (CODE10), so it may be
affiliate content.

### Talking tutorial template (from the six "Listen up / If your..." reels, 38-60 s)

| Beat | Typical time | What happens | Evidence |
|---|---|---|---|
| Hook | 0-2.5 s | Spoken formula: "Listen up. If [symptom], you're missing / it's not X, it's Y" (5 reels) or "If your X looks [bad]..." (4 reels). Big white or cream keyword ("UP!", "FAKE?", "MIRROR?") plus an opener chime at frame 0. The square chest photo slot shows 1-3 wrong examples with a small red or pink x. | R11 0.0, R24 0.29, R25 0.35, R17 0.0-2.45, R12 0.4-2.0, R28 0.5-2.43 |
| Glow-up flash | 3-4 s | A separate glam close-up appears with 3 twinkle stars and a shimmer riser, previewing the result. | R29 3.05-3.83, R27 3.0, R12 3.2 |
| Problem | 2.5-9 s | Captions such as "not the PRODUCT / it is WHERE YOU PUT IT", backed by a counter-example photo, a stock shimmer cheek or a cream comparison card. | R28 2.43, R29 5.33, R17 7.73 |
| Authority | 9-13 s | "after / 10 YEARS" in giant type **behind her head**, then "this is the best way" and "3 STEPS". | R11 10.7, R24 10.7, R28 9.1, R29 13.2 |
| Step 1 | first STEP title at 11-16 s (median 13.2) | An arched STEP ONE appears while she holds up 1 finger, followed by a locked macro demo with on-face drawings. | R11 13.4, R24 13.2, R25 11.2, R28 12.2, R29 16.3 |
| Mid-roll CTA | 40-51 % of runtime, 2.5-5.5 s long | "comment KEYWORD" with a fanned 3-page cheat sheet on the chest. | R11 25.5, R25 24.0, R28 20.4-24.9, R29 24.6-30.0 |
| Steps 2 and 3 | about 10-15 s apart | Same structure as step 1. | R11 28.5/40.5, R24 23.07/33.5, R25 27.7/36.03, R29 30.0/42.5 |
| Proof | last 5-8 s | A half-face BEFORE/AFTER label on the cheeks or a glam close-up with twinkle stars. | R28 47.63, R29 52.9, R18 52.1 |
| CTA | last 1.5-4.5 s (median 3.1 s from the end) | "FOLLOW" in mint / "makeup made" / "EASY" on the chest, or "comment" + KEYWORD (mint) at the top, over the talking head. There is never a slate. | R29 56.4, R28 51.4, R24 39.1, R27 37.0 |

Measured across all 13 tutorials: the hook section ends at a median of 4.17 s, the final CTA starts a
median of 3.1 s before the end, and 4 of 13 have a mid-roll CTA (all from the cheat-sheet era).
R27 0-11.67 reuses the R29 hook frame for frame, so she treats hooks as templates.

**Round-up variant** ("3 X I'd immediately repurchase if I lost everything", 45-66 s):
- The hook title "3 LIP LINERS / I'd immediately repurchase. / if I lost everything" builds line by line in sync with her speech, over 0-3.5 s (R32 0.0, R20 0.0).
- Product 1 starts at 3.7-6.5 s. Each product runs 11-19 s and opens with a numbered title (R20 4.4/22.13/40.33, R32 6.4/28.37/40.77, R05 3.73/14.67/26.13).
- The end is "TELL ME YOURS" (mint), the retailer and a discount code (R32 58.0-66.08), or "comment BLUSH / LINK" (R20 59.0).

### Product launch template (55-100 s, median 76 s)

| Beat | Typical time | Evidence |
|---|---|---|
| Cold open | 0-7.5 s: the best lines flash forward, or B-roll from another shoot, or a fast stash montage (0.3 s cuts) | R33 0-7.45, R18 0-1.97, R15 0.37-1.67 |
| Story and problem | 4-25 s: "10 years looking...", her old viral posts as screenshots with view counts circled in red | R15 4.73, 5.4; R33 10.0 |
| Series title | 5-10 s: "Inner Corner 101" lavender script, or "SAMPLE SEARCH · PART 1" | R31 5.2, R18 8.2, R16 9.07 |
| Proof of work | a "100+" sample counter over a montage of 1-3-frame clips, a flat-lay of numbered pots, a scoring spreadsheet | R30 11.17-13.83, R16 9.07-11.57, R15 26.1 |
| Failures | coral keywords ("FAILED", "TOO CHUNKY", "CAN'T DO BOTH") | R16 62.6, R30 38.7, R31 13.0 |
| Reveal | the music shifts to a bright shimmer cue, with sparkle stickers and a hero macro on sage green | R30 57.2, R15 64.6, R16 72.77 |
| Social proof | comment cards pop in and stack, models of 3 skin tones, "up close / in real life / on camera" | R31 43.03, R33 11.7, 89.5; R15 71.4 |
| CTA | median 5.3 s from the end: "pre-order OPEN NOW", "comment HIGHLIGHT", "follow" + her brand wordmark (1-1.5 s, she waves), and a next-part tease in the last 0.5 s | R18 65.4-72.38, R30 70.5-73.8, R16 81.57-85.31 |

The hook ends later than in tutorials (median 6.5 s), and no launch has a mid-roll CTA.

### Sponsored template (35-64 s)

- The hook lasts 2.5-3.3 s ("Hot take.", "Have you ever seen..."), and the product is on screen almost immediately (R04 2.5, R21 3.3-7.0).
- The demo is shown in feature-by-feature beats (R21 11.4-33.9).
- Feature labels are white pills with leader lines (R21 11.4, 32.9).
- The end is a discount code plus "link in bio" or "comment BALLET", 1.4-1.7 s before the end (R21 34.6, R04 62.1).
- Sponsored reels cut fastest of all: 40-59 cuts/min, median shot 1.1 s.

### Music-only template (8-17 s for transitions)

- "Before" clip: glasses, no makeup, flat daylight, 0 to about 4.5 s.
- In-camera occlusion transition on the beat drop: hands pushed into the lens (R01 4.5-5.37, R02 1.7-2.27, R03 1.0-1.65), a fan swipe (R09 4.3-5.07), or a claw-hand A-B-A-B (R22 3.83-4.67).
- "After": darker and warmer or cooler light, then one pose per beat at about 0.6-1.4 s (R22 4.67-12.47, R23 5.27-14.2, R10 5.63-14.97).
- The end often loops: R23's last shot reuses the 5.93 take.
- There are no SFX and usually no captions. Lyric words pop in around her head (R01 0.4-8.47).

---

## 2. Frequency table

ev/min counts every logged record over total runtime: 20.8 talking minutes (tutorial 11.5, launch 7.7,
sponsored 1.7) and 3.8 music minutes. "% used" is the share of reels with at least one record.
Durations exclude style records, meaning any record spanning more than 50 % of its reel.

| Category | Talking ev/min | % tutorials (13) | % launch (6) | % sponsored (2) | Music ev/min | % music (11) | Median duration, talking (IQR) |
|---|---|---|---|---|---|---|---|
| caption_emphasis | 13.0 (see note) | 92 | 100 | 50 | 0 | 0 | 1.05 s (0.65-1.45) |
| caption_lead | 4.75 | 92 | 83 | 100 | 0 | 0 | 1.62 s (1.13-2.36) |
| caption_other | 1.01 | 38 | 50 | 100 | 2.89 | 45 | 1.7 s (1.0-7.4) |
| text_animation | 1.77 | 69 | 100 | 100 | 1.31 | 9 | 1.4 s (1.0-2.25) |
| title_series (STEP, numbered, series) | 1.87 | 77 | 67 | 50 | 0.53 | 18 | 1.23 s (0.5-1.73) |
| face_drawing | 1.25 | 69 | 33 | 0 | 0 | 0 | 1.38 s (0.77-2.44) |
| annotation_arrow_label | 1.25 | 38 | 67 | 50 | 0.26 | 9 | 1.54 s (0.98-2.44) |
| macro_closeup | 3.31 | 92 | 100 | 100 | 0 | 0 | 2.1 s (1.15-3.12) |
| product_insert | 2.11 | 85 | 100 | 50 | 0.26 | 9 | 1.26 s (0.95-2.11) |
| photo_or_screenshot_insert | 2.01 | 92 | 83 | 50 | 3.42 | 18 | 1.58 s (0.87-2.53) |
| other_person_face | 0.82 | 31 | 33 | 50 | 0 | 0 | 0.7 s (0.35-1.49) |
| before_after | 0.77 | 46 | 67 | 50 | 1.58 | 45 | 1.33 s (1.09-2.58) |
| split_screen_or_grid | 0.38 | 54 | 17 | 0 | 0.26 | 9 | 2.35 s (1.44-3.39) |
| sticker_emoji_sparkle | 1.97 | 62 | 83 | 100 | 0 | 0 | 0.95 s (0.69-1.61) |
| cta_or_end_card | 1.39 | 69 | 100 | 100 | 0.26 | 9 | 1.53 s (1.26-2.28) |
| audio_sfx | 4.46 | 100 | 100 | 100 | 0 | 0 | 0.7 s (0.44-1.15) |
| music bed present (from audio_music and other records) | n/a | 8 (1/13) | 67 (4/6) | 0 | n/a | 100 | n/a |
| transition (non-hard-cut device) | 0.96 | 69* | 83* | 100* | 4.47 | 73 | 1.23 s |
| color_filter_or_grade | 0.19 | 0 | 50 | 50 | 2.37 | 82 | 1.3 s |
| zoom_punch | 0.14 | 8 | 17 | 50 | 0 | 0 | 0.1 s |
| zoom_ramp | 0.10 | 0 | 33 | 0 | 0 | 0 | 0.45 s |
| blur_or_mask_highlight (mosaic) | 0.14 | 8 | 33 | 0 | 0 | 0 | 1.05 s |
| speed_change_or_freeze | 0.14 | 0 | 33 | 50 | 0 | 0 | 1.3 s |
| other | 0.86 | 46 | 83 | 50 | 1.84 | 45 | 2.45 s |

Notes:
- **Captions:** the logs don't share a granularity. Some log one record per phrase (R11 has
  45), and others log a single "style for the whole reel" record (R05 has 0 emphasis
  records). The 8 reels logged per phrase give a median of **31.8 emphasis lockups per minute**,
  about one every 6-8 spoken words (R11 6.2, R24 6.8, R31 7.3,
  R33 6.1). Use that figure, not the 13.0 above.
- **Transitions (\*):** most talking-reel "transition" records are style notes reading "hard cuts
  only" (R18, R30, R31, R32, R25, R28,
  R14). Dissolves, wipes and slide transitions appear **0 times** in talking reels.
- **SFX:** 4.46/min undercounts the hits, because some records group several of them (the
  R32 1.1-58.7 record covers 17 bloops).

---

## 3. Caption system (post 2026-10-27)

### Lockup

- **The lead line** is small, white and lowercase in a rounded heavy sans.
  - Lookalikes: Nunito Black, Fredoka SemiBold.
  - Measured fill: #FDFAF8 (logs say #F8F8F8 or #FFFFFF).
  - Line extent is 0.022-0.044 W tall and 0.18-0.27 W wide for 2-3 words (R11 24.6: "changes your" is 0.27 W, R28 15.4: "this" is 0.08 W, R32 7.0: "number one" is 0.18 W).
  - It has a faint soft shadow and **no stroke**.
- **The keyword line** is large and set directly under the lead, centred, in a chunky rounded bubble display face.
  - Lookalikes: Coiny, Bagel Fat One, Chewy.
  - Caps for weight words ("TRIANGLE", "BRIGHT"), lowercase for ordinary ones ("whole look", "curve").
  - Measured cap height is about 0.065 W (R28 15.4 "TRIANGLE": 0.065 W tall, 0.41 W wide). Lines span 0.35-0.63 W (POUCH 0.47 W, "CAN'T DO BOTH" 0.60 W at R31 13.5, "FAILED" 0.54 W at R16 62.8).
  - **The keyword is about 2.5-3x the lead size.** The logs' "~5-6 % of height" estimate is too large: measured, it is about 3.7 % of height.
- **Inverted lockup:** the keyword sits above a small line for absolutes ("NEVER / go below your natural pouch", R11 18.9; "3 LIP LINERS / I'd immediately repurchase.", R32 0.0).
- **Three-line stack:** small / big / small (R18 0.0 "the most / PERFECT / white I tested"; R11 25.5 "I made a / cheat sheet / for YOUR eye shape").

### Timing and animation

- The lead appears with its own words. The keyword appears **on the spoken keyword**. Matched against
  the transcripts (80 lockups), the keyword is spoken a median **0.59 s** (IQR 0.31-0.89) after the
  lockup starts. Example: R31 9.0 shows the lead alone, and "BRIGHT" arrives at 10.0.
- In: a **~0.1 s opacity fade**. The logs report "no scale bounce seen" 33 times, and no pop or
  bounce is recorded anywhere (R28 3.0, R32 22.2, R30 0.8).
- Out: a hard cut, or a ~0.1 s fade (R29 12.4).
- Each lockup stays up about 1.0 s (median 1.05 s, IQR 0.65-1.45).

### Position

- The parsed y values split into a top band of 52 % (y < 0.30) and a chest band of 44 % (0.55-0.90).
  **Only 5 % fall in the middle**, over the face (n = 277).
- Measured lockup positions:
  - top: y 0.15-0.31 (R11 26.0, 0.18-0.31; R31 10.0, 0.15-0.23; R17 59.0, 0.18-0.22)
  - chest: y 0.63-0.85 (R11 24.6, 0.63-0.71; R28 15.4, 0.78-0.85)
- The rule: keep the lockup over clear space. Use the top band on medium talking heads (above her
  head) and the chest band on face close-ups and macros. The same caption moves when it carries across
  a cut (R18 11.47: y 0.15 to 0.70). On bright skin macros the lead and keyword turn plum
  instead of moving (R25 19.8-20.9, confirmed on the sheet).

### Colour semantics (hex values are pixel-sampled, with log values in brackets)

| Colour | Hex | Meaning | Evidence |
|---|---|---|---|
| Cream | #FBE7B4 (#FDEDBC, #FDE5B0, #FBE6B3; logs #F8E8B8, #FFEFAE) | default keyword | 146 mentions in 15 reels |
| White keyword | #FDFAF8 | neutral or command words: UP!, DEFINITELY, OFF, HOW, "ARE USUALLY..." | R11 0.0, 2.5, 22.1; R30 7.5 |
| Coral red | #FB736C, #FF7470 (logs #F87870, #F05A5A, #FC6C6C, #E8566E) | **failure or negative only**: FAILED, WORST, USE IT, TOO CHUNKY, CAN'T DO BOTH, LESS BRIGHT, WRONG, RED | R16 16.33, 62.6; R18 2.0; R30 6.0, 23.0, 38.7, 48.0; R31 13.0, 25.0; R15 19.6 |
| Mint | #A8EDE5, #B4DFE2, #AEE0E2 (logs #A8E8E8, #A4EEE4, #8EE2D6) | **engagement CTA keyword**: POUCH, PLUMP, BLUSH, FOLLOW, TELL ME YOURS, the concept word "pouch" | R11 6.0, 27.5; R24 39.1; R20 59.0; R29 56.4; R32 58.0 |
| Pastel pink | #FCC1D8, #F2AEC6 (logs #F7B8D0, #F5B3CF) | discount codes, the giant "10 YEARS", round-up product names, retailer name | R17 58.3 CODE10; R29 13.2; R32 6.4, 61.5 |
| Hot pink | #FC73AC (log #F27BB0) | round-up hook number ("3 blushes") | R20 0.0 |
| Literal colour | pink #F8C8D8, brown #A87858 | a colour word set in its own colour | R11 7.5, 14.5, 31.5 |
| Plum | #3E1F33 (log) | replaces white for both lines and drawings on bright skin macros | R25 18.8-45.13 |
| Lavender | #C1A7F6 (log #C8A8F8); #D8C8F8 pill; #C8B8F8 or #9878F8 checks | series and brand identity, "STEP n" pill, skin-tone checks | R31 5.2, 26.73; R33 40.4, 77.0 |

Only one accent colour appears per lockup. Coral never appears as decoration.

### Font changes by meaning

- **Bold italic serif** (Playfair Display Bold Italic), cream, for feelings, benefits and the name of the lead magnet. Examples:
  - "cheat sheet" (R11 25.5, measured #FBE6B3, 0.63 W)
  - "mesmerising eyes" (R18 9.6; R31 7.3, where the letters fade in out of order)
  - "looked off" (R18 28.9)
  - "brighten" and "sparkle" (R18 60.77, 62.87)
  - "productive" (R21 3.4)
  - "bitten lip look" (R32 20.2)
  - "I'd repurchase" (R20 0.0)
- **Thin calligraphic script** for "magic" words, with ✦ at both ends: "mesmerising" (R15 69.0), "sparkle" in pink (R11 34.3).
- **Shape words take their shape:**
  - "curve" on an arc (R15 49.4)
  - "line" struck through with a white line drawn left to right in 0.15 s (R11 5.5)
  - words rotated to follow the arm or compact: BUTTERY at -40° (R18 20.47), shimmer at -15° (R15 63.1), MATTE WHITE at +20° (R18 48.93)
  - an underline wiped left to right in about 0.4 s under ONE STROKE (R32 54.8)
- **Equation captions:** "+", "LIGHT", "SHADOW" and "3D" build piece by piece (R27 20.1). The lists "powder / + fine shimmer / + glitter" build line by line (R15 36.0).

### Behind-the-subject text

- "after" (small, white) over "10 YEARS" in giant pastel pink, about **0.91 W wide** (measured at R29 13.6; R28 9.1), or in white at about 0.06 W cap height (R11 10.7, R24 10.9).
- It sits at y 0.10-0.24, so the top of her head and hair cover the middle letters. It is on screen 1-1.3 s.
- Behind-the-head key words in the round-up: "rosy brown", "acne scars" (R20 15.2, 18.7). Serif titles in the older style: R05 1.8.
- Recipe (CapCut): duplicate the clip, apply Cutout / Remove background to the top copy, and put the text track between the two copies. With ffmpeg, matte the subject with any segmentation model and composite in the order background, text, subject.

### Pre-10-27 style (recognise it, don't copy it)

- One spoken word at a time, white bold geometric sans (Montserrat or Poppins Bold), about 0.045 H, hard swap per word.
- It sits at y about 0.72-0.77 or 0.22 (R05 5.83, R14 5.5, R07 0.0, R12 0.0).
- Thin white Didone italic titles go with it ("1. Haus Labs", R05 3.73), and a pink italic Didone typewriter in the sponsored reel (R04 0.1).

---

## 4. Face drawings and annotations

The logs record 26 face_drawing and 27 annotation records. Face drawings appear in 9 of 13 tutorials,
2 of 6 launches and no sponsored reels.

Shared rules:
- **Stroke** is thin: about 3 px at 1080 W (0.003 W). Circles are 5-6 px.
- **Colour** follows the caption colour on that shot: white by default, plum #3E1F33 on bright skin
  macros, cream or butter yellow (#F2DC8A, #FFF0B0, #FFF0C8, #F8E8B8) for guides and highlight zones.
  Red is only for UI and screenshots.
- **Draw-on** takes 0.2-0.5 s. It starts within about 0.1 s of the spoken target word ("curve",
  "lowest point", "triangle"), then **holds static until the cut**. Drawings are not tracked to the face.
  She locks the macro and keeps still.
- **Sync to the hand:** the drawn line ends at or just ahead of the brush or pencil tip. In
  R28 14.4-15.0 the dotted line stops at the brush tip by the nose, which I confirmed on the
  sheet. In R25 19.9-20.1 the arrow runs along where the brush goes next. Two reels put a
  label at the brush tip with no line, so the brush is the pointer (R28 26.5, R29 31.5).
- **Arrowheads** are small, open (two strokes, about 0.015 W) and appear **last**. The exception is the head-first dashed arrow below.
- **SFX** are optional: a 9 ms tick at about 12 kHz at the draw start (R32 4.42), or a
  0.6-0.8 s high swish (centroid 9-13 kHz) for long lines (R28 14.4, R32 54.77).
  Most drawings have no SFX.

| Variant | Recipe | Evidence |
|---|---|---|
| Curved arrow, tail first | Gentle C-curve 0.10-0.20 H long from beside the caption to the target, 3 px solid. Grows tail to head over 0.2-0.35 s (25 % at +0.1 s, full at +0.2-0.3 s, arrowhead on the last 1-2 frames), then holds. | R11 17.2-17.4, 39.5-39.8; R24 3.6-3.85; R32 4.45-4.8 (4.5 stub, 4.6 half, 4.7 line, 4.8 head); R25 3.2-3.4, 19.2-19.4, 29.4-29.7 (plum) |
| Straight arrow | 3 px, about 0.12-0.25 W. Grows in 0.2 s (stub, then +50 %, then full with head), or appears whole on the cut. It can persist across a cut and be re-placed on the new framing. | R25 19.9-20.1 (persists across the 20.40 cut); R18 5.2 (butter yellow, static); R17 7.9-8.4, 9.0-9.6 (sequential, one per photo) |
| Dashed curved arrow, head first | 3 px dashes. The arrowhead appears first at the start point and travels along a quadratic curve for 0.5 s while the dashes trail behind it, then holds. Use it to show a direction of travel, such as a wing. | R12 22.5-23.1 |
| Dashed straight guide | Dashes extend left to right over 0.3 s, the arrowhead is added 0.1 s later, and it is gone about 0.5 s later while the shot continues. | R12 28.1-28.9 |
| Dashed arrow, tail first | 3 px dashes along a slight upward curve, grown over 0.2 s, held about 1.2 s. | R27 18.6-20.0 |
| Dotted triangle (zone) | (1) An 8 px solid cream dot at the start corner as the brush touches it, with caption "start at the / OUTER CORNER". (2) +0.9 s: a dotted diagonal (round 3 px dots, 6 px gap) grows over 0.4-0.6 s with the brush, caption "outer corner / TO NOSE". (3) +0.3 s: the two closing edges snap in within 0.1-0.2 s, caption "this / TRIANGLE". (4) +0.6 s: translucent cream fill (#FEE1C4 or #F7EDD2, 35-45 % alpha), outline kept, caption merges to "THIS TRIANGLE". About 3.4 s in total, locked to the screen. | R28 13.55-16.9; R29 17.6-21.0 |
| Arc guide | A 4 px solid arc about 0.14 W wide floating just off the feature, revealed left to right over 0.5 s, held while she works. | R24 13.7-14.2 (cupid's bow); R11 15.7 (0.08 W curve under the word "curve", 0.2 s) |
| Ring trace | A 3 px cream-yellow (#FFF0B0) arc tracing the iris edge about 200° clockwise over 0.3 s. A label pops in 0.3 s earlier and a curved arrow follows 0.1 s after. | R17 5.0-6.0 |
| Measurement bracket | A short horizontal at the nose, then another at the lip 0.1 s later, then a vertical joining them grown over 0.2 s, tiny labels ("nose", "lip") 0.2 s after that, then an arc along the cupid's bow over 0.2 s. Stagger every element by 0.1-0.2 s. | R24 17.0-17.9 |
| Hand-drawn circle | A slightly lumpy ellipse (cream #F8E8B8 at 6 px, or pale yellow #F5F0A0 at 5 px tilted -20°) around a swatch. Drawn clockwise from 1 o'clock over 0.3 s (tick, quarter, three quarters, closed), then held. On screenshots: a red marker loop (#E0141E, tapered 6-10 px) around a UI button, drawn over 0.4 s, or a static double loop in dark red #901828 around a view count. | R30 0.6-0.9; R16 3.4-3.7 (on a freeze); R08 3.8-4.2; R33 10.0 |
| Labelled arrows on an inset | A small white or plum label first, then the arrow grows to the feature 0.2-0.3 s later. Mirrored pairs ("back" / "front") appear together. | R25 6.9-7.2, 8.6-8.8, 42.5-43.8 |
| Dotted zones on an illustration or another face | White dotted ellipse or crescent, thin dark-brown arrow, dark-brown handwriting-style label ("Under eyes", "Smile lines", "Mouth dip"). Each set pops in whole and replaces the previous one every 0.7-1.5 s. | R27 24.1-27.1, 6.2-9.6; R29 6.2-9.6 |
| Check, x and ECG marks | Lavender check drawn in 0.1 s beside a keyword (R33 40.8). Pink-red ECG line drawn left to right over 0.5 s (R33 20.2). Small red or pink x (about 0.03 W) in the corner of a wrong-example photo, appearing 0.0-0.2 s after it (R11 5.2, R24 1.7, R25 1.6). | as listed |

Build recipes:
- **CapCut:** the Draw tool can't be keyframed. Import a transparent stroke PNG and reveal it with a
  linear Mask whose position is keyframed along the path over 0.2-0.35 s. Or use an arrow or dashed
  sticker with a Wipe in-animation. Use one track per segment and stagger the start times.
- **Pillow:** sample the path as a polyline (quadratic Bézier for curves). For frame k of N, draw
  the prefix up to k/N with `ImageDraw.line(width=3)`, or dots every 9 px for dotted strokes. Add the
  arrowhead on the last 1-2 frames, then overlay the PNG sequence with ffmpeg.

---

## 5. Inserts

All inserts cut in and out hard, or pop on a word, with no slide, scale or fade. In talking reels at
least 47 % of tutorial cuts and 38 % of launch cuts open or close a logged insert (section 8).

### Macro close-ups

- 69 records, in 92 % of tutorials. Median 2.1 s (IQR 1.15-3.12), at 3.3/min.
- Locked single-eye macros (brow to cheek, the eye about 60 % of W) or nose-to-chin lip macros, intercut with the medium talking head (R11 0-60.5, R24 0-41.37, R25 18.63-45.13).
- Swatch macros on the arm or wrist (R30 0.0-30.83, R18 20.47).
- A brush-tip hero macro with very shallow depth of field (R30 68.23, R31 51.37).
- Captions move to the chest or turn plum on macros.

### Product inserts

- 45 records. Median 1.26 s.
- Held to the lens so it fills 40-70 % of the frame, 0.5-1 s, before the application cut (R03 5.0-52.3, R07 26.3).
- Palette in hand against a grey wall, 0.6-2.3 s (R31 1.9, 13.8, 26.73, 47.53).
- Background-removed **cutout PNGs that pop in one per beat** standing on the chest, 0.8 s apart, each with a bloop (R32 1.13 / 1.93 / 2.73).
- An overhead flat-lay of 100+ numbered pots with slow drift (R30 12.47, R16 10.9, R15 25.0).
- E-commerce product photos with a mosaic over the competitor's brand (R14 12.9-14.27).

### Square photo slot on the chest

- **x 0.30-0.70, y 0.60-0.87** (about 0.40 W square). Hard edges, no border, no shadow, no animation. I confirmed this on the R17 0-2.45 sheet.
- Swapped by hard cuts every 0.4-1.0 s in hooks (R17 0.0 / 0.55 / 1.5; R12 0.4 / 0.9 / 1.3).
- It persists across A-roll cuts (R25 6.2-9.37 across the 7.97 cut) and works as a canvas for labelled arrows (R24 5.0, 29.7-33.9: a white down arrow is swapped for a cream up arrow).
- Uses: R11 5.2, 22.0-23.4; R24 1.7, 7.2 (stacked before/after); R25 1.4, 14.73; R17 46.1-49.43.
- These swaps aren't scene cuts. That is why her hooks measure only a median of 1 cut in the first 3 s even though the picture changes 3-4 times.

### Other-person photos with X or check

- 17 records in 31 % of tutorials. Median 0.7 s (IQR 0.35-1.49).
- **Rapid montage:** 3 photos of about 0.3 s each, centred and large (x 0.07-0.93), with a thick red brush X (#F80808) on the forehead. They are followed by 2 good examples with a green check (#3CB878) (R07 0.6-1.6, 4.4-4.95).
- **Current style:** wrong examples go in the chest slot with a small red x (#E02020, #E85858) or pink x (#F08AA8) in the corner (R11 5.2, R24 1.7, R25 1.6, R28 0.5-2.43).
- Also: stock or AI faces annotated with dotted zones (R27 24.1), and models of 3 skin tones (R33 21.5, 16.1).

### Screenshots and comment cards

- **Her own old posts with platform UI kept**, full frame, 0.5-1.3 s (R14 5.73, R32 8.03). Four may pop in one after another with the view counts circled in red (R15 5.4-6.77, R33 10.0-11.65).
- **Comment cards:** real IG comments as white rounded cards, usernames blurred to grey bars. They pop in one at a time every 0.1-0.4 s and stack (R33 11.7-12.8 growing upward, 89.5-91.0 growing downward; R31 43.03-45.07 under a rising shimmer).
- Spreadsheets (R16 9.07, R30 24.1), a Xiaohongshu search screen (R20 35.03), app screen recordings (R08 3.7-10.4).
- A dark purple dim layer (#1C1830 at about 80 %, 0.1 s fade) behind bold question words (R33 12.8).

### Cream comparison and diagram cards

- A full-frame cream card (#FCF7EB, #FCF8F3, #FBF6F4) with a dark-brown (#593F37, #4B372E) two-tier heading at y 0.04-0.14.
- Two rounded or square photos side by side or stacked: "WITH AGE" (R17 7.73-10.47), "BROAD VS PRECISE" (R28 33.4, R29 38.67).
- Illustrated-face cards with dotted zones (R29 6.2-9.6, R27 6.2-13.8, R28 4.3-7.57), ball vs plate (R27 13.8), a chart card that builds left to right (R17 10.47).
- These cards hold 1.5-4 s, longer than other inserts (split_screen median 2.35 s).

### Lead-magnet cheat sheet

- 3 portrait PDF pages fanned at -8° / 0° / +8° over the chest (x 0.28-0.75, y 0.55-0.82).
- The first page pops in at the centre, and the fan opens 0.1 s later (R11 25.5/25.6). Alternatively the pages fade in staggered from left to right (R24 39.2).
- They hold 2.5-5.5 s under "comment KEYWORD", and come back once near the end (R28 43.0, R29 48.4).

### Before and after

- 22 records, in 46 % of tutorials. Median 1.33 s. Forms:
  - **The same framing hard-cut** from bare to finished under a "this → this" label (R24 9.7-10.65; R11 9.5 with a pencil swipe; R29 3.05 glow-up in place).
  - **Half-face labels on the cheeks**: "BEFORE" in white and "AFTER" or "BRIGHTER" in cream at y 0.54-0.62, in the last 5-8 s (R18 52.1, R28 47.63, R29 52.9).
  - **Stacked eye or lip photos** (R24 7.2, R11 34.2).
  - **One lens in** (R04 9.1).
  - **"up close / in real life / on camera"**: three contexts at about 0.8-1.2 s each (R15 71.4, R30 62.9).

---

## 6. Stickers, titles, counters, CTA

### Sparkles

- 41 records, in 62 % of tutorials. Median 0.95 s.
- **Only white four-point stars (✦)**, 0.01-0.03 W (10-30 px), plus tiny "+" dots.
- Place 2-4 of them around the face: inner eye corner about (0.13, 0.32), outer cheek about (0.85, 0.44) and the jaw.
- They twinkle by changing size or position every ~0.1 s on alternate frames, and appear 1-2 frames after the word or cut (R31 11.6).
- Use them on glam close-ups in the hook and the ending (R29 3.1, 11.67, 54.03; R28 7.57, 48.77), flanking sparkle words (R31 11.6 SPARKLE; R20 58.3), and as **one star at the inner corner the moment the brush touches it** (R28 45.53, R29 50.8).
- Pair each with a 6-10 kHz ting (section 7).
- Only the launches use pink hearts (#F898B8) or white daisies (R33 50.2, 73.1). Other one-offs: a "?" glyph (R16 0.1) and a thought bubble (R15 23.3).
- **No emoji stickers appear in her talking reels.** The pointe-shoe sticker is in the sponsored reel (R04 4.27).

### STEP titles

- **Arched STEP text** in white heavy rounded caps (about 0.04 W cap height, the same bubble family) set on an upward arc. Light grey outline or shadow.
- Centred above her head at y 0.11-0.22, with a ~0.1 s fade in.
- **On screen only 0.3-0.6 s** (R24 13.2-13.5 is 0.3 s; R11 13.4-13.9 is 0.5 s; R25 11.2-11.7 is 0.5 s), always while she holds up 1, 2 or 3 fingers.
- I confirmed "STEP TWO" with a peace sign at R11 28.5.
- A "BONUS" arch floats over the eye macro like a halo (R11 52.4).
- Variant:
  - "STEP 1" in a tilted chunky white at the top, with the step name in cream on the chest (R28 12.2; R29 16.3), 0.6-1.5 s.
  - A lavender pill (#D8C8F8, navy #281848 text) above a cream step name (R31 26.73).

### Series titles

- **"Inner Corner 101"** in a lavender (#C1A7F6) cursive brush script (Great Vibes or Allura). It runs diagonally across the top at x 0.08-0.93 (0.85 W) and is written on over 1.2 s, with twinkling stars at its corners and a stepped chime (R31 5.2-6.43, confirmed on the sheet).
- A lavender half-dome badge (#E4D8F6), "welcome to INNER CORNER 101" (R18 8.2).
- "SAMPLE SEARCH · PART 1" in small white tracked caps under a counter (R16 9.07).
- **A next-part tease in the last 0.5-0.7 s:** "part two / the shimmer", "part 3: THE BRUSH" (R16 84.6, R30 73.33).
- A whiteboard chapter card (R27 11.67).

### Numbered titles (round-ups)

- **Current:** "number one" (small white) / "HEART PERCENT" (pink chunky, 0.63 W) / product name (tiny white, added about 0.6 s later), at the top y 0.15-0.24 (R32 6.4, 28.37, 40.77).
- It can build in 3 steps, 0.5-0.7 s apart (R20 4.4/4.9/5.6).
- Each title has a chime (R05 3.76, 14.68, 26.10).
- Old style: "1. Haus Labs" in a thin white italic serif (R05 3.73).

### Counters

- **A rolling number in cream bubble type**, 0 → 100+ in about 0.5 s at 0.1 s steps (0, 18, 52, 77, 91, 100+). It sits under a small white label ("I tested over", "samples tested") and lands on "100+" and holds (R15 26.1-26.6; R30 11.17-13.83 over 1-3-frame micro-clips; R16 9.07-11.57, synced to about 12 cuts in 2.5 s).
- Numbered criteria use a tiny white numeral over a cream line, each held 0.6-1.6 s (R30 26.0-32.63). A scorecard builds row by row (R16 48.0).
- Music-only: "Fail x1 / x2" (R10 2.5, 3.4).

### CTA and end cards

- Always over her talking head or a posing clip. **No full-frame end slate in any of the 32 reels.**
- **Tutorials:**
  - "FOLLOW" (mint) / "makeup made" (small white) / "EASY" (cream) on the chest at y 0.60-0.72, last 1.5-2.0 s (R29 56.4-58.05, measured mint #A8EDE5, 0.46 W; R28 51.4).
  - Or "comment" (small white) / "PLUMP" (mint, 0.35 W) / "+ 4 lip looks + shade tips" (small) at the top, 2.3 s (R24 39.1).
  - Or "for the next lesson / FOLLOW" (R27 37.0).
- **Launches:** "pre-order / OPEN NOW" (cream), then "comment / HIGHLIGHT" (cream), then "follow" plus the her brand thin serif wordmark with a star in the O, 1-1.5 s while she waves (R15 74.33-78.18, R18 65.4-72.38, R31 54.0, R33 97.5-100).
- **Codes:**
  - "link in bio • code / CODE10" in pastel pink (R17 58.3)
  - "CODE10 / for 10% off / link in / bio" (R21 34.6)
  - "my Black Friday code / CODE15BF / 15% off..." (R32 64.4)
  - an earlier extended-caps salmon keyword with a hard shadow (R07 57.97)
- The comment keyword in the caption matches her IG caption automation: "comment POUCH", "LINER", "PLUMP", "LOWER", "LIGHT", "HIGHLIGHT".

---

## 7. Audio

| Archetype | SFX records | SFX/min | Reels with SFX in first 5 s | Music bed (full / partial / none) | Median loudness |
|---|---|---|---|---|---|
| Talking tutorial | 51 | 4.45 | 13/13 | 1 / 0 / 12 | -14.2 LUFS |
| Product launch | 31 | 4.00 | 4/6 | 4 / 0 / 2 (R33 is actually partial: unscored from 28-66 s) | -14.2 LUFS |
| Sponsored | 11 | 6.66 | 2/2 | 0 / 0 / 2 | -14.2 LUFS |
| Music-only | 0 | 0 | 0/11 | 11 / 0 / 0 | -14.1 LUFS |

### SFX palette

Measured from the logged spectrograms. Keyword classification of the 93 records: 52 chime or twinkle,
16 rising shimmer, 10 click or tick, 4 boom, 4 swish, 3 bloop, 3 bleep, 1 soft pop.

| Sound | Character | Synced to | Evidence |
|---|---|---|---|
| Opener chime | Stacked bell tones: about 0.75-1.5 kHz with partials at 3.5-7.5 kHz, or 4.5 / 6.1 / 10.8 kHz. Starts at frame 0 or on "UP!" (0.26-0.35 s) and decays in about 0.4 s. | The first word or keyword | R17 0.0, R29 0.0, R27 0.0, R12 0.05, R11 0.26, R24 0.29, R25 0.35 |
| Twinkle chime cluster | Staggered high bell tones at 4-11.5 kHz with stepped onsets, 0.4-1.0 s | Hook keywords, product titles, the CTA | R11 1.82, R07 4.46, R05 3.76, R24 39.5 |
| Sparkle ting | Short tonal lines at about 6 / 7.6 / 9-11 kHz, 0.2-0.3 s; single pings at 8.2 kHz | Each ✦ sticker | R29 3.3, 11.7, 50.8, 54.2; R17 22.6; R33 58.13 |
| Rising shimmer gliss | A ladder of partials sweeping about 4.5 → 15 kHz over 1.3-2 s | Glow-up reveals, series titles, comment-card stacks | R29 3.9-5.3, R27 3.9-5.3, R31 6.7-8.6, 41.0-44.3, R16 76.8 |
| 3-note rising twinkle | 2.6 → 3.3 → 3.9 kHz at 0.1-0.15 s steps, 0.35 s in total | Title or sticker pop | R25 4.85, R04 57.45, 62.55 |
| Bloop pop | A 700-750 Hz tone, 25 ms decay, about -37 dBFS | Every keyword or sticker reveal (round-ups) | R32 1.13 onward (17x), R14 11.34, 42.31 |
| Soft pop | 400-440 Hz, 40-55 ms, about -50 dBFS (very quiet) | Graphic appearances | R28 8.33, 13.54, 15.82, 30.22 |
| Click | 8-18 ms at 5-10 kHz | Screenshot or overlay in and out | R14 5.80, 6.58, 12.94; R28 2.43, 20.46 |
| Tick | 9 ms at about 12 kHz | Arrow draw start | R32 4.42 |
| Swish | 0.6-0.8 s broadband, centroid 9-13 kHz | Long draw-on lines and underlines | R32 54.77, R28 14.4 |
| Sub boom | Below 150 Hz, decaying over 1.1-2.8 s | One dramatic word per reel ("why?", "WORST") | R14 15.1, R18 2.0 |
| Censor bleep | A pure 1 kHz sine, 0.37-0.8 s, with speech muted underneath; "***" in the caption | A swear or a sensitive word | R30 4.6, R33 6.6, R16 35.0 (with a NO SIGNAL card) |

**SFX cluster in the hook.** All 3 of R11's SFX fall within the first 4.5 s, and R25
has none after 11.2 s. After the hook they mark only sparkles, titles and the CTA, so don't put an SFX
on every caption. The one exception is the bloop-per-keyword round-up (R32).

### Music

- **Tutorials:** voice only (12/13). The exception is R07, a soft chord bed that never drops below about -28 dBFS.
- **Launches:** a low pad or bass bed under the story (R16 from 9.1 s, R30 9.2-36.6). It **drops out for the problem beat** (R30 36.6-43.7, R15 2.65-3.3 before "except ONE"), then switches to a brighter cue at 4-12 kHz for the reveal (R30 57.2-66.0). Reactions stay unscored (R33 28-66).
- **Sponsored:** no bed.
- **Music-only:** a trending track. The transition cut lands on the drop or a bass hit (R02 2.27 on the 2.31 hit, R22 4.67, R23 5.27, R10 5.63), and then one cut per beat.

### Loudness

- All 32 reels measure -14.1 to -14.5 LUFS integrated.
- That uniformity suggests platform normalisation, so deliver at **-14 LUFS**. Her own master level can't be known from these files.

---

## 8. Pacing

| Archetype | Cuts | Median cuts/min | Median shot (IQR) | Shots < 1 s | Cuts in first 3 s (median) |
|---|---|---|---|---|---|
| Talking tutorial | 318 | 26.1 | 1.5 s (0.87-2.87) | 8-64 % (median 25 %) | 1 |
| Product launch | 264 | 34.1 | 1.37 s (0.9-2.04) | 8-46 % | 2 |
| Sponsored | 78 | 40.4 / 59.4 | 1.1 s (0.77-1.47) | 27 / 58 % | 2-3 |
| Music-only | 125 | 24-81 (2 single-take dance reels have 0) | 0.86 s (0.6-1.3) | 0-85 % | 0-7 |

Cut types:
- **Hard cuts only** in talking reels. The logs found no dissolves, whips or zoom transitions at 10 fps
  around the cuts (R18, R30, R31, R32, R14, R28,
  R25).
- **Most cuts change material.** At least 47 % of tutorial cuts (151/318) and 38 % of launch cuts open
  or close a logged insert: a macro, product shot, photo, screenshot, before/after or card. This is a
  lower bound, because the logs don't record every macro shot. The rest are mostly jump cuts on the
  talking head that remove pauses at **unchanged framing** (R05 "No zoom changes on the cuts",
  R11 24-29.5 checked on the sheet). Speech runs at about 4.2 words/s, which is fast.
- **Punch-in zooms are rare. I verified and quantified this.** There are 5 scale events in 32 reels:
  - zoom_punch: R15 21.6 and 22.0 (two +8 % steps), R20 31.5 (+8 % on "baddie look"), R21 34.5 (+8-10 % on the CTA)
  - zoom_ramp: R15 2.9 (100 → 135 % over 0.5 s on "ONE"), R33 52.1 (1.0 → 1.3 over 0.4 s on a reaction)

  That is **1 of 13 tutorials, 0.24 events/min in talking reels, against about 30 cuts/min**, which
  puts zooms under 1 % of edit events. None of them coincides with a detected scene cut, because +8 %
  doesn't trip the 0.25 threshold. The logs found them by eye, so a few more may be uncounted, but not
  many.
- **The hook is dense in overlays, not in cuts.** Tutorials median only 1 cut in the first 3 s, while
  the chest slot changes 3-4 times and the keyword lockup 3-5 times. Exceptions are R07 (4
  cuts, the older style) and R15 (5 cuts at 0.3 s each in the stash montage).
- **Speed devices are launch-only:**
  - a montage of 1-3-frame micro-clips (R30 11.17-12.47; R16 9.07, 0.2 s per shot)
  - a freeze-frame with a 35 % white wash and desaturation (R16 3.3-6.13)
  - a NO SIGNAL colour-bar glitch card (R16 35.33)
  - in-camera whips on reveals (R15 60.9, R04 0.7)
- **Music-only:** a white strobe three times at a 0.2 s period (R22 12.47) and a vertical
  whip into the last shot (R22 16.13).

---

## 9. Do / don't

### Ranked checklist: the 15 things that most make a reel look like hers

1. **Two-tier lockup on every phrase.** A small white lowercase rounded-sans lead (about 0.025 W) sits over a big cream (#FBE7B4) chunky bubble keyword (about 0.065 W cap height, 0.35-0.63 W wide), stacked and centred. That is about 32 lockups/min, one every 6-8 words.
2. **The keyword lands on the spoken word**, about 0.6 s after the lead line, with a 0.1 s fade in, no bounce, and about 1 s on screen.
3. **Captions sit above her head (y 0.15-0.27) or on her chest (y 0.63-0.85), never over the face.** Re-place them per shot.
4. **Fixed colour meanings:**
   - cream for the default keyword
   - coral #FB736C only for failure
   - mint #A8EDE5 for the comment or follow keyword
   - pastel pink #F7B8D0 for codes and "10 YEARS"
   - plum #3E1F33 on bright skin macros
   - colour words in their own colour
5. **Hard cuts only, to different material.** Cut from the medium talking head to a locked eye or lip macro, a product insert or a photo. Median shot about 1.5 s, with jump cuts at unchanged framing.
6. **Thin (3 px) hand-drawn guides that draw on in 0.2-0.5 s with the brush and the word, then hold static until the cut.** Curved arrows with the arrowhead last, dotted zones, arcs, brackets.
7. **The hook formula:** "Listen up. If [symptom]..." or "If your X looks [bad]...", with an opener chime at 0-0.35 s and a big keyword ("UP!", "FAKE?").
8. **Square chest photo slot** (x 0.30-0.70, y 0.60-0.87) showing wrong examples with a small red or pink x, hard-swapped every 0.4-1 s in the first 2.5 s.
9. **The authority beat:** "after / 10 YEARS" in giant type behind her head at about 9-13 s.
10. **Arched white STEP ONE / TWO / THREE above her head for only 0.3-0.6 s, on a finger count.** Steps are 10-15 s apart, with the first at about 13 s.
11. **Mid-roll lead magnet:** "comment KEYWORD" in mint over a fanned 3-page cheat sheet on the chest, 40-50 % through, 2.5-5.5 s.
12. **White ✦ twinkle stars with a 6-10 kHz ting** on the glam close-up flash (about 3 s) and on the ending, plus one star at the inner corner when the brush touches it.
13. **Voice only in tutorials:** no music bed, SFX clustered in the hook and on sparkles or titles, -14 LUFS.
14. **End on proof and then a CTA over the talking head**: a half-face BEFORE/AFTER on the cheeks, then "FOLLOW / makeup made EASY" or "comment KEYWORD" for the last 1.5-3 s. No slate.
15. **Meaning-driven typography:** a bold italic serif for feelings, benefits and "cheat sheet"; script for "mesmerising"; shape words set on an arc, struck through or rotated to the arm.

### Common mistakes

- **Adding punch-in zooms or Ken Burns pushes.** She has 1 in 13 tutorials, and the only ramps are in launches (R15 2.9, R33 52.1). Keep the jump-cut framing identical.
- **Transitions between talking shots.** Dissolves, slides and whips appear 0 times. Occlusion transitions belong only to music-only reveals.
- **Karaoke one-word captions or per-word colour highlighting.** That was her pre-10-27 style, and she dropped it.
- **Bouncy, scaling or typewriter caption pop-ins, thick outlines, heavy shadows.** Typewriter appears only in serif stories and sponsored openers (R33 18.5, R04 0.1).
- **Captions in the middle band over her face**, or left in place after a cut into a macro.
- **Coral for emphasis that isn't negative, or more than one accent colour per lockup.**
- **A music bed under tutorial voiceover.**
- **SFX on every caption.** She averages 4.5/min, mostly front-loaded.
- **Thick, neon or tracked drawings, or drawings that animate continuously.** Hers are 3 px, draw once and hold.
- **Emoji stickers, confetti, hearts in tutorials.** Use only white ✦.
- **A full-frame end card or logo slate.**
- **Long inserts.** Photos run 0.3-1.6 s, macros about 2 s, cards 1.5-4 s. An insert over 4 s is off-style except the cheat-sheet hold.

---

## 10. Open questions

- **Exact fonts.** Only lookalikes are known for the bubble keyword (Coiny, Bagel Fat One or Chewy), the rounded lead (Nunito Black or Fredoka), the serif (Playfair Display Bold Italic) and the script (Great Vibes or Allura). The CapCut font names weren't identified.
- **Tracking.** It is unclear whether drawings are ever tracked. The logs call them static, but because she holds the macro still, light stabilisation or tracking can't be ruled out.
- **Text behind the subject.** It is unknown whether this is CapCut's auto cutout or a manual mask. The hair edge quality wasn't checked frame by frame.
- **SFX sources.** It is unknown which library the sounds come from, or whether the "chimes" in R33 92-95 and R15 64.6-76.9 belong to the music bed. A quiet stereo bed in R18 also remains uncertain.
- **Loudness.** Every file is about -14.1 LUFS, which looks like platform normalisation rather than her master.
- **Inconsistent log granularity.** Captions and transitions are logged per occurrence in some reels and as one style record in others. Category rates for those two are therefore unreliable, and the guide uses the 8 per-phrase reels instead.
- **Logged positions are sometimes wrong.** The log puts R11 "cheat sheet" and "POUCH" at y about 0.13, but pixels place them at 0.21-0.28. The logs also overstate caption sizes ("~5-6 % height" against a measured ~3.7 %). Spot-check positions before relying on them.
- **Cut counts.** For the 10 reels without meta.json (R01, R02, R03, R04, R05, R06, R07, R09, R10, R13), I measured cuts here with scene detection. Scene detection misses insert swaps over continuous A-roll and small scale changes, so every cut count is a lower bound on edit events.
- **Lead-line timing.** The 0.59 s offset uses the log's `t_start`, which was read from frame sheets at 0.1-0.5 s resolution. It hasn't been measured frame-accurately.
- **Commercial status.** R17 (code CODE10) and the reels with hidden like counts (R08, R21, R03 all show 3) may be paid or affiliate posts. The archetype split assumes they aren't, apart from the two disclosed sponsors.
- **Templating.** It is unclear whether the "Listen up" hook and the cheat-sheet mid-roll are deliberate templates or a phase. The style has run only since late October 2026, and R27 reuses R29's hook verbatim.

## Restraint rules (from the v1 → v2 side-by-side, 2026-12-01)

v1 of IMG_4214 read as amateur next to her reels. What changed for v2 and why:

- **Line weight.** Her face drawings are hairline: round dots about 3 px across with a 6–9 px gap, and solid
  arrows about 3 px wide (R28 13.5, R29 17.6, R25 3.2). Thick dots and 6 px arrows look like
  stickers.
- **Fill.** A zone fill is barely there: pale cream or pink at about 0.2–0.26 alpha, feathered. A saturated
  translucent polygon looks like plastic film over the skin.
- **Geometry.** A clean three-point triangle (outer eye corner, plus two more), built point by point: dot, then
  lines, then fill. Not a four-point blob.
- **Comparisons are a designed card, not a split face.** Use a full-frame cream page (#FDF8F4 / #FCF7EB), a two-tier
  heading in dark brown #593F37 (small lowercase plus big bubble caps, no shadow), two rounded-corner photo panels,
  and a bold label with a small sub-label under each, all in the same brown (R28 33.4, R17 7.7). No
  coloured pills, no divider line through the face.
- **Painted makeup is multiplied onto the skin,** soft-edged, about 0.5 alpha. Flat alpha circles read as clown
  blush.
- **No decorative sparkles** unless the reel is about a sparkle or glitter result.
- **Sound effects.** About one per beat (8 in 9 s), not one per word. No shimmer or ting stacked on a ding.
- **Stop tracked drawings before the tracker drifts.** Check the last 0.3 s of every tracked effect. Cut to the
  next element rather than letting a drawing slide off its landmark.

## Reference reel: R26 (her blush placement tutorial, 44 s). The user's chosen model

Structure: split-face hook (0.5 s) → principle (light / shadow / blush) → credibility B-roll with sparkles
→ steps one to three → cheat-sheet CTA → recap → "THAT'S IT!" → follow CTA. Median shot 1.67 s, 4.1 words/s,
−14.1 LUFS.

- **Hook (0.5–2.9).** A front close-up with a thin white dashed centre line, drawn top to bottom in about 0.25 s.
  A small pink ✗ (#F38BA8) on the wrong side at 0.9 s, then a mint ✓ (#A5E8C9) on the right side at 1.5 s, both at
  outer lower cheek height. Caption "both sides / SAME BLUSH" (cream).
- **Wider / lifted (3.0–4.6).** A thin pinkish-white straight arrow pointing outward on the low blush, with a ✗.
  Then a thin cream arrow drawing up toward the temple, with a ✓. The keyword colour follows the meaning: WIDER is
  pink, LIFTED is cream.
- **Zone ovals with tiny labels (5.5–9.2).** A dotted oval on the zone: cream for light, a dotted line for shadow,
  pink for blush. A thin white leader line runs from a small lowercase label ("light", "shadow", "blush") placed
  off the face near the pen, with its arrowhead at the oval.
- **Square inset over the chest (17–22).** A white-background square, about 0.44 of frame width, centred over the
  chest. It holds a diagram (a face with a ✗ and arrows) while she keeps talking above it.
- **Step titles.** White, arched over the head ("STEP ONE"), on medium shots.
- **Close-ups.** Pen pointer plus a thin pink blend arrow toward the ear, and a dotted pink circle at the brush.
- **Keyword colours.** Cream #FFF1A8 for positive or neutral words; pink #F7C3D7 for blush words; taupe for
  SHADOW / CONTOUR. Lead lines are white. All have a soft dark shadow. Captions go at the top on medium shots and
  lower-middle on close-ups.

Applied to IMG_4214 in templates/plans/IMG_4214_fx_v3.json.

## Polish pass: v3 → v6 against R26 (independent reviewer scores 4 → 5.5 → 6 → 6.5)

What moved the score, biggest first. These belong in every edit of a handheld selfie clip:
1. **Framing.** A smoothed face-follow virtual camera (plan `camera`), 1.35× on medium beats, with the top of the
   head at y≈400 so top captions clear the hair. Use a hard-cut close-up at 1.6× for the hook (`macro`) and 1.8× for
   detail shots.
2. **Grade.** Cooler, brighter and lower in contrast (plan `grade`, about −800 K, yellows −0.3, gamma 1.08, whites
   lifted) to match her clean cool-pink skin.
3. **Background.** One constant, wide, feathered head-and-body ellipse, with the outside blurred 12, ×0.85 and
   saturation 0.75. Never gate it per beat: switching it on mid-shot "pops". If you use a beat-specific mask (`tame`),
   use it only across a hard cut.
4. **Painted blush.** Multiply onto the skin, about #E585B4 at 0.45–0.6, wide feather. Flat or orange discs look fake.
5. **Strokes.** A 5 px dashed centre line (dashes 11, gaps 7.5), ✗ #F28BA8 and ✓ #9FE3C8 placed on skin, and all
   graphics with a 25% soft shadow.
6. **Inset.** A face-masked crop on a #FBEFF2 backing, with an 8 px white border, 12 px corners, and its bottom edge
   at y ≤ 1565.
7. **Processing.** Sharpen radius 0.8 at 25%, grain 0.8%. More than that makes skin look plastic.

What was left at 6.5 was the footage, not the edit: flat warm overhead light, no key light, lighter makeup and a
busy room. Shoot facing a window or a ring light against a plain wall to close the gap.
Tools: `scripts/compare_pairs.py` (reference vs ours, side by side) and `scripts/preview_frames.py`.

## CapCut sound kit (matched 2026-12-03)

Her sounds were isolated from the stereo side channel (see `sfx/catalog.json`) and matched to CapCut-library sounds by
peak frequencies, centroid and decay, measured inside the page. Volumes are relative to the voice (her gain vs voice).
Match scores are acoustic distance; lower is closer.

| Her sound | Beat | CapCut sound | Volume |
|---|---|---|---|
| opener_ding | hook text, frame 0 | "Simple notification sound _ 01" (MATSU) | −19 dB |
| glitter_swish | cut to a frozen close-up while a guide line draws | "Magic reveal" (BCD Studio) | −9 dB |
| tok_pop | dots or oval appear | "Picking (Blowout, pop-up, adsorption) 3" (Koi) | −20 dB |
| bloop | keyword caption, inset pop | "Pop (lower) telop sound etc" (amuri), 0.18, near-identical | −22 dB |
| glitter_sparkle | arrow or line draw-on | "Sparkle,Metal,Shooting Star,Telop,Magic effect" (patoran) | −22 dB |
| bell_chime | keyword reveal or outro | "[Sound effect] Correct answer good!" (masato from VK) | −10 dB |

Rules from her reels:
- No sound on the ✗ and ✓ marks.
- No music in her tutorials.
- About 3 sounds in a 3 s hook, then roughly one every 3.5 s.

CapCut's search order changes between sessions, so search by the exact title.

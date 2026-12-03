"""Synthesise a small SFX library that imitates the sound effects in the reference reels.

Every sound is built from sines and shaped noise with numpy (no samples, no downloads).
The pitches, onsets and decays come from measurements of the reference audio
(reference/style/effects/*.json, category audio_sfx, re-measured on the side
channel of the reels, where the mono voice cancels and only added stereo SFX remain).

Output: assets/sfx/<name>.wav, 48 kHz, 16-bit PCM, mono, peak -6 dBFS, each sound
starting on its first sample (place it at the cue time, no offset) with raised-cosine
edges so there is no click at either end. Generation is deterministic: noise comes from
a numpy Generator seeded from the sound's name.

Usage:
  .venv/bin/python -I scripts/sfx_kit.py                 # write all WAVs
  .venv/bin/python -I scripts/sfx_kit.py bloop ding      # write some
  .venv/bin/python -I scripts/sfx_kit.py --compare       # also write reference vs
      synth spectrograms to renders/sfx-ref/compare_<name>.png (needs the reel mp4s)
  .venv/bin/python -I scripts/sfx_kit.py --list          # names, length, level
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import wave
import zlib
from pathlib import Path

import numpy as np

SR = 48000
PEAK_DBFS = -6.0
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "sfx"
REF_DIR = ROOT / "renders" / "sfx-ref"
VIDEOS = ROOT / "reference" / "reference creator" / "videos"


# ---------------------------------------------------------------- building blocks


def _rng(name: str) -> np.random.Generator:
    return np.random.default_rng(zlib.crc32(name.encode()))


def _time(duration: float) -> np.ndarray:
    return np.arange(int(round(duration * SR))) / SR


def _db(value: float) -> float:
    return 10 ** (value / 20)


def tone(duration, freq, onset=0.0, decay=0.2, gain_db=0.0, attack=0.002, phase=0.0):
    """One decaying sine partial. `freq` is a number or a function of time since onset;
    `decay` is the exponential time constant in seconds (amplitude falls 8.7 dB per tau)."""
    t = _time(duration)
    local = t - onset
    active = local >= 0
    local = np.where(active, local, 0.0)
    if callable(freq):
        inst = freq(local)
        phase_track = 2 * np.pi * np.cumsum(inst) / SR
    else:
        phase_track = 2 * np.pi * freq * local
    env = np.exp(-local / decay) if decay else np.ones_like(local)
    if attack > 0:
        env *= np.where(local < attack, 0.5 - 0.5 * np.cos(np.pi * local / attack), 1.0)
    return np.where(active, _db(gain_db) * env * np.sin(phase_track + phase), 0.0)


def shaped_noise(duration, rng, gain_fn, n_fft=1024):
    """Noise whose spectrum follows gain_fn(t_seconds, freqs_hz) -> linear gain array.
    Built by overlap-adding Hann-windowed frames of random-phase spectra (time-varying
    filter without scipy)."""
    hop = n_fft // 4
    n = int(round(duration * SR))
    out = np.zeros(n + n_fft)
    freqs = np.fft.rfftfreq(n_fft, 1 / SR)
    window = np.hanning(n_fft)
    for start in range(-n_fft // 2, n, hop):
        centre = (start + n_fft / 2) / SR
        mag = gain_fn(centre, freqs)
        spectrum = mag * np.exp(2j * np.pi * rng.random(len(freqs)))
        frame = np.fft.irfft(spectrum, n_fft) * window
        lo = max(start, 0)
        out[lo:start + n_fft] += frame[lo - start:]
    out = out[:n]
    return out / (np.abs(out).max() + 1e-12)


def band(freqs, low, high, slope=6.0):
    """Soft band-pass gain: 1 between low and high, falling `slope` dB per octave outside."""
    f = np.maximum(freqs, 1.0)
    below = np.where(f < low, (f / low) ** (slope / 6.02), 1.0)
    above = np.where(f > high, (high / f) ** (slope / 6.02), 1.0)
    return below * above


def envelope(duration, points):
    """Piecewise-linear amplitude envelope from (time, gain) pairs."""
    t = _time(duration)
    times, gains = zip(*points)
    return np.interp(t, times, gains)


def finish(x, fade_in=0.0015, fade_out=0.03):
    """Remove DC, raised-cosine edges, normalise to PEAK_DBFS."""
    x = x - np.mean(x)
    n_in, n_out = int(fade_in * SR), int(fade_out * SR)
    if n_in:
        x[:n_in] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(n_in) / n_in)
    if n_out:
        x[-n_out:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(n_out) / n_out)
    x[0] = 0.0
    x[-1] = 0.0
    return x * (_db(PEAK_DBFS) / (np.abs(x).max() + 1e-12))


def strike(duration, rng, onset=0.0, gain_db=-20.0, low=3000, high=14000, length=0.003):
    """Short broadband mallet transient, the thin vertical line under each bell onset."""
    t = _time(duration) - onset
    noise = shaped_noise(duration, rng, lambda _t, f: band(f, low, high, slope=12))
    return np.where(t >= 0, _db(gain_db) * noise * np.exp(-np.maximum(t, 0) / length), 0.0)


# ------------------------------------------------------------------------- sounds


def bloop(rng):
    """Keyword/sticker 'bloop'. R32: 17 of them (1.13, 1.93, 2.73 pencil pop-ins,
    5.81 FOR YOU, 10.08 LIGHTEST ... 58.7 TELL ME YOURS); R14 11.34 and 42.31.
    Measured: a sine gliding up from ~560 to ~790 Hz (peak energy ~700-740 Hz), ~12 ms rise,
    ~12 ms decay constant, gone by ~60 ms."""
    d = 0.075
    glide = lambda t: 560 + 240 * (1 - np.exp(-t / 0.014))
    x = tone(d, glide, decay=0.012, attack=0.011)
    x += tone(d, lambda t: 2 * glide(t), decay=0.008, attack=0.011, gain_db=-40)
    return finish(x, fade_out=0.012)


def tick(rng):
    """Pen 'tick' as an arrow starts drawing on the skin. R32 4.42-4.45: a ~9 ms
    ping in the side channel with lines at ~6.3 and ~12.5 kHz (fainter ~10.6 / 13.9 kHz)."""
    d = 0.03
    x = tone(d, 12450, decay=0.0035, attack=0.0006)
    x += tone(d, 6300, decay=0.0035, attack=0.0006, gain_db=-2)
    x += tone(d, 10600, decay=0.0025, attack=0.0006, gain_db=-12)
    x += tone(d, 13900, decay=0.0025, attack=0.0006, gain_db=-12)
    x += tone(d, 15000, decay=0.0025, attack=0.0006, gain_db=-10)
    x += strike(d, rng, gain_db=-16, low=5000, high=15000, length=0.0015)
    return finish(x, fade_in=0.0004, fade_out=0.008)


def pop(rng):
    """Soft low 'pop' on graphic appearances. R28 8.33 '3 STEPS', 13.54 triangle
    dot, 15.82, 30.22 'SMALL BRUSH', 40.49: 40-55 ms tonal pops at ~360-440 Hz, much
    quieter and lower than the bloop, with a faint high transient on the attack."""
    d = 0.09
    glide = lambda tt: 350 + 80 * (1 - np.exp(-tt / 0.02))
    x = tone(d, glide, decay=0.018, attack=0.006)
    x += strike(d, rng, gain_db=-18, low=2500, high=10000, length=0.002)
    return finish(x, fade_in=0.001, fade_out=0.015)


def click(rng):
    """Photo/screenshot pop-in 'click'. R14 12.94 and 13.64 (competitor photos),
    5.80 and 6.58 (screenshots); R28 overlay in-points. Measured: a 12-15 ms tap
    with ringing modes at ~0.93, 2.9, 4.9, 9.5 and 11.2 kHz, strongest ~4.9 kHz."""
    d = 0.04
    x = np.zeros(len(_time(d)))
    for freq, gain, tau in [(4900, 0, 0.005), (930, -4, 0.008), (2900, -8, 0.005), (9500, -9, 0.004),
                            (11250, -6, 0.004)]:
        x += tone(d, freq, decay=tau, attack=0.0006, gain_db=gain, phase=rng.random() * 6.28)
    x += strike(d, rng, gain_db=-14, low=2000, high=12000, length=0.001)
    return finish(x, fade_in=0.0004, fade_out=0.01)


def ding(rng):
    """Bell 'ding' on the stressed caption word in the hook. R24 0.29 and
    R11 0.26 ('UP!'), R24 7.58 / 39.5, R33 9.25 / 25.26 / 70.56.
    Measured: a ~0.1 s glitter flick (noise plus 7-9.6 kHz tones), then bell partials
    4.59, 6.12, 7.79, 10.79 and 12.2 kHz ringing ~0.35 s (about 80-90 dB/s decay)."""
    d = 0.6
    sparkle = shaped_noise(d, rng, lambda _t, f: band(f, 4000, 11000, slope=12))
    x = 0.3 * sparkle * envelope(d, [(0, 0), (0.01, 1), (0.08, 0.6), (0.11, 0)])
    for onset, freq in [(0.0, 9330), (0.015, 7090), (0.03, 8880), (0.045, 9550), (0.06, 8760)]:
        x += tone(d, freq, onset=onset, decay=0.025, attack=0.002, gain_db=-12, phase=rng.random() * 6.28)
    x += tone(d, 4585, onset=0.07, decay=0.11, attack=0.003)
    x += tone(d, 6123, onset=0.095, decay=0.095, attack=0.003, gain_db=-2)
    x += tone(d, 7792, onset=0.075, decay=0.08, attack=0.003, gain_db=-8)
    x += tone(d, 10787, onset=0.09, decay=0.07, attack=0.003, gain_db=-10)
    x += tone(d, 12230, onset=0.09, decay=0.08, attack=0.003, gain_db=-16)
    x += tone(d, 2770, onset=0.09, decay=0.05, attack=0.003, gain_db=-14)
    x += strike(d, rng, onset=0.07, gain_db=-18)
    return finish(x, fade_out=0.06)


def ding_open(rng):
    """Opening 'ding' on frame 0, under her first word. R29 0.0, R17 0.0,
    R12 0.05, R27 0.0. Measured: a G-major spread, 775 Hz, then 1158,
    979 and 1543 Hz entering within ~0.15 s, decaying by ~0.45 s, with the hook-ding
    partials (4.58 / 6.12 / 10.79 kHz) faintly on top."""
    d = 0.55
    x = tone(d, 775, onset=0.0, decay=0.12, attack=0.004)
    x += tone(d, 1158, onset=0.045, decay=0.11, attack=0.004, gain_db=-2)
    x += tone(d, 979, onset=0.1, decay=0.1, attack=0.004, gain_db=-6)
    x += tone(d, 1543, onset=0.16, decay=0.1, attack=0.004, gain_db=-5)
    x += tone(d, 4581, onset=0.15, decay=0.08, attack=0.003, gain_db=-16)
    x += tone(d, 6115, onset=0.16, decay=0.07, attack=0.003, gain_db=-17)
    x += tone(d, 10788, onset=0.27, decay=0.08, attack=0.003, gain_db=-26)
    return finish(x, fade_out=0.06)


def chime(rng):
    """Bright bell 'chime' on titles and reveal cuts. R31 3.55 ('MISSING A STEP'),
    49.75; R04 4.45 ('Ballet collection'), 55.5; R05 numbered product
    titles. Measured (R31 3.55): a 0.25 s cascade of glitter tones 5.5-14 kHz, then a
    sustained cluster at 2.35 / 2.64 / 2.79 / 3.14 kHz (D7 E7 F7 G7) with partials at 7.57,
    11.54 and 14.35 kHz, ringing ~0.7 s."""
    d = 1.15
    x = np.zeros(len(_time(d)))
    cascade = [(0.0, 2886, -8, 0.2), (0.0, 5524, -4, 0.2), (0.0, 9058, -2, 0.2), (0.06, 6165, -1, 0.1),
               (0.09, 6890, -2, 0.1), (0.12, 7293, 0, 0.1), (0.15, 8144, -3, 0.09), (0.17, 9118, -4, 0.09),
               (0.19, 9795, -4, 0.08), (0.2, 10016, -5, 0.08), (0.22, 11729, -8, 0.08), (0.24, 12229, -9, 0.08)]
    for onset, freq, gain, tau in cascade:
        x += tone(d, freq, onset=onset, decay=tau, attack=0.002, gain_db=gain - 4, phase=rng.random() * 6.28)
    # Dense glitter flecks near the top of the cascade.
    for _ in range(14):
        onset = 0.05 + 0.25 * rng.random()
        x += tone(d, 12500 + 2200 * rng.random(), onset=onset, decay=0.03, attack=0.002, gain_db=-16,
                  phase=rng.random() * 6.28)
    for freq, gain in [(1568, -20), (2350, -8), (2637, -6), (2794, -4), (3138, -3)]:
        x += tone(d, freq, onset=0.27, decay=0.34, attack=0.006, gain_db=gain - 2, phase=rng.random() * 6.28)
    for onset, freq, gain in [(0.28, 7570, -10), (0.34, 11540, -14), (0.3, 14350, -16)]:
        x += tone(d, freq, onset=onset, decay=0.25, attack=0.004, gain_db=gain, phase=rng.random() * 6.28)
    x += strike(d, rng, gain_db=-16)
    return finish(x, fade_out=0.1)


def twinkle_rise(rng):
    """Rising 'ding-ding-ding' on sticker pop-ins, titles and end cards. R04 57.45
    (Odette cutout) and 62.55 (end card), R25 4.85 ('3 steps' title). Measured:
    pure sines E7 2637, G#7 3322, A7 3520, B7 3951 Hz entering every 75 ms (reviewers
    reported the three loudest; A7 is there too), each ringing ~0.6 s with a thin mallet
    transient at each onset."""
    d = 1.0
    x = np.zeros(len(_time(d)))
    for i, (freq, gain) in enumerate([(2637, 0), (3322, -1), (3520, -1), (3951, 0)]):
        x += tone(d, freq, onset=0.075 * i, decay=0.17, attack=0.003, gain_db=gain)
        x += strike(d, rng, onset=0.075 * i, gain_db=-24, low=2000, high=14000, length=0.002)
    return finish(x, fade_out=0.1)


def ting(rng):
    """Short high 'ting' synced to sparkle/star stickers. R17 22.6 (star by the eye),
    32.4, 40.0, 58.3 (CODE10); R29 11.7, 50.8, 54.2; R16 73.7. Measured:
    5.66, 7.56, 8.48 kHz entering within ~40 ms, then 8.38 / 10.16 / 11.54 kHz ~0.18 s
    later, ringing to ~0.45 s."""
    d = 0.5
    x = np.zeros(len(_time(d)))
    for onset, freq, gain, tau in [(0.0, 5662, 0, 0.14), (0.02, 7558, -2, 0.12), (0.04, 8480, -3, 0.12),
                                   (0.0, 4100, -20, 0.06), (0.17, 8380, -5, 0.1), (0.18, 10163, -6, 0.1),
                                   (0.2, 11542, -8, 0.09)]:
        x += tone(d, freq, onset=onset, decay=tau, attack=0.0025, gain_db=gain, phase=rng.random() * 6.28)
    return finish(x, fade_out=0.06)


def shimmer(rng):
    """Rising 'magic shimmer' / glitter riser on reveals. R29 3.9 (cut to 'matte
    HIGHLIGHT', ~4.5 -> 15 kHz over ~1.3 s), R16 76.8 (5.5 -> 9.5 kHz over ~2 s),
    R27 3.9, R31 6.7. Measured (R29 3.9): two ladders of ringing partials
    stepping up every ~50 ms, ~7.8 -> 14.5 kHz and ~4.35 -> 8 kHz over ~0.9 s, scattered
    glitter flecks around them, then a tail of ~5.05 / 5.7 / 5.95 / 6.45 kHz to ~1.5 s."""
    d = 1.7
    x = np.zeros(len(_time(d)))
    for i in range(18):
        p = i / 17
        onset = 0.06 + 0.9 * p + 0.008 * rng.standard_normal()
        swell = -9 + 9 * min(1.0, p * 2)
        x += tone(d, 7800 * (14500 / 7800) ** p, onset=onset, decay=0.07, attack=0.004, gain_db=swell - 2,
                  phase=rng.random() * 6.28)
    for i in range(14):
        p = i / 13
        onset = 0.08 + 0.8 * p + 0.008 * rng.standard_normal()
        x += tone(d, 4350 * (8000 / 4350) ** p, onset=onset, decay=0.09, attack=0.004, gain_db=-4,
                  phase=rng.random() * 6.28)
    for _ in range(130):
        onset = 1.05 * rng.random()
        freq = 4500 * (15000 / 4500) ** rng.random()
        x += tone(d, freq, onset=onset, decay=0.025, attack=0.002, gain_db=-14 - 6 * rng.random(),
                  phase=rng.random() * 6.28)
    for freq, gain in [(5053, -6), (5696, -5), (5943, -7), (6453, -6), (7424, -12), (9584, -12)]:
        x += tone(d, freq, onset=1.0 + 0.04 * rng.random(), decay=0.22, attack=0.01, gain_db=gain,
                  phase=rng.random() * 6.28)
    air = shaped_noise(d, rng, lambda t, f: band(f, 6000 + 5000 * min(t / 1.0, 1), 15000, slope=18))
    x += 0.07 * air * envelope(d, [(0, 0), (0.9, 1), (1.15, 0.5), (1.7, 0)])
    return finish(x, fade_in=0.004, fade_out=0.15)


def whoosh(rng):
    """Airy 'swish/whoosh' on cuts into B-roll and under draw-on wipes. R32 54.77
    (ONE STROKE underline, ~0.8 s of grainy 2.5-15 kHz noise, centroid ~9-10 kHz),
    R21 27.5 (cut to the pencil shot, 8-16 kHz), R20 9.4. Shaped noise whose
    band glides up then settles, peaking at ~60 % of its length, with a light grainy flutter."""
    d = 0.7

    def shape(t, f):
        p = min(max(t / d, 0.0), 1.0)
        low = 2500 + 3500 * np.sin(np.pi * min(p / 0.6, 1.0) / 2)
        return band(f, low, 13000, slope=12) + 0.05 * band(f, 500, 1500, slope=12)

    x = shaped_noise(d, rng, shape)
    grain_rate = 0.018
    grains = rng.random(int(d / grain_rate) + 2) ** 2
    flutter = np.interp(_time(d), np.arange(len(grains)) * grain_rate, grains)
    x *= (0.2 + 0.8 * flutter) * envelope(d, [(0, 0), (0.2, 0.25), (0.42, 1.0), (0.5, 0.8), (0.7, 0.0)]) ** 1.5
    return finish(x, fade_in=0.01, fade_out=0.05)


def bass_hit(rng):
    """Sub 'boom' on match cuts and rhetorical cards. R02 2.31 (the hand-cover
    transition cut at 2.27 lands on it: a sine falling 114 -> ~38 Hz in ~0.3 s);
    R14 15.1 ('why?' card: ~1.1 s burst below 150 Hz); R18 2.0 'WORST'."""
    d = 0.85
    t = _time(d)
    glide = lambda tt: 36 + 80 * np.exp(-tt / 0.09)
    x = tone(d, glide, decay=0.17, attack=0.003)
    x += tone(d, lambda tt: 2 * glide(tt), decay=0.15, attack=0.003, gain_db=-14)
    x = np.tanh(1.8 * x) / np.tanh(1.8)
    rumble = shaped_noise(d, rng, lambda _t, f: band(f, 30, 90, slope=18))
    x += 0.12 * rumble * np.exp(-t / 0.25)
    knock = shaped_noise(d, rng, lambda _t, f: band(f, 150, 1200, slope=12))
    x += 0.25 * knock * np.exp(-t / 0.008)
    return finish(x, fade_in=0.001, fade_out=0.12)


def censor_bleep(rng):
    """1 kHz TV censor bleep over a muted swear/word. R16 35.0 (~0.8 s, into the
    NO SIGNAL card), R30 4.6 ('Holy f***', 0.37 s), R33 6.6 (0.53 s).
    Measured: a pure, flat 1000 Hz sine with ~10 ms edges. 0.5 s here; trim with atrim or
    make an exact length with ffmpeg's sine source (see README)."""
    d = 0.5
    x = tone(d, 1000, decay=0, attack=0.008)
    return finish(x, fade_in=0.0, fade_out=0.008)


SOUNDS = {f.__name__: f for f in (bloop, tick, pop, click, ding, ding_open, chime, twinkle_rise,
                                  ting, shimmer, whoosh, bass_hit, censor_bleep)}


# --------------------------------------------------------------------------- I/O


def write_wav(path: Path, x: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def render(name: str) -> np.ndarray:
    return SOUNDS[name](_rng(name))


# How far each SFX sits under her voice in the reels: the SFX's loudest 50 ms RMS minus
# the voice's 90th-percentile 50 ms RMS, measured on the instances in REFERENCES (side
# channel readings +3 dB for the mid share). Her SFX sit under speech; only the bass hit
# and the bleep (which replaces a muted word) come close to voice level.
UNDER_VOICE_DB = {"bloop": -22, "tick": -32, "pop": -32, "click": -25, "ding": -15, "ding_open": -20,
                  "chime": -13, "twinkle_rise": -12, "ting": -22, "shimmer": -14, "whoosh": -24,
                  "bass_hit": -6, "censor_bleep": -4}
# Voice level of a render normalised to about -14 LUFS (90th-percentile 50 ms RMS).
VOICE_RMS_DBFS = -13.0


def rms50_dbfs(x: np.ndarray) -> float:
    k = int(0.05 * SR)
    padded = np.pad(x, (0, -len(x) % k))
    return float(10 * np.log10(np.max(np.mean(padded.reshape(-1, k) ** 2, axis=1)) + 1e-15))


def suggested_gain_db(name: str, x: np.ndarray) -> float:
    """Gain to apply to the WAV so it lands UNDER_VOICE_DB under a ~-14 LUFS voice track."""
    return UNDER_VOICE_DB[name] + VOICE_RMS_DBFS - rms50_dbfs(x)


def describe(name: str, x: np.ndarray) -> str:
    peak = 20 * np.log10(np.abs(x).max())
    return (f"{name:13s} {len(x) / SR * 1000:5.0f} ms  peak {peak:5.1f} dBFS  max 50 ms RMS "
            f"{rms50_dbfs(x):5.1f} dBFS  {UNDER_VOICE_DB[name]:+4d} dB under voice -> volume="
            f"{suggested_gain_db(name, x):.0f}dB")


# ----------------------------------------------------------- reference comparison

# name -> list of (reel id, start s, duration s, channel). "side" = (L-R)/2, which cancels
# the mono voice and keeps the stereo SFX; "mid" where the SFX is mono in that reel.
REFERENCES = {
    "bloop": [("R32", 1.11, 0.12, "side"), ("R32", 10.06, 0.12, "side")],
    "tick": [("R32", 4.41, 0.06, "side")],
    "pop": [("R28", 8.28, 0.12, "side")],
    "click": [("R14", 12.955, 0.06, "side"), ("R14", 13.655, 0.06, "side")],
    "ding": [("R24", 0.27, 0.6, "mid")],
    "ding_open": [("R29", 0.05, 0.55, "side"), ("R17", 0.05, 0.55, "side")],
    "chime": [("R31", 3.57, 1.0, "side"), ("R31", 49.72, 1.0, "side")],
    "twinkle_rise": [("R04", 57.47, 0.9, "mid"), ("R25", 5.08, 0.9, "mid")],
    "ting": [("R17", 22.53, 0.5, "mid"), ("R29", 11.68, 0.5, "mid")],
    "shimmer": [("R29", 3.86, 1.7, "side")],
    "whoosh": [("R32", 54.8, 0.8, "side"), ("R21", 27.4, 0.8, "side")],
    "bass_hit": [("R02", 2.33, 0.85, "mid"), ("R14", 15.15, 0.85, "side")],
    "censor_bleep": [("R30", 4.58, 0.5, "mid")],
}

# Spectrogram frequency range per sound (Hz).
SPECTRUM_RANGE = {"bloop": (0, 3000), "pop": (0, 3000), "bass_hit": (0, 600), "censor_bleep": (0, 4000)}


def _spectrogram(wav: Path, png: Path, duration: float, fmax: int, fmin: int) -> None:
    # showspectrumpic's FFT size follows the image height (~720 samples), so resample to
    # 2 x fmax for frequency detail on the low-range sounds, except on very short clips,
    # where that window would be longer than the sound.
    view_rate = SR if duration < 0.2 else max(2 * fmax, 4000)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(wav), "-lavfi",
        f"aresample={view_rate},apad=whole_dur={duration},atrim=0:{duration},"
        f"showspectrumpic=s=480x360:legend=0:scale=log:fscale=lin:"
        f"start={fmin}:stop={fmax}:color=intensity:drange=70",
        str(png)], check=True)


def _normalise_wav(path: Path) -> None:
    """Scale a reference snippet to PEAK_DBFS so it shares the synth's colour scale."""
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    write_wav(path, x * (_db(PEAK_DBFS) / (np.abs(x).max() + 1e-12)))


def compare(names: list[str]) -> None:
    from PIL import Image, ImageDraw

    REF_DIR.mkdir(parents=True, exist_ok=True)
    for name in names:
        refs = REFERENCES.get(name, [])
        fmin, fmax = SPECTRUM_RANGE.get(name, (0, 16000))
        duration = max([r[2] for r in refs] + [0.1])
        panels = []
        synth_png = REF_DIR / f"synth_{name}.png"
        _spectrogram(OUT_DIR / f"{name}.wav", synth_png, duration, fmax, fmin)
        panels.append((f"synth {name}", synth_png))
        for reel, start, dur, channel in refs:
            video = VIDEOS / f"{reel}.mp4"
            if not video.exists():
                print(f"skip {reel}: no video", file=sys.stderr)
                continue
            pan = "0.5*c0-0.5*c1" if channel == "side" else "0.5*c0+0.5*c1"
            wav = REF_DIR / f"ref_{name}_{reel}_{start:.2f}.{channel}.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start}", "-t", f"{dur}", "-i", str(video),
                            "-af", f"pan=mono|c0={pan},aresample={SR}", "-c:a", "pcm_s16le", str(wav)], check=True)
            _normalise_wav(wav)
            png = wav.with_suffix(".png")
            _spectrogram(wav, png, duration, fmax, fmin)
            panels.append((f"ref {reel} @{start:.2f}s {channel}", png))
        images = [Image.open(p).convert("RGB") for _, p in panels]
        w, h = images[0].size
        sheet = Image.new("RGB", (w * len(images), h + 18), "white")
        draw = ImageDraw.Draw(sheet)
        for i, ((label, _), img) in enumerate(zip(panels, images)):
            sheet.paste(img, (i * w, 18))
            draw.text((i * w + 4, 3), f"{label}  {fmin}-{fmax} Hz, {duration:.2f} s", fill="black")
        out = REF_DIR / f"compare_{name}.png"
        sheet.save(out)
        print(f"wrote {out.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", help=f"subset of: {', '.join(SOUNDS)}")
    parser.add_argument("--compare", action="store_true", help="write reference vs synth spectrograms")
    parser.add_argument("--list", action="store_true", help="print names, lengths and levels only")
    args = parser.parse_args()
    names = args.names or list(SOUNDS)
    unknown = [n for n in names if n not in SOUNDS]
    if unknown:
        parser.error(f"unknown sound(s): {', '.join(unknown)}")
    for name in names:
        x = render(name)
        if not args.list:
            write_wav(OUT_DIR / f"{name}.wav", x)
        print(describe(name, x))
    if args.compare:
        compare(names)


if __name__ == "__main__":
    main()

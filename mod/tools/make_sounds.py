#!/usr/bin/env python3
"""Synthesize the Gouranga cultist mod's sound effects as OGG Vorbis files.

Creates:
  - cultist_chant.ogg : a short call-and-response style cultist chant with
                     hand cymbals and a low drum pulse (formant synthesis).
  - kartal.ogg     : a small metallic hand-cymbal clash.
  - gouranga.ogg   : bright celebratory bonus stinger.

Requires numpy and ffmpeg (libvorbis).  Outputs to mod/assets/sounds/.
"""
from __future__ import annotations

import math
import os
import subprocess
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "assets", "sounds"))
SR = 44100
RNG = np.random.default_rng(198406)


def save_ogg(name: str, mono: np.ndarray, quality: int = 5) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    peak = float(np.max(np.abs(mono))) if mono.size else 0.0
    if peak > 0.0:
        mono = mono / peak * 0.84
    # tiny edge fades to avoid clicks
    n = mono.size
    fade = min(n // 2, int(SR * 0.012))
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade)
        mono[:fade] *= ramp
        mono[-fade:] *= ramp[::-1]
    pcm = np.clip(mono * 32767.0, -32768, 32767).astype(np.int16)
    wav_path = os.path.join(tempfile.gettempdir(), name + ".wav")
    ogg_path = os.path.join(OUT_DIR, name + ".ogg")
    with wave.open(wav_path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis", "-q:a", str(quality), ogg_path],
        check=True,
    )
    os.remove(wav_path)
    print(f"wrote {ogg_path} ({os.path.getsize(ogg_path)} bytes, {mono.size / SR:.2f}s)")


def _envelope(t: np.ndarray, attack: float, decay: float) -> np.ndarray:
    return np.minimum(t / max(attack, 1e-4), 1.0) * np.exp(-t / max(decay, 1e-4))


# Formant table for vowel-ish choir synthesis.
VOWELS = {
    "a": [(730, 1.0, 90), (1090, 0.6, 110), (2440, 0.25, 150)],
    "e": [(530, 1.0, 80), (1840, 0.55, 120), (2480, 0.25, 160)],
    "i": [(300, 1.0, 60), (2200, 0.55, 130), (2900, 0.28, 180)],
    "o": [(570, 1.0, 80), (840, 0.6, 100), (2410, 0.22, 160)],
    "u": [(320, 1.0, 70), (870, 0.55, 100), (2240, 0.22, 160)],
}


def vowel_note(dur: float, f0: float, vowel: str, gain: float = 1.0, breath: float = 0.04) -> np.ndarray:
    n = max(int(dur * SR), 8)
    t = np.arange(n) / SR
    # slight pitch scoop & vibrato for a sung feel
    vib = 1.0 + 0.012 * np.sin(2.0 * np.pi * 5.2 * t) + 0.018 * np.exp(-t * 18.0)
    f = f0 * vib
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    src = np.zeros(n)
    for k in range(1, 44):
        amp = 1.0 / (k ** 1.08)
        src += amp * np.sin(k * phase)
    out = np.zeros(n)
    formants = VOWELS.get(vowel, VOWELS["a"])
    # add harmonic formant shaping by filtering the source through resonator-like
    # banks (simple biquad band-pass approximations done in the frequency domain
    # per short note is overkill; instead resynthesize weighted harmonics).
    out[:] = 0.0
    for k in range(1, 44):
        fk = f0 * k
        if fk > 4200.0:
            break
        w = 0.04
        for fc, fg, bw in formants:
            w += fg * math.exp(-0.5 * ((fk - fc) / (bw * 1.25)) ** 2)
        out += (w / (k ** 0.55)) * np.sin(k * phase)
    env = np.minimum(t / 0.035, 1.0) * np.minimum((dur - t) / 0.06, 1.0)
    env = np.clip(env, 0.0, 1.0)
    noise = RNG.standard_normal(n) * breath
    # emphasize breath noise around upper formants with a cheap high-pass
    if n > 2:
        noise = np.diff(noise, prepend=noise[0])
    return (out * env + noise * env) * gain


def place(buf: np.ndarray, at: float, sig: np.ndarray) -> None:
    i = int(at * SR)
    if i >= buf.size:
        return
    j = min(buf.size, i + sig.size)
    buf[i:j] += sig[: j - i]


def chant() -> np.ndarray:
    dur = 4.6
    out = np.zeros(int(dur * SR))
    # (start, dur, pitch, vowel, gain) form call-and-response chant syllables
    syllables = [
        (0.00, 0.22, 116.0, "a", 0.95),
        (0.24, 0.34, 123.0, "e", 1.0),
        (0.62, 0.18, 119.0, "i", 0.92),
        (0.82, 0.34, 125.0, "a", 1.0),
        (1.22, 0.20, 117.0, "a", 0.95),
        (1.44, 0.34, 124.0, "e", 1.0),
        (1.84, 0.18, 120.0, "i", 0.92),
        (2.04, 0.36, 126.0, "a", 1.0),
        (2.42, 0.17, 119.0, "i", 0.92),
        (2.61, 0.30, 124.0, "a", 0.98),
        (2.96, 0.19, 118.0, "a", 0.94),
        (3.17, 0.35, 124.0, "e", 0.98),
        (3.56, 0.18, 121.0, "i", 0.9),
        (3.76, 0.30, 125.0, "a", 0.95),
        (4.08, 0.22, 116.0, "a", 0.9),
        (4.32, 0.34, 122.0, "e", 0.95),
    ]
    for start, sdur, pitch, vowel, gain in syllables:
        # three male-ish voices slightly detuned for a group chant
        for det, dly, g in ((0.992, 0.0, 0.50), (1.0, 0.011, 0.58), (1.008, 0.024, 0.44)):
            note = vowel_note(sdur, pitch * det, vowel, gain * g)
            place(out, start + dly, note)
        # a soft consonant noise tick at the front of each syllable
        cticks = int(0.028 * SR)
        ct = np.arange(cticks) / SR
        click = RNG.standard_normal(cticks) * np.exp(-ct * 90.0) * 0.09
        click = np.diff(click, prepend=click[0])
        place(out, start, click)
    # kartal cymbal ticks and low hand-drum pulses
    beat_times = [0.0, 0.24, 0.62, 0.82, 1.22, 1.44, 1.84, 2.04, 2.42, 2.61, 2.96, 3.17, 3.56, 3.76, 4.08, 4.32]
    for bi, bt in enumerate(beat_times):
        strike = kartal_strike(0.24, accent=0.55 if bi % 2 == 0 else 0.36, pitch=1.0 + 0.02 * math.sin(bi * 1.7))
        place(out, bt, strike * 0.55)
        if bi % 2 == 0:
            # tuned-down thump like a mridanga / dholak bass
            nd = int(0.24 * SR)
            tt = np.arange(nd) / SR
            freq = 78.0 * np.exp(-tt * 7.5) + 46.0
            body = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-tt * 11.0) * 0.34
            place(out, bt, body)
    # simple light room echo to glue it together
    echo = np.zeros_like(out)
    d1 = int(0.085 * SR)
    d2 = int(0.19 * SR)
    echo[d1:] += out[:-d1] * 0.16
    echo[d2:] += out[:-d2] * 0.09
    out = out + echo
    return out


def kartal_strike(dur: float, accent: float = 0.8, pitch: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    # inharmonic small brass cymbal partials
    partials = [(1850.0, 1.0, 0.090), (2790.0, 0.72, 0.075), (3960.0, 0.58, 0.060),
                (5240.0, 0.44, 0.048), (6710.0, 0.34, 0.036), (8450.0, 0.26, 0.028),
                (10400.0, 0.18, 0.020)]
    sig = np.zeros(n)
    for f, amp, dec in partials:
        ff = f * pitch * (1.0 + 0.004 * RNG.standard_normal())
        sig += amp * np.sin(2.0 * np.pi * ff * t + RNG.uniform(0, 2 * math.pi)) * np.exp(-t / dec)
    # short noisy attack transient
    atk = RNG.standard_normal(n) * np.exp(-t / 0.006) * 0.5
    atk = np.diff(atk, prepend=atk[0])
    sig = (sig * 0.5 + atk * 0.45) * accent
    sig *= np.minimum(t / 0.0015, 1.0)
    return sig


def kartal() -> np.ndarray:
    out = np.zeros(int(0.55 * SR))
    place(out, 0.0, kartal_strike(0.45, 0.95, 1.0))
    place(out, 0.16, kartal_strike(0.38, 0.55, 1.03))
    return out


def bell(freq: float, dur: float, gain: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for ratio, amp, dec in ((1.0, 1.0, 0.55), (2.0, 0.42, 0.38), (3.01, 0.22, 0.26),
                            (4.17, 0.15, 0.18), (5.43, 0.1, 0.13)):
        sig += amp * np.sin(2.0 * np.pi * freq * ratio * t) * np.exp(-t / dec)
    sig *= np.minimum(t / 0.004, 1.0)
    return sig * gain


def gouranga() -> np.ndarray:
    dur = 2.6
    out = np.zeros(int(dur * SR))
    # bright ascending fanfare: C5 E5 G5 C6 with a final chord swell
    notes = [(0.00, 523.25), (0.13, 659.25), (0.26, 783.99), (0.39, 1046.5), (0.52, 1318.5)]
    for i, (at, f) in enumerate(notes):
        place(out, at, bell(f, 1.8, 0.42))
    # final chord with choir "ah"
    for f, g in ((261.63, 0.30), (392.0, 0.24), (523.25, 0.26), (783.99, 0.18), (1046.5, 0.14)):
        place(out, 0.46, bell(f, 2.0, g))
    choir = vowel_note(1.5, 392.0, "a", 0.22, breath=0.02)
    choir2 = vowel_note(1.5, 493.9, "a", 0.16, breath=0.02)
    place(out, 0.52, choir)
    place(out, 0.55, choir2)
    # cymbal splash + low punch
    place(out, 0.0, kartal_strike(0.9, 0.8, 0.95))
    place(out, 0.50, kartal_strike(0.8, 0.65, 1.12))
    nd = int(0.42 * SR)
    tt = np.arange(nd) / SR
    freq = 95.0 * np.exp(-tt * 8.0) + 42.0
    thump = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-tt * 7.0) * 0.45
    place(out, 0.0, thump)
    place(out, 0.50, thump * 0.55)
    echo = np.zeros_like(out)
    d1 = int(0.14 * SR)
    d2 = int(0.29 * SR)
    echo[d1:] += out[:-d1] * 0.20
    echo[d2:] += out[:-d2] * 0.11
    out = out + echo
    # fade the tail cleanly
    n = out.size
    fade = int(0.25 * SR)
    out[-fade:] *= np.linspace(1.0, 0.0, fade)
    return out


def main() -> None:
    save_ogg("cultist_chant", chant(), 5)
    save_ogg("kartal", kartal(), 5)
    save_ogg("gouranga", gouranga(), 5)


if __name__ == "__main__":
    main()

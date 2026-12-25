#!/usr/bin/env python3
"""Synthesise a bright, loud "Jingle Bells" arrangement for the Christmas video.

The melody (James Lord Pierpont, 1857) is in the public domain; this arrangement and every
sound in it are generated here from scratch: bell lead, piano chords, bass, sleigh bells and
a soft kick. Writes a 44.1 kHz stereo WAV.
"""
import sys
import wave

import numpy as np

SR = 44100
BPM = 140
BEAT = 60 / BPM
START = 0.9          # seconds of sleigh-bell intro before the melody
TAIL = 1.9           # seconds the last chord rings out

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """'E5' -> frequency in Hz."""
    return 440.0 * 2 ** ((NOTE[name[0]] + 12 * (int(name[1:]) + 1) - 69) / 12)


# chorus: bars 1-4 then 13-16 (ends on the home note), (note, beats)
MELODY = [("E5", 1), ("E5", 1), ("E5", 2),
          ("E5", 1), ("E5", 1), ("E5", 2),
          ("E5", 1), ("G5", 1), ("C5", 1.5), ("D5", .5),
          ("E5", 4),
          ("F5", 1), ("F5", 1), ("F5", 1.5), ("F5", .5),
          ("F5", 1), ("E5", 1), ("E5", 1), ("E5", .5), ("E5", .5),
          ("G5", 1), ("G5", 1), ("F5", 1), ("D5", 1),
          ("C5", 4)]
CHORDS = [  # one per bar: (bass root, bass fifth, chord notes)
    ("C3", "G2", ["C4", "E4", "G4"]), ("C3", "G2", ["C4", "E4", "G4"]),
    ("C3", "G2", ["C4", "E4", "G4"]), ("C3", "G2", ["C4", "E4", "G4"]),
    ("F2", "C3", ["F4", "A4", "C5"]), ("C3", "G2", ["C4", "E4", "G4"]),
    ("G2", "D3", ["G4", "B4", "D5", "F4"]), ("C3", "G2", ["C4", "E4", "G4", "C5"]),
]
BARS = len(CHORDS)
LENGTH = START + BARS * 4 * BEAT + TAIL


def env(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1, t / attack) * np.exp(-t / decay)


def add(buf, start, sig, gain=1.0, pan=0.0):
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if j <= i:
        return
    left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:j, 0] += sig[:j - i] * gain * left
    buf[i:j, 1] += sig[:j - i] * gain * right


def bell(f, dur):
    n = int((dur + 1.4) * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for ratio, amp, dec in [(1, 1, 1.1), (2, .45, .55), (3, .2, .35), (4.2, .18, .25), (5.4, .08, .15)]:
        s += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t / dec)
    return s * np.minimum(1, t / .002)


def piano(f, dur):
    n = int((dur + .6) * SR)
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * k * t * (1 + .0006 * k)) / k ** 1.2 for k in range(1, 7))
    return s * env(n, .004, .35)


def bass(f, dur):
    n = int((dur + .2) * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .1 * np.sin(6 * np.pi * f * t)
    return s * env(n, .005, .45)


def kick():
    n = int(.22 * SR)
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t / .03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .001, .09)


def sleigh_noise(n, rng):
    """Bright metallic noise: band-limited to about 5-13 kHz."""
    spec = np.fft.rfft(rng.standard_normal(n))
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec *= np.exp(-((freqs - 8500) / 3200) ** 2)
    s = np.fft.irfft(spec, n)
    return s / np.abs(s).max()


def make(path):
    n = int(LENGTH * SR)
    buf = np.zeros((n, 2))
    rng = np.random.default_rng(1225)
    noise = sleigh_noise(n, rng)

    # melody: bell lead with a quieter octave-up sparkle
    t = START
    for name, beats in MELODY:
        f = hz(name)
        add(buf, t, bell(f, beats * BEAT), .55, pan=-.1)
        add(buf, t, bell(2 * f, beats * BEAT), .12, pan=.3)
        add(buf, t, piano(f, beats * BEAT), .18)
        t += beats * BEAT

    # accompaniment: oom-pah bass on 1 and 3, piano chord stabs on 2 and 4, kick on 1 and 3
    for bar, (root, fifth, chord) in enumerate(CHORDS):
        b0 = START + bar * 4 * BEAT
        last = bar == BARS - 1
        add(buf, b0, bass(hz(root), BEAT * (4 if last else 1.5)), .5)
        add(buf, b0, kick(), .55)
        if not last:
            add(buf, b0 + 2 * BEAT, bass(hz(fifth), BEAT * 1.5), .45)
            add(buf, b0 + 2 * BEAT, kick(), .45)
            for beat in (1, 3):
                for k, c in enumerate(chord):
                    add(buf, b0 + beat * BEAT, piano(hz(c), BEAT * .8), .13, pan=-.4 + .25 * k)
        else:
            for k, c in enumerate(chord):
                add(buf, b0, piano(hz(c), TAIL + 4 * BEAT), .16, pan=-.4 + .25 * k)
                add(buf, b0 + .03 * k, bell(hz(c) * 2, TAIL + 4 * BEAT), .1, pan=.4 - .25 * k)

    # sleigh bells: intro shakes, then every eighth note, accented on the beat, then a final shake
    shake_len = int(.07 * SR)
    shake = env(shake_len, .002, .025)
    times = [i * BEAT / 2 for i in range(int(START / (BEAT / 2)))]
    times += [START + i * BEAT / 2 for i in range(BARS * 8 - 8)]
    for k, s0 in enumerate(times):
        i = int(s0 * SR)
        g = .5 if k % 2 == 0 else .3
        buf[i:i + shake_len, 0] += noise[i:i + shake_len] * shake * g
        buf[i:i + shake_len, 1] += noise[i:i + shake_len] * shake * g * .8
    end = START + (BARS - 1) * 4 * BEAT
    i, m = int(end * SR), int(1.6 * SR)
    roll = (.5 + .5 * np.sin(2 * np.pi * 16 * np.arange(m) / SR)) * np.exp(-np.arange(m) / SR / .5) * .35
    buf[i:i + m] += (noise[i:i + m] * roll)[:, None]

    # gentle fade at the very end, soft clip, normalise
    fade = int(.4 * SR)
    buf[-fade:] *= np.linspace(1, 0, fade)[:, None]
    buf = np.tanh(buf * 1.3)
    buf /= np.abs(buf).max() / .97
    pcm = (buf * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return LENGTH


if __name__ == "__main__":
    print(f"{make(sys.argv[1] if len(sys.argv) > 1 else 'jingle.wav'):.2f} s")

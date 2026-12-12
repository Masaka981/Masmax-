"""Synthesised soundtrack for the MASMAX CNC animation (no samples, no downloads: everything is generated here).

  music     : 100 bpm electronic bed (pads, bass, kick, hats) in A minor, Am-F-C-G, quieter under the machine sounds
  machine   : stepper-motor whine whose pitch follows the real axis speed of every frame,
              spindle run-up / whine / run-down and cutting noise while the tool is in the sheet,
              a metal 'clunk' each time a sub-assembly lands during the assembly
  brand     : whoosh + hit on the MASMAX intro and outro cards
The result is loudness-normalised by ffmpeg (loudnorm, -14 LUFS, true peak -1 dBTP: the usual level for online video)."""
import math, subprocess, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(7)

def _env(n, a, r):
    """Attack/release envelope of n samples (a, r in samples)."""
    e = np.ones(n)
    a = max(1, min(a, n)); r = max(1, min(r, n - a))
    e[:a] = np.linspace(0, 1, a); e[n - r:] = np.linspace(1, 0, r)
    return e

def _lowpass(x, fc):
    """One-pole low-pass, fc may be a scalar or an array (Hz)."""
    from scipy.signal import lfilter
    if np.isscalar(fc):
        k = 1 - math.exp(-2 * math.pi * fc / SR)
        return lfilter([k], [1, k - 1], x)
    k = 1 - np.exp(-2 * np.pi * np.asarray(fc) / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s += k[i] * (x[i] - s); y[i] = s
    return y

def _bandpass(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)

def _saw(f, n, ph=0.0):
    p = (ph + np.cumsum(np.full(n, f / SR))) % 1.0
    return 2 * p - 1

def _midi(m): return 440.0 * 2 ** ((m - 69) / 12)

def music(dur):
    """100 bpm, A minor: Am - F - C - G, 1 bar each."""
    n = int(dur * SR); out = np.zeros(n)
    beat = 60 / 100; bar = 4 * beat
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]          # Am, F, C, G
    roots = [45, 41, 48, 43]
    nb = int(math.ceil(dur / bar))
    for b in range(nb):
        t0 = int(b * bar * SR); L = min(int(bar * SR), n - t0)
        if L <= 0: break
        ch = chords[b % 4]
        pad = sum(_saw(_midi(m) * d, L, rng.random()) for m in ch for d in (0.997, 1.003)) / 6
        pad = _lowpass(pad, 1400) * _env(L, int(0.25 * SR), int(0.35 * SR))
        out[t0:t0 + L] += 0.16 * pad
        for k in range(8):                                                        # 8th-note bass
            s0 = t0 + int(k * beat / 2 * SR); Lb = int(beat / 2 * SR * 0.9)
            if s0 + Lb > n: break
            f = _midi(roots[b % 4] - 12 + (12 if k % 4 == 3 else 0))
            tb = np.arange(Lb) / SR
            x = np.sin(2 * np.pi * f * tb) + 0.35 * np.sin(4 * np.pi * f * tb)
            out[s0:s0 + Lb] += 0.20 * x * np.exp(-tb * 5)
        for k in range(4):                                                        # kick on every beat
            s0 = t0 + int(k * beat * SR); Lk = int(0.28 * SR)
            if s0 + Lk > n: break
            tk = np.arange(Lk) / SR
            f = 45 + 110 * np.exp(-tk * 30)
            out[s0:s0 + Lk] += 0.45 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tk * 9)
        for k in range(8):                                                        # off-beat hats
            if k % 2 == 0: continue
            s0 = t0 + int(k * beat / 2 * SR); Lh = int(0.06 * SR)
            if s0 + Lh > n: break
            h = _bandpass(rng.standard_normal(Lh), 6000, 14000) * np.exp(-np.arange(Lh) / SR * 60)
            out[s0:s0 + Lh] += 0.10 * h
    return out

def clunk(n_total, t, gain=1.0):
    """Metal parts landing: low thud + short ringing."""
    x = np.zeros(n_total); s0 = int(t * SR); L = int(0.6 * SR)
    if s0 >= n_total: return x
    L = min(L, n_total - s0); tt = np.arange(L) / SR
    thud = np.sin(2 * np.pi * (70 + 60 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 12)
    ring = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((523, 9), (1187, 14), (2210, 20))) / 3
    noise = _bandpass(rng.standard_normal(L), 400, 5000) * np.exp(-tt * 40)
    x[s0:s0 + L] = gain * (0.9 * thud + 0.35 * ring + 0.5 * noise)
    return x

def whoosh_hit(n_total, t_hit, gain=1.0):
    """Rising filtered-noise whoosh ending in a deep hit at t_hit."""
    x = np.zeros(n_total)
    Lw = int(1.2 * SR); s0 = max(0, int(t_hit * SR) - Lw); Lw = int(t_hit * SR) - s0
    if Lw > 0:
        w = rng.standard_normal(Lw); fc = np.linspace(300, 6000, Lw)
        x[s0:s0 + Lw] += 0.5 * _lowpass(w, fc) * np.linspace(0, 1, Lw) ** 2
    s1 = int(t_hit * SR); L = min(int(1.6 * SR), n_total - s1)
    if L > 0:
        tt = np.arange(L) / SR
        hit = np.sin(2 * np.pi * (40 + 80 * np.exp(-tt * 18)) * tt) * np.exp(-tt * 3.5)
        sh = _bandpass(rng.standard_normal(L), 2000, 12000) * np.exp(-tt * 6)
        x[s1:s1 + L] += hit + 0.25 * sh
    return gain * x

def machine(v_frames, spindle_frames, cutting_frames, fps, offset, n_total):
    """Stepper whine from the axis speed (mm/s, per frame), spindle whine and cutting noise."""
    n = int(len(v_frames) / fps * SR); s0 = int(offset * SR)
    tf = np.arange(len(v_frames)) / fps; ts = np.arange(n) / SR
    v = np.interp(ts, tf, v_frames); sp = np.interp(ts, tf, spindle_frames); cu = np.interp(ts, tf, cutting_frames)
    # steppers: pitch rises with speed (~ step rate), amplitude follows speed
    f = 180 + 0.9 * v
    ph = 2 * np.pi * np.cumsum(f) / SR
    amp = np.clip(v / 120.0, 0, 1) ** 0.7
    st = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph) + 0.15 * np.sign(np.sin(ph * 0.5)))
    st = st * amp * 0.22 + _bandpass(rng.standard_normal(n), 800, 4000) * amp * 0.03
    # spindle: 24 000 rpm = 400 Hz fundamental, ramps with sp (0..1)
    spr = _lowpass(sp, 0.6)                                    # slow run-up / run-down
    phs = 2 * np.pi * np.cumsum(60 + 340 * spr) / SR
    spin = (np.sin(phs) + 0.4 * np.sin(2 * phs) + 0.25 * np.sin(3.01 * phs)) * spr * 0.18
    spin += _bandpass(rng.standard_normal(n), 1500, 7000) * spr * 0.05
    # cutting: grainy band noise while the tool is in the sheet
    cut = _bandpass(rng.standard_normal(n), 900, 5000) * _lowpass(cu, 8) * 0.22
    cut *= 1 + 0.4 * np.sin(2 * np.pi * 400 * ts)              # tooth-pass modulation
    x = np.zeros(n_total); L = min(n, n_total - s0); x[s0:s0 + L] = (st + spin + cut)[:L]
    return x

def write_wav(fn, x):
    x = x / max(1e-9, np.max(np.abs(x))) * 0.9
    st = np.stack([x, x], 1)
    with wave.open(fn, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())

def build(fn_wav, dur, t_intro, t_outro_start, v_frames, spindle_frames, cutting_frames, fps, clunk_times):
    n = int(dur * SR)
    mus = music(dur)
    # music: full during intro and outro, ducked under the machine, fade in and fade out
    duck = np.ones(n); ts = np.arange(n) / SR
    duck = np.where((ts > t_intro) & (ts < t_outro_start), 0.7, 1.0)
    duck = _lowpass(duck, 2.0)
    fade = np.clip(ts / 0.6, 0, 1) * np.clip((dur - ts) / 1.5, 0, 1)
    mix = mus * duck * fade
    mix += 0.45 * machine(v_frames, spindle_frames, cutting_frames, fps, t_intro, n)
    for t in clunk_times: mix += 0.7 * clunk(n, t)
    mix += 0.8 * whoosh_hit(n, 0.35) + 0.8 * whoosh_hit(n, t_outro_start + 0.35)
    write_wav(fn_wav, mix)

def mux(video_in, wav, video_out):
    """Loudness-normalise the soundtrack and put it on the video (video stream copied, not re-encoded)."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_in, "-i", wav, "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", video_out], check=True)

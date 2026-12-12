"""Post-production: captions, title and end card, generated soundtrack, final MP4.

Run with any Python 3 that has Pillow and numpy, plus ffmpeg on PATH:

    python3 post.py                       # all frames -> ../renders/KP_MOTORS_documentary_1080p.mp4
    python3 post.py --last 1200 --out x.mp4   # partial preview

Each rendered 1280x720 frame (renders/frames/fNNNNN.jpg) is upscaled to 1920x1080 (Lanczos),
captions are composited with soft fades, and the frames are piped to ffmpeg (H.264, 30 fps,
yuv420p, +faststart) together with a soundtrack synthesised here (ambient pad + factory bed
+ weld crackle during the welding shots).
"""
import os, sys, argparse, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, "renders", "frames")
W, H, FPS, LAST = 1920, 1080, 30, 5280
FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
ORANGE = (240, 128, 32, 255)
WHITE = (255, 255, 255, 255)


def font(p, s):
    return ImageFont.truetype(p, s)


def shadowed(layer, draw_fn):
    """Draw text twice: blurred dark shadow, then the text itself."""
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sh), (0, 0, 0, 200))
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    layer.alpha_composite(sh)
    draw_fn(ImageDraw.Draw(layer), None)


def lower_third(num, title, sub):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, y = 110, 850
    # translucent band
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle((0, y - 30, 1100, y + 135), fill=(0, 0, 0, 120))
    band = band.filter(ImageFilter.GaussianBlur(25))
    im.alpha_composite(band)
    d.rectangle((x, y, x + 10, y + 105), fill=ORANGE)
    d.text((x + 34, y - 4), f"STAGE {num}", font=font(FONT_B, 30), fill=ORANGE)
    d.text((x + 34, y + 30), title, font=font(FONT_B, 54), fill=WHITE)
    if sub:
        d.text((x + 36, y + 92), sub, font=font(FONT_R, 28), fill=(230, 230, 230, 255))
    return im


def centered(lines, y0, shadow=True):
    """lines: [(text, font, fill, gap_after)]"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def draw(d, col):
        y = y0
        for t, f, fill, gap in lines:
            w = d.textlength(t, font=f)
            d.text(((W - w) / 2, y), t, font=f, fill=col or fill)
            y += f.size + gap
    if shadow:
        shadowed(im, draw)
    else:
        draw(ImageDraw.Draw(im), None)
    return im


def build_overlays():
    """Return [(first_frame, last_frame, RGBA image)]."""
    O = []
    title = centered([
        ("KP MOTORS INDUSTRY", font(FONT_B, 104), WHITE, 18),
        ("Vehicle manufacturing in the United Republic of Tanzania", font(FONT_R, 40), WHITE, 0),
    ], 400)
    O.append((40, 300, title))
    motto = centered([("Built in Tanzania, by Tanzanians.", font(FONT_B, 62), WHITE, 0)], 880)
    O.append((1110, 1380, motto))
    stages = [
        (1681, "1", "Raw Materials", "Steel sheet and tube arrive from local suppliers"),
        (1921, "2", "CNC Machining", "Laser cutting, press-brake forming, machining"),
        (2401, "3", "Body Fabrication", "Chassis frame welded on a precision jig"),
        (2701, "4", "Robotic Welding", "A two-robot cell with human supervision"),
        (3121, "5", "Mechanical Assembly", "Electric motor, battery pack and suspension"),
        (3541, "6", "Paint Shop", "Primer, sand-colour topcoat and bake"),
        (3901, "7", "Final Assembly", "Cab, wheels and cargo box"),
        (4381, "8", "Quality Control", "Alignment, fit-and-finish and sign-off"),
        (4741, "9", "The Final Vehicle", "KP MOTORS box van, ready for the road"),
    ]
    for f0, n, t, s in stages:
        O.append((f0 + 12, f0 + 12 + 125, lower_third(n, t, s)))
    end = centered([
        ("KP MOTORS", font(FONT_B, 64), WHITE, 16),
        ("Transforming Local Industry Through Engineering,", font(FONT_R, 38), WHITE, 8),
        ("Manufacturing and Automation.", font(FONT_R, 38), WHITE, 0),
    ], 840)
    O.append((5175, LAST, end))
    return O


def alpha_at(f, f0, f1, fade=12):
    if f < f0 or f > f1:
        return 0.0
    return max(0.0, min(1.0, (f - f0) / fade, (f1 - f) / fade if f1 < LAST else 1.0))


# ------------------------------------------------------------------ audio

def soundtrack(path, n_frames, sr=48000):
    rng = np.random.default_rng(7)
    n = int(n_frames / FPS * sr)
    t = np.arange(n) / sr
    out = np.zeros((n, 2), np.float32)

    # ambient pad: slow chord progression (Am - F - C - G), soft detuned sines
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63],
              [196.0, 261.63, 329.63], [196.0, 246.94, 293.66]]
    seg = 8.0
    for i in range(int(np.ceil(n / sr / seg)) + 1):
        a, b = int(i * seg * sr), min(n, int((i + 1) * seg * sr + sr))
        if a >= n:
            break
        tt = t[a:b] - i * seg
        env = np.clip(tt / 2.5, 0, 1) * np.clip((seg + 1 - tt) / 2.5, 0, 1)
        for k, fr in enumerate(chords[i % 4]):
            for det, pan in ((0.998, 0.3), (1.002, 0.7)):
                s = np.sin(2 * np.pi * fr * det * tt + k) * env * 0.035
                s += np.sin(2 * np.pi * fr * det * 0.5 * tt) * env * 0.02
                out[a:b, 0] += s * (1 - pan)
                out[a:b, 1] += s * pan

    # factory bed from S05 onwards: filtered noise + 100 Hz hum, rising in level
    def lowpass(x, k):
        return np.convolve(x, np.ones(k) / k, mode="same")
    bed = lowpass(rng.standard_normal(n), 60) * 0.25 + np.sin(2 * np.pi * 100 * t) * 0.012
    lvl = np.interp(t * FPS, [1, 1300, 1700, 5100, 5170], [0.0, 0.0, 1.0, 1.0, 0.0])
    out[:, 0] += bed * lvl
    out[:, 1] += np.roll(bed, 997) * lvl

    # weld / laser crackle during the spark shots
    def crackle(f0, f1, gain):
        a, b = int(f0 / FPS * sr), min(n, int(f1 / FPS * sr))
        if a >= n:
            return
        m = b - a
        pops = (rng.random(m) < 0.004).astype(np.float32) * rng.standard_normal(m)
        hiss = rng.standard_normal(m) * 0.15 * (rng.random(m // 2400 + 1).repeat(2400)[:m] > 0.4)
        x = np.convolve(pops, np.exp(-np.arange(120) / 18.0), mode="same") + hiss
        x -= lowpass(x, 8)  # high-pass
        env = np.clip(np.minimum(np.arange(m), m - np.arange(m)) / (0.3 * sr), 0, 1)
        out[a:b, 0] += x * env * gain
        out[a:b, 1] += x * env * gain * 0.85
    crackle(1921, 2080, 0.10)   # laser
    crackle(2420, 2700, 0.14)   # manual weld
    crackle(2701, 3000, 0.16)   # robot cell

    # master fades
    g = np.interp(t * FPS, [1, 45, n_frames - 60, n_frames], [0, 1, 1, 0])
    out *= g[:, None]
    out /= max(1e-6, np.abs(out).max()) / 0.95
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())


# ------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--last", type=int, default=LAST)
    ap.add_argument("--out", default=os.path.join(ROOT, "renders", "KP_MOTORS_documentary_1080p.mp4"))
    ap.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()

    frames = list(range(a.first, a.last + 1))
    missing = [f for f in frames if not os.path.exists(os.path.join(FRAMES, f"f{f:05d}.jpg"))]
    if missing:
        sys.exit(f"{len(missing)} frames missing, first {missing[0]}")
    overlays = build_overlays()
    wav = os.path.splitext(a.out)[0] + ".wav"
    soundtrack(wav, LAST)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-ss", f"{(a.first - 1) / FPS:.4f}", "-i", wav,
           "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-shortest",
           "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames:
        im = Image.open(os.path.join(FRAMES, f"f{f:05d}.jpg")).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        im = im.convert("RGBA")
        for f0, f1, ov in overlays:
            al = alpha_at(f, f0, f1)
            if al > 0:
                if al < 1:
                    ov = ov.copy()
                    ov.putalpha(ov.getchannel("A").point(lambda v: int(v * al)))
                im.alpha_composite(ov)
        # fade from/to black at the very start and end
        k = min(1.0, (f - 1) / 30, (LAST - f) / 30)
        if k < 1:
            im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, max(0.0, k))
        p.stdin.write(im.convert("RGB").tobytes())
        if f % 300 == 0:
            print("encoded", f, flush=True)
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed")
    os.remove(wav)
    print("wrote", a.out)


if __name__ == "__main__":
    main()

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
W, H, FPS = 1920, 1080, 30
# The edit: main timeline frames plus the inserted shots (rendered separately with render.py --camera).
EDIT = [("frames", 1, 2400),        # S01-S07c
        ("ins_saw", 3121, 3480),    # S07d/e automatic tube saw (wide, close-up)
        ("frames", 2401, 4740),     # S08-S13c
        ("ins_qc", 3121, 3540),     # S13d cab interior + S13e X-ray
        ("frames", 4741, 5280)]     # S14 reveal + end card
SEGS = []
_o = 1
for _d, _a, _b in EDIT:
    SEGS.append((_d, _a, _b, _o))
    _o += _b - _a + 1
LAST = _o - 1                       # length of the finished film in frames


def m(f, folder="frames"):
    """Frame number in a source folder -> frame number in the finished film."""
    for d, a, b, o in SEGS:
        if d == folder and a <= f <= b:
            return o + f - a
    raise ValueError(f"frame {f} of {folder} is not in the edit")


def source(of):
    """Film frame -> (folder, source frame)."""
    for d, a, b, o in SEGS:
        if o <= of <= o + b - a:
            return d, a + of - o
    raise ValueError(of)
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


def lower_third(num, title, sub, label=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, y = 110, 850
    # translucent band
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle((0, y - 30, 1100, y + 135), fill=(0, 0, 0, 120))
    band = band.filter(ImageFilter.GaussianBlur(25))
    im.alpha_composite(band)
    d.rectangle((x, y, x + 10, y + 105), fill=ORANGE)
    d.text((x + 34, y - 4), label or f"STAGE {num}", font=font(FONT_B, 30), fill=ORANGE)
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
    O.append((m(40), m(300), title))
    motto = centered([("Built in Tanzania, by Tanzanians.", font(FONT_B, 62), WHITE, 0)], 880)
    O.append((m(1110), m(1380), motto))
    stages = [
        (1681, "1", "Raw Materials", "Steel sheet and tube arrive from local suppliers"),
        (1921, "2", "CNC Machining", "Laser cutting, press-brake forming, machining, tube cutting"),
        (2401, "3", "Body Fabrication", "Chassis frame welded on a precision jig"),
        (2701, "4", "Robotic Welding", "A two-robot cell with human supervision"),
        (3121, "5", "Mechanical Assembly", "Electric motor, battery pack and suspension"),
        (3541, "6", "Paint Shop", "Primer, sand-colour topcoat and bake"),
        (3901, "7", "Final Assembly", "Cab, wheels and cargo box"),
        (4381, "8", "Quality Control", "Alignment, fit-and-finish and sign-off"),
        (4741, "9", "The Final Vehicle", "KP MOTORS box van, ready for the road"),
    ]
    for f0, n, t, s in stages:
        O.append((m(f0 + 12), m(f0 + 12 + 125), lower_third(n, t, s)))
    # inserted shots
    O.append((m(3121 + 12, "ins_saw"), m(3121 + 137, "ins_saw"),
              lower_third("2", "Automatic Tube Cutting", "A CNC band saw cuts six chassis tubes to length in one pass", label="STAGE 2 \u00b7 CHASSIS TUBES")))
    O.append((m(3121 + 12, "ins_qc"), m(3121 + 137, "ins_qc"),
              lower_third("8", "Interior & Systems Check", "Cab, controls, steering and on-board diagnostics", label="STAGE 8 \u00b7 QUALITY CONTROL")))
    O.append((m(3301 + 8, "ins_qc"), m(3301 + 92, "ins_qc"),
              lower_third("8", "Internal Design", "X-ray view of the structure, drivetrain and cab", label="STAGE 8 \u00b7 QUALITY CONTROL")))
    end = centered([
        ("KP MOTORS", font(FONT_B, 64), WHITE, 16),
        ("Transforming Local Industry Through Engineering,", font(FONT_R, 38), WHITE, 8),
        ("Manufacturing and Automation.", font(FONT_R, 38), WHITE, 0),
    ], 840)
    O.append((m(5175), LAST, end))
    return O


# X-ray callouts: anchor points projected through CAM_QC_xray at build time (blender/xray_callouts.json)
CALLOUTS = [  # label, label offset from the anchor (px), first source frame
    ("Driver cab and controls", (-40, -260), 3396),
    ("Ladder-frame chassis", (40, 250), 3408),
    ("Battery pack", (-120, 230), 3420),
    ("Motor inverter", (-330, -120), 3432),
    ("Electric drive motor", (-300, 170), 3444),
    ("Front suspension", (210, 130), 3456),
]


def draw_callouts(im, src_f, data):
    pts = data.get(str(src_f))
    if not pts:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font(FONT_B, 30)
    for name, (dx, dy), f0 in CALLOUTS:
        a = max(0.0, min(1.0, (src_f - f0) / 10.0))
        if a <= 0 or name not in pts:
            continue
        x, y = pts[name][0] * W, (1 - pts[name][1]) * H
        lx, ly = x + dx, y + dy
        al = int(255 * a)
        tw = d.textlength(name, font=f)
        bx0 = lx - tw / 2 - 16
        d.line((x, y, lx, ly), fill=(255, 255, 255, int(220 * a)), width=3)
        d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(255, 255, 255, al), width=3)
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(240, 128, 32, al))
        d.rounded_rectangle((bx0, ly - 24, bx0 + tw + 32, ly + 26), 10, fill=(10, 22, 40, int(200 * a)), outline=(240, 128, 32, al), width=2)
        d.text((bx0 + 16, ly - 18), name, font=f, fill=(255, 255, 255, al))
    im.alpha_composite(lay)


def alpha_at(f, f0, f1, fade=12):
    if f < f0 or f > f1:
        return 0.0
    return max(0.0, min(1.0, (f - f0) / fade, (f1 - f) / fade if f1 < LAST else 1.0))


# Narration (spoken by make_narration.py into renders/narration/, then mixed here with the music ducked).
# (source folder, source frame where the line starts, text as shown/spoken)
NARRATION = [
    ("frames", 45, "Welcome to KP Motors Industry. Vehicle manufacturing in the United Republic of Tanzania."),
    ("frames", 330, "On the edge of the city, a modern plant turns local steel into complete electric vans."),
    ("frames", 700, "Every arrival is checked in at the gate, and visitors are welcomed at reception."),
    ("frames", 1130, "Built in Tanzania, by Tanzanians."),
    ("frames", 1420, "Inside the main hall, every stage of production happens under one roof."),
    ("frames", 1693, "Stage one: raw materials. Steel sheet and square tube arrive from local suppliers."),
    ("frames", 1925, "Stage two: CNC machining. A fibre laser cuts the door panels,"),
    ("frames", 2088, "the press brake folds the panels,"),
    ("frames", 2248, "and the machining centre mills each bracket to a tenth of a millimetre."),
    ("ins_saw", 3130, "An automatic band saw cuts six chassis tubes to length in a single pass."),
    ("ins_saw", 3318, "Coolant protects the blade, and the cut pieces go straight to the welding area."),
    ("frames", 2413, "Stage three: body fabrication. The ladder-frame chassis is welded on a precision jig."),
    ("frames", 2713, "Stage four: robotic welding. Two robots lay identical seams under human supervision."),
    ("frames", 3010, "Every weld is checked, on the floor and on screen."),
    ("frames", 3133, "Stage five: mechanical assembly. The electric motor, battery pack and suspension are fitted to the frame."),
    ("frames", 3553, "Stage six: the paint shop. Over a grey primer, the sand-colour topcoat goes on in even, overlapping passes."),
    ("frames", 3913, "Stage seven: final assembly. The cab is lowered onto the chassis,"),
    ("frames", 4070, "the wheels are torqued to specification,"),
    ("frames", 4212, "and the cargo box is set in place."),
    ("frames", 4393, "Stage eight: quality control. Alignment, headlamps and door gaps are measured,"),
    ("frames", 4630, "and each van earns its pass."),
    ("ins_qc", 3130, "In the cab, the inspector runs the on-board diagnostics and checks the steering, lock to lock."),
    ("ins_qc", 3312, "An X-ray view shows the internal design: chassis, battery pack, drive motor and inverter."),
    ("frames", 4760, "The finished KP Motors box van, ready for the road."),
    ("frames", 4930, "Built by the team that made it."),
    ("frames", 5180, "KP Motors. Transforming local industry through engineering, manufacturing and automation."),
]
NARR_DIR = os.path.join(ROOT, "renders", "narration")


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
    lvl = np.interp(t * FPS, [m(1), m(1300), m(1700), m(5100), m(5170)], [0.0, 0.0, 1.0, 1.0, 0.0])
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
    crackle(m(1921), m(2080), 0.10)   # laser
    crackle(m(2420), m(2700), 0.14)   # manual weld
    crackle(m(2701), m(3000), 0.16)   # robot cell

    # band saw: motor hum over the saw shots, blade whine + grinding while it cuts
    a0, a1 = int(m(3121, "ins_saw") / FPS * sr), int(m(3480, "ins_saw") / FPS * sr)
    tt = t[a0:a1]
    hum = (np.sin(2 * np.pi * 148 * tt) + 0.5 * np.sin(2 * np.pi * 296 * tt)) * 0.010
    env = np.clip(np.minimum(np.arange(a1 - a0), a1 - a0 - np.arange(a1 - a0)) / (0.4 * sr), 0, 1)
    out[a0:a1, 0] += hum * env; out[a0:a1, 1] += hum * env
    for c0 in (3168, 3348):
        b0, b1 = int(m(c0, "ins_saw") / FPS * sr), int(m(c0 + 90, "ins_saw") / FPS * sr)
        k = b1 - b0; tt = np.arange(k) / sr
        x = rng.standard_normal(k)
        x = x - lowpass(x, 6)
        x = lowpass(x, 3) * 0.10
        whine = np.sin(2 * np.pi * (1150 + 40 * np.sin(2 * np.pi * 3 * tt)) * tt) * 0.025
        e = np.clip(np.minimum(np.arange(k), k - np.arange(k)) / (0.25 * sr), 0, 1)
        out[b0:b1, 0] += (x + whine) * e; out[b0:b1, 1] += (x * 0.9 + whine) * e
    # diagnostic chimes when the QC screen advances, and a double chime on PASS
    for f0, notes in ((3186, (880,)), (3246, (880, 1318.5))):
        for j, fr in enumerate(notes):
            b0 = int((m(f0, "ins_qc") / FPS + 0.16 * j) * sr); k = int(0.5 * sr)
            tt = np.arange(k) / sr
            ch = np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 7) * 0.06
            out[b0:b0 + k, 0] += ch[:max(0, min(k, n - b0))]; out[b0:b0 + k, 1] += ch[:max(0, min(k, n - b0))]

    # ---- factory sound effects (revision 9)
    def at(f, folder="frames"):
        return int(m(f, folder) / FPS * sr)
    def add(a, x, gain=1.0, pan=0.5):
        a = max(0, a); x = x[:max(0, n - a)]
        out[a:a + len(x), 0] += x * gain * (1.2 - pan)
        out[a:a + len(x), 1] += x * gain * (0.2 + pan)
    def fade(k, r=0.05):
        e = np.ones(k, np.float32); q = max(1, min(k // 2, int(r * sr)))
        e[:q] = np.linspace(0, 1, q); e[-q:] = np.linspace(1, 0, q)
        return e
    def hp(x, k=6):
        return x - lowpass(x, k)
    # birdsong over the approach and the yard (FM chirps)
    for i in range(70):
        f0 = rng.uniform(1, 1000); k = int(rng.uniform(0.08, 0.22) * sr); tt = np.arange(k) / sr
        base = rng.uniform(2200, 4200); sweep = rng.uniform(-1500, 1500)
        ph = 2 * np.pi * np.cumsum(base + sweep * tt / tt[-1] + 300 * np.sin(2 * np.pi * rng.uniform(18, 40) * tt)) / sr
        for r_ in range(rng.integers(1, 4)):
            add(at(f0) + int(r_ * 0.28 * sr), np.sin(ph) * fade(k, 0.02), 0.018, rng.uniform(0.1, 0.9))
    # forklift: engine drone and the reversing beeper in the stores
    a, b = at(1681), at(1920); k = b - a; tt = np.arange(k) / sr
    eng = (np.sin(2 * np.pi * 62 * tt) + 0.4 * np.sin(2 * np.pi * 124 * tt)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.6 * tt))
    add(a, eng * fade(k, 0.5), 0.012, 0.3)
    beep = np.sin(2 * np.pi * 1040 * tt) * ((tt % 1.0) < 0.45)
    add(a, lowpass(beep, 3) * fade(k, 0.5), 0.010, 0.3)
    # press brake: hydraulic whir on each stroke and the thump of the ram bottoming
    for fr in range(1, 2400, 110):
        if 2081 <= fr + 30 <= 2240:
            k = int(1.1 * sr); tt = np.arange(k) / sr
            whir = lowpass(rng.standard_normal(k), 30) * 0.6 + np.sin(2 * np.pi * 180 * tt) * 0.2
            add(at(fr), whir * fade(k, 0.2), 0.03, 0.6)
            k2 = int(0.35 * sr); tt2 = np.arange(k2) / sr
            add(at(fr + 30), np.sin(2 * np.pi * 55 * tt2) * np.exp(-tt2 * 14) + lowpass(rng.standard_normal(k2), 20) * np.exp(-tt2 * 20), 0.12, 0.6)
    # machining centre: spindle whine, louder and rougher while the cutter is in the part
    a, b = at(2241), at(2400); k = b - a; tt = np.arange(k) / sr
    fr_ = np.arange(k) / sr * FPS + 2241
    incut = (((fr_ - 1) % 150 >= 14) & ((fr_ - 1) % 150 < 128)).astype(np.float32)
    incut = lowpass(incut, int(0.08 * sr))
    whine = np.sin(2 * np.pi * 2830 * tt) * 0.5 + np.sin(2 * np.pi * 1415 * tt) * 0.3
    chatter = hp(rng.standard_normal(k), 4) * 0.5
    add(a, (whine * (0.5 + 0.5 * incut) + chatter * incut) * fade(k, 0.3), 0.02, 0.55)
    # robot cell: servo whine under the weld crackle
    a, b = at(2701), at(3000); k = b - a; tt = np.arange(k) / sr
    serv = np.sin(2 * np.pi * (620 + 180 * np.sin(2 * np.pi * 0.35 * tt)) * tt)
    add(a, serv * fade(k, 0.5), 0.008, 0.5)
    # spray gun: air hiss in the paint booth
    a, b = at(3541), at(3900); k = b - a
    hiss = hp(rng.standard_normal(k), 3) * (0.85 + 0.15 * np.sin(2 * np.pi * np.arange(k) / sr / 1.2))
    add(a, lowpass(hiss, 2) * fade(k, 0.4), 0.05, 0.45)
    # gantry hoist motor lowering the cab
    a, b = at(3930), at(4050); k = b - a; tt = np.arange(k) / sr
    add(a, (np.sin(2 * np.pi * 240 * tt) + 0.3 * np.sin(2 * np.pi * 480 * tt)) * fade(k, 0.3), 0.012, 0.5)
    # torque wrench ratchet on the wheel nuts
    for fr in range(4110, 4200, 30):
        for j in range(9):
            k = int(0.012 * sr)
            add(at(fr) + int(j * 0.05 * sr), hp(rng.standard_normal(k), 2) * np.exp(-np.arange(k) / (0.002 * sr)), 0.12, 0.55)
    # applause at the reveal
    a, b = at(4905), at(5150); k = b - a; tt = np.arange(k) / sr
    dens = np.interp(tt, [0, 1.0, k / sr - 2.0, k / sr], [0.0, 1.0, 1.0, 0.0])
    ap_ = np.zeros(k, np.float32)
    for c in range(int(k / sr * 45)):
        p0 = int(rng.uniform(0, k - 800))
        if rng.random() < dens[p0]:
            kk = int(rng.uniform(0.004, 0.012) * sr)
            ap_[p0:p0 + kk] += hp(rng.standard_normal(kk), 2) * np.exp(-np.arange(kk) / (0.003 * sr)) * rng.uniform(0.4, 1.0)
    add(a, ap_, 0.16, 0.5)

    # ---- narration, with the music and factory sound ducked under the voice
    import json as _json
    nj = os.path.join(NARR_DIR, "narration.json")
    if os.path.exists(nj):
        voice = np.zeros(n, np.float32)
        for it in _json.load(open(nj)):
            with wave.open(os.path.join(NARR_DIR, it["file"])) as w:
                vr = w.getframerate(); v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
                if w.getnchannels() == 2:
                    v = v.reshape(-1, 2).mean(1)
            v = np.interp(np.arange(int(len(v) * sr / vr)) * vr / sr, np.arange(len(v)), v)   # resample to 48 kHz
            a = int(it["start"] * sr)
            voice[a:a + len(v)] += v[:max(0, n - a)]
        voice *= 0.40 / max(1e-6, np.abs(voice).max())
        env = lowpass((np.abs(voice) > 0.004).astype(np.float32), int(0.12 * sr))
        env = np.clip(lowpass(np.clip(env * 4, 0, 1), int(0.35 * sr)), 0, 1)
        out *= (1.0 - 0.6 * env)[:, None]
        out[:, 0] += voice; out[:, 1] += voice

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
    def path(of):
        d, f = source(of)
        return os.path.join(ROOT, "renders", d, f"f{f:05d}.jpg")
    missing = [f for f in frames if not os.path.exists(path(f))]
    if missing:
        sys.exit(f"{len(missing)} frames missing, first {missing[0]} = {source(missing[0])}")
    overlays = build_overlays()
    import json
    cj = os.path.join(ROOT, "blender", "xray_callouts.json")
    callouts = json.load(open(cj)) if os.path.exists(cj) else {}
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
        im = Image.open(path(f)).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        im = im.convert("RGBA")
        d_, sf = source(f)
        if d_ == "ins_qc" and sf >= 3301:
            draw_callouts(im, sf, callouts)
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

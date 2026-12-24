"""MASMAX step-by-step ASSEMBLY video: the machine is built in the order of the assembly guide (MASMAX_Assembly_Guide.pdf).
Parts fly in and land group by group, captions name the step and the parts, the camera follows the work.
Run from cnc_router/cad:  xvfb-run -a -s "-screen 0 1920x1080x24" python3 assembly_video.py [--preview T1,T2,..]
Output: ../renders/MASMAX_assembly_video.mp4 (H.264 + AAC, synthesised music and landing sounds, loudness -14 LUFS)."""
import os, sys, math, subprocess, argparse, shutil, tempfile
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image, ImageDraw, ImageFont
import params as P, assembly as A
import render as RD
import soundtrack as SND

ap = argparse.ArgumentParser(); ap.add_argument("--preview", default=""); ap.add_argument("--fps", type=int, default=30)
args = ap.parse_args()
FPS, W, H = args.fps, 1920, 1080
BRAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "brand")
OUT = os.path.join(RD.OUT, "MASMAX_assembly_video.mp4")
def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)

ALL = A.build(P.X_MID, P.TRAVEL_Y / 2, P.Z_TIP_MIN + P.TRAVEL_Z)
used = set()
def G(f):
    """Group of instances not used yet that match f."""
    out = [i for i in ALL if id(i) not in used and f(i)]
    for i in out: used.add(id(i))
    return out
pn = lambda *p: (lambda i: i.pn in p)
sa = lambda s: (lambda i: i.sa == s)
def both(a, b): return lambda i: a(i) and b(i)
RU = lambda i: i.tag == "RU"

# ---------------------------------------------------------------- build sequence (same order as the assembly guide)
STEPS = [
    ("1  Frame", "40x40 steel tube frame: legs and levelling feet, side tubes and cross members, stringers, stretchers, diagonals",
     [G(pn("FR-04", "SM-13", "BP-18")), G(pn("FR-01", "FR-02")), G(pn("FR-03")), G(pn("FR-05", "FR-06", "FR-07")), G(pn("FR-08", "FR-09"))]),
    ("2  Y rails and racks", "RHS 100x50 rail tubes FR-14 bolted and shimmed on the side tubes (straight within 0.2 mm), rack hangers, racks, limit posts",
     [G(pn("FR-14")), G(pn("FB-04")), G(pn("BP-09")), G(both(sa(A.SA_FRAME), lambda i: True))]),
    ("3  Bed", "MDF vacuum plenum, spoilboard and aluminium edge angles on the stringers",
     [G(pn("MD-01")), G(pn("MD-02")), G(sa(A.SA_BED))]),
    ("4  Gantry side boxes", "Alucobond (ACP) side plate SM-01, anti-lift angle SM-17, corner angles, steel inner plate SM-08, top plate SM-04, edge angles, end plates",
     [G(pn("SM-01")), G(pn("SM-17", "AN-01")), G(pn("SM-08")), G(pn("SM-04")), G(pn("AN-04", "SM-12", "SM-14"))]),
    ("5  Twin beam", "2 RHS 100x50 beam tubes bolted between the side boxes through clips AN-05 and steel backing bars SM-23 (no welding)",
     [G(pn("FR-10")), G(pn("AN-05")), G(pn("SM-23"))]),
    ("6  Y roller units", "10 roller units per side box (2x 6200-2RS each) with steel backing pads: preload by feel, constant push force",
     [G(both(sa(A.SA_GANTRY), RU))]),
    ("7  Y drives", "Shelf SM-02, 4:1 planetary gearbox, 86HS78 motor, split pinion on the gearbox shaft into the rack, guard and cover",
     [G(pn("SM-02", "SM-03")), G(pn("BP-25")), G(lambda i: i.pn in ("BP-06", "PP-02") and i.tag == "Y"), G(pn("BP-08", "PP-07"))]),
    ("8  X screw and motor", "SFU1610 ball screw on BK12 / BF12, X motor on the 3-layer ACP plate SM-07 with 4 standoffs, coupler, drag-chain tray",
     [G(pn("FB-06", "BP-13", "BP-14")), G(pn("BP-10")), G(pn("SM-07", "HW-19")), G(lambda i: i.sa == A.SA_GANTRY and i.pn in ("BP-06", "PP-02", "BP-15")),
      G(sa(A.SA_GANTRY))]),
    ("9  X carriage", "Z column on its spine bolted to the front plate first, then the ACP box closed around the beam on 16 roller units, ball-nut plate",
     [G(pn("FR-13", "FB-03", "SM-05")), G(pn("SM-20", "AN-02")), G(pn("SM-19")), G(both(sa(A.SA_XCAR), RU)), G(sa(A.SA_XCAR))]),
    ("10  Z axis and spindle", "Z screw, ACP Z box on 12 roller units, nut bracket, NEMA 23 on the column top, spindle clamp, 1.5 kW spindle, dust shoe",
     [G(pn("BP-11", "BP-13", "BP-14")), G(pn("SM-09", "SM-21", "SM-24", "AN-03", "FB-05")), G(both(sa(A.SA_Z), RU)), G(pn("SM-11")),
      G(pn("SM-10", "BP-07", "BP-15", "PP-03")), G(pn("BP-17", "BP-16")), G(sa(A.SA_Z))]),
]
left = [i for i in ALL if id(i) not in used]
assert not left, sorted({i.pn for i in left})
for s in STEPS:
    s[2][:] = [g for g in s[2] if g]

# timing: each group flies in over FLY s, groups start STAG s apart, then the step holds
LEAD, STAG, FLY, HOLD = 1.2, 0.85, 1.3, 1.4
T_INTRO, T_OUTRO, T_FADE, T_FINALE = 3.5, 4.0, 0.8, 7.0
sched = []          # (step index, t_start, t_end)
arrive = {}         # id(inst) -> (t0, t1)
land_times = []
t = 0.0
for k, (_, _, groups) in enumerate(STEPS):
    t0 = t
    for g, grp in enumerate(groups):
        a0 = t0 + LEAD + g * STAG; a1 = a0 + FLY
        for i in grp: arrive[id(i)] = (a0, a1)
        land_times.append(a1)
    t = t0 + LEAD + (len(groups) - 1) * STAG + FLY + HOLD
    sched.append((k, t0, t))
T_BUILD = t; T_TOTAL = T_BUILD + T_FINALE
print(f"build {T_BUILD:.1f} s + finale {T_FINALE} s, {len(STEPS)} steps, {sum(len(s[2]) for s in STEPS)} groups", flush=True)

def fly_vec(i):
    ex = np.asarray(i.ex, float); n = np.linalg.norm(ex)
    v = np.array([0.0, 0.0, 900.0])
    if n > 1e-6: v = v * 0.55 + ex / n * 650.0
    return v

# ---------------------------------------------------------------- scene
ren = vtk.vtkRenderer(); win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(W, H)
win.SetMultiSamples(0); win.SetAlphaBitPlanes(1); ren.SetUseDepthPeeling(1); ren.SetMaximumNumberOfPeels(8); ren.SetOcclusionRatio(0.05)
ren.GradientBackgroundOn(); ren.SetBackground2(1.0, 1.0, 1.0); ren.SetBackground(0.74, 0.78, 0.84)
actors = [RD.actor(i) for i in ALL]
mx = [vtk.vtkMatrix4x4() for _ in ALL]
for a, m, i in zip(actors, mx, ALL):
    for r in range(3):
        for c in range(3): m.SetElement(r, c, i.R[r, c])
    a.SetUserMatrix(m); ren.AddActor(a)
pl = vtk.vtkPlaneSource(); pl.SetOrigin(-2500, -2500, -1); pl.SetPoint1(4000, -2500, -1); pl.SetPoint2(-2500, 6000, -1)
fm = vtk.vtkPolyDataMapper(); fm.SetInputConnection(pl.GetOutputPort()); fa = vtk.vtkActor(); fa.SetMapper(fm)
fa.GetProperty().SetColor(0.80, 0.80, 0.78); fa.GetProperty().SetAmbient(0.35); fa.GetProperty().SetDiffuse(0.6); ren.AddActor(fa)
ren.RemoveAllLights()
C0 = np.array([P.X_MID, 1550.0, 800.0])
for pos, inten, col in (((1.0, -1.4, 1.8), 0.85, (1.0, 0.97, 0.92)), ((-1.6, -0.6, 0.9), 0.40, (0.85, 0.9, 1.0)), ((0.2, 1.6, 1.2), 0.35, (1, 1, 1)), ((0, 0, -1), 0.10, (1, 1, 1))):
    L = vtk.vtkLight(); L.SetPositional(False); L.SetFocalPoint(*C0); L.SetPosition(*(C0 + np.array(pos) * 4500)); L.SetIntensity(inten); L.SetColor(*col); ren.AddLight(L)

# MASMAX nameplates (as in animate.py): left / right gantry side plate, Z box front, front cross member
def wb(i):
    b = i.shape().BoundingBox(); return (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
def find(p, key):
    c = [k for k, i in enumerate(ALL) if i.pn == p]; return min(c, key=lambda k: key(wb(ALL[k])))
def decal(idx, o, p1, p2):
    it = ALL[idx]; loc = lambda w: it.R.T @ (np.asarray(w, float) - it.t)
    ps = vtk.vtkPlaneSource(); ps.SetOrigin(*loc(o)); ps.SetPoint1(*loc(p1)); ps.SetPoint2(*loc(p2))
    rd = vtk.vtkPNGReader(); rd.SetFileName(os.path.join(BRAND, "MASMAX_badge.png"))
    tx = vtk.vtkTexture(); tx.SetInputConnection(rd.GetOutputPort()); tx.InterpolateOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(ps.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.SetTexture(tx); a.SetUserMatrix(mx[idx])
    a.GetProperty().SetAmbient(0.45); a.GetProperty().SetDiffuse(0.65); ren.AddActor(a)
BA = 1826 / 533
k = find("SM-01", lambda b: b[0]); b = wb(ALL[k]); xf = b[0] - 0.6; yc, w, z0 = 1550.0, 150.0, 890.0
decal(k, (xf, yc + w / 2, z0), (xf, yc - w / 2, z0), (xf, yc + w / 2, z0 + w / BA))
k = find("SM-01", lambda b: -b[0]); b = wb(ALL[k]); xf = b[1] + 0.6
decal(k, (xf, yc - w / 2, z0), (xf, yc + w / 2, z0), (xf, yc - w / 2, z0 + w / BA))
k = find("SM-09", lambda b: b[2]); b = wb(ALL[k]); yf = b[2] - 0.6; xc, w = (b[0] + b[1]) / 2, 172.0
decal(k, (xc - w / 2, yf, 1288.0 - (P.Z_TIP_MIN + 60 - (P.Z_TIP_MIN + P.TRAVEL_Z)) * 0), (xc + w / 2, yf, 1288.0), (xc - w / 2, yf, 1288.0 + w / BA))
k = find("FR-02", lambda b: b[2]); b = wb(ALL[k]); yf = b[2] - 0.6; xc, w = (b[0] + b[1]) / 2 + 280, 128.0; z0 = (b[4] + b[5]) / 2 - w / BA / 2
decal(k, (xc - w / 2, yf, z0), (xc + w / 2, yf, z0), (xc - w / 2, yf, z0 + w / BA))

# camera target per step: bounds of the parts of that step (and everything before, for the big steps)
def bounds(insts):
    lo = np.full(3, 1e9); hi = -lo
    for i in insts:
        b = wb(i); lo = np.minimum(lo, b[0::2]); hi = np.maximum(hi, b[1::2])
    return lo, hi
CAMS = []
for k, (_, _, groups) in enumerate(STEPS):
    lo, hi = bounds([i for g in groups for i in g])
    if k <= 2 or k == 4: lo, hi = bounds(ALL[:0] + [i for s in STEPS[:k + 1] for g in s[2] for i in g])
    c = (lo + hi) / 2; d = np.linalg.norm(hi - lo)
    CAMS.append((c, max(2300.0 if k >= 7 else 1700.0, d * 1.55 + 600)))
CAM_ALL = ((bounds(ALL)[0] + bounds(ALL)[1]) / 2, np.linalg.norm(bounds(ALL)[1] - bounds(ALL)[0]) * 1.12 + 300)
cam = ren.GetActiveCamera(); cam.SetViewAngle(30)
def camera(t):
    if t >= T_BUILD:                                   # finale: full machine, slow orbit
        u = (t - T_BUILD) / T_FINALE; c, d = CAM_ALL
        c0, d0 = CAMS[-1]; f = ease(min(u * 2.5, 1)); c = c0 + (c - c0) * f; d = d0 + (d - d0) * f
        az = math.radians(-58 + 70 * ease(u)); el = math.radians(26)
    else:
        k = next(k for k, t0, t1 in sched if t < t1); _, t0, t1 = sched[k]
        c1, d1 = CAMS[k]; c0, d0 = CAMS[k - 1] if k else (c1, d1 * 1.2)
        f = ease((t - t0) / 1.4); c = c0 + (c1 - c0) * f; d = d0 + (d1 - d0) * f
        az = math.radians(-58 + 22 * math.sin(2 * math.pi * t / 40.0)); el = math.radians(28)
        if k in (5, 6): el = math.radians(14)          # roller units and Y drives sit low under the side boxes
    p = c + d * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    cam.SetFocalPoint(*c); cam.SetPosition(*p); cam.SetViewUp(0, 0, 1); ren.ResetCameraClippingRange()

def apply(t):
    for i, a, m in zip(ALL, actors, mx):
        t0, t1 = arrive[id(i)]
        if t < t0: a.SetVisibility(False); continue
        a.SetVisibility(True); u = ease((t - t0) / (t1 - t0)); off = fly_vec(i) * (1 - u)
        for r in range(3): m.SetElement(r, 3, i.t[r] + off[r])
        m.Modified()

# ---------------------------------------------------------------- 2D overlays (PIL): title, step caption, progress, corner logo
F_T = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 38)
F_S = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 46)
F_C = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf", 28)
badge = Image.open(os.path.join(BRAND, "MASMAX_badge.png")).convert("RGBA"); bw = int(W * 0.17); badge = badge.resize((bw, int(badge.height * bw / badge.width)), Image.LANCZOS)
def overlay(img, t):
    im = Image.fromarray(img).convert("RGBA"); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.text((48, 36), "MASMAX 4x8 CNC router - Assembly", font=F_T, fill=(20, 26, 40, 255))
    if t < T_BUILD:
        k = next(k for k, t0, t1 in sched if t < t1); title, sub, _ = STEPS[k]; _, t0, t1 = sched[k]
        a = int(255 * max(0.0, min(1.0, (t - t0) / 0.4, (t1 - t) / 0.3)))
        y = H - 190
        d.rounded_rectangle([36, y - 18, W - 36, H - 36], 14, fill=(20, 24, 30, int(0.80 * a)))
        d.rectangle([36, y - 18, 48, H - 36], fill=(242, 128, 20, a))
        d.text((72, y - 4), "STEP " + title, font=F_S, fill=(255, 255, 255, a))
        import textwrap
        for n, ln in enumerate(textwrap.wrap(sub, 110)[:2]): d.text((72, y + 62 + n * 36), ln, font=F_C, fill=(210, 216, 226, a))
        # progress bar
        pw = W - 96; d.rectangle([48, 100, 48 + pw, 106], fill=(255, 255, 255, 160)); d.rectangle([48, 100, 48 + int(pw * t / T_BUILD), 106], fill=(242, 128, 20, 255))
    else:
        u = (t - T_BUILD) / T_FINALE; a = int(255 * min(1, u * 3, (1 - u) * 4))
        txt = "Complete machine  -  1450 x 2700 working area"; tw = d.textlength(txt, font=F_S)
        d.rounded_rectangle([(W - tw) / 2 - 30, H - 150, (W + tw) / 2 + 30, H - 70], 14, fill=(20, 24, 30, int(0.8 * a)))
        d.text(((W - tw) / 2, H - 140), txt, font=F_S, fill=(255, 255, 255, a))
    ov.alpha_composite(badge, (W - bw - 40, 30))
    im.alpha_composite(ov); return np.asarray(im.convert("RGB"))
def card(sub1, sub2):
    im = Image.open(os.path.join(BRAND, "MASMAX_title_card.png")).convert("RGB").resize((W, H)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf", 44); f2 = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf", 28)
    for txt, f, y, col in ((sub1, f1, 0.70, (255, 255, 255)), (sub2, f2, 0.77, (175, 182, 194))):
        d.text(((W - d.textlength(txt, font=f)) / 2, H * y), txt, font=f, fill=col)
    return np.asarray(im)
INTRO = card("Assembly video  -  4x8 CNC Router", f"{len(STEPS)} steps, in the order of the MASMAX assembly guide  |  Rev C3")
OUTRO = card("Built by MASMAX", "Full instructions: MASMAX_Assembly_Guide.pdf  |  Dar es Salaam")

w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.SetInputBufferTypeToRGB(); w2i.ReadFrontBufferOff()
def frame_at(t):
    apply(min(t, T_BUILD)); camera(t); win.Render(); w2i.Modified(); w2i.Update()
    img = vtk_to_numpy(w2i.GetOutput().GetPointData().GetScalars()).reshape(H, W, 3)[::-1].copy()
    return overlay(img, t)

if args.preview:
    for ts in args.preview.split(","):
        Image.fromarray(frame_at(float(ts))).save(os.path.join(os.environ.get("PREVIEW_DIR", "."), f"asm_{float(ts):05.1f}.png"))
    sys.exit(0)

tmp = tempfile.mkdtemp(); silent = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
N = int(T_TOTAL * FPS); first = last = None
for fr in range(N):
    img = frame_at(fr / FPS)
    if first is None:
        for k in range(int(T_INTRO * FPS)):
            u = (k - (T_INTRO - T_FADE) * FPS) / (T_FADE * FPS)
            ff.stdin.write((INTRO if u <= 0 else (INTRO * (1 - u) + img * u).astype(np.uint8)).tobytes())
        first = img
    ff.stdin.write(img.tobytes()); last = img
    if fr % (FPS * 5) == 0: print(f"frame {fr}/{N}", flush=True)
for k in range(int(T_OUTRO * FPS)):
    u = min(k / (T_FADE * FPS), 1.0); ff.stdin.write((last * (1 - u) + OUTRO * u).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()

# sound: music bed + a landing clunk for every group + whoosh/hit on the cards
dur = T_INTRO + T_TOTAL + T_OUTRO; n = int(dur * SND.SR); ts = np.arange(n) / SND.SR
mix = SND.music(dur) * (np.clip(ts / 0.6, 0, 1) * np.clip((dur - ts) / 1.5, 0, 1))
for lt in land_times: mix += 0.55 * SND.clunk(n, T_INTRO + lt)
mix += 0.8 * SND.whoosh_hit(n, 0.35) + 0.8 * SND.whoosh_hit(n, T_INTRO + T_TOTAL + 0.35)
wav = os.path.join(tmp, "a.wav"); SND.write_wav(wav, mix)
SND.mux(silent, wav, OUT); shutil.rmtree(tmp)
print("wrote", OUT, os.path.getsize(OUT) // 1024, "kB", f"{dur:.1f} s")

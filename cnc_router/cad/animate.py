"""Animated MP4 of the CNC router: exploded -> assembled -> each axis moving -> all axes cutting a path.
Run from cnc_router/cad:  xvfb-run -a -s "-screen 0 1920x1080x24" python3 animate.py [--fps 30] [--w 1920 --h 1080] [--preview]
Output: ../renders/CNC_animation.mp4  (H.264, yuv420p, plays on phones and in browsers)
Every frame rebuilds the assembly from assembly.build(tx, ty, tz), so the motion is the real CAD kinematics."""
import os, sys, math, subprocess, argparse
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
import params as P, assembly as A
import render as RD

ap = argparse.ArgumentParser()
ap.add_argument("--fps", type=int, default=30); ap.add_argument("--w", type=int, default=1920); ap.add_argument("--h", type=int, default=1080)
ap.add_argument("--preview", action="store_true", help="render every 10th frame to PNG only")
ap.add_argument("--times", type=str, default="", help="comma list of times (s): render only those frames to PNG")
args = ap.parse_args()
FPS, W, H = args.fps, args.w, args.h

SA_SHIFT = {A.SA_FRAME: (0, 0, 0), A.SA_BED: (0, 0, 700), A.SA_GANTRY: (0, 0, 1350), A.SA_XCAR: (0, -900, 1750), A.SA_Z: (0, -1750, 1950)}
SA_ORDER = [A.SA_FRAME, A.SA_BED, A.SA_GANTRY, A.SA_XCAR, A.SA_Z]
XMID, YMID = P.X_MID, P.TRAVEL_Y / 2
Z0 = P.Z_TIP_MIN + 3.0            # tool tip on the spoilboard surface
ZUP = P.Z_TIP_MIN + P.TRAVEL_Z    # Z fully up
SHEET_TOP = P.BED_TOP + P.SHEET[2]
ZCUT, ZLIFT = SHEET_TOP - 6.0, SHEET_TOP + 20.0
def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u

# ------------------------------------------------------------------ timeline (seconds)
SEG = [("hold_exploded", 2.5), ("assemble", 8.0), ("hold", 1.5), ("y", 6.0), ("ydrive", 10.0), ("x", 6.0), ("z", 4.5), ("cut", 10.0), ("park", 2.5)]
T_TOTAL = sum(d for _, d in SEG)
def seg_at(t):
    t0 = 0.0
    for name, d in SEG:
        if t < t0 + d: return name, (t - t0) / d, t0
        t0 += d
    return SEG[-1][0], 1.0, t0 - SEG[-1][1]

# cutting path: rounded-rectangle pocket outline + a circle, in the middle of the bed (tool centre, mm)
def cut_path(u):
    cx, cy = XMID, YMID - 200
    if u < 0.55:                                    # rectangle 700 x 900 with corner radius 100, one lap
        a, b, r = 350, 450, 100
        L = 4 * (a - r) + 4 * (b - r) + 2 * math.pi * r
        s = u / 0.55 * L
        segs = [("l", (cx - a + r, cy - b), (cx + a - r, cy - b)), ("c", (cx + a - r, cy - b + r), -90),
                ("l", (cx + a, cy - b + r), (cx + a, cy + b - r)), ("c", (cx + a - r, cy + b - r), 0),
                ("l", (cx + a - r, cy + b), (cx - a + r, cy + b)), ("c", (cx - a + r, cy + b - r), 90),
                ("l", (cx - a, cy + b - r), (cx - a, cy - b + r)), ("c", (cx - a + r, cy - b + r), 180)]
        for kind, p, q in segs:
            ln = math.dist(p, q) if kind == "l" else math.pi * r / 2
            if s <= ln:
                if kind == "l": f = s / ln; return p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
                ang = math.radians(q + 90 * s / ln); return p[0] + r * math.cos(ang), p[1] + r * math.sin(ang)
            s -= ln
        return cx - a + r, cy - b
    if u < 0.62:                                    # move to the circle start (Z up in pose())
        f = ease((u - 0.55) / 0.07); return lerp(cx - 350 + 100, cx + 250, f), lerp(cy - 450, cy, f)
    f = (u - 0.62) / 0.38                            # circle Ø500
    ang = 2 * math.pi * f; return cx + 250 * math.cos(ang), cy + 250 * math.sin(ang)

def pose(t):
    """Returns (tx, ty, tz, per-SA assembly progress dict, explode factor dict, caption, camera state)."""
    name, u, _ = seg_at(t)
    tx, ty, tz = XMID, YMID, ZUP
    prog = {sa: 1.0 for sa in SA_ORDER}
    cap = ""
    if name == "hold_exploded":
        prog = {sa: 0.0 for sa in SA_ORDER}; cap = "Rev C CNC router 1450 x 2700 (Alucobond stage 1): exploded view"
    elif name == "assemble":
        for k, sa in enumerate(SA_ORDER):
            prog[sa] = ease((u * 8.0 - 0.3 - k * 1.35) / 2.4)
        cap = ["SA-1 Frame: 40x40 tube weldment + RHS 100x50 Y rail tubes", "SA-5 Spoilboard and vacuum table",
               "SA-2 Gantry: bolted Alucobond (ACP) side boxes + steel angles + twin RHS beam", "SA-3 X carriage: doubled-ACP box on 16 roller units",
               "SA-4 Z axis: fixed RHS column + moving ACP box on 12 roller units"][min(4, int(u * 8.0 / 1.6))]
    elif name == "hold":
        cap = "Assembled"
    elif name == "y":
        ty = YMID + 1050 * math.sin(2 * math.pi * u) * ease(min(u * 6, 1) * min((1 - u) * 6, 1))
        cap = "Y axis: gantry rolls on 20 roller units (6200-2RS) on the RHS tracks, 2x 86HS78 + 4:1 planetary gearbox, rack & pinion"
    elif name == "ydrive":
        ty = YMID + 320 * math.sin(2 * math.pi * u) * ease(min(u * 8, 1) * min((1 - u) * 8, 1))
        cap = "Y drive close-up: 86HS78 motor -> 4:1 planetary gearbox -> helical pinion m2 20T (on the gearbox shaft) rolling along the rack"
    elif name == "x":
        tx = XMID + 620 * math.sin(2 * math.pi * u) * ease(min(u * 6, 1) * min((1 - u) * 6, 1))
        cap = "X axis: carriage box on 16 roller units around the twin beam, SFU1610 ball screw, 86HS78"
    elif name == "z":
        tz = lerp(ZUP, Z0, 0.5 - 0.5 * math.cos(2 * math.pi * u))
        cap = "Z axis: box on 12 roller units runs on the fixed RHS column, SFU1605 ball screw, NEMA 23"
    elif name == "cut":
        tx, ty = cut_path(u)
        if u < 0.04: f = ease(u / 0.04); tx, ty = lerp(XMID, tx, f), lerp(YMID, ty, f); tz = lerp(ZUP, ZCUT, f)
        elif 0.55 <= u < 0.62: tz = ZLIFT
        else: tz = ZCUT
        
        cap = "All axes together: cutting an 18 mm MDF sheet (simulated tool path; Rev C: light cuts)"
    elif name == "park":
        f = ease(u); tx, ty, tz = lerp(cut_path(1.0)[0], XMID, f), lerp(cut_path(1.0)[1], YMID, f), lerp(ZCUT, ZUP, f)
        cap = "Parked"
    tz = min(max(tz, P.Z_TIP_MIN), ZUP)
    return tx, ty, tz, prog, cap, name, u

# ------------------------------------------------------------------ scene
ren = vtk.vtkRenderer(); win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(W, H)
win.SetMultiSamples(0); win.SetAlphaBitPlanes(1); ren.SetUseDepthPeeling(1); ren.SetMaximumNumberOfPeels(8); ren.SetOcclusionRatio(0.05)
ren.GradientBackgroundOn(); ren.SetBackground2(1.0, 1.0, 1.0); ren.SetBackground(0.74, 0.78, 0.84)
insts0 = A.build(XMID, YMID, ZUP)
actors = [RD.actor(it) for it in insts0]
for a in actors: ren.AddActor(a)
for it, a in zip(insts0, actors):           # pinions in gold so the rolling mesh reads in the close-up
    if it.pn == "BP-08": a.GetProperty().SetColor(0.86, 0.66, 0.22)
# floor
pl = vtk.vtkPlaneSource(); pl.SetOrigin(-2500, -2500, -1); pl.SetPoint1(4000, -2500, -1); pl.SetPoint2(-2500, 6000, -1)
fm = vtk.vtkPolyDataMapper(); fm.SetInputConnection(pl.GetOutputPort()); fa = vtk.vtkActor(); fa.SetMapper(fm)
fa.GetProperty().SetColor(0.80, 0.80, 0.78); fa.GetProperty().SetAmbient(0.35); fa.GetProperty().SetDiffuse(0.6); ren.AddActor(fa)
ren.RemoveAllLights()
C = np.array([XMID, 1550.0, 800.0]); D = 4500.0
for pos, inten, col in (((1.0, -1.4, 1.8), 0.85, (1.0, 0.97, 0.92)), ((-1.6, -0.6, 0.9), 0.40, (0.85, 0.9, 1.0)), ((0.2, 1.6, 1.2), 0.35, (1, 1, 1)), ((0, 0, -1), 0.10, (1, 1, 1))):
    L = vtk.vtkLight(); L.SetPositional(False); L.SetFocalPoint(*C); L.SetPosition(*(C + np.array(pos) * D)); L.SetIntensity(inten); L.SetColor(*col); ren.AddLight(L)
# tool-path trace (red polyline drawn on the spoilboard during the cut segment)
trace_pts = vtk.vtkPoints(); trace_lines = vtk.vtkCellArray(); trace = vtk.vtkPolyData(); trace.SetPoints(trace_pts); trace.SetLines(trace_lines)
tm = vtk.vtkPolyDataMapper(); tm.SetInputData(trace); ta = vtk.vtkActor(); ta.SetMapper(tm)
ta.GetProperty().SetColor(0.85, 0.1, 0.1); ta.GetProperty().SetLineWidth(6); ta.GetProperty().LightingOff(); ren.AddActor(ta)
# 18 mm MDF sheet (1220 x 2440) on the spoilboard, shown from the cut segment on
sh = vtk.vtkCubeSource(); sh.SetBounds(XMID - P.SHEET[0] / 2, XMID + P.SHEET[0] / 2, YMID - P.SHEET[1] / 2, YMID + P.SHEET[1] / 2, P.BED_TOP, SHEET_TOP)
sm = vtk.vtkPolyDataMapper(); sm.SetInputConnection(sh.GetOutputPort()); sheet = vtk.vtkActor(); sheet.SetMapper(sm)
sheet.GetProperty().SetColor(0.86, 0.72, 0.52); sheet.GetProperty().SetAmbient(0.25); sheet.VisibilityOff(); ren.AddActor(sheet)
# captions
def text(size, pos, bold=False):
    t = vtk.vtkTextActor(); tp = t.GetTextProperty(); tp.SetFontSize(size); tp.SetColor(0.08, 0.1, 0.15); tp.SetBold(bold); tp.SetFontFamilyToArial(); tp.SetBackgroundColor(1, 1, 1); tp.SetBackgroundOpacity(0.75)
    t.SetDisplayPosition(*pos); ren.AddActor2D(t); return t
title = text(int(H * 0.032), (int(W * 0.025), int(H * 0.93)), True); title.SetInput("DIY 4x8 CNC router - Rev C (Alucobond, no welding)")
cap = text(int(H * 0.026), (int(W * 0.025), int(H * 0.035)))
pos_t = text(int(H * 0.022), (int(W * 0.66), int(H * 0.93)))

cam = ren.GetActiveCamera(); cam.SetViewAngle(30); cam.SetViewUp(0, 0, 1)
def camera(t, name, u):
    # slow orbit around the machine; further out while exploded; closer during Z and cut segments
    az = math.radians(-58 + 40 * math.sin(2 * math.pi * t / T_TOTAL))
    el = math.radians(28)
    dist, foc = 5600.0, C.copy()
    if name == "hold_exploded": dist = 9600; foc = C + np.array([0, -600, 950])
    elif name == "assemble":
        f = ease(u); dist = lerp(9600, 5600, f); foc = C + np.array([0, -600, 950]) * (1 - f)
    elif name in ("z",):
        f = ease(min(u * 4, 1)) * ease(min((1 - u) * 4, 1)); dist = lerp(5600, 3000, f)
        foc = C + (np.array([0, YMID + P.FOOT_C_FROM_TOOL - 1550 - 300, 1100 - 800]) * f)
    elif name == "ydrive":
        # fly in to the left Y drive, track it while the gantry moves, fly back out
        fin = ease(min(u * 5, 1)) * ease(min((1 - u) * 5, 1))
        fy = pose(t)[1] + P.FOOT_C_FROM_TOOL
        near = np.array([P.PINION_X + 12, fy, 672.0])
        foc = C + (near - C) * fin
        dist = lerp(5600, 660, fin)
        az = lerp(az, math.radians(-118 + 14 * math.sin(math.pi * u)), fin)
        el = lerp(el, math.radians(10), fin)
    elif name == "cut":
        f = ease(min(u * 5, 1)); dist = lerp(5600, 5000, f)
    elif name == "park":
        dist = lerp(5000, 5600, ease(u))
    p = foc + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    cam.SetFocalPoint(*foc); cam.SetPosition(*p); cam.SetViewUp(0, 0, 1)
    ren.ResetCameraClippingRange()

XRAY = {"PP-07": 0.0, "SM-03": 0.15, "SM-02": 0.35, "SM-01": 0.25, "SM-17": 0.2, "SM-08": 0.3, "SM-12": 0.25, "SM-14": 0.25, "AN-01": 0.3, "AN-04": 0.3, "FB-07": 0.4, "SM-18": 0.5, "BP-24": 0.5, "HW-12": 0.5, "PP-06": 0.3}
left_ydrive = [i for i, it in enumerate(insts0) if it.pn in XRAY and it.sa == A.SA_GANTRY and it.t[0] < 0]
def xray(on):
    for i in left_ydrive:
        a = actors[i]; op = XRAY[insts0[i].pn] if on else 1.0
        a.SetVisibility(op > 0); a.GetProperty().SetOpacity(max(op, 0.0))
mx_cache = [vtk.vtkMatrix4x4() for _ in actors]
for a, m in zip(actors, mx_cache): a.SetUserMatrix(m)
def apply(insts, prog):
    for it, m in zip(insts, mx_cache):
        k = 1.0 - prog[it.sa]
        t = it.t + it.ex * k + np.asarray(SA_SHIFT[it.sa], float) * k
        for i in range(3):
            for j in range(3): m.SetElement(i, j, it.R[i, j])
            m.SetElement(i, 3, t[i])
        m.Modified()

OUT = os.path.join(RD.OUT, "CNC_animation.mp4")
N = int(T_TOTAL * FPS)
ff = None
if not args.preview and not args.times:
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.SetInputBufferTypeToRGB(); w2i.ReadFrontBufferOff()
last_name = None
TIMES = [float(x) for x in args.times.split(",") if x]
frames = [int(round(x * FPS)) for x in TIMES] if TIMES else range(N)
if TIMES and ff: ff.stdin.close(); ff.wait(); ff = None
for fr in frames:
    if args.preview and fr % 10: continue
    t = fr / FPS
    tx, ty, tz, prog, caption, name, u = pose(t)
    insts = A.build(tx, ty, tz)
    assert len(insts) == len(actors)
    apply(insts, prog)
    if name == "cut" and tz < SHEET_TOP:
        n = trace_pts.InsertNextPoint(tx, ty, SHEET_TOP + 2.0)
        if n > 0 and last_name == "cutdown":
            ln = vtk.vtkLine(); ln.GetPointIds().SetId(0, n - 1); ln.GetPointIds().SetId(1, n); trace_lines.InsertNextCell(ln)
        last_name = "cutdown"; trace_pts.Modified(); trace_lines.Modified(); trace.Modified()
    else:
        last_name = name
    sheet.SetVisibility(name in ("cut", "park"))
    cap.SetInput(caption)
    pos_t.SetInput(f"X {tx:7.1f}   Y {ty:7.1f}   Z {tz - P.BED_TOP:6.1f} mm" if name not in ("hold_exploded", "assemble") else "")
    camera(t, name, u)
    xray(name == "ydrive" and 0.12 < u < 0.88)
    win.Render()
    w2i.Modified(); w2i.Update()
    img = vtk_to_numpy(w2i.GetOutput().GetPointData().GetScalars()).reshape(H, W, 3)[::-1]
    if args.preview or TIMES:
        from PIL import Image; Image.fromarray(img).save(os.path.join(os.environ.get("PREVIEW_DIR", "."), f"anim_{fr:04d}.png"))
    else:
        ff.stdin.write(np.ascontiguousarray(img).tobytes())
    if fr % (FPS * 2) == 0: print(f"frame {fr}/{N}  t={t:.1f}s  {name}", flush=True)
if ff:
    ff.stdin.close(); ff.wait(); print("wrote", OUT, os.path.getsize(OUT) // 1024, "kB")

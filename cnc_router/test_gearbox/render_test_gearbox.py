"""Renders + PDF for the printed test gearbox. Run after make_test_gearbox.py:  xvfb-run -a python3 render_test_gearbox.py"""
import os, sys, math, json
import numpy as np
import vtk
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import make_test_gearbox as T
import params as P

ph = T.planet_phases(); T.PLANET_PHASE = [p for p, _ in ph]
S = {n: f() for n, (f, *_ ) in T.PARTS.items()}
COL = {"TG-01": (0.20, 0.45, 0.80), "TG-02": (0.25, 0.55, 0.88), "TG-03": (0.95, 0.55, 0.15), "TG-04": (0.30, 0.75, 0.40),
       "TG-05": (0.85, 0.25, 0.25), "TG-06": (0.80, 0.30, 0.55), "TG-07": (0.95, 0.75, 0.15), "TG-08": (0.55, 0.55, 0.60),
       "TG-09": (0.6, 0.6, 0.3), "TG-10": (0.4, 0.4, 0.4), "HW": (0.72, 0.72, 0.75), "MOT": (0.08, 0.08, 0.09)}

def poly(shape, tol=0.08):
    v, f = shape.val().tessellate(tol, 0.2)
    pts = vtk.vtkPoints()
    for p in v: pts.InsertNextPoint(p.x, p.y, p.z)
    cells = vtk.vtkCellArray()
    for t in f:
        cells.InsertNextCell(3); [cells.InsertCellPoint(i) for i in t]
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(35); n.Update()
    return n.GetOutput()

def actor(shape, col, opacity=1.0):
    m = vtk.vtkPolyDataMapper(); m.SetInputData(poly(shape))
    a = vtk.vtkActor(); a.SetMapper(m); pr = a.GetProperty(); pr.SetColor(*col); pr.SetSpecular(0.3); pr.SetSpecularPower(25)
    pr.SetAmbient(0.18); pr.SetDiffuse(0.8); pr.SetOpacity(opacity)
    return a

def render(items, fn, view, up=(0, 0, 1), size=(1800, 1200), labels=None, zoom=1.0):
    ren = vtk.vtkRenderer(); win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
    ren.GradientBackgroundOn(); ren.SetBackground(0.78, 0.82, 0.88); ren.SetBackground2(1, 1, 1)
    for shape, col in items: ren.AddActor(actor(shape, col))
    cam = ren.GetActiveCamera(); cam.SetPosition(*view); cam.SetFocalPoint(0, 0, 0); cam.SetViewUp(*up)
    ren.ResetCamera(); cam.Zoom(zoom); ren.ResetCameraClippingRange()
    if labels:
        for txt, p in labels:
            ta = vtk.vtkBillboardTextActor3D(); ta.SetInput(txt); ta.SetPosition(*p)
            tp = ta.GetTextProperty(); tp.SetFontSize(26); tp.SetColor(0.05, 0.05, 0.1); tp.SetBackgroundColor(1, 1, 1); tp.SetBackgroundOpacity(0.8)
            ren.AddActor(ta)
    win.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(win); w.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(os.path.join(HERE, "png", fn)); wr.SetInputConnection(w.GetOutputPort()); wr.Write()
    return os.path.join(HERE, "png", fn)

def c(pn): return COL[pn[:5]]
motor = T.boxc(-43, -43, -60 - 78, 43, 43, -60).edges("|Z").fillet(4).union(T.cyl(36.5, -60, -58)).union(T.cyl(7, -58, -25))
asm = [(s, c(n)) for n, s in T.placed(S)]
imgs = []
# 1 assembled with motor, pinion on a rack piece
rack = S["TG-08_rack_m2_300_RH"].rotate((0, 0, 0), (1, 0, 0), 0)
rk = rack.translate((-T.RACK_L / 2, -(T.RPL + T.RP), 10.0))   # rack teeth +Y toward the pinion axis... place below in Y
rk = S["TG-08_rack_m2_300_RH"].rotate((0, 0, 0), (0, 0, 1), 0).translate((-T.RACK_L / 2, -T.RPL - T.RP, 10.0))
# rack frame: length X, teeth +Y, face Z 0..24 -> sits beside the pinion at y = -(RP+22) .. pitch line at y = -RP
ext = [(s, col) for s, col in asm if True]
imgs.append(render(ext + [(motor, COL["MOT"]), (rk, COL["TG-08"])], "TG_01_assembled_on_rack.png", (-420, -520, 330), zoom=1.25))
# 2 section (cut half away)
cutter = T.boxc(-200, 0, -300, 200, 200, 200)
sec = [(s.cut(cutter), col) for s, col in asm] + [(motor.cut(cutter), COL["MOT"])]
hw = [T.cyl(21, -12, 0).cut(T.cyl(10, -13, 1)).cut(cutter)]
for k, a in enumerate(T.PL_ANG):
    x, y = T.A_C * math.cos(a), T.A_C * math.sin(a)
    hw.append(T.cyl(2.5, -50, -20, x, y).cut(cutter))
    for z0 in (T.Z_PL[0], T.Z_PL[1] - 5): hw.append(T.cyl(8, z0, z0 + 5, x, y).cut(T.cyl(2.5, z0 - 1, z0 + 6, x, y)).cut(cutter))
hw.append(T.cyl(4, -14.5, 40).union(T.cyl(6.5, -23, -14.5)).cut(cutter))
hw = [h for h in hw if h.val().Volume() > 1]
imgs.append(render(sec + [(h, COL["HW"]) for h in hw], "TG_02_section.png", (60, 700, 120), zoom=1.2,
                   labels=[("TG-02 cover / output face", (-60, 0, 8)), ("6004-2RS", (0, 0, 2)), ("TG-05 carrier + D20 shaft", (16, 0, 30)),
                           ("TG-04 planet (2x 625ZZ)", (30, 0, -34)), ("TG-03 sun on motor shaft", (0, 0, -40)),
                           ("TG-01 housing + ring 45T", (-58, 0, -30)), ("TG-06 carrier ring + posts", (-36, 0, -48)), ("86HS78", (0, 0, -100)),
                           ("TG-07 test pinion", (25, 0, 22))]))
# 3 exploded
ex = {"TG-01": -60, "TG-03": 20, "TG-06": 75, "TG-04": 130, "TG-05": 200, "TG-02": 280, "TG-10": 330, "TG-07": 380}
exl = []
for n, s in T.placed(S):
    exl.append((s.translate((0, 0, ex[n[:5]])), c(n)))
exl.append((motor.translate((0, 0, -140)), COL["MOT"]))
lab = [("TG-07 test pinion", (45, 0, 402)), ("TG-10 spacer", (40, 0, 335)), ("TG-02 cover", (75, 0, 275)), ("TG-05 carrier + shaft", (60, 0, 200)),
       ("TG-04 planets x3", (65, 0, 96)), ("TG-06 carrier ring", (65, 0, 40)), ("TG-03 sun", (35, 0, -17)), ("TG-01 housing / ring gear", (75, 0, -95)),
       ("86HS78 motor", (65, 0, -240))]
imgs.append(render(exl, "TG_03_exploded.png", (-600, -700, 260), size=(1400, 1800), labels=lab, zoom=1.15))
# 4 rack + pinion close-up and the 2-piece option
pin = S["TG-07_test_pinion_m2_20T_RH"]
r = S["TG-08_rack_m2_300_RH"]
items = [(r, COL["TG-08"]), (pin.translate((60, T.RPL + T.RP, 0)), COL["TG-07"])]
items += [(S["TG-08A_rack_half_A_RH"].translate((0, -60, 0)), (0.5, 0.6, 0.7)), (S["TG-08B_rack_half_B_RH"].translate((3, -60, 0)), (0.6, 0.5, 0.7)),
          (S["TG-09_rack_joint_gauge_RH"].translate((T.RACK_L / 2 - 4 * T.PT, -60 + 6.0, 0)), COL["TG-09"])]
imgs.append(render(items, "TG_04_rack_pinion.png", (-150, -320, 420), zoom=1.2,
                   labels=[("TG-08 rack m2 helical, 45 teeth = 300.9 mm", (150, 30, 30)), ("TG-07 test pinion", (60, 70, 40)),
                           ("2-piece option TG-08A/B + joint gauge TG-09", (150, -60, 60))]))
print("\n".join(imgs))

"""Renders + README/PDF for the modular rack. xvfb-run -a python3 render_modular_rack.py"""
import os, sys, math, json, textwrap
import vtk
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import modular_rack as R
import make_test_gearbox as T
os.makedirs(os.path.join(HERE, "png"), exist_ok=True)
def poly(shape, tol=0.05):
    v, f = shape.val().tessellate(tol, 0.2)
    pts = vtk.vtkPoints(); [pts.InsertNextPoint(p.x, p.y, p.z) for p in v]
    cells = vtk.vtkCellArray()
    for t in f: cells.InsertNextCell(3); [cells.InsertCellPoint(i) for i in t]
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(35); n.Update(); return n.GetOutput()
def render(items, fn, pos, focal, up=(0, 1, 0), size=(1800, 1000), labels=(), angle=30):
    ren = vtk.vtkRenderer(); win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
    ren.GradientBackgroundOn(); ren.SetBackground(0.78, 0.82, 0.88); ren.SetBackground2(1, 1, 1)
    for s, col in items:
        m = vtk.vtkPolyDataMapper(); m.SetInputData(poly(s)); a = vtk.vtkActor(); a.SetMapper(m)
        p = a.GetProperty(); p.SetColor(*col); p.SetSpecular(0.3); p.SetAmbient(0.2); ren.AddActor(a)
    for txt, p in labels:
        ta = vtk.vtkBillboardTextActor3D(); ta.SetInput(txt); ta.SetPosition(*p); tp = ta.GetTextProperty()
        tp.SetFontSize(28); tp.SetColor(0.05, 0.05, 0.1); tp.SetBackgroundColor(1, 1, 1); tp.SetBackgroundOpacity(0.85); ren.AddActor(ta)
    cam = ren.GetActiveCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(*focal); cam.SetViewUp(*up); cam.SetViewAngle(angle)
    ren.ResetCameraClippingRange(); win.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(win); w.Update()
    wr = vtk.vtkPNGWriter(); fn = os.path.join(HERE, "png", fn); wr.SetFileName(fn); wr.SetInputConnection(w.GetOutputPort()); wr.Write(); return fn
cS, cM, cE, cG, cP = (0.30, 0.55, 0.85), (0.55, 0.75, 0.40), (0.85, 0.50, 0.25), (0.85, 0.75, 0.2), (0.95, 0.75, 0.15)
n = 43; L = n * R.PT
S, M, E = R.piece(n, "S"), R.piece(n, "M"), R.piece(21, "E")
# 1: three pieces, the middle one lifted to show the joint
imgs = [render([(S, cS), (M.translate((L, 0, 0)), cM), (E.translate((2 * L + 60, 45, 0)), cE)],
               "RK_01_chain.png", (420, 260, 560), (400, 10, 12), size=(2000, 900), angle=40,
               labels=[("RK-S43 start", (140, 45, 12)), ("RK-M43 middle (print as many as needed)", (430, 45, 12)), ("RK-E end (any length)", (650, 90, 12)),
                       ("slide on sideways", (2 * L + 30, 70, 12))])]
# 2: joint close-up from below (back face), pieces slightly apart
jt = [(S, cS), (M.translate((L, 0, 30)), cM)]
imgs.append(render(jt, "RK_02_joint_back.png", (L - 70, 60, 150), (L + 5, 8, 18), up=(0, 1, 0), angle=40,
                   labels=[("dovetail tongue (S/M +X end)", (L + 8, 8, 24)), ("socket with end wall (M/E -X end): slide on along the face width", (L + 30, 30, 50))]))
# 3: joint assembled with the gauge and the pinion
pin = T.tg07_pinion(+1)
g = R.gauge(1)
items = [(S, cS), (M.translate((L, 0, 0)), cM), (g.translate((L - 4 * R.PT, 1.5, 0)), cG), (pin.translate((L + 45, R.RPL + T.RP, 0)), cP)]
imgs.append(render(items, "RK_03_joint_gauge.png", (L - 40, 160, 190), (L + 10, 20, 12), angle=35,
                   labels=[("joint gauge RK-G8 across the joint", (L - 10, 60, 12)), ("pinion rolls over the joint", (L + 45, 95, 30)), ("joint", (L, 30, 30))]))
print(imgs)

"""Stage 9: renders of the raised MASMAX lettering on the stations (out/renders/lettering_*.png).
The letters are drawn dark only for visibility; they print in the station filament.

    python lettering_render.py
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cadquery as cq, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import legs as L, parts as P
def S(w): return w.val() if isinstance(w, cq.Workplane) else w
stF = S(L.abd_station(False)); stR = S(L.abd_station(True)).mirror("YZ")
capF = S(L.abd_cap(False)); capR = S(L.abd_cap(True)).mirror("YZ")
items = [((0.86, 0.47, 0.16), stF), ((0.86, 0.47, 0.16), stR), ((0.55, 0.58, 0.62), capF), ((0.55, 0.58, 0.62), capR),
         ((0.33, 0.36, 0.40), S(P.tray())), ((0.70, 0.72, 0.75), S(P.top_cover()))]
INK = (0.10, 0.10, 0.12)
for rear in (False, True):
    t = S(L.station_text(rear))
    if rear:
        t = t.mirror("YZ")
    for sol in t.Solids():
        c = sol.Center()
        items.append((INK, sol.translate(cq.Vector(0, 0.06 if c.y > 0 else -0.06, 0))))
def go(fname, pos, focal, size=(2000, 1100), zoom=1.0):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    for col, s in items:
        vs, ts = s.tessellate(0.05, 0.15)
        pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.array([(v.x, v.y, v.z) for v in vs]), deep=True))
        tri = np.array(ts, dtype=np.int64)
        cells = np.hstack([np.full((len(tri), 1), 3, dtype=np.int64), tri]).ravel()
        ca = vtk.vtkCellArray(); ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(cells, deep=True))
        pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
        nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35); nm.SplittingOn()
        mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(nm.GetOutputPort())
        ac = vtk.vtkActor(); ac.SetMapper(mp); pr = ac.GetProperty(); pr.SetColor(*col); pr.SetDiffuse(0.85); pr.SetAmbient(0.2)
        ren.AddActor(ac)
        fe = vtk.vtkFeatureEdges(); fe.SetInputData(pd); fe.BoundaryEdgesOff(); fe.NonManifoldEdgesOff(); fe.ManifoldEdgesOff()
        fe.FeatureEdgesOn(); fe.SetFeatureAngle(40)
        em = vtk.vtkPolyDataMapper(); em.SetInputConnection(fe.GetOutputPort()); em.ScalarVisibilityOff()
        ea = vtk.vtkActor(); ea.SetMapper(em); ea.GetProperty().SetColor(0.05, 0.05, 0.05); ea.GetProperty().SetOpacity(0.5)
        ren.AddActor(ea)
    lk = vtk.vtkLightKit(); lk.AddLightsToRenderer(ren)
    cam = ren.GetActiveCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(*focal); cam.SetViewUp(0, 0, 1)
    ren.ResetCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(*focal); cam.SetViewAngle(30); ren.ResetCameraClippingRange()
    cam.Zoom(zoom)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetSize(*size); win.AddRenderer(ren); win.Render()
    w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(fname); wr.SetInputConnection(w2i.GetOutputPort()); wr.Write()
    from PIL import Image, ImageChops                     # trim the white margin
    im = Image.open(fname).convert("RGB")
    bb = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    if bb:
        im.crop((max(bb[0] - 20, 0), max(bb[1] - 20, 0), min(bb[2] + 20, im.width), min(bb[3] + 20, im.height))).save(fname)
    print(fname)
O = os.path.join(HERE, "out", "renders") + os.sep
go(O + "lettering_left_MAS_MAX.png", (-60, 520, 140), (0, 0, 30))
go(O + "lettering_right_MAS_MAX.png", (60, -520, 140), (0, 0, 30))
go(O + "lettering_front_MAS_closeup.png", (115, 230, 70), (89, 50, 53), size=(1400, 1100))
go(O + "lettering_rear_MAS_closeup.png", (-128, -228, 70), (-100, -46, 53), size=(1400, 1100))

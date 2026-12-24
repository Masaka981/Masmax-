"""Photo-style shaded renders of the CAD model (VTK offscreen) and a PDF book of them.
Run from cnc_router/cad:  python3 render.py   -> ../renders/*.png and ../renders/CNC_3D_renders.pdf"""
import os, sys, math
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import params as P, registry as REG, assembly as A, bom as BOM
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "renders")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- materials (colour, specular, specular power, metallic look)
MAT = {
    "frame":   ((0.13, 0.20, 0.33), 0.35, 30),   # powder-coated steel, dark blue
    "gantry":  ((0.80, 0.33, 0.07), 0.35, 30),   # gantry steel parts painted orange
    "sheet":   ((0.22, 0.24, 0.27), 0.30, 25),   # black-grey painted sheet metal
    "zinc":    ((0.72, 0.74, 0.76), 0.70, 60),   # bright steel / zinc parts
    "rail":    ((0.62, 0.64, 0.67), 0.90, 80),   # ground steel rails, screws, racks
    "block":   ((0.20, 0.32, 0.55), 0.60, 50),   # linear blocks (blue end caps look)
    "motor":   ((0.08, 0.08, 0.09), 0.45, 30),   # black motors
    "alu":     ((0.85, 0.86, 0.88), 0.80, 70),   # aluminium
    "mdf":     ((0.72, 0.56, 0.38), 0.05, 5),    # MDF
    "print":   ((0.98, 0.50, 0.08), 0.25, 20),   # printed parts (orange)
    "print2":  ((0.15, 0.15, 0.15), 0.25, 20),   # dark printed parts
    "spindle": ((0.80, 0.82, 0.85), 0.90, 90),
    "belt":    ((0.05, 0.05, 0.05), 0.10, 5),
    "rubber":  ((0.10, 0.10, 0.10), 0.10, 5),
    "acp":     ((0.80, 0.82, 0.85), 0.55, 40),   # Rev C: Alucobond-type composite panels (silver metallic)
}
def material(pn, sa):
    p = pn[:2]
    if pn in ("BP-09", "BP-10", "BP-11"): return "rail"
    if pn == "BP-24": return "block"
    if pn in ("BP-06", "BP-07"): return "motor"
    if pn in ("BP-16",): return "spindle"
    if pn in ("BP-17", "BP-15", "BP-13", "BP-14", "BP-12", "BP-25"): return "zinc"
    if pn in ("BP-18", "BP-19", "BP-08"): return "zinc"
    if p == "HW": return "zinc"
    if pn in A.ACP_PARTS: return "acp"
    if pn == "FB-07": return "zinc"
    if p == "AN": return "gantry"
    if pn in ("FR-14", "FR-13"): return "rail"                       # running tubes: bare steel, oiled
    if p == "FR" or p == "FB": return "gantry" if sa in (A.SA_GANTRY, A.SA_XCAR) else ("sheet" if sa == A.SA_Z else "frame")
    if p == "SM":
        if pn in ("SM-08", "SM-17", "SM-07", "SM-23"): return "gantry"
        if pn in ("SM-05", "SM-19", "SM-20", "SM-09", "SM-21"): return "sheet"
        return "sheet"
    if p == "AL": return "alu"
    if p == "MD": return "mdf"
    if p == "PP": return "print2" if pn in ("PP-02", "PP-03", "PP-08") else "print"
    return "zinc"

_mesh = {}
def polydata(pn):
    if pn not in _mesh:
        shp = REG.shape(pn)
        bb = shp.BoundingBox(); tol = max(0.05, min(0.5, 0.002 * max(bb.xlen, bb.ylen, bb.zlen)))
        vs, tris = shp.tessellate(tol, 0.3)
        pts = np.array([[v.x, v.y, v.z] for v in vs], float)
        t = np.array(tris, np.int64)
        cells = np.hstack([np.full((len(t), 1), 3, np.int64), t]).ravel()
        pd = vtk.vtkPolyData(); vp = vtk.vtkPoints(); vp.SetData(numpy_to_vtk(pts, deep=True)); pd.SetPoints(vp)
        ca = vtk.vtkCellArray(); ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(cells, deep=True)); pd.SetPolys(ca)
        nf = vtk.vtkPolyDataNormals(); nf.SetInputData(pd); nf.SetFeatureAngle(35); nf.SplittingOn(); nf.ConsistencyOn(); nf.AutoOrientNormalsOff(); nf.Update()
        _mesh[pn] = nf.GetOutput()
    return _mesh[pn]

def actor(it, offset=(0, 0, 0), edges=False):
    m = vtk.vtkPolyDataMapper(); m.SetInputData(polydata(it.pn))
    a = vtk.vtkActor(); a.SetMapper(m)
    col, spec, sp = MAT[material(it.pn, it.sa)]
    pr = a.GetProperty(); pr.SetColor(*col); pr.SetSpecular(spec); pr.SetSpecularPower(sp); pr.SetDiffuse(0.85); pr.SetAmbient(0.18)
    pr.SetInterpolationToPhong()
    mx = vtk.vtkMatrix4x4(); t = it.t + np.asarray(offset, float)
    for i in range(3):
        for j in range(3): mx.SetElement(i, j, it.R[i, j])
        mx.SetElement(i, 3, t[i])
    a.SetUserMatrix(mx)
    return a

def render(insts, fname, view=(1.0, -1.25, 0.75), up=(0, 0, 1), size=(2400, 1600), explode=0.0, sa_off=None, zoom=1.0,
           focus=None, floor=True, labels=None, bg=((0.93, 0.95, 0.98), (0.62, 0.68, 0.76)), style=None):
    """style: optional function(inst, vtkActor) called for every actor (e.g. to grey out parts already fitted)."""
    r = vtk.vtkRenderer(); w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.AddRenderer(r); w.SetSize(*size)
    w.SetMultiSamples(0 if (os.environ.get('NOMS') or style) else 8)
    if style: w.SetAlphaBitPlanes(1); r.SetUseDepthPeeling(1); r.SetMaximumNumberOfPeels(8); r.SetOcclusionRatio(0.0)
    r.GradientBackgroundOn(); r.SetBackground2(*bg[0]); r.SetBackground(*bg[1])
    lo = np.full(3, 1e9); hi = -lo
    for it in insts:
        off = it.ex * explode + (np.asarray(sa_off.get(it.sa, (0, 0, 0))) if sa_off else 0)
        a = actor(it, off)
        if style: style(it, a)
        r.AddActor(a)
        b = a.GetBounds(); lo = np.minimum(lo, b[0::2]); hi = np.maximum(hi, b[1::2])
    if floor:
        pl = vtk.vtkPlaneSource(); c = (lo + hi) / 2; d = (hi - lo).max() * 1.6
        pl.SetOrigin(c[0] - d, c[1] - d, lo[2] - 1); pl.SetPoint1(c[0] + d, c[1] - d, lo[2] - 1); pl.SetPoint2(c[0] - d, c[1] + d, lo[2] - 1)
        fm = vtk.vtkPolyDataMapper(); fm.SetInputConnection(pl.GetOutputPort()); fa = vtk.vtkActor(); fa.SetMapper(fm)
        fa.GetProperty().SetColor(0.80, 0.80, 0.78); fa.GetProperty().SetAmbient(0.35); fa.GetProperty().SetDiffuse(0.6); r.AddActor(fa)
    # lights: key, fill, rim
    r.RemoveAllLights()
    c = (lo + hi) / 2; d = np.linalg.norm(hi - lo)
    for pos, inten, col in (((1.0, -1.4, 1.8), 0.85, (1.0, 0.97, 0.92)), ((-1.6, -0.6, 0.9), 0.40, (0.85, 0.9, 1.0)), ((0.2, 1.6, 1.2), 0.35, (1, 1, 1)),
                            ((0, 0, -1), 0.10, (1, 1, 1))):
        L = vtk.vtkLight(); L.SetPositional(False); L.SetFocalPoint(*c); L.SetPosition(*(c + np.array(pos) * d)); L.SetIntensity(inten); L.SetColor(*col)
        r.AddLight(L)
    # shadows + ambient occlusion for a realistic look
    try:
        if os.environ.get("CNC_SHADOWS"): r.UseShadowsOn()
        if not os.environ.get('NOSSAO'): r.SetUseSSAO(True); r.SetSSAORadius(d * 0.01); r.SetSSAOBias(d * 0.0005); r.SetSSAOKernelSize(64); r.SetSSAOBlur(True)
    except Exception:
        pass
    # FXAA + multisampling renders black on Mesa llvmpipe: multisampling only
    cam = r.GetActiveCamera()
    v = np.asarray(view, float); v /= np.linalg.norm(v)
    cam.SetViewUp(*up); cam.SetViewAngle(15)
    cam.SetFocalPoint(*c); cam.SetPosition(*(c + v * d * 4.5))
    # tight fit: project every actor's bounding-box corners and centre / scale the view to fill 88 %
    corners = []
    acts = r.GetActors(); acts.InitTraversal()
    for _ in range(acts.GetNumberOfItems()):
        b = acts.GetNextActor().GetBounds()
        corners += [(x, y, z) for x in b[0:2] for y in b[2:4] for z in b[4:6]]
    corners = np.array(corners); aspect = size[0] / size[1]
    w.Render()
    for _ in range(10):
        r.ResetCameraClippingRange()
        coord = vtk.vtkCoordinate(); coord.SetCoordinateSystemToWorld()
        pts2 = []
        for p in corners:
            coord.SetValue(*p); x_, y_ = coord.GetComputedDoubleDisplayValue(r); pts2.append((2 * x_ / size[0] - 1, 2 * y_ / size[1] - 1))
        ndc = np.array(pts2)
        lo2, hi2 = ndc.min(0), ndc.max(0); cx, cy = (lo2 + hi2) / 2; ext = max((hi2 - lo2)[0] / 2, (hi2 - lo2)[1] / 2)
        # pan: move focal point and camera together in the view plane
        dist = cam.GetDistance(); hh = dist * math.tan(math.radians(cam.GetViewAngle() / 2))
        vu = np.array(cam.GetViewUp()); dop = np.array(cam.GetDirectionOfProjection()); rt = np.cross(dop, vu)
        shift = rt * cx * hh * aspect + vu * cy * hh
        cam.SetFocalPoint(*(np.array(cam.GetFocalPoint()) + shift)); cam.SetPosition(*(np.array(cam.GetPosition()) + shift))
        if os.environ.get('DEBUGFIT'): print('fit', r.GetSize(), w.GetSize(), lo2, hi2, ext, flush=True)
        cam.Dolly(min(1.5, max(0.5, (0.88 / ext) ** 0.8)))
    cam.Zoom(zoom)
    r.ResetCameraClippingRange()
    w.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(w); f.SetInputBufferTypeToRGB(); f.Update()
    # label projection (world -> display) before closing
    lab2d = []
    if labels:
        coord = vtk.vtkCoordinate(); coord.SetCoordinateSystemToWorld()
        for txt, p in labels:
            coord.SetValue(*p); x, y = coord.GetComputedDoubleDisplayValue(r); lab2d.append((txt, x / size[0], y / size[1]))
    wr = vtk.vtkPNGWriter(); wr.SetFileName(os.path.join(OUT, fname)); wr.SetInputConnection(f.GetOutputPort()); wr.Write()
    w.Finalize()
    return os.path.join(OUT, fname), lab2d


# ---------------------------------------------------------------- book
SA_SHIFT = {A.SA_FRAME: (0, 0, 0), A.SA_BED: (0, 0, 700), A.SA_GANTRY: (0, 0, 1350), A.SA_XCAR: (0, -900, 1750), A.SA_Z: (0, -1750, 1950)}
STUDIO = ((1.0, 1.0, 1.0), (0.78, 0.81, 0.86))

def centre(it, off):
    b = actor(it, off).GetBounds(); return ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2)

def pn_labels(insts, explode=0.0):
    seen, out = set(), []
    for it in insts:
        if it.pn in seen: continue
        seen.add(it.pn); out.append((it.pn, centre(it, it.ex * explode)))
    return out

def main():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Rectangle
    insts = A.build()
    names = {i["pn"]: i["desc"] for i in BOM.items()}
    item = {i["pn"]: i["item"] for i in BOM.items()}
    pages = []
    def add(title, sub, img, labels=None, legend=True):
        pages.append((title, sub, img, labels or [], legend))
    S = (2400, 1600)
    # 1-3 assembled
    p, _ = render(insts, "01_assembled_front_right.png", view=(1.0, -1.35, 0.75), size=S, zoom=1.0, floor=False, bg=STUDIO)
    add("Complete machine", "Rev C (stage 1, Alucobond). Tool at bed centre. 1450 x 2700 bed, 40x40 frame with 100x50 RHS Y rails, bolted ACP gantry boxes (no welding) on 6200-2RS roller units, dual rack-and-pinion Y.", p)
    p, _ = render(insts, "02_assembled_rear_left.png", view=(-1.0, 1.2, 0.8), size=S, zoom=1.0, floor=False, bg=STUDIO)
    add("Complete machine - rear left", "X motor on a 3 x ACP plate with 4 standoffs into the steel backing bars SM-23 (bolted through the ACP side plate); Y drives (motor + 4:1 planetary gearbox) hang under each side box; drag-chain trays.", p)
    p, _ = render(insts, "03_assembled_front_low.png", view=(0.35, -1.0, 0.28), size=S, zoom=1.0, floor=False, bg=STUDIO)
    add("Complete machine - front, low angle", "Twin 100x50 RHS beam, roller-box X carriage, RHS Z column with roller box, 65 mm spindle, dust shoe.", p)
    # 4 full exploded
    sa_lab = []
    for sa in (A.SA_FRAME, A.SA_BED, A.SA_GANTRY, A.SA_XCAR, A.SA_Z):
        its = [i for i in insts if i.sa == sa]
        lo = np.full(3, 1e9); hi = -lo
        for it in its:
            b = actor(it, it.ex * 0.35 + np.asarray(SA_SHIFT[sa])).GetBounds(); lo = np.minimum(lo, b[0::2]); hi = np.maximum(hi, b[1::2])
        sa_lab.append((sa, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + 80)))
    p, lab = render(insts, "04_exploded_full.png", view=(1.0, -1.2, 0.7), size=S, explode=0.35, sa_off=SA_SHIFT, zoom=1.0, floor=False, bg=STUDIO, labels=sa_lab)
    add("Exploded view - complete machine", "Sub-assemblies lifted in build order: frame, bed, Y gantry, X carriage, Z axis.", p, [(t, x, y, True) for t, x, y in lab])
    # 5-9 sub-assemblies exploded with part labels
    for sa, fn, vw, ex, zm, txt in (
            (A.SA_FRAME, "05_frame_exploded.png", (1.0, -1.3, 0.8), 0.6, 1.3, "Welded frame: 40x40 side tubes with 100x50x3 RHS Y rail tubes on top, 9 cross members, 5 stringers, 19 legs, stretchers, diagonals, rack hangers + racks."),
            (A.SA_GANTRY, "06_gantry_exploded.png", (1.0, -1.2, 0.75), 1.0, 1.3, "Doubled-ACP side and top plates, steel inner plate and anti-lift angle, bolted with steel angles; twin RHS beam bolted through clips AN-05 + backing bars SM-23; X ball screw; Y drives (4:1)."),
            (A.SA_XCAR, "07_xcarriage_exploded.png", (1.0, -1.4, 0.6), 1.0, 1.35, "Bolted box of four doubled-ACP (2x4 mm) plates joined by steel angles AN-02, 16 roller units with steel backing pads, ball-nut plate, X limit sensors."),
            (A.SA_Z, "08_z_exploded.png", (-1.0, -1.3, 0.6), 1.0, 1.35, "Fixed RHS Z column on a 65x20 spine; moving doubled-ACP box (steel corner angles) on 12 roller units; SFU1605 + BK12/BF12, NEMA 23, spindle clamp, dust shoe."),
            (A.SA_BED, "09_bed_exploded.png", (1.0, -1.3, 1.0), 1.0, 1.35, "Vacuum plenum (MDF), spoilboard / bleeder (MDF), aluminium edge angles.")):
        its = [i for i in insts if i.sa == sa]
        p, lab = render(its, fn, view=vw, size=S, explode=ex, zoom=0.97, floor=False, bg=STUDIO, labels=pn_labels(its, ex))
        add(f"Exploded view - {sa}", txt, p, [(f"{t}", x, y, False) for t, x, y in lab])
        p, _ = render(its, fn.replace("exploded", "assembled"), view=vw, size=S, zoom=0.97, floor=False, bg=STUDIO)
        add(f"{sa} - assembled", txt, p)
    # close-ups: Y drive and Z/spindle
    ty = P.TRAVEL_Y / 2; foot_c = ty + P.FOOT_C_FROM_TOOL
    near = [i for i in insts if abs(i.t[0] - P.PINION_X) < 420 and abs(i.t[1] - foot_c) < 450 and i.t[2] < 1010]
    yd = [i for i in near if i.pn in ("SM-02", "SM-03", "BP-25", "BP-06", "PP-02", "BP-08", "PP-07",
                                      "SM-01", "SM-04", "SM-08", "SM-12", "SM-17", "SM-18", "BP-24", "HW-12", "BP-09", "FB-04", "FR-01", "FR-14", "AN-01", "FB-07")
          and i.t[0] < 0]
    p, _ = render(yd, "20_y_drive_closeup.png", view=(-1.0, -0.9, 0.35), size=S, zoom=1.0, floor=False, bg=STUDIO)
    add("Close-up - left side box and Y drive", "86HS78 -> 4:1 planetary gearbox (bolted up under the shelf) -> helical pinion m2 20T on the gearbox shaft -> rack. Side box rolls on 10 roller units.", p)
    ydx = [i for i in yd if i.pn in ("SM-02", "SM-03", "BP-25", "BP-06", "PP-02", "BP-08", "PP-07")]
    p, lab = render(ydx, "21_y_drive_exploded.png", view=(-1.0, -0.9, 0.35), size=S, explode=0.6, zoom=1.0, floor=False, bg=STUDIO, labels=pn_labels(ydx, 0.6))
    add("Exploded - left Y drive (4:1 planetary)", "Shelf SM-02 (leg bolted to the side plate, 2 gussets SM-03) carries the gearbox BP-25 underneath (4x M6, spigot Ø52); motor BP-06 under the gearbox, pinion BP-08 on its shaft, guard PP-07 on top.", p, [(t, x, y, False) for t, x, y in lab])
    # roller unit and rail section
    ru = [i for i in insts if i.tag == "RU" and i.sa == A.SA_GANTRY and abs(i.t[1] - (foot_c - P.RU_STATION_Y)) < 60 and i.t[0] < 0]
    sec = ru + [i for i in insts if i.pn in ("FR-14", "FR-01", "FB-04", "BP-09", "SM-01", "SM-04", "SM-08", "SM-17") and i.t[0] < 0 and (i.pn not in ("FR-14", "FR-01", "FB-04", "BP-09") or True)]
    one = A.roller((0, 0, 0), (0, 0, 1), (1, 0, 0), "RU")
    for i in one:                       # explode along the axle so the stack order is visible
        i.ex = np.zeros(3) if i.pn == "SM-18" else np.array([0.0, (110.0 if i.pn == "HW-12" else (-45.0 if i.t[1] < 0 else 45.0)), -35.0])
    p, lab = render(one, "23_roller_unit_exploded.png", view=(1.0, -0.7, -0.45), size=S, explode=1.0, zoom=0.9, floor=False, bg=STUDIO, labels=pn_labels(one, 1.0))
    add("Roller unit (48 used on X, Y and Z)", "SM-18 clevis (welded flat bar 30x4) + 2x 6200-2RS (10x30x9) on an M10 button-head axle in slots: push onto the tube, tighten = preload. Base: 2x M8 to the carrier plate.", p, [(t, x, y, False) for t, x, y in lab])
    zz = [i for i in insts if i.sa in (A.SA_Z, A.SA_XCAR)]
    p, _ = render(zz, "22_z_spindle_closeup.png", view=(0.9, -1.2, 0.45), size=S, zoom=1.0, floor=False, bg=STUDIO)
    add("Close-up - X carriage, Z axis and spindle", "Z roller box on the fixed RHS column, SFU1605 + NEMA 23 on the column top, 65 mm spindle in cast clamp, printed dust shoe.", p)
    # ---- PDF
    leg = [("Frame (painted steel)", "frame"), ("Alucobond (ACP) panels", "acp"), ("Steel angles / brackets (painted)", "gantry"), ("Steel sheet parts", "sheet"), ("Running tubes, screws, racks", "rail"),
           ("6200-2RS bearings", "block"), ("Motors", "motor"), ("Aluminium", "alu"), ("MDF bed", "mdf"), ("3D-printed", "print"), ("Bought steel parts", "zinc")]
    with PdfPages(os.path.join(OUT, "CNC_3D_renders.pdf")) as pdf:
        # cover
        for k, (title, sub, img, labels, legend) in enumerate(pages, 1):
            fig = plt.figure(figsize=(16.54, 11.69))   # A3 landscape
            ax = fig.add_axes([0.02, 0.09, 0.96, 0.82]); ax.imshow(plt.imread(img)); ax.axis("off")
            H, W = plt.imread(img).shape[:2]
            for (t, x, y, big) in labels:
                if not (0 <= x <= 1 and 0 <= y <= 1): continue
                px, py = x * W, (1 - y) * H
                if big:
                    ax.text(px, py, t, fontsize=14, weight="bold", ha="center", va="bottom", bbox=dict(fc="white", ec="0.2", lw=0.8, alpha=0.9))
                else:
                    dx, dy = px - W / 2, py - H / 2; n = math.hypot(dx, dy) or 1
                    tx, ty = px + dx / n * 60, py + dy / n * 60
                    ax.annotate(f"{item.get(t, '')}  {t}", xy=(px, py), xytext=(tx, ty), fontsize=7.5, ha="center",
                                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="0.3", lw=0.5, alpha=0.92),
                                arrowprops=dict(arrowstyle="-", lw=0.5, color="0.2"))
            fig.text(0.02, 0.965, title, fontsize=20, weight="bold")
            fig.text(0.02, 0.935, sub, fontsize=11, color="0.25")
            fig.text(0.98, 0.965, f"DIY 4x8 CNC Router  |  3D renders  |  page {k} of {len(pages)}", fontsize=10, ha="right", color="0.3")
            if legend:
                x0 = 0.02
                for nm, mk in leg:
                    fig.patches.append(Rectangle((x0, 0.045), 0.012, 0.018, transform=fig.transFigure, fc=MAT[mk][0], ec="0.3", lw=0.4))
                    fig.text(x0 + 0.015, 0.049, nm, fontsize=7.5); x0 += 0.098
            fig.text(0.02, 0.015, "Rendered directly from the CAD model (cad/assembly.py). Labels: BOM item number and part number. Colours show the intended finishes; bought parts are simplified envelopes.",
                     fontsize=8, color="0.35")
            pdf.savefig(fig, dpi=150); plt.close(fig)
    print("pages", len(pages))

if __name__ == "__main__":
    main()

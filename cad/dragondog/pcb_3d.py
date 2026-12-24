"""DragonDog main board: 3D model (CadQuery -> STEP) and rendered views (VTK, off-screen).

  out/pcb/DragonDog_MainBoard_3D.step   board + all parts (simplified bodies, real footprint positions / heights)
  out/pcb/pcb_3d_top.png                 3D view from the front-left, above
  out/pcb/pcb_3d_bottom.png              3D view from below (copper, tinned pads)
  out/pcb/pcb_3d_eyes.png                head with the two red 5 mm eye LEDs in their sockets + LED cable

Part bodies are simplified (boxes / cylinders) at the real footprint positions and the heights used for the
16 mm component envelope under the shelf (params: PCB + 16 mm). Board textures come from pcb_outputs.py.
"""
import math
import os

import numpy as np
import cadquery as cq

import pcb

OUT = pcb.OUT
T = 1.6                                   # board thickness (params.PCB_T)

COL = {"board": (0.12, 0.42, 0.23), "black": (0.08, 0.08, 0.09), "nano": (0.10, 0.32, 0.70), "gold": (0.85, 0.68, 0.25),
       "silver": (0.78, 0.78, 0.80), "term": (0.15, 0.55, 0.32), "adapter": (0.42, 0.20, 0.55), "res": (0.86, 0.76, 0.56),
       "cap_blue": (0.10, 0.22, 0.55), "cap_y": (0.90, 0.72, 0.20), "red": (0.85, 0.06, 0.05), "chip": (0.13, 0.13, 0.14),
       "white": (0.92, 0.92, 0.90), "elco47": (0.15, 0.15, 0.17), "copper": (0.80, 0.50, 0.25), "head": (0.42, 0.50, 0.44),
       "wire_r": (0.80, 0.10, 0.10), "wire_k": (0.12, 0.12, 0.12), "wire_w": (0.92, 0.92, 0.92)}


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)).val()


def zcyl(d, x, y, z0, z1):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0)).val()


def cyl_axis(d, p0, p1):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    v = p1 - p0
    L = float(np.linalg.norm(v))
    return cq.Solid.makeCylinder(d / 2, L, cq.Vector(*p0), cq.Vector(*(v / L)))


def sphere(r, c):
    return cq.Workplane("XY").sphere(r).translate(c).val()


ITEMS = []                                # (name, solid, colour)


def add(name, solid, col):
    ITEMS.append((name, solid, col))


def pin_row(pads, top=8.5 + 2.5, base=2.5, base_col="black", plastic=True):
    for pd in pads:
        add("pin", box(pd.x - 0.32, pd.x + 0.32, pd.y - 0.32, pd.y + 0.32, -2.5, T + top), "gold")
        if plastic:
            add("hdr", box(pd.x - 1.27, pd.x + 1.27, pd.y - 1.27, pd.y + 1.27, T, T + base), base_col)


def build():
    ITEMS.clear()
    b = box(0, pcb.BW, 0, pcb.BH, 0, T)
    for pd in pcb.PADS:
        b = b.cut(zcyl(pd.drill, pd.x, pd.y, -1, T + 1))
    add("board", b, "board")
    P = pcb.BY_REF
    # --- Nano on two female headers
    n = P["U1"]
    rows = {}
    for pd in n.pads:
        rows.setdefault(round(pd.y, 2), []).append(pd)
    for y, pads in rows.items():
        xs = [p.x for p in pads]
        add("socket", box(min(xs) - 1.27, max(xs) + 1.27, y - 1.27, y + 1.27, T, T + 8.5), "black")
    x0, x1 = pcb.NANO_U1 - 3.8, pcb.NANO_U1 + 14 * 2.54 + 3.8
    yc = pcb.NANO_V1 + 7.62
    zb = T + 8.5 + 2.5
    add("nano", box(x0, x1, yc - 9.25, yc + 9.25, zb, zb + 1.6), "nano")
    for y, pads in rows.items():
        for pd in pads:
            add("npin", box(pd.x - 0.32, pd.x + 0.32, pd.y - 0.32, pd.y + 0.32, T + 6.0, zb + 2.0), "gold")
    chip = cq.Workplane("XY").rect(7.0, 7.0).extrude(1.1).rotate((0, 0, 0), (0, 0, 1), 45).translate((x0 + 20.0, yc, zb + 1.6)).val()
    add("atmega", chip, "chip")
    add("ch340", box(x0 + 30.5, x0 + 34.5, yc - 3.0, yc + 3.0, zb + 1.6, zb + 3.0), "chip")
    add("usb", box(x1 - 7.6, x1 + 1.6, yc - 3.9, yc + 3.9, zb + 1.6, zb + 5.6), "silver")
    add("reg", box(x0 + 6.0, x0 + 9.5, yc - 3.2, yc + 3.2, zb - 1.6, zb), "chip")
    add("btn", box(x0 + 25.0, x0 + 28.0, yc - 1.5, yc + 1.5, zb + 1.6, zb + 3.1), "white")
    # --- PCA9685 adapter in DIP-28 socket
    u = P["U2"]
    ux = (pcb.U_PCA_A + pcb.U_PCA_B) / 2
    uy0, uy1 = pcb.vi(0) - 1.9, pcb.vi(13) + 1.9
    add("dipsock", box(pcb.U_PCA_B - 1.3, pcb.U_PCA_A + 1.3, uy0, uy1, T, T + 4.2), "black")
    add("adapter", box(pcb.U_PCA_B - 1.6, pcb.U_PCA_A + 1.6, uy0 + 0.3, uy1 - 0.3, T + 7.2, T + 8.8), "adapter")
    for pd in u.pads:
        add("apin", box(pd.x - 0.32, pd.x + 0.32, pd.y - 0.32, pd.y + 0.32, T + 3.0, T + 10.3), "gold")
    add("tssop", box(ux - 2.2, ux + 2.2, (uy0 + uy1) / 2 - 4.9, (uy0 + uy1) / 2 + 4.9, T + 8.8, T + 9.9), "chip")
    # --- resistor networks
    for ref in ("RN1", "RN2"):
        r = P[ref]
        x0_, y0_, x1_, y1_ = r.body_world()
        add(ref, box(x0_ + 0.2, x1_ - 0.2, y0_ + 0.4, y1_ - 0.4, T + 0.6, T + 4.6), "black")
    # --- servo headers + other pin headers
    for c in range(16):
        pin_row(P[f"J{10 + c}"].pads)
    pin_row(P["J5"].pads)
    pin_row(P["J6"].pads)
    pin_row(P["J7"].pads)
    pin_row(P["JP1"].pads)
    jp = P["JP1"].pads
    for a, bb in ((0, 1), (2, 3)):
        pa, pb = jp[a], jp[bb]
        add("shunt", box(min(pa.x, pb.x) - 1.25, max(pa.x, pb.x) + 1.25, min(pa.y, pb.y) - 1.25, max(pa.y, pb.y) + 1.25,
                         T + 4.6, T + 10.6), "red")
    # --- screw terminals
    for ref in ("J1", "J2", "J3", "J4"):
        r = P[ref]
        x0_, y0_, x1_, y1_ = r.body_world()
        add(ref, box(x0_, x1_, y0_, y1_, T, T + 10.0), "term")
        for pd in r.pads:
            add("screw", zcyl(3.4, pd.x, pd.y, T + 10.0, T + 10.4), "silver")
            # wire entry hole on the -y side of the part frame
            dx, dy = pcb._rot(0, -4.1, r.rot)
            add("entry", box(pd.x + dx - 1.6 - abs(dy) * 0, pd.x + dx + 1.6, pd.y + dy - 0.2 - 1.4 * (abs(dx) > 0),
                             pd.y + dy + 0.2 + 1.4 * (abs(dx) > 0), T + 3.0, T + 6.0), "black")
    # --- LM2940 lying flat + M3 screw
    r = P["U3"]
    p1 = r.pads[0]
    add("to220_body", box(p1.x + 2.54 - 5.1, p1.x + 2.54 + 5.1, p1.y + 3.8, p1.y + 13.0, T + 1.3, T + 4.6), "black")
    tab = box(p1.x + 2.54 - 5.1, p1.x + 2.54 + 5.1, p1.y + 3.8, p1.y + 19.4, T, T + 1.3).cut(zcyl(3.6, p1.x + 2.54, p1.y + 16.6, 0, 5))
    add("to220_tab", tab, "silver")
    add("m3", zcyl(5.5, p1.x + 2.54, p1.y + 16.6, T + 1.3, T + 3.3), "silver")
    for pd in r.pads[:3]:
        add("lead", box(pd.x - 0.4, pd.x + 0.4, pd.y - 0.25, p1.y + 3.8, T + 2.6, T + 3.0), "silver")
        add("lead2", box(pd.x - 0.4, pd.x + 0.4, pd.y - 0.25, pd.y + 0.25, -1.5, T + 3.0), "silver")
    # --- electrolytics + ceramics
    for ref, dia, h, col in (("C5", 10.0, 12.5, "cap_blue"), ("C6", 10.0, 12.5, "cap_blue"), ("C2", 6.3, 11.0, "elco47")):
        r = P[ref]
        cx = (r.pads[0].x + r.pads[1].x) / 2
        cy = (r.pads[0].y + r.pads[1].y) / 2
        add(ref, zcyl(dia, cx, cy, T + 0.5, T + h - 0.5), col)
        add(ref + "top", zcyl(dia - 1.0, cx, cy, T + h - 0.5, T + h), "silver")
        # minus stripe (towards pin 2)
        p2 = r.pads[1]
        ang = math.atan2(p2.y - cy, p2.x - cx)
        sx, sy = cx + (dia / 2 - 0.15) * math.cos(ang), cy + (dia / 2 - 0.15) * math.sin(ang)
        add(ref + "stripe", zcyl(1.4, sx, sy, T + 0.6, T + h - 0.6), "white")
    for ref, col in (("C1", "cap_y"), ("C3", "cap_y"), ("C4", "cap_y")):
        r = P[ref]
        a, c = r.pads
        cx, cy = (a.x + c.x) / 2, (a.y + c.y) / 2
        horiz = abs(a.x - c.x) > abs(a.y - c.y)
        w, d = (4.6, 2.4) if horiz else (2.4, 4.6)
        add(ref, box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, T + 1.5, T + 5.5), col)
    # --- standing resistors (body over pin 1, wire back to pin 2)
    for ref in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "D3"):
        r = P[ref]
        a, c = r.pads
        if ref == "D3":                                    # DO-41 Schottky, cathode band at the top
            add(ref, zcyl(2.7, a.x, a.y, T + 1.0, T + 6.2), "chip")
            add(ref + "band", zcyl(2.8, a.x, a.y, T + 5.4, T + 6.0), "silver")
        else:
            add(ref, zcyl(2.4, a.x, a.y, T + 1.0, T + 7.5), "res")
            for k, colr in enumerate(("red", "black", "gold")):
                add(ref + "band", zcyl(2.5, a.x, a.y, T + 5.6 - 1.4 * k, T + 6.1 - 1.4 * k), colr if colr != "black" else "chip")
        add(ref + "w1", cyl_axis(0.6, (c.x, c.y, T), (c.x, c.y, T + 9.0)), "silver")
        add(ref + "w2", cyl_axis(0.6, (a.x, a.y, T + 9.0), (c.x, c.y, T + 9.0)), "silver")
        add(ref + "w3", cyl_axis(0.6, (a.x, a.y, T + 7.5), (a.x, a.y, T + 9.0)), "silver")
    # --- Q1 IRLU024N I-PAK standing (pins along v): body 6.6 x 2.3 x 6.1, drain tab on the +u face
    q = P["Q1"].pads
    qv0, qv1 = q[0].y - 1.01, q[2].y + 1.01
    add("Q1", box(q[0].x - 1.15, q[0].x + 0.85, qv0, qv1, T + 2.4, T + 8.5), "black")
    add("Q1tab", box(q[0].x + 0.85, q[0].x + 1.35, qv0, qv1, T + 2.4, T + 9.5), "silver")
    for pd in q:
        add("Q1lead", box(pd.x - 0.3, pd.x + 0.3, pd.y - 0.4, pd.y + 0.4, -1.5, T + 2.4), "silver")
    # --- wire link W1
    a, c = P["W1"].pads
    add("W1a", cyl_axis(0.6, (a.x, a.y, T), (a.x, a.y, T + 1.0)), "silver")
    add("W1b", cyl_axis(0.6, (c.x, c.y, T), (c.x, c.y, T + 1.0)), "silver")
    add("W1c", cyl_axis(0.6, (a.x, a.y, T + 1.0), (c.x, c.y, T + 1.0)), "silver")
    return ITEMS


def eye_parts():
    """Head (head frame) + two red 5 mm LEDs in the eye sockets + their 3-core cable to the left cheek slot."""
    import head_tail as HT
    items = [("head", HT.head_solid(), "head")]
    for side in (1, -1):
        y0 = side * 13.9
        def yc(a, b, d):
            return cyl_axis(d, (42, side * a, 6.5), (42, side * b, 6.5))
        items.append(("flange", yc(13.9, 14.9, 5.8), "red"))
        items.append(("body", yc(14.9, 20.0, 5.0), "red"))
        items.append(("dome", sphere(2.5, (42, side * 20.0, 6.5)), "red"))
        # leads bent towards the cable
        items.append(("lead_a", cyl_axis(0.5, (42, side * 13.9, 7.8), (42, side * 10.0, 7.8)), "silver"))
        items.append(("lead_k", cyl_axis(0.5, (42, side * 13.9, 5.2), (42, side * 10.0, 5.2)), "silver"))
    # cable: from both LEDs to the left cheek slot (x -9..1, z 10.2-14.2, at y = CHEEK_Y)
    pts_l = [(42, 10.0, 7.8), (20, 6.0, 12.0), (-4, HT.CHEEK_Y - 2.0, 12.2), (-4, HT.CHEEK_Y + 6.0, 12.2)]
    pts_r = [(42, -10.0, 7.8), (30, -4.0, 10.0), (20, 4.0, 12.6), (-4, HT.CHEEK_Y - 2.0, 12.8), (-4, HT.CHEEK_Y + 6.0, 12.8)]
    pts_g = [(42, 10.0, 5.2), (20, 5.0, 11.0), (-4, HT.CHEEK_Y - 2.0, 11.6), (-4, HT.CHEEK_Y + 6.0, 11.6)]
    pts_g2 = [(42, -10.0, 5.2), (30, -3.0, 9.0), (20, 5.0, 11.0)]
    for pts, col in ((pts_l, "wire_r"), (pts_r, "wire_w"), (pts_g, "wire_k"), (pts_g2, "wire_k")):
        for p0, p1 in zip(pts[:-1], pts[1:]):
            items.append(("wire", cyl_axis(0.9, p0, p1), col))
    return items


# ===================================================================== rendering
def mesh(solid, tol=0.05):
    vs, ts = solid.tessellate(tol, 0.25)
    return np.array([(v.x, v.y, v.z) for v in vs], float), np.array(ts, np.int64)


def render(items, path, cam_pos, focal, view_up=(0, 0, 1), size=(2400, 1500), textures=None, opac=None, zoom=1.0,
           glow=("red",)):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    ren = vtk.vtkRenderer()
    ren.GradientBackgroundOn()
    ren.SetBackground(0.80, 0.84, 0.88)
    ren.SetBackground2(0.98, 0.98, 0.99)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    lk = vtk.vtkLightKit()
    lk.SetKeyLightIntensity(0.9)
    lk.AddLightsToRenderer(ren)
    by_col = {}
    for name, s, col in items:
        if name == "board" and textures:
            continue
        v, t = mesh(s, 0.03 if name not in ("head",) else 0.1)
        by_col.setdefault(col, []).append((v, t))
    for col, lst in by_col.items():
        off = 0
        V, TT = [], []
        for v, t in lst:
            V.append(v)
            TT.append(t + off)
            off += len(v)
        V, TT = np.vstack(V), np.vstack(TT)
        pts = vtk.vtkPoints()
        pts.SetData(numpy_to_vtk(V, deep=True))
        cells = np.hstack([np.full((len(TT), 1), 3, np.int64), TT]).ravel()
        ca = vtk.vtkCellArray()
        ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(cells, deep=True))
        pd = vtk.vtkPolyData()
        pd.SetPoints(pts)
        pd.SetPolys(ca)
        nm = vtk.vtkPolyDataNormals()
        nm.SetInputData(pd)
        nm.SetFeatureAngle(35)
        nm.SplittingOn()
        mp = vtk.vtkPolyDataMapper()
        mp.SetInputConnection(nm.GetOutputPort())
        ac = vtk.vtkActor()
        ac.SetMapper(mp)
        pr = ac.GetProperty()
        pr.SetColor(*COL[col])
        pr.SetSpecular(0.35 if col in ("silver", "gold", "copper") else 0.15)
        pr.SetSpecularPower(30)
        if col in glow:
            pr.SetAmbient(0.55)
            pr.SetDiffuse(0.8)
        if opac and col in opac:
            pr.SetOpacity(opac[col])
        ren.AddActor(ac)
    if textures:
        # board: green edge box + textured top and bottom faces
        for (z, img, mirror) in ((T + 0.012, textures[0], False), (-0.012, textures[1], True)):
            ps = vtk.vtkPlaneSource()
            if mirror:
                ps.SetOrigin(pcb.BW, 0, z); ps.SetPoint1(0, 0, z); ps.SetPoint2(pcb.BW, pcb.BH, z)
            else:
                ps.SetOrigin(0, 0, z); ps.SetPoint1(pcb.BW, 0, z); ps.SetPoint2(0, pcb.BH, z)
            rd = vtk.vtkPNGReader()
            rd.SetFileName(img)
            tx = vtk.vtkTexture()
            tx.SetInputConnection(rd.GetOutputPort())
            tx.InterpolateOn()
            mp = vtk.vtkPolyDataMapper()
            mp.SetInputConnection(ps.GetOutputPort())
            ac = vtk.vtkActor()
            ac.SetMapper(mp)
            ac.SetTexture(tx)
            ac.GetProperty().SetAmbient(0.25)
            ren.AddActor(ac)
        edge = [it for it in items if it[0] == "board"][0][1]
        v, t = mesh(edge, 0.05)
        pts = vtk.vtkPoints()
        pts.SetData(numpy_to_vtk(v, deep=True))
        cells = np.hstack([np.full((len(t), 1), 3, np.int64), t]).ravel()
        ca = vtk.vtkCellArray()
        ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(cells, deep=True))
        pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
        mp = vtk.vtkPolyDataMapper(); mp.SetInputData(pd)
        ac = vtk.vtkActor(); ac.SetMapper(mp); ac.GetProperty().SetColor(0.85, 0.82, 0.62)
        ren.AddActor(ac)
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(*focal)
    cam.SetPosition(*cam_pos)
    cam.SetViewUp(*view_up)
    cam.SetViewAngle(24)
    ren.ResetCameraClippingRange()
    cam.Zoom(zoom)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.Update()
    wr = vtk.vtkPNGWriter()
    wr.SetFileName(path)
    wr.SetInputConnection(w2i.GetOutputPort())
    wr.Write()


def annotate(path, title, lines):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    img = plt.imread(path)
    h, w = img.shape[:2]
    fig = plt.figure(figsize=(w / 200, h / 200), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img)
    ax.axis("off")
    ax.text(30, 60, title, fontsize=15, weight="bold", color="#1a1a1a", va="top")
    for k, s in enumerate(lines):
        ax.text(30, 150 + k * 55, s, fontsize=9.5, color="#333333", va="top")
    fig.savefig(path, dpi=200)
    plt.close(fig)


def export_step(items, path):
    asm = cq.Assembly(name="DragonDog_MainBoard")
    for k, (name, s, col) in enumerate(items):
        c = COL[col]
        asm.add(s, name=f"{name}_{k}", color=cq.Color(c[0], c[1], c[2], 1.0))
    asm.save(path)


def main():
    items = build()
    export_step(items, os.path.join(OUT, "DragonDog_MainBoard_3D.step"))
    tex = (os.path.join(OUT, "tex_top.png"), os.path.join(OUT, "tex_bottom.png"))
    c = (pcb.BW / 2, pcb.BH / 2, 4.0)
    p = os.path.join(OUT, "pcb_3d_top.png")
    render(items, p, (c[0] + 120, c[1] - 165, 150), c, textures=tex, zoom=1.05)
    annotate(p, "DragonDog main board rev 2 - 3D view (parts side)",
             ["105 x 70 mm, single layer, all THT.  Front of the robot = right (servo headers ch 0-7), rear = left (ch 8-15).",
              "Arduino Nano on sockets (USB to the front), PCA9685 on a DIP-28 adapter, LM2940 lying flat, eye header J6 (EYE_R, EYE_L, GND), pump driver Q1 + J7 (behind the Nano)."])
    p = os.path.join(OUT, "pcb_3d_bottom.png")
    render(items, p, (c[0] - 70, c[1] - 175, -185), (c[0] + 4, c[1] + 6, 22), textures=tex, zoom=0.9)
    annotate(p, "Bottom (solder side): one copper layer, GND pour, 1.8-2.0 mm servo rails",
             ["All copper on the bottom; holes non-plated.  Pads >= 3.3 mm away from the tray ledges under the long edges."])
    eitems = eye_parts()
    p = os.path.join(OUT, "pcb_3d_eyes.png")
    render(eitems, p, (175, 150, 95), (35, 0, 4), size=(2200, 1500), opac={"head": 0.30}, zoom=1.1)
    annotate(p, "Eyes: two red 5 mm LEDs in the head eye sockets (head shown transparent)",
             ["Sockets at (42, +/-20.5, 6.5) in the head frame (existing CAD); leads to a 3-core cable out of the left cheek slot,",
              "through the yaw yoke to J6 on the main board. Left eye = D1 on D5, right eye = D2 on D6, 330 R each (9 mA), PWM brightness."])
    print("3D done")


if __name__ == "__main__":
    main()

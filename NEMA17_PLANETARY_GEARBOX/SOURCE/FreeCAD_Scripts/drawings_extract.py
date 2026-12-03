"""PHASE 8a - orthographic projections with hidden-line removal (FreeCAD TechDraw.projectEx).

For each component and assembly the solids are projected (exact HLR on the B-rep) and the
visible / hidden edges and section faces are written as 2-D polylines to
SOURCE/build/drawings/*.json.  render_drawings.py turns them into dimensioned PDF sheets.
Run: freecadcmd drawings_extract.py [name ...]
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import FreeCAD as App
import Part
import TechDraw

import gb_params
import parts
import assembly
import components

V = App.Vector
G = gb_params.load()
OUT = os.path.join(gb_params.PROJECT, "SOURCE", "build", "drawings")
os.makedirs(OUT, exist_ok=True)


def mat_rows(r, u, v):
    m = App.Matrix()
    m.A11, m.A12, m.A13 = r
    m.A21, m.A22, m.A23 = u
    m.A31, m.A32, m.A33 = v
    return m


S3, S2, S6 = math.sqrt(3), math.sqrt(2), math.sqrt(6)
VIEWS = {
    "top": mat_rows((1, 0, 0), (0, 1, 0), (0, 0, 1)),                 # looking down -Z
    "bottom": mat_rows((1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "front": mat_rows((1, 0, 0), (0, 0, 1), (0, -1, 0)),               # viewer at -Y
    "right": mat_rows((0, 1, 0), (0, 0, 1), (1, 0, 0)),                # viewer at +X
    "iso": mat_rows((1 / S2, 1 / S2, 0), (-1 / S6, 1 / S6, 2 / S6), (1 / S3, -1 / S3, 1 / S3)),
}


def polylines(shape, defl=0.02):
    out = []
    if shape is None or shape.isNull():
        return out
    for e in shape.Edges:
        try:
            pts = e.discretize(Deflection=defl)
        except Exception:
            continue
        if len(pts) >= 2:
            out.append([(round(p.x, 4), round(p.y, 4)) for p in pts])
    return out


def project(shape, view, hidden=True):
    s = shape.copy()
    s.transformShape(VIEWS[view])
    r = TechDraw.projectEx(s, V(0, 0, 1))
    vis = []
    for k in (0, 1, 3):          # sharp, smooth, outline (silhouette)
        vis += polylines(r[k])
    hid = []
    if hidden:
        for k in (5, 6, 8):
            hid += polylines(r[k])
    bb = s.optimalBoundingBox() if hasattr(s, "optimalBoundingBox") else s.BoundBox
    return dict(visible=vis, hidden=hid, bbox=[bb.XMin, bb.XMax, bb.YMin, bb.YMax])


def section_front(shape, keep_pos_y=True):
    """Half-section on the XZ plane, viewed from -Y (front)."""
    cutter = Part.makeBox(1000, 1000, 1000, V(-500, -1000, -500))      # removes y < 0
    cut = shape.cut(cutter)
    if cut.isNull() or not cut.Solids or cut.Volume < 1e-6:
        return dict(visible=[], hidden=[], bbox=[0, 0, 0, 0], section_faces=[])
    d = project(cut, "front", hidden=False)
    faces = []
    for f in cut.Faces:
        if isinstance(f.Surface, Part.Plane) and abs(f.BoundBox.YMin) < 1e-6 and abs(f.BoundBox.YMax) < 1e-6:
            loops = []
            for w in f.Wires:
                pts = w.discretize(Deflection=0.02)
                loops.append([(round(p.x, 4), round(p.z, 4)) for p in pts])
            faces.append(loops)
    d["section_faces"] = faces
    return d


def comp_views(key, shape):
    c = next(x for x in components.all_printed() if x["key"] == key)
    shp = shape
    if c.get("frame") == "local" or key.startswith("cal_"):
        pass
    views = {}
    if key in ("planet_pin", "output_shaft"):
        views["front"] = project(shp, "front")
        views["right"] = project(shp, "right")
        views["top"] = project(shp, "top")
    else:
        views["top"] = project(shp, "top")
        views["section"] = section_front(shp)
    views["iso"] = project(shp, "iso", hidden=False)
    bb = shp.optimalBoundingBox()
    return dict(key=key, id=c["id"], name=c["name"], qty=c["qty"], desc=c["desc"], views=views,
                bbox3d=[bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax], volume=shp.Volume)


def assembly_views():
    base = assembly.build_base_shapes(G)
    items = assembly.assembly_items(G, base, 0.0, motor=False, hardware=True)
    out = {}
    # general arrangement: half section + top + iso, each item separately so balloons can find them
    sec = []
    for it in items:
        d = section_front(it["shape"])
        if d["visible"] or d["section_faces"]:
            sec.append(dict(name=it["name"], key=it["key"], color=it["color"], **d))
    top = Part.makeCompound([it["shape"] for it in items])
    out["GA"] = dict(section=sec, top=project(top, "top", hidden=False),
                     iso=project(top, "iso", hidden=False))
    # motor mounted interface drawing
    items_m = assembly.assembly_items(G, base, 0.0, motor=True, hardware=True)
    comp_m = Part.makeCompound([it["shape"] for it in items_m])
    out["MOTOR"] = dict(front=project(comp_m, "front", hidden=False), right=project(comp_m, "right", hidden=False),
                        top=project(comp_m, "top", hidden=False))
    # exploded iso, per item (for balloons)
    ex = assembly.explode(items_m)
    exv = []
    comp_e = Part.makeCompound([it["shape"] for it in ex])
    whole = project(comp_e, "iso", hidden=False)
    for it in ex:
        c = it["shape"].BoundBox.Center
        p = VIEWS["iso"].multiply(c)
        exv.append(dict(name=it["name"], key=it["key"], anchor=(p.x, p.y)))
    out["EXPLODED"] = dict(iso=whole, items=exv)
    # item anchors for GA balloons (section plane)
    anchors = {}
    for it in items:
        bb = it["shape"].BoundBox
        anchors[it["name"]] = [bb.XMin, bb.XMax, bb.ZMin, bb.ZMax]
    out["anchors"] = anchors
    return out


def main(sel):
    t0 = time.time()
    for c in components.all_printed():
        if sel and c["key"] not in sel:
            continue
        shp = getattr(parts, c["builder"])(G)
        d = comp_views(c["key"], shp)
        json.dump(d, open(os.path.join(OUT, f"{c['id']}_{c['name']}.json"), "w"))
        print(f"  {c['name']:40s} {time.time() - t0:6.1f}s", flush=True)
    if not sel or "assembly" in sel:
        d = assembly_views()
        json.dump(d, open(os.path.join(OUT, "assembly.json"), "w"))
        print(f"  assembly {time.time() - t0:6.1f}s", flush=True)


main([a for a in sys.argv[1:] if not a.endswith(".py")])

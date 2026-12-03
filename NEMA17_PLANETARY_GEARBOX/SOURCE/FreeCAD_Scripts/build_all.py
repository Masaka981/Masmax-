"""PHASES 2-5 and 7 - build every part and assembly, save FCStd, export STEP and STL.

Run:  freecadcmd build_all.py        (from any directory)
Outputs go into the project tree (CAD/, STEP/, STL/) plus SOURCE/build/ for
intermediate data (render meshes, part metadata).
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
for p in (HERE, os.path.join(os.getcwd(), "SOURCE", "FreeCAD_Scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import FreeCAD as App
import Part
import Mesh
import MeshPart
import Import

import gb_params
import parts
import assembly
import components

V = App.Vector
G = gb_params.load()
PRJ = gb_params.PROJECT
BUILD = os.path.join(PRJ, "SOURCE", "build")
RENDER = os.path.join(BUILD, "render")
for d in (BUILD, RENDER):
    os.makedirs(d, exist_ok=True)


def log(*a):
    print(*a, flush=True)


def path(*p):
    full = os.path.join(PRJ, *p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    return full


def flat_params(d, prefix=""):
    out = []
    for k, v in d.items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict):
            out += flat_params(v, prefix + k + ".")
        else:
            out.append((prefix + k, v))
    return out


def add_param_sheet(doc):
    sh = doc.addObject("Spreadsheet::Sheet", "Parameters")
    sh.set("A1", "parameter")
    sh.set("B1", "value")
    raw = json.load(open(gb_params.PARAM_FILE))
    for i, (k, v) in enumerate(flat_params(raw), start=2):
        sh.set(f"A{i}", k)
        sh.set(f"B{i}", "'" + str(v) if isinstance(v, str) or v is None else str(v))
    return sh


def save_part_doc(name, shape, desc, fpath):
    doc = App.newDocument(name)
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    o.addProperty("App::PropertyString", "Description", "Gearbox").Description = desc
    o.addProperty("App::PropertyString", "Material", "Gearbox").Material = "PLA"
    o.addProperty("App::PropertyString", "Generator", "Gearbox").Generator = \
        "SOURCE/FreeCAD_Scripts/build_all.py from SOURCE/Parameter_Configuration/gearbox_parameters.json"
    add_param_sheet(doc)
    doc.recompute()
    doc.saveAs(fpath)
    Import.export([o], fpath.replace(".FCStd", ".step").replace(os.sep + "CAD" + os.sep + "Individual_Parts",
                                                                 os.sep + "STEP" + os.sep + "Individual_Components"))
    App.closeDocument(doc.Name)


def mesh_of(shape):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=G.P.export.stl_linear_deflection,
                                  AngularDeflection=math.radians(G.P.export.stl_angular_deflection_deg),
                                  Relative=False)


def print_orient(shape, code):
    s = shape.copy()
    if code == components.FLIP:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    elif code == components.LAY_FLAT_NEG_Y:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    bb = s.optimalBoundingBox()
    s.translate(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, -bb.ZMin))
    return s


def save_assembly(items, fname, title, label):
    doc = App.newDocument(fname)
    grp = doc.addObject("App::Part", "Gearbox")
    grp.Label = title
    objs = []
    for it in items:
        o = doc.addObject("Part::Feature", it["name"])
        # store base shape + placement where possible (animation macro moves placements)
        if "explode_offset" in it or it.get("sectioned"):
            o.Shape = it["shape"]
        else:
            o.Shape = it["base"]
            o.Placement = it["placement"]
        o.addProperty("App::PropertyString", "Group_", "Gearbox").Group_ = it["group"]
        o.addProperty("App::PropertyColor", "DisplayColor", "Gearbox").DisplayColor = it["color"]
        grp.addObject(o)
        objs.append(o)
    add_param_sheet(doc)
    doc.recompute()
    fp = path("CAD", label, fname + ".FCStd")
    doc.saveAs(fp)
    return doc, grp, objs, fp


def write_render_meshes(items, tag):
    d = os.path.join(RENDER, tag)
    os.makedirs(d, exist_ok=True)
    meta = []
    for it in items:
        m = MeshPart.meshFromShape(Shape=it["shape"], LinearDeflection=0.05, AngularDeflection=math.radians(12),
                                   Relative=False)
        fn = os.path.join(d, it["name"] + ".stl")
        m.write(fn)
        meta.append(dict(file=fn, name=it["name"], color=it["color"], group=it["group"]))
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"), indent=1)


def main():
    t0 = time.time()
    meta = {}
    # ------------------------------------------------ individual parts
    for c in components.all_printed():
        t = time.time()
        shp = getattr(parts, c["builder"])(G)
        if not shp.isValid():
            raise RuntimeError(c["name"] + " invalid")
        base = f"{c['id']}_{c['name']}"
        save_part_doc(c["name"], shp, c["desc"], path("CAD", "Individual_Parts", base + ".FCStd"))
        mesh_of(shp).write(path("STL", "Individual_Components", base + ".stl"))
        po = print_orient(shp, c["orient"])
        mesh_of(po).write(path("STL", "Print_Ready", f"{base}_x{c['qty']}.stl"))
        bb = po.BoundBox
        meta[c["key"]] = dict(id=c["id"], name=c["name"], qty=c["qty"], volume_mm3=shp.Volume,
                              area_mm2=shp.Area, mass_g_solid=shp.Volume * G.P.material.density_g_cm3 / 1000.0,
                              print_bbox=[bb.XLength, bb.YLength, bb.ZLength], valid=shp.isValid(),
                              n_solids=len(shp.Solids), cad_bbox=[shp.BoundBox.XMin, shp.BoundBox.XMax,
                                                                  shp.BoundBox.YMin, shp.BoundBox.YMax,
                                                                  shp.BoundBox.ZMin, shp.BoundBox.ZMax])
        log(f"  part {base:42s} {shp.Volume:9.1f} mm3  {time.time() - t:5.1f}s")
    json.dump(meta, open(os.path.join(BUILD, "parts_meta.json"), "w"), indent=1)

    # ------------------------------------------------ assemblies
    base = assembly.build_base_shapes(G)
    items = assembly.assembly_items(G, base, 0.0, motor=False, hardware=True)
    doc, grp, objs, fp = save_assembly(items, "Gearbox_Complete_Assembly", "NEMA17 5:1 planetary gearbox",
                                       "Complete_Assembly")
    Import.export([grp], path("STEP", "Complete_Assembly", "Gearbox_Complete_Assembly.step"))
    App.closeDocument(doc.Name)
    log("  complete assembly", fp)
    write_render_meshes(items, "complete")

    items_m = assembly.assembly_items(G, base, 0.0, motor=True, hardware=True)
    doc, grp, objs, fp = save_assembly(items_m, "Gearbox_Motor_Mounted_Assembly",
                                       "NEMA17 gearbox mounted on motor", "Complete_Assembly")
    Import.export([grp], path("STEP", "Complete_Assembly", "Gearbox_Motor_Mounted_Assembly.step"))
    App.closeDocument(doc.Name)
    write_render_meshes(items_m, "motor")
    log("  motor-mounted assembly", fp)

    ex = assembly.explode(items_m)
    doc, grp, objs, fp = save_assembly(ex, "Gearbox_Exploded_Assembly", "Exploded assembly", "Exploded_Assembly")
    Import.export([grp], path("CAD", "Exploded_Assembly", "Gearbox_Exploded_Assembly.step"))
    App.closeDocument(doc.Name)
    write_render_meshes(ex, "exploded")
    log("  exploded assembly", fp)

    sec = assembly.section(items_m)
    for s in sec:
        s["sectioned"] = True
    doc, grp, objs, fp = save_assembly(sec, "Gearbox_Sectional_Assembly", "Half-section (XZ plane)",
                                       "Sectional_Assembly")
    Import.export([grp], path("CAD", "Sectional_Assembly", "Gearbox_Sectional_Assembly.step"))
    App.closeDocument(doc.Name)
    write_render_meshes(sec, "section")
    log("  sectional assembly", fp)

    # explode offsets for drawings / docs
    json.dump({it["name"]: it["explode_offset"] for it in ex}, open(os.path.join(BUILD, "explode_offsets.json"), "w"),
              indent=1)
    log(f"build_all finished in {time.time() - t0:.1f}s")


main()

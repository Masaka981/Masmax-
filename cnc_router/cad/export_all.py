"""Exports: STEP for every part and the assemblies, DXF flat patterns (sheet_metal/), STL (printed_parts/)."""
import os, sys, json
import cadquery as cq
import params as P, registry as REG, assembly as A
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def main():
    os.makedirs(os.path.join(HERE, "step", "parts"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "sheet_metal"), exist_ok=True); os.makedirs(os.path.join(ROOT, "printed_parts"), exist_ok=True)
    info = {}
    for pn, m in sorted(REG.modules().items()):
        shp = REG.shape(pn)
        cq.exporters.export(cq.Workplane().add(shp), os.path.join(HERE, "step", "parts", f"{pn}.step"))
        bb = shp.BoundingBox()
        info[pn] = dict(volume=shp.Volume(), bbox=[bb.xlen, bb.ylen, bb.zlen])
        if pn.startswith("SM-"):
            ext = m.SM.write_dxf(os.path.join(ROOT, "sheet_metal", f"{pn}_flat.dxf"))
            info[pn]["flat"] = ext
        if pn.startswith("PP-"):
            cq.exporters.export(cq.Workplane().add(shp), os.path.join(ROOT, "printed_parts", f"{pn}.stl"), tolerance=0.05, angularTolerance=0.1)
    insts = A.build()
    A.to_assembly(insts).export(os.path.join(HERE, "step", "CNC-00_full_assembly.step"))
    for sa, fn in ((A.SA_FRAME, "SA-1_frame"), (A.SA_GANTRY, "SA-2_y_gantry"), (A.SA_XCAR, "SA-3_x_carriage"), (A.SA_Z, "SA-4_z_assembly"), (A.SA_BED, "SA-5_spoilboard")):
        A.to_assembly([i for i in insts if i.sa == sa], fn).export(os.path.join(HERE, "step", f"{fn}.step"))
    json.dump(info, open(os.path.join(HERE, "part_info.json"), "w"), indent=1)
    print("exported", len(info), "parts")
if __name__ == "__main__": main()

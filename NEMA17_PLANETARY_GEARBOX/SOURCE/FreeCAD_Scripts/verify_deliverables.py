"""PHASE 10 - verify that every deliverable exists and is valid (plain Python: trimesh, pypdf, openpyxl, zipfile).

Writes SOURCE/build/inventory.json; exit code 1 if anything is missing or invalid.
"""
import json
import os
import sys
import zipfile

import gb_params
import components

PRJ = gb_params.PROJECT
BUILD = os.path.join(PRJ, "SOURCE", "build")

REQUIRED_DIRS = ["CAD/Individual_Parts", "CAD/Complete_Assembly", "CAD/Exploded_Assembly", "CAD/Sectional_Assembly",
                 "STL/Individual_Components", "STL/Print_Ready", "STEP/Individual_Components", "STEP/Complete_Assembly",
                 "DRAWINGS/Component_Drawings", "DRAWINGS/Assembly_Drawings", "DRAWINGS/Exploded_Drawings",
                 "DOCUMENTATION", "CALCULATIONS", "SOURCE/FreeCAD_Scripts", "SOURCE/Parameter_Configuration"]
REQUIRED_FILES = ["DOCUMENTATION/Engineering_Design_Report.pdf", "DOCUMENTATION/Technical_Specifications.pdf",
                  "DOCUMENTATION/Assembly_Manual.pdf", "DOCUMENTATION/3D_Printing_Guide.pdf",
                  "DOCUMENTATION/Maintenance_Guide.pdf", "DOCUMENTATION/Bill_of_Materials.xlsx",
                  "CALCULATIONS/Gear_Geometry.pdf", "CALCULATIONS/Mechanical_Calculations.pdf",
                  "CALCULATIONS/Validation_Report.pdf", "SOURCE/README.md",
                  "SOURCE/Parameter_Configuration/gearbox_parameters.json",
                  "CAD/Complete_Assembly/Gearbox_Complete_Assembly.FCStd",
                  "CAD/Complete_Assembly/Gearbox_Motor_Mounted_Assembly.FCStd",
                  "DOCUMENTATION/Motion_Demonstration/Gearbox_Motion_Demonstration.gif",
                  "DOCUMENTATION/Motion_Demonstration/Gearbox_Motion_Demonstration.mp4",
                  "DRAWINGS/Assembly_Drawings/A01_General_Arrangement.pdf",
                  "DRAWINGS/Assembly_Drawings/A02_Motor_Interface_and_Installation.pdf",
                  "DRAWINGS/Exploded_Drawings/E01_Exploded_Assembly.pdf"]


def chk_pdf(p):
    from pypdf import PdfReader
    r = PdfReader(p)
    n = len(r.pages)
    txt = "".join((r.pages[i].extract_text() or "") for i in range(min(n, 2)))
    return n > 0 and len(txt) > 50, f"PDF, {n} page(s)"


def chk_stl(p):
    import trimesh
    m = trimesh.load(p, force="mesh")
    ok = m.is_watertight and m.is_winding_consistent and m.volume > 0 and len(m.faces) > 10
    return ok, f"STL {len(m.faces)} tri, {'watertight' if m.is_watertight else 'OPEN'}, V={m.volume / 1000:.2f} cm³"


def chk_step(p):
    head = open(p, "rb").read(400).decode("latin1")
    tail = open(p, "rb").read()[-200:].decode("latin1")
    n = open(p, "rb").read().count(b"MANIFOLD_SOLID_BREP")
    return head.startswith("ISO-10303-21") and "END-ISO-10303-21" in tail and n > 0, f"STEP, {n} solid(s)"


def chk_fcstd(p):
    z = zipfile.ZipFile(p)
    names = z.namelist()
    ok = "Document.xml" in names and z.testzip() is None and any(n.endswith((".brp", ".brep")) for n in names)
    return ok, f"FCStd zip, {sum(n.endswith(('.brp', '.brep')) for n in names)} shape(s)"


def chk_xlsx(p):
    from openpyxl import load_workbook
    wb = load_workbook(p)
    return len(wb.sheetnames) >= 2 and wb.active.max_row > 5, f"XLSX, sheets: {', '.join(wb.sheetnames)}"


def chk_gif(p):
    from PIL import Image
    im = Image.open(p)
    return getattr(im, "n_frames", 1) > 10, f"GIF {im.size[0]}x{im.size[1]}, {im.n_frames} frames"


def chk_mp4(p):
    b = open(p, "rb").read(64)
    return b"ftyp" in b and os.path.getsize(p) > 10000, "MP4 container"


def chk_json(p):
    json.load(open(p))
    return True, "JSON parses"


def chk_text(p):
    return os.path.getsize(p) > 100, "text"


def chk_py(p):
    compile(open(p).read(), p, "exec")
    return True, "compiles"


CHECKS = {".pdf": chk_pdf, ".stl": chk_stl, ".step": chk_step, ".fcstd": chk_fcstd, ".xlsx": chk_xlsx, ".gif": chk_gif,
          ".mp4": chk_mp4, ".json": chk_json, ".md": chk_text, ".py": chk_py, ".fcmacro": chk_py, ".sh": chk_text}


def human(n):
    for u in ("B", "kB", "MB"):
        if n < 1024:
            return f"{n:.0f} {u}"
        n /= 1024
    return f"{n:.1f} GB"


def main():
    files, fails = [], []
    for d in REQUIRED_DIRS:
        if not os.path.isdir(os.path.join(PRJ, d)):
            fails.append(f"missing directory {d}")
    # expected per-part files
    expected = list(REQUIRED_FILES)
    for c in components.all_printed():
        base = f"{c['id']}_{c['name']}"
        expected += [f"STL/Individual_Components/{base}.stl", f"STL/Print_Ready/{base}_x{c['qty']}.stl",
                     f"STEP/Individual_Components/{base}.step", f"CAD/Individual_Parts/{base}.FCStd"]
        if c in components.COMPONENTS:
            expected.append(f"DRAWINGS/Component_Drawings/{base}.pdf")
    for p in expected:
        if not os.path.exists(os.path.join(PRJ, p)):
            fails.append(f"missing {p}")
    # check everything that is in the deliverable folders
    for top in ("CAD", "STL", "STEP", "DRAWINGS", "DOCUMENTATION", "CALCULATIONS", "SOURCE"):
        for root, dirs, fs in os.walk(os.path.join(PRJ, top)):
            dirs[:] = [d for d in dirs if d not in ("build", "__pycache__")]
            for f in sorted(fs):
                p = os.path.join(root, f)
                rel = os.path.relpath(p, PRJ)
                ext = os.path.splitext(f)[1].lower()
                fn = CHECKS.get(ext)
                if fn is None:
                    continue
                try:
                    ok, msg = fn(p)
                except Exception as e:  # noqa
                    ok, msg = False, f"error: {e}"
                if os.path.getsize(p) == 0:
                    ok, msg = False, "empty file"
                files.append({"path": rel, "size": human(os.path.getsize(p)), "check": ("OK " if ok else "FAIL ") + msg})
                if not ok:
                    fails.append(f"{rel}: {msg}")
                print(f"{'OK  ' if ok else 'FAIL'} {rel:85s} {msg}")
    res = {"ok": not fails, "fails": fails, "n_files": len(files), "n_expected": len(expected), "files": files}
    json.dump(res, open(os.path.join(BUILD, "inventory.json"), "w"), indent=1)
    print(f"\n{len(files)} files checked, {len(expected)} expected names, {len(fails)} problem(s)")
    for f in fails:
        print("  -", f)
    print("DELIVERABLES:", "PASS" if not fails else "FAIL")
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()

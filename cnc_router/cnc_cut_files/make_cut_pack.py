"""Collects every cutting file of the whole machine into one zip (default: CNC_cut_pack.zip next to this script).
Run from cnc_router:  python3 cnc_cut_files/make_cut_pack.py [out.zip]"""
import os, sys, glob, zipfile, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "cad"))
import registry as REG
import ezdxf

def dxf_no_text(fn):
    """The DXF as text with every TEXT / MTEXT entity removed: the shop gets cut lines only."""
    import io
    doc = ezdxf.readfile(fn); msp = doc.modelspace()
    for e in [e for e in msp if e.dxftype() in ("TEXT", "MTEXT")]: msp.delete_entity(e)
    s = io.StringIO(); doc.write(s); return s.getvalue()
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "CNC_cut_pack.zip")
acp, bar = [], []
for pn in sorted(p for p in REG.modules() if p.startswith("SM-")):
    (bar if REG.part(pn).PART.get("kind") == "bar" else acp).append(pn)
README = f"""CNC router 4x8 (Rev C3) - CUT PACK: every cutting file of the whole machine
Only Alucobond / ACP 4 mm is cut as sheet. No steel sheet is needed.

00_CNC_cut_sheets_4x8.pdf   START HERE: board layout + cut list, steel parts from bar stock, saw cut list (whole machine)
01_CNC_drawing_set.pdf      all drawings (assemblies + one sheet per part with views, hole table, mark-out)

1_CNC_ACP_board/            ACP4_board1.dxf = ALL ACP parts nested on ONE 1220 x 2440 board (CNC router). mm, 1:1.
                            Layers: CUT_INNER (cut first), CUT_OUTER (cut last, tabs), SHEET (do not cut), no text.
2_ACP_parts_single/         the same ACP parts one per DXF ({len(acp)} files), if you want to nest them yourself.
                            Cut the quantity in the PDF: '2 x 4 mm' parts = 2 layers each, '3 x 4 mm' = 3 layers each.
3_steel_bar_parts/          steel parts SAWN from angle / flat bar, then drilled ({len(bar)} files: DXF + hole list CSV).
                            Flat bar parts: print the DXF at 1:1 as a drilling template. Angle / welded parts: mark out
                            from the MARK-OUT table on the drawing (the DXF flat includes a bend allowance).
4_saw_cut_list/             cut_list.csv: every tube, angle and flat bar of the machine with cut lengths + 6 m bars to buy.

Not in this pack: the MDF plenum / spoilboard (MD-01, MD-02) are surfaced and grooved on the finished machine;
3D-printed parts are in printed_parts/ and test_gearbox/ (STL).
"""
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("CNC_cut_pack/README.txt", README)
    z.write(os.path.join(HERE, "CNC_cut_sheets_4x8.pdf"), "CNC_cut_pack/00_CNC_cut_sheets_4x8.pdf")
    z.write(os.path.join(ROOT, "drawings", "CNC_drawing_set.pdf"), "CNC_cut_pack/01_CNC_drawing_set.pdf")
    for f in sorted(glob.glob(os.path.join(HERE, "ACP4_board*"))):
        z.write(f, "CNC_cut_pack/1_CNC_ACP_board/" + os.path.basename(f))
    for pn in acp: z.writestr(f"CNC_cut_pack/2_ACP_parts_single/{pn}_flat.dxf", dxf_no_text(os.path.join(ROOT, "sheet_metal", f"{pn}_flat.dxf")))
    for pn in bar:
        for ext in ("_flat.dxf", "_holes.csv"):
            z.write(os.path.join(ROOT, "sheet_metal", pn + ext), f"CNC_cut_pack/3_steel_bar_parts/{pn}{ext}")
    z.write(os.path.join(ROOT, "cut_list.csv"), "CNC_cut_pack/4_saw_cut_list/cut_list.csv")
print(out, len(acp), "ACP parts,", len(bar), "bar parts")

"""Builds CNC_cut_sheets_4x8.pdf (+ png/ previews) from the nested board DXFs written by make_cut_sheets.py.
The drawings are made from the DXF geometry itself, so the PDF shows exactly what is in the cut files.
Run from cnc_router:  python3 cnc_cut_files/make_cut_pdf.py"""
import os, csv, json, textwrap, datetime, collections
import ezdxf
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle
import importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("mcs_consts", os.path.join(HERE, "make_cut_sheets.py"))
src = open(os.path.join(HERE, "make_cut_sheets.py")).read()
MATS = {}; exec(src[src.index("MATS = {"):src.index("def mat_key")], {}, ns := {}); MATS = ns["MATS"]
BW, BL = 1220.0, 2440.0
S = json.load(open(os.path.join(HERE, "cut_summary.json")))
COL = dict(CUT_OUTER="#c0392b", CUT_INNER="#1f5fbf", BEND="#27ae60", LABEL="#333333", SHEET="#888888")
FILL = dict(ACP4="#d6dde4", STEEL6="#c9c9c9", STEEL4="#d2d2d2", STEEL3="#dadada", STEEL2="#e2e2e2")
TODAY = datetime.date.today().isoformat()

def draw(ax, fn, key, ylim=None, labels=True):
    msp = ezdxf.readfile(os.path.join(HERE, fn)).modelspace()
    ax.add_patch(Rectangle((0, 0), BW, BL, fc="white", ec=COL["SHEET"], lw=1.2, ls="--"))
    for e in msp:
        L = e.dxf.layer; t = e.dxftype()
        if t == "LWPOLYLINE" and L == "CUT_OUTER":
            ax.add_patch(MPoly([(x, y) for x, y, *_ in e.get_points("xy")], closed=True, fc=FILL[key], ec=COL[L], lw=0.8))
        elif t == "LWPOLYLINE" and L == "CUT_INNER":
            ax.add_patch(MPoly([(x, y) for x, y, *_ in e.get_points("xy")], closed=True, fc="white", ec=COL[L], lw=0.6))
        elif t == "CIRCLE":
            ax.add_patch(Circle((e.dxf.center.x, e.dxf.center.y), e.dxf.radius, fc="white", ec=COL["CUT_INNER"], lw=0.4))
        elif t == "LINE" and L == "BEND":
            ax.plot([e.dxf.start.x, e.dxf.end.x], [e.dxf.start.y, e.dxf.end.y], color=COL[L], lw=0.8, ls="-.")
        elif labels and t == "TEXT" and L == "LABEL" and e.dxf.text.startswith("SM-"):
            ax.text(e.dxf.insert.x, e.dxf.insert.y, e.dxf.text, fontsize=5.5 if ylim is None else 6.5, color=COL[L], ha="left", va="bottom",
                    rotation=e.dxf.get("rotation", 0), clip_on=True)
    ax.set_aspect("equal"); ax.set_xlim(-30, BW + 30); ax.set_ylim(*(ylim or (-30, BL + 30)))
    ax.tick_params(labelsize=6); ax.grid(lw=0.2, alpha=0.4)

def table(ax, rows, cols, widths, fs=7):
    ax.axis("off")
    t = ax.table(cellText=rows, colLabels=cols, colWidths=widths, loc="upper center", cellLoc="left")
    t.auto_set_font_size(False); t.set_fontsize(fs); t.scale(1, 1.25)
    for (r, c), cell in t.get_celld().items():
        cell.set_linewidth(0.3)
        if r == 0: cell.set_facecolor("#e8e8e8"); cell.set_text_props(weight="bold")
    return t

def legend(ax, where="upper left", anchor=None):
    import matplotlib.lines as ml
    h = [ml.Line2D([], [], color=COL["CUT_OUTER"], lw=1.5, label="CUT_OUTER - outline, cut LAST, with tabs"),
         ml.Line2D([], [], color=COL["CUT_INNER"], lw=1.5, label="CUT_INNER - holes, cut FIRST"),
         ml.Line2D([], [], color=COL["BEND"], lw=1.5, ls="-.", label="BEND - do not cut"),
         ml.Line2D([], [], color=COL["SHEET"], lw=1.5, ls="--", label="SHEET 1220 x 2440 - do not cut")]
    ax.legend(handles=h, loc=where, bbox_to_anchor=anchor, fontsize=6.5, frameon=False, ncol=2 if anchor else 1)

parts = S["parts"]
with PdfPages(os.path.join(HERE, "CNC_cut_sheets_4x8.pdf")) as pdf:
    # ---------------- cover
    f = plt.figure(figsize=(11.69, 8.27))
    f.text(0.05, 0.93, "CNC router 4x8 (Rev C2) - flat-part cut sheets on 4 x 8 ft boards (1220 x 2440 mm)", fontsize=15, weight="bold")
    f.text(0.05, 0.895, f"Generated {TODAY} by cnc_cut_files/make_cut_sheets.py + make_cut_pdf.py from sheet_metal/SM-xx_flat.dxf.  All DXF units mm ($INSUNITS = 4), 1:1.", fontsize=8.5)
    a = f.add_axes([0.05, 0.60, 0.9, 0.27])
    rows = []
    for s in S["summary"]:
        n_parts = sum(p["qty"] for p in parts if p["key"] == s["key"])
        rows.append([s["file"], MATS[s["key"]][0], str(s["parts"]), f"{s['used']:.0f} %", f"{s['y_max']:.0f} mm",
                     f"1 full board" if s["y_max"] > 1200 else f"strip {BW:.0f} x {s['y_max'] + 10:.0f} mm (remnant OK)", str(s["errors"])])
    table(a, rows, ["DXF file", "Material", "Pieces", "Area used", "Used length", "Stock needed", "DXF audit errors"],
          [0.15, 0.30, 0.06, 0.08, 0.09, 0.22, 0.10], fs=8)
    notes = [
        "HOW TO CUT",
        "1. Import the DXF at 1:1 in mm. Check one known dimension (e.g. the board outline 1220 x 2440) before cutting.",
        "2. Cut layer CUT_INNER first (holes, tool inside), then CUT_OUTER (outlines, tool outside). Layers BEND, LABEL and SHEET are NOT cut.",
        "3. ACP / Alucobond: " + MATS["ACP4"][3] + ".",
        "    Spoilboard + vacuum or screws in the waste; keep the protective film on; cut the face that will be visible UP.",
        "4. Rev C3: NO STEEL SHEET IS NEEDED. Only ACP 4 mm is cut on the CNC. Every steel part is cut from angle or flat bar with a saw and drill (last page).",
        "5. Multi-layer panels ('2 x 4 mm' / '3 x 4 mm' ACP): each panel is 2 or 3 identical layers, so the board carries 2 or 3 pieces per panel.",
        "    Stack the layers the SAME face up (do not flip one over), check the holes line up, then bond them as in the assembly guide (step 5.0).",
        "6. Gaps between parts 12 mm (Ø6 bit), edge margin 15 mm. The one board is 79 % used and has no spare: buy a 2nd board for mistakes and test coupons.",
        "7. Hole sizes are final. Holes for bolts through ACP are sized for the steel sleeve HW-14 (sleeve OD + 0.2).",
        "UNVERIFIED: the nesting is rectangular (bounding box); the cutter's CAM may nest tighter. Tabs are added in CAM, not in the DXF.",
    ]
    for i, n in enumerate(notes):
        f.text(0.05, 0.50 - i * 0.034, n, fontsize=8.5, weight="bold" if i == 0 or n.startswith("UNVERIFIED") else "normal",
               color="#a00000" if n.startswith("UNVERIFIED") else "black")
    pdf.savefig(f); plt.close(f)

    # ---------------- bar stock list (Rev C3)
    HOW = {"SM-02": "saw 253; trim legs 91 / 92; drill; bore Ø52.5 (hole saw 52 + file)",
           "SM-03": "saw triangles from the bar; chamfer heel 12; weld into SM-02",
           "SM-08": "saw 420; drill 4x M6 + 4x Ø9 (roller units)",
           "SM-10": "saw 110; drill motor pattern; weld on top of FR-13",
           "SM-11": "saw 60; trim legs 44 / 40; bore Ø28.5; 6x M5 + 2x Ø9",
           "SM-13": "saw 80 squares; Ø13 hole; weld M12 nut + leg",
           "SM-15": "saw 113; bend 90° in a vice 30 from one end; 2x Ø5.5",
           "SM-17": "saw 360; trim legs 76 / 46; drill",
           "SM-18": "saw base 76 + 2 legs 36; weld in jig (gap 22.0); drill slots",
           "SM-23": "saw 230; match-drill with SM-01; weld M8 nut on 2 holes",
           "FB-08": "saw 90; bore 28.5; tap 6x M5 on PCD 38; 4x Ø6.6",
           "AN-06": "saw 142; 2x Ø6.6 + 2x Ø9 (slot ±2)",
           "HW-19": "cut tube 41 + M8 rod 73; nyloc + Ø24 washers"}
    f = plt.figure(figsize=(11.69, 8.27))
    f.text(0.04, 0.95, "Steel parts WITHOUT sheet (Rev C3): cut from angle / flat bar with a saw + drill", fontsize=13, weight="bold")
    f.text(0.04, 0.915, textwrap.fill("Print the part drawing (drawings/, sheet CNC-SM-xx) at 100 % and use the flat view as a drilling template: glue it on, centre-punch, drill. "
           "Bar sizes are assumed to be in local stock (calc flag): a size up is fine if the fit is re-checked, a size down is not.", 170), fontsize=8, va="top")
    rows = [[b["pn"], textwrap.shorten(b["name"], 48), textwrap.shorten(b["material"].replace(" (bar stock, no sheet)", ""), 40), b["size"], str(b["qty"]),
             HOW.get(b["pn"], "")] for b in S["bars"]]
    ta = f.add_axes([0.03, 0.05, 0.94, 0.83])
    t = table(ta, rows, ["Part", "Name", "Stock", "Cut", "Qty", "How"], [0.05, 0.22, 0.17, 0.2, 0.035, 0.325], fs=6.5)
    t.scale(1, 1.6)
    pdf.savefig(f); f.savefig(os.path.join(HERE, "png", "bar_stock_list.png"), dpi=110); plt.close(f)

    # ---------------- full saw cut list for the whole machine (tubes, angles, flat bars) from ../cut_list.csv
    cl = list(csv.reader(open(os.path.join(HERE, "..", "cut_list.csv"))))
    body = [r for r in cl[1:] if r and not r[0].startswith("#") and r[0][:2] in ("FR", "FB", "AL", "AN", "SM")]
    summ = [r for r in cl if r and "bars of" in (r[1] if len(r) > 1 else "")]
    for pg, chunk in enumerate([body[:24], body[24:]]):
        if not chunk: continue
        f = plt.figure(figsize=(11.69, 8.27))
        f.text(0.04, 0.95, f"Saw cut list - whole machine (every tube, angle and flat bar)  {pg + 1}/2", fontsize=13, weight="bold")
        f.text(0.04, 0.92, "From cut_list.csv (bom.py). Cut square unless noted; deburr. SM-xx = Rev C3 ex-sheet parts: drill / trim after sawing, per drawing CNC-SM-xx.", fontsize=8)
        rows = [[r[0], textwrap.shorten(r[1], 60), r[2].replace("S235 ", "").replace("rectangular hollow section", "RHS"), r[3], r[4], textwrap.shorten(r[5], 34), r[6]] for r in chunk]
        ta = f.add_axes([0.03, 0.45 if pg == 1 else 0.04, 0.94, 0.86 if pg == 0 else 0.45])
        table(ta, rows, ["Part", "Description", "Stock", "Cut mm", "Qty", "Ends", "Total mm"], [0.05, 0.37, 0.18, 0.06, 0.04, 0.2, 0.07], fs=6.5)
        if pg == 1 or len(body) <= 24:
            tb = f.add_axes([0.03, 0.02, 0.6, 0.40])
            tt = table(tb, [[r[0].replace("S235 ", ""), r[1], r[3].replace("total cut ", ""), r[5].replace("waste ", "")] for r in summ],
                  ["Stock to buy (6 m bars, 3 mm kerf)", "Bars", "Total cut", "Offcut"], [0.45, 0.2, 0.17, 0.17], fs=6.0)
            tt.scale(1, 0.85)
            f.text(0.65, 0.38, textwrap.fill("Short totals (under 1 m) can be bought as offcuts. HW-19 standoffs: tube 12x1.5 cut 4 x 41 mm + M8 rod 4 x 73 mm. "
                   "Sleeves HW-14: see BOM.", 55), fontsize=7.5, va="top")
        pdf.savefig(f); f.savefig(os.path.join(HERE, "png", f"saw_cut_list_{pg + 1}.png"), dpi=110); plt.close(f)

    # ---------------- per board
    for s in S["summary"]:
        key = s["key"]; fn = s["file"]
        pl = list(csv.DictReader(open(os.path.join(HERE, fn.replace(".dxf", "_placements.csv")))))
        full = s["y_max"] > 1200
        f = plt.figure(figsize=(11.69, 8.27))
        f.text(0.04, 0.955, f"{fn}  -  {MATS[key][0]}  -  board {s['board']} of {s['n_boards']}", fontsize=13, weight="bold")
        f.text(0.04, 0.925, textwrap.fill(f"{s['parts']} pieces, {s['used']:.0f} % of the board area, used length {s['y_max']:.0f} mm.   Process: {MATS[key][3]}", 190),
               fontsize=7.5, va="top")
        if full:
            ax = f.add_axes([0.03, 0.04, 0.33, 0.85]); draw(ax, fn, key)
            legend(ta := f.add_axes([0.40, 0.04, 0.57, 0.15]), "lower left"); ta.axis("off")
            f.text(0.40, 0.22, textwrap.fill("Layers 2 or 3: the panel is 2 or 3 identical 4 mm ACP layers bonded SAME face up (do not flip one), so 'Required' counts layers. "
                   "Labels on the LABEL layer are not cut (engrave 0.2 mm only if you want them).", 110), fontsize=8, va="top")
            ta = f.add_axes([0.40, 0.30, 0.57, 0.59])
        else:
            ax0 = f.add_axes([0.03, 0.04, 0.12, 0.85]); draw(ax0, fn, key, labels=False)
            ax0.add_patch(Rectangle((0, 0), BW, s["y_max"] + 10, fill=False, ec="orange", lw=1.5)); ax0.set_title("full board", fontsize=7)
            ax = f.add_axes([0.18, 0.42, 0.79, 0.43]); draw(ax, fn, key, ylim=(-20, s["y_max"] + 30)); ax.set_title("used strip (zoom)", fontsize=8)
            legend(ax, "upper left", (0.0, -0.06))
            ta = f.add_axes([0.18, 0.02, 0.79, 0.30])
        cnt = collections.Counter(p["part"] for p in pl)
        rows = []
        for pn in sorted(cnt):
            P = next(p for p in parts if p["pn"] == pn)
            rows.append([pn, P["name"][:52], f"{P['w']:.0f} x {P['h']:.0f}", str(P["layers"]) if key == "ACP4" else "-", str(cnt[pn]), str(P["qty"])])
        if full or len(rows) > 6:
            table(ta, rows, ["Part", "Name", "Flat size mm", "Layers", "On board", "Required"], [0.08, 0.55, 0.13, 0.07, 0.08, 0.09], fs=7.5)
        else:
            table(ta, rows, ["Part", "Name", "Flat size mm", "Layers", "On board", "Required"], [0.08, 0.55, 0.13, 0.07, 0.08, 0.09], fs=8)
        pdf.savefig(f); f.savefig(os.path.join(HERE, "png", fn.replace(".dxf", ".png")), dpi=110); plt.close(f)
print("PDF + PNG written")

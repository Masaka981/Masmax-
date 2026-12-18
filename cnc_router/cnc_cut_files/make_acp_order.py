"""MASMAX Alucobond (ACP) manufacturing pack: the files to send to the sign shop / CNC cutting service.
  MASMAX_ACP_order.pdf            order sheet + board layout + part list + one page per part (sizes and holes)
  MASMAX_ACP_order.zip            the PDF + the board DXF + single-part DXFs + placements CSV + README
Everything is drawn from the same DXF files the CNC will cut, so the PDF shows exactly what is in the files.
Run from cnc_router:  python3 cnc_cut_files/make_acp_order.py   (after make_cut_sheets.py)"""
import os, csv, json, textwrap, datetime, collections, zipfile
import ezdxf
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
OUTD = os.path.join(HERE, "acp_order"); os.makedirs(OUTD, exist_ok=True)
S = json.load(open(os.path.join(HERE, "cut_summary.json")))
BOARD = [s for s in S["summary"] if s["key"] == "ACP4"]
PARTS = {p["pn"]: p for p in S["parts"] if p["key"] == "ACP4"}
LOGO = plt.imread(os.path.join(ROOT, "brand", "MASMAX_logo.png"))
BW, BL = 1220.0, 2440.0
COL = dict(CUT_OUTER="#c0392b", CUT_INNER="#1f5fbf", LABEL="#333333", SHEET="#888888", CUT="#c0392b")
TODAY = datetime.date.today().isoformat()
REV = "Rev C3"
A4L = (11.69, 8.27)

def header(f, title, page):
    f.add_axes([0.80, 0.925, 0.17, 0.06]).imshow(LOGO); f.axes[-1].axis("off")
    f.text(0.03, 0.95, title, fontsize=14, weight="bold")
    f.text(0.03, 0.02, f"MASMAX 4x8 CNC router  |  Alucobond / ACP 4 mm cut parts  |  {REV}  |  {TODAY}  |  page {page}", fontsize=7, color="#555")

def table(ax, rows, cols, widths, fs=8, scale=1.35):
    ax.axis("off")
    t = ax.table(cellText=rows, colLabels=cols, colWidths=widths, loc="upper center", cellLoc="left")
    t.auto_set_font_size(False); t.set_fontsize(fs); t.scale(1, scale)
    for (r, c), cell in t.get_celld().items():
        cell.set_linewidth(0.3)
        if r == 0: cell.set_facecolor("#1d2433"); cell.set_text_props(weight="bold", color="white")
    return t

def draw_board(ax, fn, labels=True):
    msp = ezdxf.readfile(fn).modelspace()
    ax.add_patch(Rectangle((0, 0), BW, BL, fc="white", ec=COL["SHEET"], lw=1.2, ls="--"))
    for e in msp:
        L = e.dxf.layer; t = e.dxftype()
        if t == "LWPOLYLINE" and L == "CUT_OUTER":
            ax.add_patch(MPoly([(x, y) for x, y, *_ in e.get_points("xy")], closed=True, fc="#d6dde4", ec=COL[L], lw=0.8))
        elif t == "LWPOLYLINE" and L == "CUT_INNER":
            ax.add_patch(MPoly([(x, y) for x, y, *_ in e.get_points("xy")], closed=True, fc="white", ec=COL[L], lw=0.6))
        elif t == "CIRCLE":
            ax.add_patch(Circle((e.dxf.center.x, e.dxf.center.y), e.dxf.radius, fc="white", ec=COL["CUT_INNER"], lw=0.4))
        elif labels and t == "TEXT" and L == "LABEL" and e.dxf.text.startswith("SM-"):
            ax.text(e.dxf.insert.x, e.dxf.insert.y, e.dxf.text, fontsize=5.5, color=COL[L], rotation=e.dxf.get("rotation", 0), clip_on=True)
    ax.set_aspect("equal"); ax.set_xlim(-30, BW + 30); ax.set_ylim(-30, BL + 30); ax.tick_params(labelsize=6); ax.grid(lw=0.2, alpha=0.4)

def holes(pn):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "sheet_metal", f"{pn}_holes.csv"))))
    return rows, collections.Counter(r["size"] for r in rows)

def draw_part(ax, pn):
    msp = ezdxf.readfile(os.path.join(ROOT, "sheet_metal", f"{pn}_flat.dxf")).modelspace()
    xs, ys = [], []
    for e in msp:
        t = e.dxftype()
        if t == "LWPOLYLINE":
            p = [(x, y) for x, y, *_ in e.get_points("xy")]; xs += [q[0] for q in p]; ys += [q[1] for q in p]
            ax.add_patch(MPoly(p, closed=True, fc="#d6dde4", ec=COL["CUT_OUTER"], lw=1.0))
        elif t == "CIRCLE":
            ax.add_patch(Circle((e.dxf.center.x, e.dxf.center.y), e.dxf.radius, fc="white", ec=COL["CUT_INNER"], lw=0.7))
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    rows, _ = holes(pn)
    for r in rows:
        ax.text(float(r["x_flat_mm"]), float(r["y_flat_mm"]), r["tag"], fontsize=6, ha="center", va="center", color="#1f5fbf", weight="bold")
    d = max(x1 - x0, y1 - y0) * 0.06
    ax.annotate("", (x0, y0 - d), (x1, y0 - d), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text((x0 + x1) / 2, y0 - d * 1.6, f"{x1 - x0:.1f}", ha="center", va="top", fontsize=9)
    ax.annotate("", (x0 - d, y0), (x0 - d, y1), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(x0 - d * 1.6, (y0 + y1) / 2, f"{y1 - y0:.1f}", ha="right", va="center", fontsize=9, rotation=90)
    ax.set_aspect("equal"); ax.set_xlim(x0 - 4 * d, x1 + 2 * d); ax.set_ylim(y0 - 4 * d, y1 + 2 * d)
    ax.tick_params(labelsize=6); ax.grid(lw=0.2, alpha=0.4)
    return x1 - x0, y1 - y0


def dxf_no_text(fn):
    """The DXF as text with every TEXT / MTEXT entity removed: the shop gets cut lines only."""
    import io
    doc = ezdxf.readfile(fn); msp = doc.modelspace()
    for e in [e for e in msp if e.dxftype() in ("TEXT", "MTEXT")]: msp.delete_entity(e)
    s = io.StringIO(); doc.write(s); return s.getvalue()

board_fn = os.path.join(HERE, BOARD[0]["file"])
pl = list(csv.DictReader(open(board_fn.replace(".dxf", "_placements.csv"))))
on_board = collections.Counter(p["part"] for p in pl)
n_holes = sum(holes(pn)[1].total() * on_board[pn] for pn in on_board)
sizes_all = collections.Counter()
for pn in on_board:
    for s, k in holes(pn)[1].items(): sizes_all[s] += k * on_board[pn]

pdf_fn = os.path.join(OUTD, "MASMAX_ACP_order.pdf")
with PdfPages(pdf_fn) as pdf:
    page = 1
    # ---------------- 1. order sheet
    f = plt.figure(figsize=A4L); header(f, "CNC cutting order - Alucobond / ACP 4 mm", page)
    order = [["Material", "Aluminium composite panel (Alucobond type) 4 mm: 0.5 mm aluminium skins + core (FR core preferred)"],
             ["Board size", "1220 x 2440 mm (4 x 8 ft)"],
             ["Boards", f"{len(BOARD)} board to cut  +  1 spare board (not cut) for mistakes and test pieces"],
             ["Pieces", f"{BOARD[0]['parts']} pieces, {len(on_board)} different parts, {n_holes} holes  ({BOARD[0]['used']:.0f} % of the board used)"],
             ["Cut file", f"{os.path.basename(BOARD[0]['file'])}  (DXF, mm, scale 1:1). Single-part DXFs are also included."],
             ["Cut", "Full depth through the panel (4 mm + 0.2), on a spoilboard. Cut the WHOLE panel: no V-groove, no folding."],
             ["Order of cuts", "1. CUT_INNER (blue) - holes and cut-outs, tool INSIDE the line.   2. CUT_OUTER (red) - outlines, tool OUTSIDE the line, with small tabs."],
             ["Do not cut", "SHEET layer (board outline). The file has no text: only cut lines."],
             ["Tolerance", "Outline ±0.3 mm, hole Ø +0.2 / -0 mm, hole position ±0.2 mm. Holes MUST be cut at the DXF size (steel sleeves go in them later)."],
             ["Tool (suggestion)", "Ø6 single-flute up-cut carbide, 18 000 rpm, 2500-3500 mm/min, one pass. Small holes (Ø6.6-Ø8.5): Ø3 or Ø4 tool, or drill."],
             ["Finish", "Keep the protective film on. Deburr the edges lightly. Keep pieces of the same shape together (see the part pages)."],
             ["Delivery", "All pieces + the off-cuts larger than 200 x 200 mm. Please keep pieces of the same part together."],
             ["Customer", "MASMAX                                    Phone: ____________________          Date needed: ______________"]]
    table(f.add_axes([0.03, 0.12, 0.94, 0.78]), order, ["Item", "Requirement"], [0.17, 0.83], fs=8.5, scale=1.9)
    f.text(0.03, 0.08, textwrap.fill("Multi-layer parts: '2 x 4 mm' and '3 x 4 mm' parts are 2 or 3 identical pieces that we bond together ourselves after cutting. "
           "They are already counted on the board: please cut every piece in the file, do not bond them.", 170), fontsize=8.5, va="top", color="#a33")
    pdf.savefig(f); plt.close(f); page += 1
    # ---------------- 2. board layout
    f = plt.figure(figsize=A4L); header(f, f"Board layout - {os.path.basename(BOARD[0]['file'])}  (1220 x 2440, mm)", page)
    draw_board(f.add_axes([0.03, 0.06, 0.36, 0.84]), board_fn)
    rows = [[pn, PARTS[pn]["name"][:46], f"{PARTS[pn]['w']:.0f} x {PARTS[pn]['h']:.0f}", str(PARTS[pn]["layers"]), str(on_board[pn])] for pn in sorted(on_board)]
    rows.append(["", "TOTAL", "", "", str(sum(on_board.values()))])
    table(f.add_axes([0.42, 0.30, 0.55, 0.60]), rows, ["Part", "Name", "Size mm", "Layers", "Pieces"], [0.10, 0.57, 0.15, 0.08, 0.10], fs=8, scale=1.3)
    import matplotlib.lines as ml
    lg = f.add_axes([0.42, 0.08, 0.55, 0.18]); lg.axis("off")
    lg.legend(handles=[ml.Line2D([], [], color=COL["CUT_INNER"], lw=2, label="CUT_INNER - holes / cut-outs: cut FIRST, tool inside"),
                       ml.Line2D([], [], color=COL["CUT_OUTER"], lw=2, label="CUT_OUTER - outlines: cut LAST, tool outside, tabs"),
                       ml.Line2D([], [], color=COL["SHEET"], lw=2, ls="--", label="SHEET - board edge, do not cut")], loc="upper left", fontsize=8, frameon=False)
    lg.text(0, 0.15, textwrap.fill("Hole sizes on the board: " + ",  ".join(f"{s} x{k}" for s, k in sorted(sizes_all.items(), key=lambda q: float(q[0][1:]))), 95), fontsize=7.5, va="top")
    pdf.savefig(f); plt.close(f); page += 1
    # ---------------- 3.. one page per part
    for pn in sorted(on_board):
        P = PARTS[pn]; rows, cnt = holes(pn)
        f = plt.figure(figsize=A4L); header(f, f"{pn}  {P['name']}", page)
        w, h = draw_part(f.add_axes([0.03, 0.06, 0.60, 0.84]), pn)
        info = [["Material", "ACP 4 mm"], ["Flat size", f"{w:.1f} x {h:.1f} mm"], ["Layers per panel", f"{P['layers']} (bonded by us)"],
                ["Pieces to cut", str(on_board[pn])], ["DXF", f"{pn}_flat.dxf"]]
        table(f.add_axes([0.66, 0.70, 0.31, 0.20]), info, ["Part data", ""], [0.45, 0.55], fs=8.5, scale=1.5)
        hs = [[s, str(k)] for s, k in sorted(cnt.items(), key=lambda q: float(q[0][1:]))]
        table(f.add_axes([0.66, 0.44, 0.31, 0.22]), hs, ["Hole size", "Qty / piece"], [0.5, 0.5], fs=8.5, scale=1.4)
        coord = [[r["tag"], f"{float(r['x_flat_mm']):.1f}", f"{float(r['y_flat_mm']):.1f}", r["size"]] for r in rows]
        if len(coord) <= 16:
            table(f.add_axes([0.66, 0.06, 0.31, 0.36]), coord, ["Tag", "X", "Y", "Size"], [0.18, 0.27, 0.27, 0.28], fs=6.5, scale=1.0)
        else:
            f.text(0.66, 0.40, f"{len(coord)} holes - X/Y of every hole: single_parts/{pn}_holes.csv", fontsize=8)
        pdf.savefig(f); plt.close(f); page += 1

README = f"""MASMAX - Alucobond / ACP 4 mm CNC cutting order ({REV}, {TODAY})

MASMAX_ACP_order.pdf      START HERE: order sheet (material, quantities, cutting rules), board layout, one page per part.
board/{os.path.basename(BOARD[0]['file'])}  ALL {BOARD[0]['parts']} pieces nested on ONE 1220 x 2440 board. DXF in mm, scale 1:1.
                          Layers: CUT_INNER (cut first, tool inside), CUT_OUTER (cut last, tool outside, tabs),
                          SHEET (board edge, do not cut). No text in the file.
board/*_placements.csv    position and rotation of each piece on the board.
single_parts/             the same {len(on_board)} parts one per DXF (layer CUT), if you prefer to nest them yourself,
                          + *_holes.csv: X/Y and size of every hole (tags as in the PDF).
                          Pieces to cut per part: see the PDF (multi-layer parts are counted in pieces).

Material: ACP 4 mm (0.5 mm Al skins). 1 board to cut + 1 spare. Cut through, no V-groove. Keep the film on.
Holes must be cut at the DXF size: steel sleeves are fitted in them later.
"""
zip_fn = os.path.join(OUTD, "MASMAX_ACP_order.zip")
with zipfile.ZipFile(zip_fn, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("MASMAX_ACP_order/README.txt", README)
    z.write(pdf_fn, "MASMAX_ACP_order/MASMAX_ACP_order.pdf")
    z.write(board_fn, "MASMAX_ACP_order/board/" + os.path.basename(board_fn))
    z.write(board_fn.replace(".dxf", "_placements.csv"), "MASMAX_ACP_order/board/" + os.path.basename(board_fn).replace(".dxf", "_placements.csv"))
    for pn in sorted(on_board):
        z.writestr(f"MASMAX_ACP_order/single_parts/{pn}_flat.dxf", dxf_no_text(os.path.join(ROOT, "sheet_metal", f"{pn}_flat.dxf")))
        z.write(os.path.join(ROOT, "sheet_metal", f"{pn}_holes.csv"), f"MASMAX_ACP_order/single_parts/{pn}_holes.csv")
print(pdf_fn, page - 1, "pages;", zip_fn, BOARD[0]["parts"], "pieces,", n_holes, "holes")

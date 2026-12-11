"""Nests every flat sheet part (SM-xx) onto 4 x 8 ft boards (1220 x 2440 mm), one material/thickness per board,
and writes CNC-ready DXF files (mm) + a PDF with the layouts and cut lists.

Run from cnc_router:  python3 cnc_cut_files/make_cut_sheets.py      (after cad/export_all.py has written sheet_metal/*.dxf)

DXF layers (all on each board):
  CUT_INNER   holes and inner cut-outs  - cut FIRST, tool on the inside (or centre-line for plasma/laser kerf comp.)
  CUT_OUTER   part outlines             - cut LAST, tool on the outside, use tabs on the router
  BEND        bend lines (steel)        - do NOT cut: mark / etch only, or ignore
  LABEL       part number text          - do NOT cut (engrave 0.2 mm deep if you want the parts labelled)
  SHEET       board outline 1220 x 2440 - reference only, do NOT cut
"""
import os, sys, glob, math, csv, datetime
import ezdxf
from ezdxf import bbox
from ezdxf.math import Matrix44
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "cad"))
import registry as REG

BOARD_W, BOARD_L = 1220.0, 2440.0
MATS = {   # key: (label, gap between parts, edge margin, process note)
    "ACP4":   ("Alucobond / ACP 4 mm (0.5 mm Al skins, FR core)", 12.0, 15.0,
               "CNC router: Ø6 single-flute up-cut (or O-flute) carbide, 18000 rpm, 2500-3500 mm/min, one pass 4.2 mm on a spoilboard; holes inside, outlines outside with 4 tabs 6 x 1 mm"),
}

def mat_key(material):
    m = material.lower()
    if "acp" in m:                                                  # "ACP 2 x 4 mm" / "ACP 3 x 4 mm" = 2 / 3 bonded layers per panel
        import re; g = re.search(r"(\d) x 4 mm", m); return "ACP4", (int(g.group(1)) if g else 1)
    raise ValueError(material)

# ------------------------------------------------------------------ read the flat parts
parts, bars = [], []
for pn in sorted(p for p in REG.modules() if p.startswith("SM-")):
    f = os.path.join(ROOT, "sheet_metal", f"{pn}_flat.dxf")
    if not os.path.exists(f): continue
    PA = REG.part(pn).PART
    if PA.get("kind") == "bar":                                     # Rev C3: cut from angle / flat bar, not from a sheet
        bars.append(dict(pn=pn, name=PA["name"], material=PA["material"], size=PA["size"], qty=PA["qty"], note=REG.part(pn).SM.note)); continue
    key, layers = mat_key(PA["material"])
    doc = ezdxf.readfile(f); msp = doc.modelspace()
    ents = [e for e in msp if e.dxf.layer in ("CUT", "BEND")]
    bb = bbox.extents([e for e in ents if e.dxf.layer == "CUT"])
    polys = [e for e in ents if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == "CUT"]
    def area(p):
        pts = [(x, y) for x, y, *_ in p.get_points("xy")]
        return abs(sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))) / 2
    outer = max(polys, key=area)
    parts.append(dict(pn=pn, name=REG.part(pn).PART["name"], key=key, qty=PA["qty"] * layers, layers=layers, doc=doc, ents=ents, outer=outer,
                      x0=bb.extmin.x, y0=bb.extmin.y, w=bb.size.x, h=bb.size.y, size=PA["size"], material=PA["material"]))

# ------------------------------------------------------------------ MaxRects nesting (rectangles, 0/90 deg)
class Bin:
    def __init__(s, W, H): s.W, s.H, s.free, s.used = W, H, [(0, 0, W, H)], []
    def insert(s, w, h):
        best = None
        for fx, fy, fw, fh in s.free:
            for rw, rh, rot in ((w, h, 0), (h, w, 90)):
                if rw <= fw + 1e-6 and rh <= fh + 1e-6:
                    score = (min(fw - rw, fh - rh), max(fw - rw, fh - rh), fy, fx)   # best short side fit, then bottom-left
                    if best is None or score < best[0]: best = (score, fx, fy, rw, rh, rot)
        if best is None: return None
        _, x, y, rw, rh, rot = best
        s._split((x, y, rw, rh)); s.used.append((x, y, rw, rh)); return x, y, rot
    def _split(s, r):
        x, y, w, h = r; nf = []
        for fx, fy, fw, fh in s.free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy: nf.append((fx, fy, fw, fh)); continue
            if x > fx: nf.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: nf.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: nf.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: nf.append((fx, y + h, fw, fy + fh - y - h))
        s.free = [a for a in nf if not any(a != b and a[0] >= b[0] and a[1] >= b[1] and a[0] + a[2] <= b[0] + b[2] and a[1] + a[3] <= b[1] + b[3] for b in nf)]

def nest(key):
    label, gap, margin, note = MATS[key]
    items = []
    for p in parts:
        if p["key"] == key: items += [p] * p["qty"]
    items.sort(key=lambda p: -(max(p["w"], p["h"]) * 10000 + min(p["w"], p["h"])))
    boards = []
    for p in items:
        for b in boards:
            r = b["bin"].insert(p["w"] + gap, p["h"] + gap)
            if r: b["placed"].append((p, r)); break
        else:
            b = dict(bin=Bin(BOARD_W - 2 * margin + gap, BOARD_L - 2 * margin + gap), placed=[]); boards.append(b)
            r = b["bin"].insert(p["w"] + gap, p["h"] + gap)
            assert r, f"{p['pn']} does not fit on a board"
            b["placed"].append((p, r))
    return boards

def xform(p, x, y, rot, margin):
    """Matrix taking the part's own DXF coordinates to the board."""
    m = Matrix44.translate(-p["x0"], -p["y0"], 0)
    if rot == 90: m = m @ Matrix44.z_rotate(math.pi / 2) @ Matrix44.translate(p["h"], 0, 0)
    return m @ Matrix44.translate(margin + x, margin + y, 0)

def write_board(key, k, board, n_boards):
    label, gap, margin, note = MATS[key]
    doc = ezdxf.new("R2010", setup=True); doc.header["$INSUNITS"] = 4; doc.header["$MEASUREMENT"] = 1
    for name, col in (("SHEET", 8), ("CUT_OUTER", 1), ("CUT_INNER", 5), ("BEND", 3), ("LABEL", 2)): doc.layers.add(name, color=col)
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (BOARD_W, 0), (BOARD_W, BOARD_L), (0, BOARD_L)], close=True, dxfattribs={"layer": "SHEET"})
    rows = []; area = 0.0
    for i, (p, (x, y, rot)) in enumerate(board["placed"]):
        M = xform(p, x, y, rot, margin)
        for e in p["ents"]:
            c = e.copy(); c.transform(M)
            c.dxf.layer = "BEND" if e.dxf.layer == "BEND" else ("CUT_OUTER" if e is p["outer"] else "CUT_INNER")
            msp.add_entity(c)
        w, h = (p["w"], p["h"]) if rot == 0 else (p["h"], p["w"])
        cx, cy = margin + x + w / 2, margin + y + h / 2
        msp.add_text(f"{p['pn']}-{i+1}", height=min(12.0, max(4.0, min(w, h) / 8)), dxfattribs={"layer": "LABEL"}).set_placement((cx, cy), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        rows.append((i + 1, p["pn"], p["name"], rot, round(margin + x, 1), round(margin + y, 1), round(w, 1), round(h, 1)))
        area += w * h
    msp.add_text(f"{key} board {k}/{n_boards}: {label} - 1220 x 2440 mm - units mm - {datetime.date.today()}", height=10,
                 dxfattribs={"layer": "LABEL"}).set_placement((15, BOARD_L + 10))
    fn = f"{key}_board{k}.dxf"
    doc.saveas(os.path.join(HERE, fn))
    with open(os.path.join(HERE, f"{key}_board{k}_placements.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["n", "part", "name", "rotation_deg", "x_mm", "y_mm", "w_mm", "h_mm"]); w.writerows(rows)
    return fn, rows

def ezdxf_check(fn):
    d = ezdxf.readfile(os.path.join(HERE, fn)); a = d.audit(); return len(a.errors)

if __name__ == "__main__":
    for f in glob.glob(os.path.join(HERE, "*_board*.dxf")) + glob.glob(os.path.join(HERE, "*_board*_placements.csv")): os.remove(f)
    summary = []
    for key in MATS:
        boards = nest(key)
        if not boards: continue
        for k, b in enumerate(boards, 1):
            fn, rows = write_board(key, k, b, len(boards))
            used = sum(r[6] * r[7] for r in rows) / (BOARD_W * BOARD_L) * 100
            summary.append(dict(key=key, board=k, n_boards=len(boards), file=fn, parts=len(rows), used=used,
                                y_max=max(r[5] + r[7] for r in rows), errors=ezdxf_check(fn)))
            print(f"{fn}: {len(rows)} parts, {used:.0f} % of the board, uses up to y = {summary[-1]['y_max']:.0f} mm, audit errors {summary[-1]['errors']}")
    import json
    for pn in ("FB-08", "AN-06", "HW-19"):                          # Rev C3 stock parts that replace sheet parts
        PA = REG.part(pn).PART; bars.append(dict(pn=pn, name=PA["name"], material=PA["material"], size=PA["size"], qty=PA["qty"], note=""))
    json.dump(dict(summary=summary, bars=bars, parts=[{k: v for k, v in p.items() if k in ("pn", "name", "key", "qty", "layers", "w", "h", "size", "material")} for p in parts]),
              open(os.path.join(HERE, "cut_summary.json"), "w"), indent=1, default=float)

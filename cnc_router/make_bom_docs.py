"""MASMAX bill of materials as a spreadsheet and a PDF, from BOM.csv and cut_list.csv (written by cad/bom.py).
Run from cnc_router:  python3 make_bom_docs.py
  MASMAX_BOM.xlsx   sheets: Summary, BOM (all lines, unit price input + totals), Shopping list (buy items by supplier),
                    Steel stock (6 m lengths to buy), Saw cut list
  MASMAX_BOM.pdf    the same BOM, grouped by sub-assembly, with the stock to buy"""
import os, csv, math, collections, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as XLImage
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image

HERE = os.path.dirname(os.path.abspath(__file__))
BOM = list(csv.DictReader(open(os.path.join(HERE, "BOM.csv"))))
_cl = open(os.path.join(HERE, "cut_list.csv")).read().split("\n")
_k = next(i for i, l in enumerate(_cl) if l.startswith('"# stock') or l.startswith("# stock"))
CUT = list(csv.DictReader(_cl[:_k]))
BARS = [r for r in csv.reader(_cl[_k + 1:]) if r and r[0]]     # stock, "n bars of 6000 mm", "", "total cut x mm", "", "waste y mm"
LOGO = os.path.join(HERE, "brand", "MASMAX_logo.png")
REV, TODAY = "Rev C3", datetime.date.today().isoformat()
for r in BOM: r["qty"] = int(float(r["quantity"] or 0))
SA = sorted({r["sub_assembly"] for r in BOM}, key=lambda s: (s.split()[0], s))

def make_type(r):
    return {"Buy": "BUY", "Fabricate": "MAKE", "Print": "3D PRINT"}.get(r["print_or_fabricate"], r["print_or_fabricate"])

# ---------------------------------------------------------------- steel stock (6 m lengths, as computed by cad/bom.py)
npieces = collections.Counter()
for c in CUT: npieces[c["stock"]] += int(float(c["quantity"]))
STOCK = [(b[0], float(b[3].split()[2]), npieces[b[0]], int(b[1].split()[0])) for b in BARS]

# ---------------------------------------------------------------- Excel
HDR = PatternFill("solid", fgColor="1D2433"); SUB = PatternFill("solid", fgColor="F28014"); ALT = PatternFill("solid", fgColor="F2F4F7")
INP = PatternFill("solid", fgColor="FFF6D5")
thin = Side(style="thin", color="C8CCD4"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
wb = Workbook()

def head(ws, cols, widths, row=1):
    for j, (c, w) in enumerate(zip(cols, widths), 1):
        x = ws.cell(row=row, column=j, value=c); x.font = Font(bold=True, color="FFFFFF"); x.fill = HDR
        x.alignment = Alignment(vertical="center", wrap_text=True); x.border = BOX
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[row].height = 30

# Summary
ws = wb.active; ws.title = "Summary"
try:
    img = XLImage(LOGO); img.width, img.height = 330, 69; ws.add_image(img, "A1")
except Exception: pass
ws["A5"] = f"MASMAX 4x8 CNC router - Bill of materials ({REV}, {TODAY})"; ws["A5"].font = Font(bold=True, size=14)
ws["A6"] = "Working area 1450 x 2700 x 150 mm. Machine 2013 x 3366 mm, about 516 kg. Gantry, X carriage and Z box in Alucobond 4 mm (bolted, no welding)."
rows = [("BOM lines", len(BOM)), ("Pieces in total", sum(r["qty"] for r in BOM)),
        ("Lines to BUY", sum(1 for r in BOM if r["print_or_fabricate"] == "Buy")),
        ("Lines to MAKE (cut / drill / weld)", sum(1 for r in BOM if r["print_or_fabricate"] == "Fabricate")),
        ("Lines to 3D PRINT", sum(1 for r in BOM if r["print_or_fabricate"] == "Print")),
        ("Alucobond 4 mm boards 1220 x 2440", "1 to cut (38 pieces) + 1 spare"),
        ("Steel + aluminium 6 m lengths (all sizes)", sum(s[3] for s in STOCK)),
        ("Total cost (TZS) - fill unit prices on sheet 'BOM'", "=BOM!K{}".format(len(BOM) + 3))]
for i, (k, v) in enumerate(rows):
    ws.cell(row=8 + i, column=1, value=k).font = Font(bold=True); c = ws.cell(row=8 + i, column=2, value=v); c.alignment = Alignment(horizontal="left")
ws.cell(row=8 + len(rows) - 1, column=2).number_format = "#,##0"
r0 = 8 + len(rows) + 1
ws.cell(row=r0, column=1, value="Sub-assembly").font = Font(bold=True); ws.cell(row=r0, column=2, value="Lines").font = Font(bold=True); ws.cell(row=r0, column=3, value="Pieces").font = Font(bold=True)
for i, s in enumerate(SA):
    ws.cell(row=r0 + 1 + i, column=1, value=s); ws.cell(row=r0 + 1 + i, column=2, value=sum(1 for r in BOM if r["sub_assembly"] == s))
    ws.cell(row=r0 + 1 + i, column=3, value=sum(r["qty"] for r in BOM if r["sub_assembly"] == s))
ws.cell(row=r0 + len(SA) + 2, column=1, value="Prices are not filled in: enter the unit price (TZS) in the yellow column of sheet 'BOM'; totals update automatically.").font = Font(italic=True)
ws.cell(row=r0 + len(SA) + 3, column=1, value="Options not in this BOM: AC-18 aluminium-angle clevis or PC-18 printed clevis instead of the steel SM-18 (see alu_clevis/, printed_clevis/).").font = Font(italic=True)
ws.column_dimensions["A"].width = 52; ws.column_dimensions["B"].width = 34; ws.column_dimensions["C"].width = 10

# BOM
ws = wb.create_sheet("BOM")
cols = ["#", "Part no", "Description", "Material", "Size", "Qty", "Make / buy", "Sub-assembly", "Source / supplier", "Unit price TZS", "Line total TZS", "Notes"]
head(ws, cols, [5, 9, 52, 30, 30, 6, 10, 22, 40, 13, 15, 30])
for i, r in enumerate(BOM, 2):
    vals = [int(r["item"]), r["part_number"], r["description"], r["material"], r["size"], r["qty"], make_type(r), r["sub_assembly"],
            r["supplier_type"], float(r["unit_cost_TZS"]) if r["unit_cost_TZS"] else None, f"=IF(J{i}=\"\",\"\",F{i}*J{i})", r["notes"]]
    for j, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=j, value=v); c.border = BOX; c.alignment = Alignment(vertical="top", wrap_text=j in (3, 4, 5, 9, 12))
        if i % 2: c.fill = ALT
    ws.cell(row=i, column=10).fill = INP; ws.cell(row=i, column=10).number_format = "#,##0"; ws.cell(row=i, column=11).number_format = "#,##0"
n = len(BOM) + 1
ws.cell(row=n + 2, column=9, value="TOTAL").font = Font(bold=True)
t = ws.cell(row=n + 2, column=11, value=f"=SUM(K2:K{n})"); t.font = Font(bold=True); t.number_format = "#,##0"
ws.freeze_panes = "C2"; ws.auto_filter.ref = f"A1:L{n}"

# Shopping list (BUY items by supplier)
ws = wb.create_sheet("Shopping list")
head(ws, ["Supplier", "Part no", "Description", "Size / spec", "Qty", "Bought?"], [42, 9, 60, 36, 6, 9])
row = 2
for sup in sorted({r["supplier_type"] for r in BOM if r["print_or_fabricate"] == "Buy"}):
    c = ws.cell(row=row, column=1, value=sup); c.font = Font(bold=True, color="FFFFFF"); c.fill = SUB
    for j in range(2, 7): ws.cell(row=row, column=j).fill = SUB
    row += 1
    for r in (x for x in BOM if x["print_or_fabricate"] == "Buy" and x["supplier_type"] == sup):
        for j, v in enumerate(["", r["part_number"], r["description"], r["size"], r["qty"], "[  ]"], 1):
            c = ws.cell(row=row, column=j, value=v); c.border = BOX; c.alignment = Alignment(vertical="top", wrap_text=j in (3, 4))
        row += 1
ws.freeze_panes = "A2"

# Steel stock
ws = wb.create_sheet("Bar stock to buy")
head(ws, ["Stock (S235 unless noted)", "Pieces", "Total length m", "6 m lengths to buy"], [55, 8, 15, 18])
for i, (k, tot, npc, nb) in enumerate(STOCK, 2):
    for j, v in enumerate([k, npc, round(tot / 1000, 2), nb], 1): ws.cell(row=i, column=j, value=v).border = BOX
ws.cell(row=len(STOCK) + 3, column=1, value="Lengths: first-fit decreasing, 3 mm saw kerf. Pick the straightest tubes for the rails (FR-14).").font = Font(italic=True)

# Saw cut list
ws = wb.create_sheet("Saw cut list")
head(ws, ["Part no", "Description", "Stock", "Cut length mm", "Qty", "End cut", "Total length mm"], [9, 50, 42, 13, 6, 14, 15])
for i, c in enumerate(CUT, 2):
    for j, k in enumerate(["part_number", "description", "stock", "cut_length_mm", "quantity", "end_cut", "total_length_mm"], 1):
        v = c[k]
        try: v = float(v) if k in ("cut_length_mm", "total_length_mm") else (int(float(v)) if k == "quantity" else v)
        except ValueError: pass
        x = ws.cell(row=i, column=j, value=v); x.border = BOX; x.alignment = Alignment(wrap_text=j in (2, 3), vertical="top")
ws.freeze_panes = "A2"
xlsx = os.path.join(HERE, "MASMAX_BOM.xlsx"); wb.save(xlsx)

# ---------------------------------------------------------------- PDF
ss = getSampleStyleSheet()
P7 = ParagraphStyle("p7", parent=ss["Normal"], fontSize=7, leading=8.4)
P7B = ParagraphStyle("p7b", parent=P7, fontName="Helvetica-Bold", textColor=colors.white)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11, spaceBefore=6, spaceAfter=3, textColor=colors.HexColor("#1D2433"))
NAVY, ORANGE = colors.HexColor("#1D2433"), colors.HexColor("#F28014")
def esc(s): return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def page_deco(c, d):
    c.saveState(); w, h = landscape(A4)
    c.drawImage(LOGO, w - 62 * mm, h - 16 * mm, width=50 * mm, height=10.5 * mm, mask="auto")
    c.setFont("Helvetica", 7); c.setFillColor(colors.grey)
    c.drawString(12 * mm, 7 * mm, f"MASMAX 4x8 CNC router  |  Bill of materials  |  {REV}  |  {TODAY}")
    c.drawRightString(w - 12 * mm, 7 * mm, f"page {d.page}"); c.restoreState()

def tbl(data, widths, header_bg=NAVY):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), header_bg), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C8CCD4")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F4F7")]),
                           ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    return t

story = [Paragraph(f"Bill of materials - MASMAX 4x8 CNC router ({REV})", H1),
         Paragraph("Working area 1450 x 2700 x 150 mm. Machine 2013 x 3366 mm, about 516 kg. Frame and rails in steel tube; gantry, X carriage and Z box in "
                   "Alucobond 4 mm (bolted, no welding). Generated from the CAD model (cad/bom.py), so it matches the drawings and cutting files.", P7), Spacer(0, 4)]
summ = [[Paragraph(x, P7B) for x in ("Item", "Value")]]
for k, v in [("BOM lines / pieces", f"{len(BOM)} lines, {sum(r['qty'] for r in BOM)} pieces"),
             ("To BUY / MAKE / 3D PRINT", f"{sum(1 for r in BOM if r['print_or_fabricate']=='Buy')} / {sum(1 for r in BOM if r['print_or_fabricate']=='Fabricate')} / {sum(1 for r in BOM if r['print_or_fabricate']=='Print')} lines"),
             ("Alucobond 4 mm boards 1220 x 2440", "1 to cut (38 pieces, file MASMAX_ACP_order) + 1 spare"),
             ("Steel + aluminium 6 m lengths", f"{sum(s[3] for s in STOCK)} lengths in {len(STOCK)} sizes (table at the end)"),
             ("Prices", "Not filled in: use MASMAX_BOM.xlsx (yellow column) to price the machine.")]:
    summ.append([Paragraph(k, P7), Paragraph(v, P7)])
story += [tbl(summ, [70 * mm, 200 * mm]), Spacer(0, 4)]
W = [8 * mm, 14 * mm, 76 * mm, 42 * mm, 44 * mm, 9 * mm, 18 * mm, 62 * mm]
for s in SA:
    rows = [r for r in BOM if r["sub_assembly"] == s]
    story.append(Paragraph(f"{esc(s)}  ({len(rows)} lines, {sum(r['qty'] for r in rows)} pieces)", H2))
    data = [[Paragraph(x, P7B) for x in ("#", "Part", "Description", "Material", "Size", "Qty", "Make/buy", "Source")]]
    for r in rows:
        data.append([Paragraph(r["item"], P7), Paragraph(r["part_number"], P7), Paragraph(esc(r["description"]), P7), Paragraph(esc(r["material"]), P7),
                     Paragraph(esc(r["size"]), P7), Paragraph(str(r["qty"]), P7), Paragraph(make_type(r), P7), Paragraph(esc(r["supplier_type"]), P7)])
    story.append(tbl(data, W))
story += [PageBreak(), Paragraph("Steel and aluminium stock to buy (6 m lengths)", H2)]
data = [[Paragraph(x, P7B) for x in ("Stock", "Pieces", "Total length", "6 m lengths")]]
for k, tot, npc, nb in STOCK: data.append([Paragraph(esc(k), P7), Paragraph(str(npc), P7), Paragraph(f"{tot / 1000:.2f} m", P7), Paragraph(f"<b>{nb}</b>", P7)])
story += [tbl(data, [120 * mm, 20 * mm, 30 * mm, 30 * mm], ORANGE),
          Paragraph("First-fit decreasing, 3 mm saw kerf. Saw lengths per part: cut_list.csv / MASMAX_BOM.xlsx sheet 'Saw cut list'. "
                    "Pick the straightest tubes for the Y rails FR-14.", P7), Spacer(0, 6),
          Paragraph("Notes", H2),
          Paragraph("Options not in this BOM: the roller clevis SM-18 (welded steel) can be replaced by AC-18 (aluminium angle, alu_clevis/) or PC-18 (3D printed, test only, printed_clevis/). "
                    "Items marked ASSUMED in calculations.md section 11 (motor torque, gearbox dimensions, bar sizes, ACP grade) must be checked with the seller before buying.", P7)]
pdf = os.path.join(HERE, "MASMAX_BOM.pdf")
SimpleDocTemplate(pdf, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=18 * mm, bottomMargin=12 * mm,
                  title="MASMAX CNC router - Bill of materials").build(story, onFirstPage=page_deco, onLaterPages=page_deco)
print(xlsx, pdf, len(BOM), "lines;", sum(s[3] for s in STOCK), "steel lengths")

"""MASMAX illustrated assembly guide (PDF) from assembly.md + the step pictures of cad/assembly_guide_images.py + BOM.csv.
Run from cnc_router:  (cd cad && xvfb-run -a python3 assembly_guide_images.py) && python3 make_assembly_guide.py
  -> MASMAX_Assembly_Guide.pdf
Every step: picture (parts of this step in colour, parts fitted before see-through grey), parts list for the step,
the instructions (assembly.md, unchanged wording) and a CHECK box with the targets to reach before going on."""
import os, re, csv, json, datetime
from PIL import Image as PImage, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, Image, PageBreak,
                                KeepTogether, CondPageBreak, NextPageTemplate)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "renders", "assembly_guide")
LOGO = os.path.join(HERE, "brand", "MASMAX_logo.png")
LBL = json.load(open(os.path.join(IMG, "labels.json")))
BOM = {r["part_number"]: r for r in csv.DictReader(open(os.path.join(HERE, "BOM.csv")))}
REV, TODAY = "Rev C3", datetime.date.today().isoformat()
TMP = os.path.join(IMG, "_labelled"); os.makedirs(TMP, exist_ok=True)

DJ = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", DJ + "DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DVB", DJ + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", DJ + "DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DVM", DJ + "DejaVuSansMono.ttf"))   # no oblique installed
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB"); registerFontFamily("DVM", normal="DVM", bold="DVM", italic="DVM", boldItalic="DVM")
NAVY, ORANGE, GREY = colors.HexColor("#1D2433"), colors.HexColor("#F28014"), colors.HexColor("#C8CCD4")
BODY = ParagraphStyle("b", fontName="DV", fontSize=8.6, leading=11.2, spaceAfter=2.5)
SMALL = ParagraphStyle("s", parent=BODY, fontSize=7.4, leading=9.2, spaceAfter=0)
CAP = ParagraphStyle("c", parent=BODY, fontName="DVI", fontSize=7.6, leading=9.4, textColor=colors.HexColor("#444"), spaceAfter=6)
H1 = ParagraphStyle("h1", fontName="DVB", fontSize=16, leading=20, textColor=NAVY, spaceBefore=2, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="DVB", fontSize=11.5, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4)
TH = ParagraphStyle("th", parent=SMALL, fontName="DVB", textColor=colors.white)

def inline(s):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<font name='DVM'>\1</font>", s)
    return s

def table(rows, widths, head=NAVY, fs=SMALL):
    data = [[Paragraph(inline(c) if i else f"<b>{inline(c)}</b>", fs if i else TH) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), head), ("GRID", (0, 0), (-1, -1), 0.25, GREY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F4F7")]),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t

def box(title, items, bg="#FFF6D5", edge="#F28014"):
    rows = [[Paragraph(f"<b>{title}</b>", BODY)]] + [[Paragraph("☐  " + inline(i), BODY)] for i in items]
    t = Table(rows, colWidths=[180 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg)), ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor(edge)),
                           ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    return t

def callout(text):
    t = Table([[Paragraph(inline(text), BODY)]], colWidths=[180 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDECEA")), ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#C0392B")),
                           ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
    return t

def labelled(fn):
    """Exploded views: draw the part-number labels on the picture."""
    src = os.path.join(IMG, fn); labs = LBL.get(fn) or []
    if not labs: return src
    im = PImage.open(src).convert("RGB"); d = ImageDraw.Draw(im); W, H = im.size
    f = ImageFont.truetype(DJ + "DejaVuSans-Bold.ttf", int(H * 0.026))
    for t, x, y in labs:
        if not (0 <= x <= 1 and 0 <= y <= 1): continue
        px, py = x * W, (1 - y) * H; tw = d.textlength(t, font=f); th = H * 0.03
        d.rectangle([px - tw / 2 - 5, py - th / 2 - 2, px + tw / 2 + 5, py + th / 2 + 2], fill=(255, 255, 255), outline=(29, 36, 51), width=2)
        d.text((px - tw / 2, py - th / 2), t, font=f, fill=(29, 36, 51))
    out = os.path.join(TMP, fn); im.save(out); return out

def pic(fn, caption, w=180 * mm):
    p = labelled(fn); iw, ih = PImage.open(p).size
    im = Image(p, width=w, height=w * ih / iw)
    return [im, Paragraph(caption, CAP)]

def pics2(a, b, caption):
    pa, pb = labelled(a), labelled(b); w = 89 * mm
    ims = [Image(p, width=w, height=w * PImage.open(p).size[1] / PImage.open(p).size[0]) for p in (pa, pb)]
    t = Table([ims], colWidths=[90 * mm, 90 * mm]); t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return [t, Paragraph(caption, CAP)]

def parts(pns, title="Parts for this step"):
    rows = [["Part", "Description", "Size / spec", "Qty (machine)"]]
    for pn in pns:
        r = BOM.get(pn)
        if r: rows.append([pn, r["description"][:90], r["size"][:48], r["quantity"]])
    return [Paragraph(f"<b>{title}</b>", SMALL), Spacer(0, 1.5), table(rows, [16 * mm, 92 * mm, 54 * mm, 18 * mm]), Spacer(0, 5)]

LEGEND = "Colour = parts fitted in this step.  See-through grey = parts already fitted."
# ---------------------------------------------------------------- what goes where (inserted before the matching line of assembly.md)
INSERT = {
    "## 1.": pic("01_frame.png", "Step 1 - frame SA-1: 40x40 side tubes, 9 cross members, 5 stringers, 19 legs, stretchers and diagonals, levelling feet.")
             + parts(["FR-01", "FR-02", "FR-03", "FR-04", "FR-05", "FR-06", "FR-07", "FR-08", "FR-09", "SM-13", "BP-18", "CS-02"]),
    "## 2.": pic("02_rails_racks.png", "Step 2 - Y rail tubes FR-14 bolted and shimmed on the side tubes, rack hangers and racks, limit posts and bumpers. " + LEGEND)
             + parts(["FR-14", "HW-13", "FB-04", "BP-09", "PP-04", "PP-08", "BP-19", "AL-04"]),
    "## 3.": pic("03_bed.png", "Step 3 - bed SA-5: MDF plenum, spoilboard and aluminium edge angles on the stringers. " + LEGEND)
             + parts(["MD-01", "MD-02", "AL-01", "AL-02", "HW-01"]),
    "## 4.": pics2("04b_roller.png", "04_roller_exploded.png", "Step 4 - roller unit: clevis SM-18, 2x 6200-2RS (BP-24), axle HW-12 (M10x40 button head + nyloc). "
                   "Right: the stack on the axle. 48 units + 4 spare. Option: aluminium-angle clevis AC-18 (alu_clevis/AC_alu_clevis.pdf).")
             + parts(["SM-18", "BP-24", "HW-12", "HW-02"]),
    "0. **Rev C: ACP panels": parts(["SM-01", "SM-04", "SM-05", "SM-06", "SM-07", "SM-09", "SM-12", "SM-14", "SM-19", "SM-20", "SM-21", "SM-24", "HW-14", "CS-03"],
                                    "Alucobond (ACP) parts - cut by the sign shop from MASMAX_ACP_order (1 board 4x8)"),
    "1. **Side boxes**": pics2("05a_side_box.png", "05a_side_box_exploded.png", "Step 5.1 - left side box: doubled-ACP side plate SM-01 and top plate SM-04, steel inner plate SM-08, "
                               "anti-lift angle SM-17, corner angles AN-01, edge angles AN-04, end plates SM-12, web SM-14. Right: exploded. Build the right box the same way (mirror).")
                         + parts(["SM-01", "SM-04", "SM-08", "SM-12", "SM-14", "SM-17", "AN-01", "AN-04", "HW-15", "HW-16"]),
    "2. **Beam": pic("05b_beam.png", "Step 5.2 - twin beam FR-10 (RHS 100x50x3) bolted between the side boxes through clips AN-05 and backing bars SM-23. " + LEGEND)
                 + parts(["FR-10", "AN-05", "SM-23", "HW-17"]),
    "3. **Y roller units": pic("05c_y_rollers.png", "Step 5.3 - 10 Y roller units per side box (seen from below, left box): 4 on top, 2 outer, 2 inner, 2 anti-lift; "
                               "steel pads FB-07 behind the units on ACP. " + LEGEND)
                           + parts(["SM-18", "BP-24", "HW-12", "FB-07", "HW-02"]),
    "4. **Y drive": pics2("05d_y_drive.png", "05d_y_drive_exploded.png", "Step 5.4 - Y drive (left): shelf SM-02 with gussets SM-03, gearbox BP-25 bolted up under the shelf, "
                          "motor BP-06, split pinion BP-08 on the gearbox shaft, guard PP-07, motor cover PP-02. Right: exploded.")
                    + parts(["SM-02", "SM-03", "BP-25", "BP-06", "BP-08", "PP-07", "PP-02", "HW-11"]),
    "5. **X screw and motor": pic("05e_x_drive.png", "Step 5.5 - X ball screw SFU1610 on BF12 / BK12 and risers FB-06, X motor on the 3-layer ACP plate SM-07 with 4 standoffs HW-19, "
                                  "coupler, X limit targets SM-15, drag-chain tray AL-05. " + LEGEND)
                             + parts(["FB-06", "BP-13", "BP-14", "BP-10", "BP-15", "SM-07", "HW-19", "SM-15", "AL-05", "PP-06"]),
    "## 6.": pics2("06_x_carriage.png", "06_x_carriage_exploded.png", "Step 6 - X carriage SA-3 around the beam (with the Z column FR-13 on its spine FB-03): "
                   "doubled-ACP plates SM-05 / SM-19 / 2x SM-20, corner angles AN-02, 16 roller units, nut plate SM-06 + FB-08 + AN-06. Right: exploded.")
             + parts(["FR-13", "FB-03", "SM-05", "SM-19", "SM-20", "AN-02", "SM-06", "FB-08", "AN-06", "BP-12", "FB-07", "HW-03", "HW-07"]),
    "## 7.": pics2("07_z_axis.png", "07_z_axis_exploded.png", "Step 7 - Z axis SA-4: moving doubled-ACP box (SM-09, 2x SM-21, 2x SM-24, angles AN-03) on 12 roller units, "
                   "SFU1605 on BK12 / BF12, NEMA 23 on the shelf SM-10, spindle clamp and spindle, dust shoe. Right: exploded.")
             + parts(["SM-09", "SM-21", "SM-24", "AN-03", "FB-05", "SM-11", "SM-10", "BP-11", "BP-07", "BP-16", "BP-17", "PP-01", "PP-03"]),
    "## 8.": parts(["EL-01", "EL-02", "EL-03", "EL-04", "EL-05", "EL-06", "EL-07", "EL-08", "EL-09", "EL-10", "EL-11", "EL-12", "PP-09", "DC-01"],
                   "Electrical parts (wiring diagram: drawing CNC-E01 in the drawing set)"),
}
CHECKS = {
    "## 1.": ["Top rectangle diagonals equal within **1 mm** (after tacking and every 10 welds)", "Legs square to the top on two faces",
              "Top of the side tubes level within **0.5 mm** (levelling feet)", "Frame painted, except nothing yet - rail tubes come next"],
    "## 2.": ["Running faces ground bare and flat, lightly oiled, **not painted**", "Each FR-14 straight to the string within **0.2 mm**",
              "Top face level within **0.2 mm** over the length", "The two tubes parallel within **0.3 mm** (1550 mm inner spacing) and level with each other within **0.2 mm**",
              "Rack pitch line parallel to the rail within **0.1 mm**; joints set with a spare rack piece"],
    "## 3.": ["Plenum glued and sealed", "Spoilboard surfaced only once the machine runs (step 9.6)"],
    "## 4.": ["Clevis inside gap **22 mm**, slots in line (Ø10 rod passes)", "Axle at **25 Nm**; both bearings turn freely and smoothly",
              "Normal-clearance bearings (not C3); rough bearings rejected"],
    "## 5.": ["Side box: SM-01 and SM-08 inner faces parallel within **0.3 mm**, diagonals equal", "Beam square to the side boxes within **0.3 mm over 300 mm**",
              "Gantry pushes the full length with a **constant force**; no roller turns freely", "Anti-lift rollers **0.02-0.05 mm** clear of the tube",
              "Pinion in full mesh with no tight spot along the whole rack; SM-02 at 22 Nm", "Lost motion on reversal ≤ **0.05 mm** (else controller backlash compensation)",
              "Gantry diagonals (1000 x 1000) equal within **0.3 mm**; both Y home switches trip at the same place"],
    "## 6.": ["Z column square to SM-05 within **0.1 mm per 100 mm** (two faces); spine bolts 40 Nm", "SM-20 length between front and rear plates **176.0 +0/-0.3 mm**",
              "No play at the tool when rocking the carriage; constant rolling force", "Ball-screw run-out at mid travel ≤ **0.05 mm**; nut runs without side load"],
    "## 7.": ["Z box square on a flat plate before tightening", "No play, constant force over the Z travel", "Spindle tram ≤ **0.05 mm** over a Ø150 sweep",
              "Dust-shoe brush 3-5 mm below the collet nut"],
    "## 8.": ["Both E-stops drop K1 and cut the motor PSU and VFD (tested before anything moves)", "Drivers at **4.2 A peak**, 50 % idle current, 1/8 microstep",
              "Drivers stay enabled when idle (Z back-drive)", "Every sensor lights its input in LinuxCNC; gap 2 mm"],
    "## 9.": ["Motor step angle checked (1.8° or 0.9°) and steps/mm set", "1000 mm square: diagonals within **0.3 mm**", "Ø200 circle round within **0.1-0.15 mm**",
              "First cuts light (≤ 40 N lateral): 3 mm deep, 2.5 m/min"],
}

# ---------------------------------------------------------------- parse assembly.md
md = open(os.path.join(HERE, "assembly.md")).read().split("\n")
story = []
title_md = md[0].lstrip("# ").strip()

class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "h1":
            self.notify("TOCEntry", (0, f.getPlainText(), self.page))

def deco(c, d):
    c.saveState(); w, h = A4
    c.drawImage(LOGO, w - 60 * mm, h - 15 * mm, width=48 * mm, height=10 * mm, mask="auto")
    c.setStrokeColor(ORANGE); c.setLineWidth(1.2); c.line(15 * mm, h - 17 * mm, w - 15 * mm, h - 17 * mm)
    c.setFont("DV", 7); c.setFillColor(colors.grey)
    c.drawString(15 * mm, 8 * mm, f"MASMAX 4x8 CNC router  |  Assembly guide  |  {REV}  |  {TODAY}")
    c.drawRightString(w - 15 * mm, 8 * mm, f"page {d.page}"); c.restoreState()

def cover(c, d):
    c.saveState(); w, h = A4
    c.setFillColor(NAVY); c.rect(0, h - 95 * mm, w, 95 * mm, fill=1, stroke=0)
    c.drawImage(os.path.join(HERE, "brand", "MASMAX_logo_white.png"), 20 * mm, h - 45 * mm, width=110 * mm, height=23 * mm, mask="auto")
    c.setFillColor(colors.white); c.setFont("DVB", 24); c.drawString(20 * mm, h - 65 * mm, "4x8 CNC Router - Assembly Guide")
    c.setFont("DV", 11); c.drawString(20 * mm, h - 75 * mm, f"{REV}  |  Alucobond gantry, roller guides, rack and pinion Y  |  {TODAY}")
    p = os.path.join(IMG, "08_complete.png"); iw, ih = PImage.open(p).size; W = 180 * mm
    c.drawImage(p, 15 * mm, h - 100 * mm - W * ih / iw, width=W, height=W * ih / iw)
    c.setFillColor(NAVY); c.setFont("DV", 9)
    y = 62 * mm
    for k, v in (("Working area", "1450 x 2700 x 150 mm (full 4x8 sheets)"), ("Machine", "2013 x 3366 mm, bed top 856 mm, about 516 kg"),
                 ("Guides", "48 roller units (2x 6200-2RS each) on RHS 100x50 steel tubes"), ("Drives", "Y: 2x 86HS78 + 4:1 gearbox, rack m2  |  X: SFU1610  |  Z: SFU1605"),
                 ("Control", "LinuxCNC + Mesa 7i96S, 1.5 kW 65 mm spindle")):
        c.setFont("DVB", 9); c.drawString(20 * mm, y, k); c.setFont("DV", 9); c.drawString(55 * mm, y, v); y -= 6 * mm
    c.setFont("DV", 7); c.setFillColor(colors.grey); c.drawString(20 * mm, 12 * mm, "Read with the drawing set CNC_drawing_set.pdf and the bill of materials MASMAX_BOM.pdf.")
    c.restoreState()

doc = Doc(os.path.join(HERE, "MASMAX_Assembly_Guide.pdf"), pagesize=A4, title="MASMAX CNC router - Assembly guide", author="MASMAX")
fr = Frame(15 * mm, 13 * mm, 180 * mm, 262 * mm, id="f")
doc.addPageTemplates([PageTemplate("cover", [fr], onPage=cover), PageTemplate("body", [fr], onPage=deco)])
story += [NextPageTemplate("body"), PageBreak()]
toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t0", fontName="DV", fontSize=10, leading=16, leftIndent=0)]
story += [Paragraph("Contents", ParagraphStyle("h1c", parent=H1)), toc, Spacer(0, 8),
          Paragraph("<b>How to use this guide</b>", H2),
          Paragraph("Work through the steps in order. Every step shows a picture: <b>parts in colour are fitted in that step</b>, see-through grey parts were fitted before. "
                    "Exploded pictures carry the part numbers. Part numbers (FR-14, SM-01 ...) are the numbers of the bill of materials and the drawings. "
                    "'Qty' in the part lists is the quantity for the whole machine. Tick each box in the yellow CHECK panels before going on: "
                    "a fault found later costs much more time.", BODY),
          Paragraph("References: <b>CNC-02..08</b> assembly drawings, <b>CNC-SM / PP / D</b> part drawings, <b>CNC-E01</b> wiring (CNC_drawing_set.pdf); "
                    "calc §x = calculations.md.", BODY), Spacer(0, 4),
          box("SAFETY", ["Never weld near Alucobond (ACP): all welding is done on steel parts before any ACP is fitted (step 5.0.6).",
                         "All mains wiring by a qualified electrician; test both E-stops before anything moves.",
                         "Wear eye protection when grinding; keep the spindle guard and dust extraction on; never reach into the machine while it is powered."],
              bg="#FDECEA", edge="#C0392B"), PageBreak()]

i = 1; section = None; quote = []; tbl = []; first_h2 = True
def flush_table():
    global tbl
    if tbl:
        rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in tbl if not re.match(r"^\|\s*-", r)]
        n = len(rows[0]); w = {4: [44, 46, 22, 68], 3: [40, 90, 50]}.get(n, [180 / n] * n)
        story.append(table(rows, [x * mm for x in w])); story.append(Spacer(0, 5)); tbl = []
def flush_quote():
    global quote
    if quote: story.append(callout(" ".join(quote))); story.append(Spacer(0, 5)); quote = []
def end_section():
    if section and section in CHECKS:
        story.append(Spacer(0, 4)); story.append(KeepTogether(box(f"CHECK before going on ({section[3:].strip()})", CHECKS[section]))); story.append(Spacer(0, 4))

while i < len(md):
    line = md[i]; s = line.strip(); i += 1
    if not s.startswith("|"): flush_table()
    if not s.startswith(">"): flush_quote()
    if s.startswith("## "):
        end_section(); section = s[:5].strip() if s[3].isdigit() else s
        key = s[:5].strip() + ("." if not s[:5].strip().endswith(".") else "")
        if not first_h2: story.append(PageBreak())
        first_h2 = False
        story.append(Paragraph(inline(s[3:]), H1))
        k = s.split()[1] if len(s.split()) > 1 else ""
        sk = "## " + k
        if sk in INSERT: story += INSERT[sk]
        section = sk
        continue
    if s.startswith(">"): quote.append(s.lstrip("> ").strip()); continue
    if s.startswith("|"): tbl.append(s); continue
    if not s: continue
    for k, v in INSERT.items():
        if not k.startswith("##") and s.startswith(k):
            story.append(CondPageBreak(110 * mm)); story += v
    indent = (len(line) - len(line.lstrip(" "))) // 3
    m = re.match(r"^(\d+)\.\s+(.*)", s)
    if m:
        story.append(Paragraph(inline(m.group(2)), ParagraphStyle("n", parent=BODY, leftIndent=10 + 12 * indent, bulletIndent=12 * indent, bulletFontName="DVB"),
                               bulletText=m.group(1) + "."))
    elif s.startswith("- "):
        story.append(Paragraph(inline(s[2:]), ParagraphStyle("u", parent=BODY, leftIndent=10 + 12 * indent, bulletIndent=2 + 12 * indent, bulletFontName="DV"), bulletText="•"))
    else:
        story.append(Paragraph(inline(s), BODY))
flush_table(); flush_quote(); end_section()
story += [PageBreak(), Paragraph("Finished machine", H1)]
story += pic("08_complete.png", "The complete MASMAX 4x8 CNC router, front right.", w=160 * mm) + pic("08b_complete_rear.png", "Rear left: X motor on its plate, both Y drives, drag-chain trays.", w=160 * mm)
doc.multiBuild(story)
print("written", doc.filename)

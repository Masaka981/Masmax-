#!/usr/bin/env python3
"""
Assemble outputs/pdf/MASMAX_documentation.pdf:
  cover + 3D renders, electrical verification report, calculations, BOM,
  Proteus guide (rendered from the Markdown sources), then the KiCad
  schematic PDF, PCB layer plots and drill map.
"""
import glob
import os
import re
import subprocess
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import design as D  # noqa: E402

OUTPDF = os.path.join(ROOT, "outputs", "pdf")
ss = getSampleStyleSheet()
S = {
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=16,
                         spaceAfter=6, textColor=colors.HexColor("#123")),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12.5,
                         spaceBefore=8, spaceAfter=4),
    "h3": ParagraphStyle("h3", parent=ss["Heading3"], fontSize=11),
    "p": ParagraphStyle("p", parent=ss["BodyText"], fontSize=9, leading=12),
    "li": ParagraphStyle("li", parent=ss["BodyText"], fontSize=9, leading=12,
                         leftIndent=12, bulletIndent=3),
    "q": ParagraphStyle("q", parent=ss["BodyText"], fontSize=9, leading=12,
                        leftIndent=10, textColor=colors.HexColor("#7a1f00"),
                        backColor=colors.HexColor("#fff3e6"), borderPadding=4),
    "td": ParagraphStyle("td", parent=ss["BodyText"], fontSize=7, leading=8.6),
    "code": ParagraphStyle("code", parent=ss["Code"], fontSize=7.5),
}


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r'<font face="Courier">\1</font>', t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def md_to_flow(path, width):
    flow = []
    lines = open(path).read().splitlines()
    i = 0
    para = []

    def flush():
        if para:
            flow.append(Paragraph(inline(" ".join(para)), S["p"]))
            para.clear()

    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                r = lines[i].strip()
                if not re.match(r"^\|[\s\-:|]+\|$", r):
                    rows.append([c.strip() for c in r.strip("|").split("|")])
                i += 1
            ncol = max(len(r) for r in rows)
            data = [[Paragraph(inline(c), S["td"]) for c in r + [""] *
                     (ncol - len(r))] for r in rows]
            t = Table(data, colWidths=[width / ncol] * ncol, repeatRows=1)
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
                ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            flow += [t, Spacer(1, 4)]
            continue
        if s.startswith("#"):
            flush()
            lvl = len(s) - len(s.lstrip("#"))
            flow.append(Paragraph(inline(s.lstrip("#").strip()),
                                  S["h%d" % min(lvl, 3)]))
        elif s.startswith("> ") and not para:
            flush()
            flow.append(Paragraph(inline(s.lstrip("> ")), S["q"]))
        elif re.match(r"^(\*|-|\d+\.)\s", s):
            flush()
            m = re.match(r"^(\*|-|\d+\.)\s+(.*)", s)
            txt = [m.group(2)]
            while (i + 1 < len(lines) and lines[i + 1].startswith("  ")
                   and lines[i + 1].strip() and not re.match(
                       r"^(\*|-|\d+\.)\s", lines[i + 1].strip())):
                i += 1
                txt.append(lines[i].strip())
            bullet = m.group(1) if m.group(1)[0].isdigit() else "•"
            indent = (len(ln) - len(ln.lstrip())) // 3
            st = ParagraphStyle("lix", parent=S["li"],
                                leftIndent=12 + 10 * indent,
                                bulletIndent=3 + 10 * indent)
            flow.append(Paragraph(inline(" ".join(txt)), st, bulletText=bullet))
        elif s == "---":
            flush()
            flow.append(Spacer(1, 6))
        elif not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()
    return flow


def footer(c, doc):
    c.saveState()
    c.setFont("Helvetica", 7)
    c.drawString(15 * mm, 8 * mm, "%s rev %s - %s" % (D.TITLE, D.REV, D.DATE))
    c.drawRightString(195 * mm, 8 * mm, "page %d" % doc.page)
    c.restoreState()


def main():
    body = os.path.join(OUTPDF, "_body.pdf")
    doc = SimpleDocTemplate(body, pagesize=A4, leftMargin=15 * mm,
                            rightMargin=15 * mm, topMargin=14 * mm,
                            bottomMargin=14 * mm, title=D.TITLE)
    W = A4[0] - 30 * mm
    f = []
    f.append(Paragraph(D.TITLE, ParagraphStyle(
        "t", parent=S["h1"], fontSize=22, alignment=TA_CENTER,
        spaceAfter=4)))
    f.append(Paragraph("Engineering design package - revision %s - %s" %
                       (D.REV, D.DATE), ParagraphStyle(
                           "st", parent=S["p"], alignment=TA_CENTER,
                           fontSize=11)))
    f.append(Spacer(1, 6))
    img = os.path.join(ROOT, "outputs", "3d", "masmax_3d_front_left.png")
    if os.path.exists(img):
        f.append(Image(img, width=W, height=W * 0.62, kind="proportional"))
    spec = [
        ["Controller", "Arduino Nano classic (ATmega328P, 5 V), socketed"],
        ["Servo outputs", "6 x MG996R on D2-D7 via 330 R; 1x3 2.54 mm headers"],
        ["Bluetooth", "HC-05 breakout: D10 RX <- TXD, D11 TX -> 1k/2k -> RXD"],
        ["Input", "6.0 V regulated, XT60PW-M, 20 A ATO fuse, SMBJ6.5A TVS"],
        ["Logic supply", "LT1763-5 LDO behind SS34 isolation diode + 1000 uF hold-up"],
        ["PCB", "110 x 81 mm, 2 layers, 1.2 mm FR4, 2 oz Cu, 4 x M3"],
        ["Design basis", "15 A worst case (6 x 2.5 A MG996R reference stall - "
                         "MUST be verified by measurement)"],
        ["Checks", "KiCad DRC 0 violations; schematic = PCB = design source "
                   "(113 pins, 23 nets); copper widths measured on filled pours"],
    ]
    t = Table([[Paragraph("<b>%s</b>" % a, S["td"]), Paragraph(b, S["td"])]
               for a, b in spec], colWidths=[35 * mm, W - 35 * mm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    f += [t, Spacer(1, 4)]
    f.append(Paragraph(
        "Contents: verification report - calculations - BOM - Proteus "
        "guide - 3D views - schematic (A3) - PCB layer plots - drill map.",
        S["p"]))
    for md in ("docs/ELECTRICAL_VERIFICATION_REPORT.md",
               "docs/CALCULATIONS.md", "outputs/bom/BOM.md",
               "proteus/PROTEUS_GUIDE.md"):
        f.append(PageBreak())
        f += md_to_flow(os.path.join(ROOT, md), W)
    f.append(PageBreak())
    f.append(Paragraph("3D views (component envelopes) and board renders",
                       S["h1"]))
    for name in ("masmax_3d_rear_right.png", "board_top_render.png",
                 "board_bottom_render.png"):
        p = os.path.join(ROOT, "outputs", "3d", name)
        if os.path.exists(p):
            f.append(KeepTogether([Paragraph(name, S["p"]),
                                   Image(p, width=W, height=W * 0.74,
                                         kind="proportional")]))
    doc.build(f, onFirstPage=footer, onLaterPages=footer)

    parts = [body, os.path.join(OUTPDF, "masmax_schematic.pdf"),
             os.path.join(OUTPDF, "masmax_pcb_layers.pdf")]
    parts += sorted(glob.glob(os.path.join(ROOT, "outputs", "gerbers",
                                           "*-drl_map.pdf")))
    out = os.path.join(OUTPDF, "MASMAX_documentation.pdf")
    subprocess.run(["pdfunite"] + [p for p in parts if os.path.exists(p)]
                   + [out], check=True)
    os.remove(body)
    print("wrote", os.path.normpath(out))


if __name__ == "__main__":
    main()

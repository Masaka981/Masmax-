"""Shared helpers for the PDF documentation (reportlab platypus)."""
import datetime
import json
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

import gb_params

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVM", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

PRJ = gb_params.PROJECT
BUILD = os.path.join(PRJ, "SOURCE", "build")
IMG = os.path.join(BUILD, "img")
TODAY = datetime.date.today().isoformat()
REV = "A"

ss = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("t", fontName="DVB", fontSize=20, leading=25, spaceAfter=6),
    "sub": ParagraphStyle("s", fontName="DV", fontSize=10.5, leading=14, textColor=colors.HexColor("#444444")),
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=13.5, leading=17, spaceBefore=10, spaceAfter=5,
                         textColor=colors.HexColor("#1b3a5c")),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=10.5, leading=13.5, spaceBefore=7, spaceAfter=3),
    "p": ParagraphStyle("p", fontName="DV", fontSize=8.6, leading=12, alignment=TA_LEFT, spaceAfter=4),
    "small": ParagraphStyle("sm", fontName="DV", fontSize=7.2, leading=9.5),
    "cell": ParagraphStyle("c", fontName="DV", fontSize=7.3, leading=9.2),
    "cellb": ParagraphStyle("cb", fontName="DVB", fontSize=7.3, leading=9.2),
    "mono": ParagraphStyle("m", fontName="DVM", fontSize=7.4, leading=9.6, backColor=colors.HexColor("#f3f3f3"),
                           borderPadding=3, spaceAfter=5),
    "warn": ParagraphStyle("w", fontName="DV", fontSize=8.4, leading=11.5, backColor=colors.HexColor("#fff4d6"),
                           borderColor=colors.HexColor("#e0a800"), borderWidth=0.6, borderPadding=5, spaceAfter=7,
                           spaceBefore=3),
    "note": ParagraphStyle("n", fontName="DV", fontSize=8.2, leading=11, backColor=colors.HexColor("#e8f1fb"),
                           borderColor=colors.HexColor("#4a7fb5"), borderWidth=0.5, borderPadding=5, spaceAfter=7,
                           spaceBefore=3),
}


def load(name):
    return json.load(open(os.path.join(BUILD, name)))


def P(t, st="p"):
    return Paragraph(t, S[st])


def H1(t):
    return Paragraph(t, S["h1"])


def H2(t):
    return Paragraph(t, S["h2"])


def bullets(items, st="p"):
    return ListFlowable([ListItem(Paragraph(i, S[st]), leftIndent=10) for i in items], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontName="DV")


def steps(items):
    return ListFlowable([ListItem(Paragraph(i, S["p"]), leftIndent=14) for i in items], bulletType="1",
                        leftIndent=16, bulletFontName="DVB", bulletFontSize=8.5)


def tbl(rows, widths=None, header=True, zebra=True, fs=None, total_mm=180):
    data = []
    for i, r in enumerate(rows):
        st = S["cellb"] if (header and i == 0) else S["cell"]
        data.append([c if not isinstance(c, (str, int, float)) else Paragraph(fmt(c), st) for c in r])
    W = total_mm * mm
    if widths:
        tot = sum(widths)
        widths = [W * w / tot for w in widths]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#9aa3ad")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
             ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe7f0")))
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if i % 2 == 0:
                style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f6f8fa")))
    t.setStyle(TableStyle(style))
    return t


def fmt(v):
    if isinstance(v, float):
        if abs(v) >= 1000:
            return f"{v:.0f}"
        if abs(v) >= 100:
            return f"{v:.1f}"
        if abs(v) >= 1:
            return f"{v:.3f}".rstrip("0").rstrip(".")
        return f"{v:.4f}".rstrip("0").rstrip(".") if v != 0 else "0"
    return str(v)


def img(name, width_mm=170, path=None):
    p = path or os.path.join(IMG, name)
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(p).getSize()
    w = width_mm * mm
    return Image(p, width=w, height=w * ih / iw)


def passfail(ok):
    return '<font color="#1a7f37"><b>PASS</b></font>' if ok else '<font color="#c62828"><b>FAIL</b></font>'


def build(path, title, subtitle, story, doc_no):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def deco(c, d):
        c.saveState()
        c.setFont("DV", 7)
        c.setFillColor(colors.HexColor("#666666"))
        c.drawString(15 * mm, 287 * mm, f"NEMA 17 single-stage 5:1 planetary gearbox  |  {title}")
        c.drawRightString(195 * mm, 287 * mm, f"{doc_no}  rev {REV}  {TODAY}")
        c.setStrokeColor(colors.HexColor("#bbbbbb"))
        c.line(15 * mm, 285.5 * mm, 195 * mm, 285.5 * mm)
        c.drawString(15 * mm, 9 * mm, "Generated from SOURCE/Parameter_Configuration/gearbox_parameters.json by the scripts in SOURCE/FreeCAD_Scripts")
        c.drawRightString(195 * mm, 9 * mm, f"page {d.page}")
        c.restoreState()

    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=17 * mm,
                            bottomMargin=15 * mm, title=title, author="Parametric gearbox generator",
                            subject="NEMA 17 5:1 planetary gearbox")
    head = [Paragraph(title, S["title"]), Paragraph(subtitle, S["sub"]),
            Paragraph(f"Document {doc_no} - revision {REV} - {TODAY}", S["sub"]), Spacer(1, 6 * mm)]
    doc.build(head + story, onFirstPage=deco, onLaterPages=deco)
    return path


__all__ = ["P", "H1", "H2", "bullets", "steps", "tbl", "img", "build", "load", "passfail", "S", "mm", "PageBreak",
           "Spacer", "KeepTogether", "fmt", "PRJ", "BUILD", "IMG"]

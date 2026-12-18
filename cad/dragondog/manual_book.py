"""Book typesetting engine for the DragonDog programming manual (manual_pdf.py).

- LaTeX equations (latex + dvipng, cached PNG at 600 dpi): display equations numbered per chapter, inline $...$ math
  inside paragraphs (baseline aligned), colour-coded symbols (macros in PREAMBLE).
- Book furniture: chapter openers, running header with the chapter title, Definition / Result / Example / Note /
  Caution / Tip boxes, numbered derivation steps, figures and tables numbered per chapter, formula sheet.
- Code: pygments syntax colouring (keywords, functions, project API, strings, numbers, comments), line numbers,
  title bar with language and file, long lines wrapped with a continuation mark; dark terminal boxes for output.
"""
import hashlib
import os
import re
import subprocess
from xml.sax.saxutils import escape

from pygments import lex
from pygments.lexers import CppLexer, MatlabLexer, PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String, Token
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, Image, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle, XPreformatted)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))
TEXDIR = os.path.join(HERE, "out", "manual", "tex")

# ------------------------------------------------------------------------------------------------------ fonts, colours
DJ = "/usr/share/fonts/truetype/dejavu/"
for name, f in (("DV", "DejaVuSans"), ("DVB", "DejaVuSans-Bold"), ("DVI", "DejaVuSans-Oblique"),
                ("DVBI", "DejaVuSans-BoldOblique"), ("DVM", "DejaVuSansMono"), ("DVMB", "DejaVuSansMono-Bold"),
                ("DVMI", "DejaVuSansMono-Oblique"), ("DVMBI", "DejaVuSansMono-BoldOblique"),
                ("DVS", "DejaVuSerif"), ("DVSB", "DejaVuSerif-Bold")):
    try:
        pdfmetrics.registerFont(TTFont(name, DJ + f + ".ttf"))
    except Exception:
        pdfmetrics.registerFont(TTFont(name, DJ + "DejaVuSans.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVBI")
pdfmetrics.registerFontFamily("DVM", normal="DVM", bold="DVMB", italic="DVMI", boldItalic="DVMBI")

HEX = dict(
    navy="#0D2B4E", blue="#1565C0", sky="#E3F2FD", gold="#F9A825", cream="#FFF8E1", green="#2E7D32", mint="#E8F5E9",
    red="#C62828", rose="#FFEBEE", purple="#6A1B9A", lilac="#F3E5F5", grey="#546E7A", mist="#ECEFF1", orange="#E65100",
    teal="#00838F", ink="#212121")
C = {k: colors.HexColor(v) for k, v in HEX.items()}
# symbol colour key (used in LaTeX macros and in paragraph markup)
KEY = dict(joint=HEX["blue"], length=HEX["orange"], pos=HEX["green"], force=HEX["red"], gait=HEX["purple"])

# ------------------------------------------------------------------------------------------------------ paragraph styles
ST = dict(
    body=ParagraphStyle("body", fontName="DVS", fontSize=9.6, leading=13.4, spaceAfter=5, alignment=TA_JUSTIFY,
                        autoLeading="max", textColor=C["ink"]),
    lead=ParagraphStyle("lead", fontName="DVI", fontSize=9.8, leading=13.8, spaceAfter=6, textColor=C["grey"],
                        autoLeading="max"),
    small=ParagraphStyle("small", fontName="DV", fontSize=7.8, leading=10, autoLeading="max"),
    cell=ParagraphStyle("cell", fontName="DV", fontSize=7.9, leading=10, autoLeading="max"),
    cellb=ParagraphStyle("cellb", fontName="DVB", fontSize=7.9, leading=10, textColor=colors.white),
    cap=ParagraphStyle("cap", fontName="DV", fontSize=8, leading=10.5, textColor=C["grey"], alignment=TA_CENTER,
                       spaceAfter=8, autoLeading="max"),
    h2=ParagraphStyle("h2", fontName="DVB", fontSize=12.5, leading=16, textColor=C["navy"], spaceBefore=10,
                      spaceAfter=5),
    h3=ParagraphStyle("h3", fontName="DVB", fontSize=10, leading=13, textColor=C["blue"], spaceBefore=6, spaceAfter=3),
    boxt=ParagraphStyle("boxt", fontName="DVB", fontSize=8.8, leading=11, textColor=colors.white),
    boxb=ParagraphStyle("boxb", fontName="DVS", fontSize=9.2, leading=12.8, autoLeading="max", alignment=TA_JUSTIFY),
    code=ParagraphStyle("code", fontName="DVM", fontSize=6.9, leading=8.6),
    term=ParagraphStyle("term", fontName="DVM", fontSize=7.0, leading=8.7, textColor=colors.HexColor("#C5E1A5")),
    chapno=ParagraphStyle("chapno", fontName="DVB", fontSize=34, leading=38, textColor=colors.white,
                          alignment=TA_CENTER),
    chapt=ParagraphStyle("chapt", fontName="DVB", fontSize=19, leading=23, textColor=C["navy"]),
    chapk=ParagraphStyle("chapk", fontName="DV", fontSize=8, leading=10, textColor=C["grey"]),
    part=ParagraphStyle("part", fontName="DVB", fontSize=10, leading=12, textColor=C["gold"]),
    toc0=ParagraphStyle("toc0", fontName="DVB", fontSize=10, leading=15, textColor=C["navy"]),
    toc1=ParagraphStyle("toc1", fontName="DV", fontSize=8.8, leading=11.5, leftIndent=16),
)
PAGE_W, PAGE_H = A4
MARGIN = 17 * mm
TEXT_W = PAGE_W - 2 * MARGIN

# --------------------------------------------------------------------------------------------------------------- LaTeX
PREAMBLE = r"""\documentclass[11pt]{article}
\usepackage{amsmath,amssymb,bm,xcolor}
\usepackage[active,tightpage]{preview}\setlength\PreviewBorder{0.6pt}
\definecolor{cJ}{HTML}{%s}\definecolor{cL}{HTML}{%s}\definecolor{cP}{HTML}{%s}
\definecolor{cF}{HTML}{%s}\definecolor{cG}{HTML}{%s}\definecolor{cBox}{HTML}{FFF3C4}\definecolor{cEdge}{HTML}{F9A825}
\newcommand{\ta}{{\color{cJ}\theta_1}}\newcommand{\tb}{{\color{cJ}\theta_2}}\newcommand{\tc}{{\color{cJ}\theta_3}}
\newcommand{\tth}{{\color{cJ}\boldsymbol{\theta}}}\newcommand{\thd}{{\color{cJ}\dot{\boldsymbol{\theta}}}}
\newcommand{\La}{{\color{cL}L_1}}\newcommand{\Lb}{{\color{cL}L_2}}\newcommand{\Lc}{{\color{cL}L_3}}
\newcommand{\cL}[1]{{\color{cL}#1}}\newcommand{\cJ}[1]{{\color{cJ}#1}}\newcommand{\cP}[1]{{\color{cP}#1}}
\newcommand{\cF}[1]{{\color{cF}#1}}\newcommand{\cG}[1]{{\color{cG}#1}}
\newcommand{\pp}{{\color{cP}\mathbf{p}}}\newcommand{\pd}{{\color{cP}\dot{\mathbf{p}}}}
\newcommand{\uu}{{\color{cP}u}}\newcommand{\vv}{{\color{cP}v}}\newcommand{\yy}{{\color{cP}y}}
\newcommand{\zz}{{\color{cP}z}}\newcommand{\FF}{{\color{cF}\mathbf{F}}}\newcommand{\tauv}{{\color{cF}\boldsymbol{\tau}}}
\newcommand{\res}[1]{\fcolorbox{cEdge}{cBox}{$\displaystyle #1$}}
\newcommand{\atantwo}{\operatorname{atan2}}
\pagestyle{empty}
\begin{document}
""" % tuple(KEY[k].lstrip("#") for k in ("joint", "length", "pos", "force", "gait"))

DISPLAY_SCALE = 0.86
INLINE_SCALE = 0.86


def _render(src, kind):
    """Compile one LaTeX snippet; returns (png path, width pt, height pt, depth pt). Cached by content hash."""
    os.makedirs(TEXDIR, exist_ok=True)
    key = hashlib.md5((PREAMBLE + "mbox" + kind + src).encode()).hexdigest()[:16]
    png = os.path.join(TEXDIR, key + ".png")
    meta = png + ".txt"
    if not (os.path.exists(png) and os.path.exists(meta)):
        body = {"display": "\\begin{preview}\\mbox{$\\displaystyle %s$}\\end{preview}" % src,
                "inline": "\\begin{preview}\\mbox{$%s$}\\end{preview}" % src}[kind]
        tex = os.path.join(TEXDIR, key + ".tex")
        with open(tex, "w") as f:
            f.write(PREAMBLE + body + "\n\\end{document}\n")
        r = subprocess.run(["latex", "-interaction=nonstopmode", "-halt-on-error", key + ".tex"], cwd=TEXDIR,
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("LaTeX failed for:\n%s\n%s" % (src, r.stdout[-1500:]))
        r = subprocess.run(["dvipng", "-T", "tight", "-D", "600", "--depth", "-bg", "Transparent", "-o", png,
                            key + ".dvi"], cwd=TEXDIR, capture_output=True, text=True)
        m = re.search(r"depth=(-?\d+)", r.stdout)
        with open(meta, "w") as f:
            f.write(m.group(1) if m else "0")
        for ext in (".tex", ".dvi", ".aux", ".log"):
            try:
                os.remove(os.path.join(TEXDIR, key + ext))
            except OSError:
                pass
    w, h = ImageReader(png).getSize()
    depth = int(open(meta).read() or 0)
    return png, w * 72 / 600, h * 72 / 600, depth * 72 / 600


def math_inline(src):
    png, w, h, d = _render(src, "inline")
    s = INLINE_SCALE
    return '<img src="%s" width="%.2f" height="%.2f" valign="%.2f"/>' % (png, w * s, h * s, -d * s)


_MATH = re.compile(r"\$(.+?)\$")


def md(text):
    """Paragraph markup with $...$ inline LaTeX, `code` spans and **bold**."""
    parts = []
    pos = 0
    for m in _MATH.finditer(text):
        parts.append(_md_text(text[pos:m.start()]))
        parts.append(math_inline(m.group(1)))
        pos = m.end()
    parts.append(_md_text(text[pos:]))
    return "".join(parts)


def _md_text(t):
    t = re.sub(r"`([^`]+)`", lambda m: fn(m.group(1)), t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t


def fn(name):
    """Inline code / function name: monospace, purple, bold for calls."""
    col = HEX["purple"] if "(" in name or name.endswith(".m") or name.endswith(".h") else HEX["teal"]
    return '<font name="DVMB" size="8.4" color="%s">%s</font>' % (col, escape(name))


def kw(word, col="blue"):
    return '<font name="DVB" color="%s">%s</font>' % (HEX[col], word)


# ------------------------------------------------------------------------------------------------------- code colouring
PROJECT_API = set("""fk ik withinLimits clampJoints jointsToServo servoToCounts walkFoot sway gaitFeet smooth01 fmod1
clampr writeLeg writeFeet standPose command setup loop fk_leg ik_leg hip_origin within_limits joint_to_servo
knee_crank_angle jacobian_leg head_fk head_look_at head_to_servo tail_joint_angles tail_fk tail_servo_to_cable
tail_cable_to_servo feet nominal walk_feet leg_state support_margin foot_forces jacobian_body joint_torque analyse
cyc sstep standing_torques export_reference swing_set""".split())
LEXERS = {"matlab": MatlabLexer, "cpp": CppLexer, "python": PythonLexer}
LANG_LABEL = {"matlab": ("MATLAB / Octave", "#E65100"), "cpp": ("C++ (Arduino)", "#1565C0"),
              "python": ("Python", "#2E7D32")}


def _tok_style(tt, val, nxt):
    """(colour, bold, italic) for a token; nxt = next non-space token value (call detection)."""
    if tt in Comment.Preproc or tt in Comment.PreprocFile:
        return "#AD1457", False, False
    if tt in Comment:
        return "#7B8A97", False, True
    if tt in String:
        return "#2E7D32", False, False
    if tt in Number:
        return "#D84315", False, False
    if tt in Keyword.Type:
        return "#00838F", True, False
    if tt in Keyword:
        return "#7B1FA2", True, False
    if tt in Name:
        if val in PROJECT_API or val.startswith("dragondog_") or val.startswith("example_"):
            return "#0D47A1", True, False
        if tt in Name.Function or nxt == "(":
            return "#1565C0", False, False
        if tt in Name.Builtin:
            return "#00838F", False, False
        if tt in Name.Class or tt in Name.Namespace:
            return "#00695C", True, False
        return "#263238", False, False
    if tt in Operator or tt in Token.Punctuation:
        return "#546E7A", False, False
    return "#263238", False, False


def highlight_lines(code, lang):
    """-> list of lines, each a list of (text, colour, bold, italic)."""
    toks = [(tt, v) for tt, v in lex(code, LEXERS[lang](stripnl=False, ensurenl=True))]
    out, cur = [], []
    for i, (tt, v) in enumerate(toks):
        nxt = next((t[1] for t in toks[i + 1:i + 4] if t[1].strip()), "")
        sty = _tok_style(tt, v, nxt[:1])
        pieces = v.split("\n")
        for j, p in enumerate(pieces):
            if p:
                cur.append((p.replace("\t", "    "), *sty))
            if j < len(pieces) - 1:
                out.append(cur)
                cur = []
    if cur:
        out.append(cur)
    while out and not "".join(t for t, *_ in out[-1]).strip():
        out.pop()
    return out


def _span(t, col, b, i):
    f = "DVM" + ("B" if b else "") + ("I" if i else "")
    if f == "DVMBI":
        f = "DVMB"
    return '<font name="%s" color="%s">%s</font>' % (f, col, escape(t))


def _wrap(line, width):
    """Split a token line into visual lines of at most width chars."""
    rows, cur, n = [], [], 0
    for t, *s in line:
        while n + len(t) > width:
            cut = width - n
            if cut > 0:
                cur.append((t[:cut], *s))
            rows.append(cur)
            cur, n, t = [], 0, t[cut:] if cut > 0 else t
        if t:
            cur.append((t, *s))
            n += len(t)
    rows.append(cur)
    return rows


# -------------------------------------------------------------------------------------------------------- the document
class Anchor(Flowable):
    """Zero-size marker: TOC entry, PDF outline entry, running-header chapter title."""

    def __init__(self, level, text, chapter=None):
        super().__init__()
        self.level, self.text, self.chapter = level, text, chapter
        self.width = self.height = 0

    def draw(self):
        pass


class Book(BaseDocTemplate):
    def __init__(self, path, title, subject, short):
        super().__init__(path, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=20 * mm,
                         bottomMargin=17 * mm, title=title, author="DragonDog project", subject=subject)
        self.short = short
        self.cur_chapter = ""
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f", leftPadding=0,
                   rightPadding=0)
        self.addPageTemplates([PageTemplate("cover", [fr]),
                               PageTemplate("main", [fr], onPageEnd=self._decor)])

    def _decor(self, c, d):
        c.saveState()
        c.setFillColor(C["navy"])
        c.rect(0, PAGE_H - 9 * mm, PAGE_W, 9 * mm, stroke=0, fill=1)
        c.setFillColor(C["gold"])
        c.rect(0, PAGE_H - 9.8 * mm, PAGE_W, 0.8 * mm, stroke=0, fill=1)
        c.setFont("DVB", 7.8)
        c.setFillColor(colors.white)
        c.drawString(MARGIN, PAGE_H - 6 * mm, self.cur_chapter)
        c.setFont("DV", 7.8)
        c.drawRightString(PAGE_W - MARGIN, PAGE_H - 6 * mm, self.short)
        c.setFillColor(C["grey"])
        c.setFont("DV", 7.2)
        c.drawString(MARGIN, 9 * mm, "DragonDog project  -  PROV = provisional value, verify on the robot")
        c.setFillColor(C["navy"])
        c.roundRect(PAGE_W - MARGIN - 12 * mm, 6.8 * mm, 12 * mm, 5.6 * mm, 1.5 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("DVB", 8)
        c.drawCentredString(PAGE_W - MARGIN - 6 * mm, 8.6 * mm, str(d.page))
        c.restoreState()

    def beforeDocument(self):
        self.cur_chapter = ""

    def afterFlowable(self, f):
        if isinstance(f, Anchor):
            key = "bm" + hashlib.md5(f"{f.level}{f.text}".encode()).hexdigest()[:12]
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.text, key, level=f.level, closed=f.level > 0)
            self.notify("TOCEntry", (f.level, f.text, self.page, key))
            if f.chapter:
                self.cur_chapter = f.chapter


class Writer:
    """Accumulates the story with chapter-numbered equations, figures, tables, examples."""

    def __init__(self):
        self.story = []
        self.ch = 0
        self.sec = 0
        self.n = dict(eq=0, fig=0, tab=0, ex=0)
        self.labels = {}
        self.sheet = []          # (chapter title, label, tex) for the formula sheet
        self.chapter_title = ""
        self.appendix = None

    # ---- structure
    def add(self, *fl):
        self.story.extend(fl)

    def part(self, roman, title, blurb):
        self.add(PageBreak())
        band = Table([[Paragraph(f"PART {roman}", ST["part"])],
                      [Paragraph(title, ParagraphStyle("pt", parent=ST["chapt"], textColor=colors.white,
                                                       fontSize=24, leading=30))],
                      [Paragraph(blurb, ParagraphStyle("pb", parent=ST["lead"], textColor=colors.HexColor(
                          "#CFD8DC"), fontSize=11, leading=16))]],
                     colWidths=[TEXT_W], style=[("BACKGROUND", (0, 0), (-1, -1), C["navy"]),
                                                ("LEFTPADDING", (0, 0), (-1, -1), 14), ("TOPPADDING", (0, 0), (-1, 0), 18),
                                                ("BOTTOMPADDING", (0, -1), (-1, -1), 22),
                                                ("LINEBELOW", (0, -1), (-1, -1), 3, C["gold"])])
        self.add(Spacer(1, 60 * mm), Anchor(0, f"Part {roman}. {title}", chapter=f"Part {roman}  -  {title}"), band)

    def chapter(self, title, goal, uses=None, appendix=None):
        self.add(PageBreak())
        if appendix:
            self.appendix = appendix
            no, label = appendix, f"Appendix {appendix}"
        else:
            self.ch += 1
            no, label = str(self.ch), f"Chapter {self.ch}"
        self.sec = 0
        self.n.update(eq=0, fig=0, tab=0, ex=0)
        self.chapter_title = title
        self.add(Anchor(0, f"{no}. {title}" if not appendix else f"{label}. {title}", chapter=f"{label}  -  {title}"))
        right = [Paragraph(label.upper(), ST["chapk"]), Paragraph(title, ST["chapt"])]
        t = Table([[Paragraph(no, ST["chapno"]), right]], colWidths=[24 * mm, TEXT_W - 24 * mm],
                  style=[("BACKGROUND", (0, 0), (0, 0), C["blue"]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                         ("LEFTPADDING", (1, 0), (1, 0), 10), ("TOPPADDING", (0, 0), (-1, -1), 8),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LINEBELOW", (0, 0), (-1, 0), 2.5, C["gold"])])
        self.add(t, Spacer(1, 6))
        rows = [[Paragraph(md(f"<b>In this chapter.</b> {goal}"), ST["lead"])]]
        if uses:
            rows.append([Paragraph(md("<b>Code:</b> " + ", ".join(fn(u) for u in uses)), ST["small"])])
        self.add(Table(rows, colWidths=[TEXT_W], style=[("LINEBEFORE", (0, 0), (0, -1), 2.5, C["gold"]),
                                                       ("LEFTPADDING", (0, 0), (-1, -1), 9),
                                                       ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FAFAFA"))]),
                 Spacer(1, 6))

    def _num(self):
        return self.appendix if self.appendix else str(self.ch)

    def section(self, title):
        self.sec += 1
        t = f"{self._num()}.{self.sec}  {title}"
        self.add(CondPageBreak(45 * mm), Anchor(1, t), Paragraph(t, ST["h2"]))

    def sub(self, title):
        self.add(CondPageBreak(28 * mm), Paragraph(md(title), ST["h3"]))

    def p(self, text, style="body"):
        self.add(Paragraph(md(text), ST[style]))

    def bullets(self, items, style="body"):
        for it in items:
            st = ParagraphStyle("bl", parent=ST[style], leftIndent=12, bulletIndent=2, bulletFontName="DVB",
                                bulletColor=C["blue"])
            self.add(Paragraph(md(it), st, bulletText="\u25B8"))

    def steps(self, items):
        """Numbered steps with coloured badges: items = [(heading, text or flowable list)]."""
        for i, (head, body) in enumerate(items, 1):
            badge = Table([[Paragraph(str(i), ParagraphStyle("bd", fontName="DVB", fontSize=10, leading=12,
                                                            textColor=colors.white, alignment=TA_CENTER))]],
                          colWidths=[6.5 * mm], rowHeights=[6.5 * mm],
                          style=[("BACKGROUND", (0, 0), (-1, -1), C["blue"]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                 ("ROUNDEDCORNERS", [3, 3, 3, 3])])
            cont = [Paragraph(md(f"<b>{head}</b>"), ST["body"])]
            for b in (body if isinstance(body, list) else [body]):
                cont.append(Paragraph(md(b), ST["body"]) if isinstance(b, str) else b)
            self.add(Table([[badge, cont]], colWidths=[10 * mm, TEXT_W - 10 * mm],
                           style=[("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                  ("TOPPADDING", (0, 0), (-1, -1), 1)]))

    # ---- equations
    def eq_flow(self, src, label=None, kind="display", number=True, sheet=False, scale=DISPLAY_SCALE,
                width=TEXT_W):
        png, w, h, _ = _render(src, kind)
        s = min(scale, (width - 22 * mm) / w)
        if os.environ.get("EQ_DEBUG") and s < 0.8 * scale:
            print(f"shrunk {s / scale:.2f}: {src[:90]}")
        img = Image(png, width=w * s, height=h * s)
        if not number:
            return Table([[img]], colWidths=[width], style=[("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                                            ("TOPPADDING", (0, 0), (-1, -1), 3),
                                                            ("BOTTOMPADDING", (0, 0), (-1, -1), 3)])
        self.n["eq"] += 1
        tag = f"{self._num()}.{self.n['eq']}"
        if label:
            self.labels[label] = tag
        if sheet:
            self.sheet.append((self.chapter_title, tag, src, kind))
        return Table([[img, Paragraph(f"({tag})", ParagraphStyle("eqn", fontName="DV", fontSize=9,
                                                                 textColor=C["grey"]))]],
                     colWidths=[width - 16 * mm, 16 * mm],
                     style=[("ALIGN", (0, 0), (0, 0), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("ALIGN", (1, 0), (1, 0), "RIGHT"), ("TOPPADDING", (0, 0), (-1, -1), 3),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 0)])

    def eq(self, src, label=None, **kw):
        self.add(self.eq_flow(src, label, **kw))

    def ref(self, label):
        return f"({self.labels.get(label, '?')})"

    # ---- boxes
    def box(self, kind, title, content, keep=False):
        colour, bg, word = {"def": ("blue", "sky", "Definition"), "result": ("gold", "cream", "Result"),
                            "example": ("green", "mint", None), "note": ("grey", "mist", "Note"),
                            "caution": ("red", "rose", "Caution"), "tip": ("purple", "lilac", "Programming tip")}[kind]
        if kind == "example":
            self.n["ex"] += 1
            word = f"Example {self._num()}.{self.n['ex']}"
        head = f"{word}  \u2014  {title}" if title else word
        rows = [[Paragraph(md(head), ST["boxt"])]]
        for c in (content if isinstance(content, list) else [content]):
            rows.append([Paragraph(md(c), ST["boxb"]) if isinstance(c, str) else c])
        t = Table(rows, colWidths=[TEXT_W],
                  style=[("BACKGROUND", (0, 0), (-1, 0), C[colour]), ("BACKGROUND", (0, 1), (-1, -1), C[bg]),
                         ("BOX", (0, 0), (-1, -1), 0.8, C[colour]), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                         ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 1), (-1, -1), 2),
                         ("BOTTOMPADDING", (0, -1), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, 0), 4),
                         ("BOTTOMPADDING", (0, 0), (-1, 0), 4)])
        self.add(Spacer(1, 3), KeepTogether([t]) if keep else t, Spacer(1, 7))

    def result(self, title, srcs, label=None, sheet=True, text=None):
        """Key-result box with one or more boxed, numbered equations."""
        rows = []
        if text:
            rows.append(text)
        for i, s in enumerate(srcs if isinstance(srcs, list) else [srcs]):
            lab = label[i] if isinstance(label, list) else (label if i == 0 else None)
            rows.append(self.eq_flow(s, lab, sheet=sheet, width=TEXT_W - 16))
        self.box("result", title, rows, keep=True)

    # ---- tables and figures
    def table(self, rows, widths, caption=None, header=True, colour="navy", font=None):
        st = ST["cell"]
        data = []
        for i, r in enumerate(rows):
            data.append([Paragraph(md(c), ST["cellb"] if header and i == 0 else st) if isinstance(c, str) else c
                         for c in r])
        ts = [("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B0BEC5")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2)]
        if header:
            ts.append(("BACKGROUND", (0, 0), (-1, 0), C[colour]))
        for i in range(1 if header else 0, len(rows)):
            if (i % 2 == 0) == header:
                ts.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F5F7F9")))
        flow = [Table(data, colWidths=[w * mm for w in widths], style=ts, repeatRows=1 if header else 0,
                      hAlign="CENTER")]
        if caption:
            self.n["tab"] += 1
            lab = f"<b>Table {self._num()}.{self.n['tab']}</b>  " if self._num() != "0" else ""
            flow.append(Paragraph(md(lab + caption), ST["cap"]))
        else:
            flow.append(Spacer(1, 6))
        self.add(*flow)

    def figure(self, path, width_mm, caption, max_h_mm=200):
        if not os.path.exists(path):
            self.p(f"<i>[missing figure {os.path.basename(path)}]</i>")
            return
        iw, ih = ImageReader(path).getSize()
        w = width_mm * mm
        h = w * ih / iw
        if h > max_h_mm * mm:
            h = max_h_mm * mm
            w = h * iw / ih
        self.n["fig"] += 1
        self.add(KeepTogether([Image(path, width=w, height=h),
                               Paragraph(md(f"<b>Figure {self._num()}.{self.n['fig']}</b>  {caption}"),
                                         ST["cap"])]))

    # ---- code
    def code(self, code, lang, title=None, numbers=True, first=1, width=104, run=None):
        label, col = LANG_LABEL[lang]
        right = f'<font color="#B0BEC5">{escape(run)}</font>' if run else ""
        bar = Table([[Paragraph(f'<font color="{col}">\u25CF</font> <b>{label}</b>' +
                                (f'  <font color="#CFD8DC">{escape(title)}</font>' if title else ""),
                                ParagraphStyle("cb", fontName="DV", fontSize=8, leading=10, textColor=colors.white)),
                      Paragraph(right, ParagraphStyle("cr", fontName="DVM", fontSize=7.2, leading=10,
                                                      alignment=2))]],
                    colWidths=[TEXT_W * 0.62, TEXT_W * 0.38],
                    style=[("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#263238")),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                           ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7)])
        lines = highlight_lines(code, lang)
        vis = []
        for i, ln in enumerate(lines):
            for j, row in enumerate(_wrap(ln, width)):
                num = f"{first + i:4d}" if (numbers and j == 0) else ("   \u21AA" if j else "    ")
                vis.append(f'<font name="DVM" color="#B0BEC5">{num}  </font>' +
                           "".join(_span(t, *s) for t, *s in row))
        self.add(CondPageBreak(30 * mm), Spacer(1, 2), bar)
        chunk = 6
        for k in range(0, len(vis), chunk):
            block = XPreformatted("\n".join(vis[k:k + chunk]), ST["code"])
            last = k + chunk >= len(vis)
            self.add(Table([[block]], colWidths=[TEXT_W],
                           style=[("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7F9FB")),
                                  ("LINEBEFORE", (0, 0), (0, -1), 2.2, colors.HexColor(col)),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 1 if k else 4),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 4 if last else 0)]))
        self.add(Spacer(1, 7))

    def code_file(self, path, lang=None, title=None, run=None):
        lang = lang or {".m": "matlab", ".py": "python", ".h": "cpp", ".cpp": "cpp", ".ino": "cpp"}[
            os.path.splitext(path)[1]]
        self.code(open(path, encoding="utf-8").read(), lang, title or os.path.basename(path), run=run)

    def terminal(self, text, title="Output"):
        text = text.rstrip("\n")
        bar = Table([[Paragraph(f'<font color="#FF5F56">\u25CF</font> <font color="#FFBD2E">\u25CF</font> '
                                f'<font color="#27C93F">\u25CF</font>  <font color="#B0BEC5">{escape(title)}</font>',
                                ParagraphStyle("tb", fontName="DV", fontSize=7.6, leading=9.5))]],
                    colWidths=[TEXT_W], style=[("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#37474F")),
                                               ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                                               ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)])
        rows = []
        for ln in text.split("\n"):
            while len(ln) > 112:
                rows.append(ln[:112])
                ln = "   " + ln[112:]
            rows.append(ln)
        self.add(CondPageBreak(20 * mm), bar)
        for k in range(0, len(rows), 8):
            blk = "\n".join(_term_colour(r) for r in rows[k:k + 8])
            self.add(Table([[XPreformatted(blk, ST["term"])]], colWidths=[TEXT_W],
                           style=[("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1E272C")),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 1 if k else 4),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 4 if k + 8 >= len(rows) else 0)]))
        self.add(Spacer(1, 7))


def _term_colour(line):
    s = escape(line)
    s = re.sub(r"\b(PASS|all tests passed|yes)\b", r'<font color="#69F0AE"><b>\1</b></font>', s)
    s = re.sub(r"\b(FAIL|NO)\b", r'<font color="#FF5252"><b>\1</b></font>', s)
    s = re.sub(r"(-?\d+\.\d+e[-+]\d+)", r'<font color="#FFD54F">\1</font>', s)
    if line.startswith("$") or line.startswith(">>"):
        s = '<font color="#80D8FF">%s</font>' % s
    return s


def toc_flowable():
    t = TableOfContents()
    t.levelStyles = [ST["toc0"], ST["toc1"]]
    t.dotsMinLevel = 1
    return t

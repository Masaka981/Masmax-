"""Minimal drawing writer: the same shapes as DXF (R12) and SVG, in mm."""
import math


class Drawing:
    """Tiny line/circle/text drawing written as both R12 DXF and SVG, in mm."""
    COLOURS = {"CUT": (7, "#111"), "DRILL": (1, "#c22"), "DIM": (5, "#25a")}

    def __init__(self):
        self.items = []

    def line(self, x1, y1, x2, y2, layer="DIM"):
        self.items.append(("L", layer, x1, y1, x2, y2))

    def rect(self, x, y, w, h, layer="CUT"):
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        self.items.append(("P", layer, pts))

    def poly(self, pts, layer="CUT"):
        self.items.append(("P", layer, list(pts)))

    def slot(self, x, y, length, d):
        """Slot along y, total length given, centred on x, y."""
        r, h, pts = d / 2, (length - d) / 2, []
        for side, start in ((1, 0), (-1, 180)):
            for i in range(9):
                t = math.radians(start + i * 22.5)
                pts.append((x + r * math.cos(t), y + side * h + r * math.sin(t)))
        self.items.append(("P", "DRILL", pts))

    def circle(self, x, y, d):
        self.items.append(("C", "DRILL", x, y, d / 2))

    def text(self, x, y, s, h=4):
        self.items.append(("T", "DIM", x, y, h, s))

    def hdim(self, x1, x2, y, label=None):
        self.line(x1, y, x2, y)
        for x in (x1, x2):
            self.line(x, y - 2, x, y + 2)
        self.text((x1 + x2) / 2 - 6, y + 1.5, label or f"{x2 - x1:g}")

    def vdim(self, y1, y2, x, label=None):
        self.line(x, y1, x, y2)
        for y in (y1, y2):
            self.line(x - 2, y, x + 2, y)
        self.text(x + 2, (y1 + y2) / 2 - 2, label or f"{y2 - y1:g}")

    def dxf(self):
        o = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
             "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", "3"]
        for name, (colour, _) in self.COLOURS.items():
            o += ["0", "LAYER", "2", name, "70", "0", "62", str(colour), "6", "CONTINUOUS"]
        o += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
        for kind, layer, *a in self.items:
            if kind == "L":
                o += ["0", "LINE", "8", layer, "10", f"{a[0]:g}", "20", f"{a[1]:g}", "11", f"{a[2]:g}", "21", f"{a[3]:g}"]
            elif kind == "C":
                o += ["0", "CIRCLE", "8", layer, "10", f"{a[0]:g}", "20", f"{a[1]:g}", "40", f"{a[2]:g}"]
            elif kind == "T":
                o += ["0", "TEXT", "8", layer, "10", f"{a[0]:g}", "20", f"{a[1]:g}", "40", f"{a[2]:g}", "1", a[3]]
            else:
                o += ["0", "POLYLINE", "8", layer, "66", "1", "70", "1", "10", "0", "20", "0"]
                for x, y in a[0]:
                    o += ["0", "VERTEX", "8", layer, "10", f"{x:g}", "20", f"{y:g}"]
                o += ["0", "SEQEND", "8", layer]
        return "\n".join(o + ["0", "ENDSEC", "0", "EOF", ""])

    def svg(self, x0, y0, w, h):
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="{x0} {-y0 - h} {w} {h}">']
        for kind, layer, *a in self.items:
            st = f'stroke="{self.COLOURS[layer][1]}" stroke-width="0.3" fill="none"'
            if kind == "L":
                o.append(f'<line x1="{a[0]:g}" y1="{-a[1]:g}" x2="{a[2]:g}" y2="{-a[3]:g}" {st}/>')
            elif kind == "C":
                o.append(f'<circle cx="{a[0]:g}" cy="{-a[1]:g}" r="{a[2]:g}" {st}/>')
            elif kind == "T":
                o.append(f'<text x="{a[0]:g}" y="{-a[1]:g}" font-size="{a[2]:g}" font-family="sans-serif" fill="{self.COLOURS[layer][1]}">{a[3]}</text>')
            else:
                pts = " ".join(f"{x:g},{-y:g}" for x, y in a[0])
                o.append(f'<polygon points="{pts}" {st}/>')
        return "\n".join(o + ["</svg>", ""])

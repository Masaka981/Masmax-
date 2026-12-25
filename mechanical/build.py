"""Generate the cut list and drawings, and check the design numbers.

Run from the repository root: python3 -m mechanical.build
Edit params.json (and calc/config.json), then rerun. Needs only Python.
"""
import csv
import json
import math
from pathlib import Path

from calc.sizes import calculate, load_config, load_presets

HERE = Path(__file__).parent


def load_params():
    return json.loads((HERE / "params.json").read_text())


# ---------------------------------------------------------------- cut list

def cut_list(p):
    """Rows: assembly, part, material, thickness, qty, length, width, note."""
    f, fo, m = p["frame"], p["former"], p["mandrel"]
    rhs, pairs = f["rhs"], f["leg_pairs"]
    inner = f["inner_width"]
    bay = (f["length"] - pairs * rhs) // (pairs - 1)
    cfg = load_config()["range_mm"]
    w_max, g_max = cfg["W"][1], cfg["G"][1]
    d_max = 2 * (p["carriage_cam"]["base_radius"] + p["carriage_cam"]["lift"]) + 20
    T = p["sheet"]["thickness"]
    R, A, S = "RHS 50x50 steel", "Aluminium plate", "Steel bar"
    return [
        ("Frame", "Leg", R, 3, 2 * pairs, f["leg"], rhs, "Weld M12 foot nut in base"),
        ("Frame", "Top rail", R, 3, 2, f["length"], rhs, ""),
        ("Frame", "Bottom rail", R, 3, 2 * (pairs - 1), bay, rhs, "Between legs"),
        ("Frame", "Top cross member", R, 3, pairs, inner, rhs, ""),
        ("Frame", "Bottom cross member", R, 3, pairs, inner, rhs, ""),
        ("Frame", "Former and mandrel support beam", R, 3, 4, inner, rhs, ""),
        ("Frame", "Lever and cam post", R, 3, 2, 600, rhs, ""),
        ("Former", "Forming half-plate", A, T, 4, fo["length"], fo["half_width"], "Two layers; halves overlap at W=100, meet at W=200"),
        ("Former", "Gusset plate", A, T, 2, fo["length"], fo["gusset_plate_width"], "Taper entry 150 mm; round paper edge to R3"),
        ("Former", "Side carriage plate", A, T, 2, fo["length"], 110, ""),
        ("Mandrel", "Corner strip", A, T, 4 * m["strips_per_corner"], m["strip_length"], m["strip_width"], "Three per corner; see mandrel_large.dxf"),
        ("Mandrel", "Face plate small", A, T, 1, 98, 38, "W-2 x G-2"),
        ("Mandrel", "Face plate medium", A, T, 1, 138, 68, "W-2 x G-2"),
        ("Mandrel", "Face plate large", A, T, 1, w_max - m["clearance"], g_max - m["clearance"], "mandrel_large.dxf"),
        ("Mandrel", "Yoke plate", A, T, 2, 340, 80, "Upper and lower"),
        ("Mandrel", "Slotted corner carrier", A, T, 2, 200, 100, "One fixed, one on width screw"),
        ("Bottom former", "Main fold arm", A, T, 2, 210, 90, "Spring loaded; round edges R3"),
        ("Bottom former", "Side tuck arm", A, T, 2, 90, 45, "Spring loaded"),
        ("Bottom former", "Carriage jaw", A, T, 2, 190, 80, "Two suction cups each"),
        ("Bottom former", "Carriage base", A, T, 1, 260, 200, ""),
        ("Slitter", "Knife carriage plate", A, T, 2, 200, 150, "Second set later for two-up"),
        ("Slitter", "Rail end plate", A, T, 2, 200, 120, ""),
        ("Feed", "Roller side plate", A, T, 2, 300, 180, "Feed and pinch roller bearings"),
        ("Feed", "Pull roller side plate", A, T, 2, 200, 150, ""),
        ("Cams", "Carriage cam disc", A, T, 2, d_max, d_max, "Two discs bolted to make 12 mm"),
        ("Cams", "Other cam disc", A, T, 10, 200, 200, "Five cams, two discs each; up to 25 mm lift"),
        ("Feed", "Feed roller tube 50 OD", "Steel tube", 3, 1, 1200, 50, "Add 5 mm rubber, grind to 60 mm"),
        ("Feed", "Pull roller tube 50 OD", "Steel tube", 3, 1, 260, 50, "Add 5 mm rubber, grind to 60.5 mm"),
        ("Feed", "Pinch roller bar 40 dia", S, 40, 2, 260, 40, "Feed and pull positions; spring loaded"),
        ("Unwind", "Roll shaft", S, 40, 1, 1500, 40, "Two lathe-made 76 mm core cones"),
        ("Unwind", "Idler and dancer roller tube 50 OD", "Steel tube", 3, 3, 1250, 50, "6204 bearing each end"),
        ("Drive", "Main cam shaft", S, 30, 1, 1400, 30, "8 mm keyway"),
        ("Slitter", "Slitter rail rod", S, 20, 2, 1300, 20, "Full width, ready for two-up"),
        ("Former", "Guide rod", S, 16, 4, 350, 16, "Two width, two gusset"),
        ("Mandrel", "Guide rod", S, 16, 4, 350, 16, "Two width, two vertical"),
        ("Bottom former", "Carriage guide rod", S, 16, 2, 800, 16, ""),
        ("Screws", "Width screw", "Tr16x4 bar", 16, 2, 250, 16, "Former and mandrel, chained 1:1"),
        ("Screws", "Gusset and depth screw", "Tr16x4 bar", 16, 4, 200, 16, "Two former, two mandrel, linked 1:1"),
        ("Screws", "Slitter screw", "Tr16x4 bar", 16, 1, 450, 16, "300 mm travel"),
    ]


def bars_needed(p, rows):
    """First-fit-decreasing nesting of the RHS pieces into stock bars."""
    stock, kerf = p["frame"]["bar_stock"], p["frame"]["saw_kerf"]
    pieces = sorted((r[5] for r in rows if r[2].startswith("RHS") for _ in range(r[4])), reverse=True)
    bars = []
    for length in pieces:
        need = length + kerf
        for i, free in enumerate(bars):
            if free >= need:
                bars[i] -= need
                break
        else:
            bars.append(stock - need)
    return len(bars), sum(pieces)


def sheets_needed(p, rows):
    """Guillotine nesting (tightest fit, 90 degree turns allowed). Every layout
    it finds is buildable, so the count is an upper limit."""
    s, gap = p["sheet"], p["sheet"]["gap"]
    pieces = [(r[5], r[6]) for r in rows if r[2] == "Aluminium plate" for _ in range(r[4])]
    pieces.sort(key=lambda q: (-max(q), -min(q)))
    whole = (s["length"] - gap, s["width"] - gap)
    free, sheets = [whole], 1
    for piece in pieces:
        fits = []
        for turn in (piece, piece[::-1]):
            w, h = turn[0] + gap, turn[1] + gap
            fits += [(min(f[0] - w, f[1] - h), i, w, h) for i, f in enumerate(free) if f[0] >= w and f[1] >= h]
        if not fits:
            sheets += 1
            free.append(whole)
            fits = [(0, len(free) - 1, piece[0] + gap, piece[1] + gap)]
        _, i, w, h = min(fits)
        fw, fh = free.pop(i)
        if fw - w < fh - h:  # keep the larger offcut in one piece
            free += [(fw - w, h), (fw, fh - h)]
        else:
            free += [(fw - w, fh), (w, fh - h)]
    return sheets, sum(a * b for a, b in pieces) / 1e6


# ------------------------------------------------------------ design checks

def move_time(distance, speed, accel):
    if distance < speed * speed / accel:
        return 2 * math.sqrt(distance / accel)
    return distance / speed + speed / accel


def checks(p):
    """Return (name, value, limit text, ok) for each design check."""
    out = []

    def add(name, value, limit, ok):
        out.append((name, value, limit, bool(ok)))

    fd, t, cc, r = p["feed"], p["timing_deg"], p["carriage_cam"], p["roll"]
    cfg, D = load_config(), p["cutter_to_mandrel"]
    add("Cycle angles add up", f"{sum(t.values())} deg", "360 deg", sum(t.values()) == 360)
    for name, q in load_presets()["presets"].items():
        W, G, H = q["W_mm"], q["G_mm"], q["H_mm"]
        s = calculate(W, G, H, unit="mm")
        window = s["cycle_time_s"] * t["feed"] / 360
        need = move_time(s["blank_length_mm"], fd["max_speed_mm_s"], fd["accel_mm_s2"])
        add(f"Feed time, {name}", f"{need:.2f} s", f"<= {window:.2f} s", need <= window)
        hold = s["cycle_time_s"] * t["press and hold"] / 360
        add(f"Glue hold, {name}", f"{hold:.2f} s", ">= 1.5 s", hold >= 1.5 - 1e-9)
        add(f"Tube fits before mandrel, {name}", f"{s['blank_length_mm']:g} mm", f"< {D} mm", s["blank_length_mm"] < D)
        add(f"Tube fits on mandrel, {name}", f"{H + 30} mm", f"<= {p['mandrel']['usable_length']} mm", H + 30 <= p["mandrel"]["usable_length"])
    gmax, wmin = cfg["range_mm"]["G"][1], cfg["range_mm"]["W"][0]
    room = wmin - gmax
    add("Gusset plates clear centre spacer (W=100, G=80)", f"{room} mm", f">= {p['former']['spacer_zone']} mm", room >= p["former"]["spacer_zone"])
    radius = cfg["feed"]["roller_diameter_mm"] / 2000
    torque = fd["web_pull_limit_N"] * radius + fd["inertia_kg_m2"] * fd["accel_mm_s2"] / 1000 / radius
    avail = fd["motor_holding_Nm"] * fd["usable_fraction"]
    add("Feed motor torque", f"{torque:.2f} Nm", f"<= {avail:.2f} Nm", torque <= avail)
    mass = math.pi / 4 * (r["max_diameter"] ** 2 - r["core"] ** 2) * r["max_width"] * 1e-9 * r["paper_density"]
    # worst case: the whole load at mid-span
    d = r["shaft_diameter"]
    stress = mass * 9.81 * r["bearing_span"] / 4 / (math.pi * d ** 3 / 32)
    add(f"Roll shaft bending ({mass:.0f} kg at mid-span)", f"{stress:.0f} MPa", "<= 125 MPa", stress <= 125)
    beta = math.radians(t["carry onto mandrel"])
    slope = math.pi / 2 * cc["lift"] / beta  # harmonic motion, peak at mid-lift
    angle = math.degrees(math.atan(slope / (cc["base_radius"] + cc["lift"] / 2)))
    add("Carriage cam pressure angle", f"{angle:.0f} deg", f"<= {cc['max_pressure_angle_deg']} deg", angle <= cc["max_pressure_angle_deg"])
    mu, pitch_d, lead = 0.15, 14, 4
    add("Tr16x4 self-locking", f"{math.degrees(math.atan(lead / math.pi / pitch_d)):.1f} deg",
        f"< {math.degrees(math.atan(mu / math.cos(math.radians(15)))):.1f} deg", lead / math.pi / pitch_d < mu / math.cos(math.radians(15)))
    end = p["layout_x"]["cutter"] + D + p["mandrel"]["strip_length"]
    add("Stations fit in frame", f"{end} mm", f"<= {p['frame']['length'] - 50} mm", end <= p["frame"]["length"] - 50)
    return out


# ---------------------------------------------------------------- drawings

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


STRIP_BOLTS = (40, 215, 390)   # M5, holding the three strips together
STRIP_MOUNTS = (460, 485)      # M6, to the slotted carrier


def mandrel_drawing(p):
    m, T = p["mandrel"], p["sheet"]["thickness"]
    cfg = load_config()["range_mm"]
    w, h = cfg["W"][1] - m["clearance"], cfg["G"][1] - m["clearance"]
    sw, sl = m["strip_width"], m["strip_length"]
    ex, ey = sw / 2, m["strips_per_corner"] * T / 2  # hole centred on corner block end
    d = Drawing()
    d.rect(0, 0, w, h)
    for x in (ex, w - ex):
        for y in (ey, h - ey):
            d.circle(x, y, 4.5)
    d.hdim(0, w, -12)
    d.hdim(ex, w - ex, h + 8)
    d.hdim(0, ex, h + 18)
    d.vdim(0, h, w + 10)
    d.vdim(ey, h - ey, w + 30)
    d.text(w + 50, 50, f"FACE PLATE, LARGE - 1 off, {T} mm aluminium")
    d.text(w + 50, 42, "4 holes 4.5 dia, countersink for M4 on the outer face")
    d.text(w + 50, 34, f"Holes {ex:g} mm and {ey:g} mm from the edges")
    d.text(w + 50, 26, "Break all paper edges to R0.5 to R1")
    y = -75
    for name, bolt, note in (("OUTER STRIP", 5.5, "bolt holes 5.5, countersink M5 outside"),
                             ("MIDDLE STRIP", 5.5, f"bolt holes 5.5; tap front end M4 x 12 deep on the {ex:g} mm centreline"),
                             ("INNER STRIP", 4.2, "bolt holes 4.2, tap M5")):
        d.rect(0, y, sl, sw)
        for x in STRIP_BOLTS:
            d.circle(x, y + sw / 2, bolt)
        for x in STRIP_MOUNTS:
            d.circle(x, y + sw / 2, 6.5)
        d.text(0, y + sw + 3, f"{name} - 4 off, {T} mm aluminium - {note}; mount holes 6.5")
        y -= sw + 17
    base = y + sw + 17
    x_prev = 0
    for i, x in enumerate(STRIP_BOLTS + STRIP_MOUNTS):
        d.hdim(0, x, base - 10 - 9 * i)
    d.hdim(0, sl, base - 10 - 9 * 5)
    d.vdim(base, base + sw, sl + 10)
    return d, (-15, base - 70, sl + 50, h + 30 - (base - 70))


def layout_svg(p):
    x, f, fo = p["layout_x"], p["frame"], p["former"]
    L, face = f["length"], x["cutter"] + p["cutter_to_mandrel"]
    top, r = 900, p["roll"]["max_diameter"] / 2
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-150 -1560 {L + 300} 1720" font-family="sans-serif" font-size="44">',
         f'<rect x="-150" y="-1560" width="{L + 300}" height="1720" fill="#fff"/>']

    def rect(a, y, w, h, fill="#ccd3da"):
        o.append(f'<rect x="{a}" y="{-y - h}" width="{w}" height="{h}" fill="{fill}" stroke="#333" stroke-width="4"/>')

    def circ(a, y, rad, fill="#eee"):
        o.append(f'<circle cx="{a}" cy="{-y}" r="{rad}" fill="{fill}" stroke="#333" stroke-width="4"/>')

    def label(a, n, y=1300):
        o.append(f'<line x1="{a}" y1="{-y + 45}" x2="{a}" y2="-1010" stroke="#25a" stroke-width="3"/>'
                 f'<circle cx="{a}" cy="{-y}" r="42" fill="#25a"/><text x="{a}" y="{-y + 16}" fill="#fff" text-anchor="middle">{n}</text>')

    def line(pts):
        o.append('<polyline fill="none" stroke="#a5682a" stroke-width="9" points="' + " ".join(f"{a},{-y}" for a, y in pts) + '"/>')

    rect(0, top - 50, L, 50)
    rect(0, 120, L, 50)
    for i in range(f["leg_pairs"]):
        rect(round(i * (L - 50) / (f["leg_pairs"] - 1)), 0, 50, f["leg"])
    circ(x["roll"], 960, r, "#d9b28a")
    circ(x["roll"], 960, 38)
    web = 990
    line([(x["roll"] + 60, 960 - r + 6), (740, 700), (x["dancer"], 560), (870, 700), (930, web), (x["cutter"], web)])
    circ(740, 700, 25); circ(x["dancer"], 560, 25); circ(900, 960, 25)
    circ(x["slitter"], web + 48, 50); circ(x["slitter"], web - 40, 32)
    circ(x["feed"], web - 30, 30); circ(x["feed"], web + 22, 20)
    rect(x["former"], web - 12, fo["length"], 24, "#9fb6cc")
    circ(2080, web + 42, 30, "#f3e3a1")
    circ(x["pull"], web - 30, 30); circ(x["pull"], web + 22, 20)
    rect(x["cutter"], web + 5, 14, 110, "#c66")
    rect(x["cutter"] + 30, web - 50, 500, 14, "#e8e8e8")
    rect(face, web - 39, p["mandrel"]["strip_length"], 78, "#9fb6cc")
    rect(face - 14, web + 45, 14, 100, "#7a9"); rect(face - 14, web - 145, 14, 100, "#7a9")
    circ(2600, 420, 140, "#e6e6e6"); circ(2600, 420, 15)
    rect(2950, 180, 300, 200, "#bbb")
    o.append('<text x="2600" y="-225" text-anchor="middle" font-size="36">cam shaft</text><text x="3100" y="-265" text-anchor="middle" font-size="36">motor, gearbox</text>')
    for a, n in ((x["roll"], 1), (x["dancer"], 2), (x["slitter"], 3), (x["feed"], 4), (1700, 5), (2080, 6),
                 (x["pull"], 7), (x["cutter"] + 85, 8), (2640, 9), (face + 200, 10)):
        label(a, n, 1400)
    o.append(f'<text x="0" y="-1490">Side view, guards not shown. Frame {L} mm long, {f["inner_width"] + 100} mm wide, rail height {top} mm. Paper runs left to right.</text>')
    o.append('<text x="0" y="70" font-size="36">1 roll and brake | 2 dancer | 3 slitter | 4 feed rollers | 5 former and gusset plates</text>'
             '<text x="0" y="125" font-size="36">6 seam glue | 7 pull and seam pinch | 8 cut-off | 9 carriage and drop flap | 10 mandrel and fold arms</text></svg>')
    return "\n".join(o) + "\n"


def main():
    p = load_params()
    rows = cut_list(p)
    with open(HERE / "cut_list.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["assembly", "part", "material", "thickness_or_dia_mm", "quantity", "length_mm", "width_mm", "note"])
        w.writerows(rows)
    d, box = mandrel_drawing(p)
    (HERE / "mandrel_large.dxf").write_text(d.dxf())
    (HERE / "mandrel_large.svg").write_text(d.svg(*box))
    (HERE / "layout.svg").write_text(layout_svg(p))
    n, total = bars_needed(p, rows)
    s, area = sheets_needed(p, rows)
    print(f"RHS: {total / 1000:.1f} m, {n} bars of 6 m")
    print(f"6 mm aluminium: {area:.2f} m2, {s} sheet(s) of 2440 x 1220")
    results = checks(p)
    for name, value, limit, ok in results:
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {value} ({limit})")
    if not all(r[3] for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

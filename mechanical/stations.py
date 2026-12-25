"""Cutting, gluing and folding stations: flat parts, cams, drawings, checks.

Axes used here, all in mm:
  x  along the paper, 0 = the cut line        (machine x = cutter + x)
  y  across the paper, 0 = fixed datum side of the bag, W = moving side
  z  height above the floor; the paper runs at z = WEB
"""
import math

from calc.sizes import load_config, load_presets
from mechanical.drawing import Drawing

WEB = 990
T = 6

# Cut-off
BLADE_L, RAKE_DEG, STROKE, OVERLAP, BLADE_T = 240, 4.0, 25.0, 2.0, 5
BEAM_L, ROD_Y, RHS = 390, (-65, 265), 50
BEAM_BOTTOM = 1020            # underside of the moving beam at bottom of stroke
CLAMP = 24.2                  # height of upper blade held against the beam
RAKE_RISE = BLADE_L * math.tan(math.radians(RAKE_DEG))
BLADE_H = round(BEAM_BOTTOM - (WEB - OVERLAP - RAKE_RISE) + CLAMP, 1)

# Cams and levers
ROD_X = 30                    # guide rods, yoke and blade link
SHAFT_Z, ROLLER_R, LIFT = 420, 17.5, 12.5
LEVER_IN, LEVER_OUT = 85, 170
CAMS = {  # name: (profile base radius, discs, events in params timing_deg: rise, fall)
    "BLADE": (130, 2, "blade down, glue pad up", "blade up, glue pad down"),
    "SIDE TUCK": (105, 1, "side tucks in", "side tucks out"),
    "LOWER ARM": (105, 1, "lower arm in", "lower arm out"),
    "UPPER ARM": (105, 1, "upper arm in", "upper arm out"),
}

# Fold arms: pivot is PIVOT mm from the mandrel face and PIVOT mm outside the bag
PIVOT, SURFACE, SHAFT_R = 12, 11.5, 5
UPPER_L, LOWER_L, TUCK_L, TUCK_H, TUCK_REACH = 75, 65, 70, 16, 40
HUB_Y = (20, 80)
UPPER_BOLT, LOWER_BOLT = 20.5, -24     # bolt line, measured from the bag edge
DRUM_R = LIFT * LEVER_OUT / LEVER_IN / (math.pi / 2)


# ------------------------------------------------------------------- parts

def part(station, name, material, t, qty, pts, holes=(), slots=(), note=""):
    return dict(station=station, name=name, material=material, t=t, qty=qty, pts=pts,
                holes=list(holes), slots=list(slots), note=note)


def box(w, h):
    return [(0, 0), (w, 0), (w, h), (0, h)]


def parts():
    al = "Aluminium plate"
    out = [
        part("cutting", "Upper blade", "Tool steel", BLADE_T, 1,
             [(0, 0), (BLADE_L, round(RAKE_RISE, 2)), (BLADE_L, BLADE_H), (0, BLADE_H)],
             slots=[(x, BLADE_H - 12, 12, 6.5) for x in (30, 120, 210)],
             note="Sloping edge cuts. Grind 20 deg bevel on the side away from the lower blade; harden"),
        part("cutting", "Lower blade", "Tool steel", BLADE_T, 1, box(BLADE_L, 30),
             holes=[(x, 10, 6.5) for x in (30, 120, 210)],
             note="Top edge cuts, ground square. Countersink M6 flush on the cutting face; harden"),
        part("cutting", "Cam lever", al, T, 5, box(290, 40),
             holes=[(15, 20, 10.2), (15 + LEVER_OUT, 20, 16), (15 + LEVER_OUT + LEVER_IN, 20, 15)],
             note="Two for the blade, one per fold cam. Left to right: pull link, pivot bush, 6202 roller pin"),
        part("gluing", "Glue pad frame", al, T, 1,
             [(y + 34, z - 870) for y, z in
              [(-34, 870), (-22, 870), (-22, 977), (-14, 977), (-14, 940), (214, 940), (214, 977), (222, 977),
               (222, 870), (234, 870), (234, 989), (204, 989), (204, 955), (-4, 955), (-4, 989), (-34, 989)]],
             holes=[(y + 34, 77.5, 4.5) for y in (35, 55, 65, 85, 115)]
             + [(6, z, 4.5) for z in (10, 40)] + [(262, z, 4.5) for z in (10, 40)],
             note="Stands across the glue tray. Printed racks screw to the legs"),
        part("gluing", "Seam glue slide", al, T, 1, box(120, 100),
             holes=[(x, y, 5.5) for x in (15, 105) for y in (15, 85)],
             slots=[(x, 50, 60, 6.5) for x in (45, 75)], note="Slots run across the machine: 53 mm of adjustment"),
        part("folding", "Fold head side plate", al, T, 2, box(130, 240),
             holes=[(x, 15, 8.5) for x in (25, 105)],
             slots=[(130 - 60, 130 + s * 42, 34, 10.2) for s in (1, -1)]
             + [(x, 130 + s * 42, 28, 6.5) for s in (1, -1) for x in (45, 95)],
             note="Wide slots carry the arm shafts, narrow slots clamp the bearing blocks"),
        part("folding", "Side tuck plate", al, T, 2, box(TUCK_L, TUCK_H),
             holes=[(TUCK_L - TUCK_REACH + b, TUCK_H / 2, 5.5) for b in (-22, 0)],
             note="Right end is the tip. Countersink on the paper side"),
    ]
    for name, p in load_presets()["presets"].items():
        w = p["W_mm"] - 4
        for arm, length, start, run in (("Upper", UPPER_L, 14, 47), ("Lower", LOWER_L, 10, 26)):
            out.append(part("folding", f"{arm} arm plate {name}", al, T, 1, box(w, length),
                            slots=[(y - 2, start + run / 2, run, 5.5) for y in HUB_Y],
                            note="Top edge is the tip. Left edge is the datum side. Countersink slots on the paper side"))
    return out


def cut_rows():
    """Extra rows for cut_list.csv: assembly, part, material, thickness, qty, L, W, note."""
    rows = []
    for q in parts():
        xs, ys = [a for a, _ in q["pts"]], [b for _, b in q["pts"]]
        size = sorted((max(xs) - min(xs), max(ys) - min(ys)), reverse=True)
        rows.append((q["station"].capitalize(), q["name"], q["material"], q["t"], q["qty"], *size,
                     f"stations/{q['station']}_parts.dxf"))
    for name, (base, discs, *_ ) in CAMS.items():
        d = 2 * (base + LIFT) + 5
        rows.append(("Cams", f"{name.capitalize()} cam disc", "Aluminium plate", T, discs, d, d, "stations/cams.dxf"))
    rows += [
        ("Cutting", "Lower beam, upper beam, yoke", "RHS 50x50 steel", 3, 3, BEAM_L, RHS, ""),
        ("Cutting", "Lower beam stub", "RHS 50x50 steel", 3, 2, 60, RHS, "Weld to the lower beam, see STATIONS.md"),
        ("Cutting", "Blade guide rod", "Steel bar", 16, 2, 400, 16, "M12 both ends"),
        ("Folding", "Main arm shaft", "Steel bar", 10, 2, 330, 10, ""),
        ("Folding", "Tuck arm shaft", "Steel bar", 10, 2, 48, 10, ""),
        ("Gluing", "Seam wheel square shaft", "Steel bar", 12, 1, 500, 12, "Square bar, ends turned to 12 mm round"),
    ]
    return rows


# -------------------------------------------------------------------- cams

def motion(phi, rise, fall):
    """Harmonic rise, dwell, fall. Returns 0..1 at shaft angle phi (degrees)."""
    a, b = rise
    c, d = fall
    if a <= phi < b:
        return (1 - math.cos(math.pi * (phi - a) / (b - a))) / 2
    if b <= phi < c:
        return 1.0
    if c <= phi < d:
        return (1 + math.cos(math.pi * (phi - c) / (d - c))) / 2
    return 0.0


def cam_profile(base, rise, fall, step=1.5):
    """Profile that lifts a ROLLER_R roller sitting at the top of the cam.

    Drawn as seen with the shaft turning clockwise, so angle phi of the cycle
    is at phi anticlockwise from the top.
    """
    n = round(360 / step)
    e = 1e-3
    pts = []
    for i in range(n):
        phi = i * step
        r = base + ROLLER_R + LIFT * motion(phi, rise, fall)
        dr = LIFT * (motion(phi + e, rise, fall) - motion(phi - e, rise, fall)) / math.radians(2 * e)
        a = math.radians(90 + phi)
        x, y = r * math.cos(a), r * math.sin(a)
        # tangent of the roller-centre path, then step inwards by one roller radius
        tx, ty = dr * math.cos(a) - r * math.sin(a), dr * math.sin(a) + r * math.cos(a)
        k = ROLLER_R / math.hypot(tx, ty)
        pts.append((x - ty * k, y + tx * k))
    return pts


# ------------------------------------------------------------ fold geometry

def bar(theta, r0, r1, o0, o1):
    """Corners (u, h) of a bar on an arm. u = upstream of the mandrel face,
    h = distance from the pivot towards the bag. theta 0 = closed, 90 = open."""
    s, c = math.sin(math.radians(theta)), math.cos(math.radians(theta))
    return [(PIVOT + r * s - o * c, r * c + o * s) for r, o in ((r0, o0), (r1, o0), (r1, o1), (r0, o1))]


def gap(a, b):
    """Distance between convex polygons along the best separating edge normal.
    Negative means they overlap. Never larger than the true distance."""
    best = -1e9
    for poly in (a, b):
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            nx, ny = y2 - y1, x1 - x2
            n = math.hypot(nx, ny)
            if not n:
                continue
            pa = [(x * nx + y * ny) / n for x, y in a]
            pb = [(x * nx + y * ny) / n for x, y in b]
            best = max(best, min(pa) - max(pb), min(pb) - max(pa))
    return best


def fold_clearances(G, W, timing, step=0.25):
    """Smallest gaps between the moving fold arms over one full turn."""
    half = G / 2 + PIVOT

    def theta(phi, cam):
        _, _, rise, fall = CAMS[cam]
        return 90 * (1 - motion(phi, timing[rise], timing[fall]))

    worst = {"upper and lower arm": 1e9, "upper arm and tucks": 1e9, "lower arm and tucks": 1e9}
    for i in range(int(360 / step)):
        phi = i * step
        up, lo, tk = (theta(phi, c) for c in ("UPPER ARM", "LOWER ARM", "SIDE TUCK"))
        r = PIVOT + G - 2
        upper = [[(u, half - h) for u, h in b] for b in
                 (bar(up, r - UPPER_L, r, SURFACE - T, SURFACE), bar(up, -12, 42, -12, SURFACE - T))]
        r = PIVOT + G / 2 - 12
        lower = [[(u, h - half) for u, h in b] for b in
                 (bar(lo, r - LOWER_L, r, SURFACE - T, SURFACE), bar(lo, -22, 8, -12, SURFACE - T))]
        # side tuck, seen from the side: only where it is inside the bag width
        tuck = bar(tk, PIVOT + TUCK_REACH - TUCK_L, PIVOT + TUCK_REACH, SURFACE - T, SURFACE)
        inside = []
        limit = PIVOT + 2  # main arm plates start 2 mm inside the bag edge
        for (u1, h1), (u2, h2) in zip(tuck, tuck[1:] + tuck[:1]):
            if h1 >= limit:
                inside.append(u1)
            if (h1 - limit) * (h2 - limit) < 0:
                inside.append(u1 + (u2 - u1) * (limit - h1) / (h2 - h1))
        worst["upper and lower arm"] = min([worst["upper and lower arm"]] + [gap(a, b) for a in upper for b in lower])
        if inside:
            z = TUCK_H / 2
            rect = [(min(inside), -z), (max(inside), -z), (max(inside), z), (min(inside), z)]
            for key, arms in (("upper arm and tucks", upper), ("lower arm and tucks", lower)):
                worst[key] = min([worst[key]] + [gap(a, rect) for a in arms])
    return worst


# ------------------------------------------------------------------ checks

def cut_force(plies=5, ply_mm=0.11, shear_mpa=60, dull=4):
    """Raked shear: strength x cut area at any moment, times a dull-blade factor."""
    t = plies * ply_mm
    return dull * shear_mpa * t * t / (2 * math.tan(math.radians(RAKE_DEG)))


def checks(p):
    out = []

    def add(name, value, limit, ok):
        out.append((name, value, limit, bool(ok)))

    t = p["timing_deg"]
    opening = STROKE - RAKE_RISE - OVERLAP
    add("Blade opening for paper", f"{opening:.1f} mm", ">= 6 mm", opening >= 6)
    force = cut_force()
    add("Cutting force, dull blade", f"{force:.0f} N", "<= 600 N", force <= 600)
    inertia = (RHS ** 4 - (RHS - 6) ** 4) / 12
    bend = force * (ROD_Y[1] - ROD_Y[0]) ** 3 / (48 * 200000 * inertia)
    add("Blade beam bending", f"{bend:.3f} mm", "<= 0.03 mm", bend <= 0.03)
    stress = force / 2 * LEVER_OUT / (T * (40 ** 3 - 16 ** 3) / 12 / 20)
    add("Blade lever stress, each of two", f"{stress:.0f} MPa", "<= 60 MPa", stress <= 60)
    add("Blade stroke from cam and lever", f"{LIFT * LEVER_OUT / LEVER_IN:.1f} mm", f"{STROKE:g} mm", LIFT * LEVER_OUT / LEVER_IN == STROKE)
    add("Cam shaft lines up with the blade lever", f"{p['layout_x']['cam_shaft'] - p['layout_x']['cutter']} mm",
        f"{ROD_X + LEVER_IN + LEVER_OUT} mm", p["layout_x"]["cam_shaft"] - p["layout_x"]["cutter"] == ROD_X + LEVER_IN + LEVER_OUT)
    add("Glue frame clears the blade beam", f"{BEAM_BOTTOM - (989 + STROKE):g} mm", ">= 4 mm", BEAM_BOTTOM - 989 - STROKE >= 4)
    add("Blade waits for the feed", f"{t['blade down, glue pad up'][0]} deg", f">= {t['feed'][1]} deg", t["blade down, glue pad up"][0] >= t["feed"][1])
    add("Mandrel is home before folding ends, tucks lead", f"{t['mandrel in'][1]} deg", f"< {t['side tucks in'][1]} deg", t["mandrel in"][1] < t["side tucks in"][1])

    for name, (base, _, rise, fall) in CAMS.items():
        rp = base + ROLLER_R
        beta = math.radians(min(t[rise][1] - t[rise][0], t[fall][1] - t[fall][0]))
        angle = math.degrees(math.atan(math.pi / 2 * LIFT / beta / (rp + LIFT / 2)))
        add(f"{name.capitalize()} cam pressure angle", f"{angle:.0f} deg", "<= 35 deg", angle <= 35)
        accel = (math.pi / beta) ** 2 * LIFT / 2
        nose = (rp + LIFT) ** 2 / (rp + LIFT + accel) - ROLLER_R
        add(f"{name.capitalize()} cam nose radius", f"{nose:.1f} mm", ">= 4 mm", nose >= 4)
    for name, q in load_presets()["presets"].items():
        W, G = q["W_mm"], q["G_mm"]
        add(f"Bottom glue patch width, {name}", f"{W - G - 20} mm", ">= 20 mm", W - G - 20 >= 20)
        for pair, g in fold_clearances(G, W, t).items():
            add(f"Gap between {pair}, {name}", f"{g:.1f} mm", ">= 1 mm", g >= 1)
        tip = p["fold_plane"] - (2 * PIVOT + G - 2)
        add(f"Open arms clear the cutter, {name}", f"{tip} mm", ">= 80 mm from cut", tip >= 80)
    return out


# ---------------------------------------------------------------- drawings

def parts_sheet(station):
    d, y, right = Drawing(), 0, 0
    for q in (q for q in parts() if q["station"] == station):
        w, h = max(a for a, _ in q["pts"]), max(b for _, b in q["pts"])
        y -= h
        d.poly([(a, b + y) for a, b in q["pts"]])
        lines = [f"{q['name'].upper()} - {q['qty']} off, {q['t']} mm {q['material'].lower()}", q["note"],
                 "Positions from the lower left corner:"]
        for a, b, dia in q["holes"]:
            d.circle(a, b + y, dia)
        for dia in sorted({c[2] for c in q["holes"]}):
            lines.append(f"  {dia:g} dia: " + ", ".join(f"({a:g}, {b:g})" for a, b, c in q["holes"] if c == dia))
        for a, b, length, dia in q["slots"]:
            d.slot(a, b + y, length, dia)
            lines.append(f"  slot {dia:g} x {length:g} upright, centre ({a:g}, {b:g})")
        d.hdim(0, w, y - 8)
        d.vdim(y, y + h, w + 6)
        for i, text in enumerate(lines):
            d.text(w + 30, y + h - 5 - 7 * i, text)
        right = max(right, w + 30 + 2.3 * max(map(len, lines)))
        y -= max(30, 7 * len(lines) - h + 15)
    return d, (-10, y, math.ceil(right + 20), math.ceil(10 - y))


def cam_sheet(p):
    d, t, x = Drawing(), p["timing_deg"], 0
    for name, (base, discs, rise, fall) in CAMS.items():
        x += 155
        d.poly([(a + x, b) for a, b in cam_profile(base, t[rise], t[fall])])
        d.circle(x, 0, 30)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            d.circle(x + 30 * math.cos(a), 30 * math.sin(a), 6.5)
        d.circle(x, 90, 4)  # timing mark at cycle angle 0
        for i, s in enumerate((f"{name} CAM - {discs} off, {T} mm aluminium",
                               f"Base radius {base}, lift {LIFT:g}, roller 35 dia",
                               f"Rise {t[rise][0]}-{t[rise][1]} deg, fall {t[fall][0]}-{t[fall][1]} deg",
                               "Bore 30, 4 holes 6.5 on 60 PCD, 4 mm mark = 0 deg",
                               "Shaft turns CLOCKWISE in this view")):
            d.text(x - 120, -165 - 9 * i, s, 5)
        x += 155
    return d, (0, -215, x, 375)


def assembly_svg(p):
    """Side view (large bag) and front view of the cutter with the glue pad."""
    G, face = 80, p["fold_plane"]
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-130 -1150 1330 790" font-family="sans-serif" font-size="13">',
         '<rect x="-130" y="-1150" width="1330" height="790" fill="#fff"/>']

    def poly(pts, fill, dx=0):
        o.append('<polygon points="' + " ".join(f"{a + dx:.1f},{-b:.1f}" for a, b in pts) + f'" fill="{fill}" stroke="#333" stroke-width="1"/>')

    def rect(x0, z0, x1, z1, fill, dx=0):
        poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], fill, dx)

    def circ(x, z, r, fill):
        o.append(f'<circle cx="{x}" cy="{-z}" r="{r}" fill="{fill}" stroke="#333"/>')

    def text(x, z, s, size=13):
        o.append(f'<text x="{x}" y="{-z}" font-size="{size}">{s}</text>')

    def note(x, z, tx, tz, s):
        o.append(f'<line x1="{x}" y1="{-z}" x2="{tx}" y2="{-tz + 4}" stroke="#25a" stroke-width="0.8"/>')
        o.append(f'<text x="{tx}" y="{-tz}" fill="#25a">{s}</text>')

    steel, alu, glue, red = "#c5ccd3", "#9fb6cc", "#f3e3a1", "#d88"
    text(-110, 1130, "SIDE VIEW, large bag, blade up, arms open", 16)
    top = BEAM_BOTTOM + STROKE
    rect(-55, 930, -5, 980, steel); rect(-5, 930, 55, 980, "#e3e7eb")
    rect(-5, 960, 0, 990, red)
    rect(5, top, 55, top + 50, steel)
    rect(0, WEB - OVERLAP - RAKE_RISE + STROKE, 5, top + CLAMP, red)
    rect(8, WEB + STROKE, 52, top, "#e9d9c3")
    rect(22, top + 50 - 400, 38, 930, "#ddd")
    rect(5, top - 350, 55, top - 300, steel)
    rect(6.5, 931, 58.5, 974, glue)
    rect(30, 955, 50, 965, "#c93")
    lever_z = SHAFT_Z + CAMS["BLADE"][0] + ROLLER_R + LIFT / 2
    poly([(15, lever_z + 33), (15, lever_z - 7), (305, lever_z - 28), (305, lever_z + 12)], alu)
    circ(ROD_X + LEVER_OUT, lever_z, 8, "#fff")
    circ(285, SHAFT_Z + CAMS["BLADE"][0] + ROLLER_R, ROLLER_R, "#eee")
    pts = cam_profile(130, *[p["timing_deg"][k] for k in CAMS["BLADE"][2:]])
    o.append('<clipPath id="c"><rect x="-130" y="-1150" width="1330" height="770"/></clipPath><g clip-path="url(#c)">')
    poly([(a + 285, b + SHAFT_Z) for a, b in pts], "#e6e6e6")
    circ(285, SHAFT_Z, 15, "#fff")
    o.append("</g>")
    o.append(f'<line x1="30" y1="{-(top - 350)}" x2="30" y2="{-(lever_z + 12)}" stroke="#333" stroke-width="5"/>')
    half = G / 2 + PIVOT
    for sign, reach, length in ((1, G - 2, UPPER_L), (-1, G / 2 - 12, LOWER_L)):
        for b, fill in ((bar(90, -12 if sign > 0 else -22, 42 if sign > 0 else 8, -12, SURFACE - T), "#cfe3d2"),
                        (bar(90, PIVOT + reach - length, PIVOT + reach, SURFACE - T, SURFACE), "#7a9")):
            poly([(face - u, WEB + sign * (half - h)) for u, h in b], fill)
        circ(face - PIVOT, WEB + sign * half, 5, "#fff")
    rect(face, WEB - 39, 500, WEB + 39, alu)
    rect(face - G, WEB - 40.5, 480, WEB - 39.2, "#a5682a"); rect(face - G, WEB + 39.2, 480, WEB + 40.5, "#a5682a")
    note(2, 1060, -110, 1100, "upper blade"); note(-3, 975, -115, 1000, "lower blade")
    note(-30, 940, -115, 910, "lower beam"); note(40, 960, 75, 905, "glue pad in tray")
    note(30, top - 325, 75, top - 310, "yoke"); note(30, 1080, 75, 1105, "moving beam")
    note(face - 70, WEB + 48, 150, 1070, "upper arm"); note(face - 20, WEB - 48, 215, 915, "lower arm")
    note(400, WEB, 420, 1060, "mandrel inside the tube"); note(130, lever_z, 130, 640, "lever, 2:1")
    note(360, 480, 440, 540, "blade cam")
    o.append('<line x1="0" y1="-845" x2="200" y2="-845" stroke="#333"/>')
    for x in (0, 200):
        o.append(f'<line x1="{x}" y1="-838" x2="{x}" y2="-852" stroke="#333"/>')
    text(60, 850, "200, cut line to fold plane")

    dx = 830
    text(660, 1130, "FRONT VIEW of cutter, blade down, glue pad up", 16)
    b = BEAM_BOTTOM
    rect(-95, 930, 295, 980, "#e3e7eb", dx)
    rect(-95, b, 295, b + 50, steel, dx)
    for y in ROD_Y:
        rect(y - 8, b + 50 - 400, y + 8, b + 50, "#ddd", dx)
    rect(-95, b - 350, 295, b - 300, steel, dx)
    rect(0, WEB, 200, b, "#e9d9c3", dx)
    e = WEB - OVERLAP - RAKE_RISE
    rect(-19, 931, 219, 974, glue, dx)
    frame = next(q for q in parts() if q["name"] == "Glue pad frame")
    poly([(y - 34, z + 870 + STROKE) for y, z in frame["pts"]], alu, dx)
    rect(50, 980, 150, WEB, "#c93", dx)
    o.append(f'<polygon points="{dx - 20},{-e} {dx + 220},{-(e + RAKE_RISE)} {dx + 220},{-(e + BLADE_H)} {dx - 20},{-(e + BLADE_H)}" fill="none" stroke="#c22" stroke-width="1.5"/>')
    note(dx - 15, 1040, dx - 165, 1095, "upper blade outline, 4 degree slope")
    note(dx - 28, 915, dx - 165, 880, "glue pad frame"); note(dx - 65, 760, dx - 165, 790, "guide rod")
    note(dx + 100, b - 325, dx + 120, 740, "yoke, pulled down by the lever")
    o.append(f'<line x1="{dx - 65}" y1="-620" x2="{dx + 265}" y2="-620" stroke="#333"/>')
    for y in ROD_Y:
        o.append(f'<line x1="{dx + y}" y1="-613" x2="{dx + y}" y2="-627" stroke="#333"/>')
    text(dx + 85, 625, "330")
    return "\n".join(o + ["</svg>", ""])


def outputs(p):
    files = {"assembly.svg": assembly_svg(p)}
    sheets = {f"{s}_parts": parts_sheet(s) for s in ("cutting", "gluing", "folding")}
    sheets["cams"] = cam_sheet(p)
    for name, (d, view) in sheets.items():
        files[name + ".dxf"], files[name + ".svg"] = d.dxf(), d.svg(*view)
    return files

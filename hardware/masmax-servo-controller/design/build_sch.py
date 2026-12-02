#!/usr/bin/env python3
"""
Generate the KiCad 7 schematic (.kicad_sch) from design.py.

Every symbol except U1 is copied unchanged from the installed KiCad 7
symbol libraries (flattened where the library uses `extends`).  U1
(LT1763-5, SO-8) is not in the KiCad 7 library and is drawn here from the
datasheet pin table (see design.py, verify="custom").

Connectivity is made with a short wire stub on every pin terminated by a
net label (signals) or a power symbol (+6V, +5V, GND).  Unused pins carry
an explicit no-connect flag.  The resulting netlist is checked against
design.py and against the PCB copper by verify_netlist.py.
"""
import math
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402
from sexpr import parse, dump, q, uq, find  # noqa: E402

SYMDIR = "/usr/share/kicad/symbols"
OUT = os.path.join(HERE, "..", "kicad", D.PROJECT + ".kicad_sch")
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, "masmax/root-sheet"))
_n = [0]


def uid():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "masmax/sch/%d" % _n[0]))


# ------------------------------------------------------------ library
_libcache = {}


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib == "masmax":
        return parse(CUSTOM[name])
    if lib not in _libcache:
        _libcache[lib] = {uq(s[1]): s for s in
                          find(parse(open(os.path.join(
                              SYMDIR, lib + ".kicad_sym")).read()), "symbol")}
    syms = _libcache[lib]
    s = [list(x) if isinstance(x, list) else x for x in syms[name]]
    ext = find(s, "extends")
    if ext:                                   # flatten derived symbol
        parent = lib_symbol(lib + ":" + uq(ext[0][1]))
        pname = uq(parent[1])
        props = {uq(p[1]): p for p in find(s, "property")}
        out = [x for x in parent if not (isinstance(x, list) and
                                         x[0] in ("property", "symbol"))]
        out[1] = q(name)
        for p in find(parent, "property"):
            out.append(props.pop(uq(p[1]), p))
        out.extend(props.values())
        for sub in find(parent, "symbol"):
            sub = list(sub)
            sub[1] = q(uq(sub[1]).replace(pname, name, 1))
            out.append(sub)
        s = out
    return s


def embedded(lib_id):
    s = lib_symbol(lib_id)
    s = list(s)
    s[1] = q(lib_id)
    return s


def pins_of(lib_id):
    """{number: (x, y, angle, name)} in symbol coordinates (y up)."""
    res = {}

    def walk(e):
        for x in e:
            if isinstance(x, list):
                if x and x[0] == "pin":
                    at = find(x, "at")[0]
                    num = uq(find(x, "number")[0][1])
                    nm = uq(find(x, "name")[0][1])
                    res[num] = (float(at[1]), float(at[2]), float(at[3]), nm)
                else:
                    walk(x)
    walk(lib_symbol(lib_id))
    return res


CUSTOM = {"LT1763-5_S8": """(symbol "LT1763-5_S8" (pin_names (offset 0.762)) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at -7.62 7.62 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Value" "LT1763-5_S8" (at 0 7.62 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Footprint" "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm" (at 0 -12.7 0) (effects (font (size 1.27 1.27)) hide))
  (property "Datasheet" "https://www.analog.com/media/en/technical-documentation/data-sheets/1763fh.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (property "ki_description" "500mA low-noise LDO, fixed 5V, SO-8. Pinout drawn for MASMAX from the ADI datasheet - verify before ordering." (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (symbol "LT1763-5_S8_0_1"
    (rectangle (start -7.62 5.08) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "LT1763-5_S8_1_1"
    (pin power_in line (at -10.16 2.54 0) (length 2.54) (name "IN" (effects (font (size 1.27 1.27)))) (number "8" (effects (font (size 1.27 1.27)))))
    (pin input line (at -10.16 -2.54 0) (length 2.54) (name "~{SHDN}" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
    (pin power_out line (at 10.16 2.54 180) (length 2.54) (name "OUT" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
    (pin input line (at 10.16 0 180) (length 2.54) (name "SENSE" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
    (pin passive line (at 10.16 -2.54 180) (length 2.54) (name "BYP" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
    (pin power_in line (at -2.54 -10.16 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
    (pin passive line (at 0 -10.16 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
    (pin passive line (at 2.54 -10.16 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27)))))))"""}

POWER_SYM = {D.NET_GND: "power:GND", D.NET_5V: "power:+5V",
             D.NET_6V: "power:+6V"}

# ----------------------------------------------------------- placement
# (x, y) of each symbol origin on the A3 sheet (mm, multiples of 1.27)
G = 2.54


def g(v):
    return round(v / 1.27) * 1.27


SCH = {
    # Power entry block
    "J1": (25.4, 50.8), "F1": (50.8, 53.34), "D1": (71.12, 60.96),
    "C1": (86.36, 60.96), "C2": (104.14, 60.96), "C3": (121.92, 60.96),
    "C4": (139.7, 60.96), "R7": (154.94, 53.34), "D3": (154.94, 71.12),
    "TP1": (30.48, 68.58), "TP3": (45.72, 68.58),
    # 5V regulator block
    "D2": (190.5, 53.34), "C5": (205.74, 66.04), "C6": (223.52, 66.04),
    "U1": (256.54, 55.88), "C7": (292.1, 66.04), "C8": (314.96, 66.04),
    "R8": (340.36, 55.88), "D4": (340.36, 73.66), "TP2": (360.68, 50.8),
    # Arduino Nano
    "A1": (106.68, 167.64),
    # Bluetooth
    "J8": (35.56, 254.0), "R9": (71.12, 259.08), "R10": (88.9, 266.7),
    # Mechanical
    "H1": (350.52, 248.92), "H2": (363.22, 248.92), "H3": (375.92, 248.92),
    "H4": (388.62, 248.92),
}
for i in range(6):
    SCH["R%d" % (i + 1)] = (220.98, 129.54 + i * 22.86)
    SCH["J%d" % (i + 2)] = (279.4, 132.08 + i * 22.86)
ROT = {"R%d" % (i + 1): 90 for i in range(6)}
ROT.update({"F1": 90, "R9": 90, "D1": 270, "D2": 180, "D3": 90, "D4": 90})
MIRROR = {"J1", "J8"}

# pins joined by one direct wire (+ one net label on it)
PAIRS = {("J1", "2"): ("F1", "1"), ("R7", "2"): ("D3", "2"),
         ("R8", "2"): ("D4", "2"), ("J8", "5"): ("R9", "1")}
for i in range(6):
    PAIRS[("R%d" % (i + 1), "2")] = ("J%d" % (i + 2), "1")
# pins whose stubs are joined and terminated once
MERGE = [[("U1", "8"), ("U1", "5")], [("U1", "1"), ("U1", "2")],
         [("U1", "3"), ("U1", "6"), ("U1", "7")],
         [("A1", "29"), ("A1", "4")]]
# power-symbol direction overrides
PDIR = {("J1", "1"): "down", ("F1", "2"): "up", ("U1", "1"): "up",
        ("J8", "3"): "right", ("J8", "2"): "up", ("D2", "2"): "up",
        ("U1", "6"): "down"}
# vertical bus bars in the servo block: (ref,pin) -> bus name
BUS = {}
BUSES = {"6V": dict(x=261.62, net=D.NET_6V, pts=[]),
         "GND": dict(x=266.7, net=D.NET_GND, pts=[])}
for i in range(6):
    BUS[("J%d" % (i + 2), "2")] = "6V"
    BUS[("J%d" % (i + 2), "3")] = "GND"

items = []
power_n = [0]


def wire(x1, y1, x2, y2):
    items.append(["wire", ["pts", ["xy", "%.2f" % x1, "%.2f" % y1],
                           ["xy", "%.2f" % x2, "%.2f" % y2]],
                  ["stroke", ["width", "0"], ["type", "default"]],
                  ["uuid", uid()]])


def junction(x, y):
    items.append(["junction", ["at", "%.2f" % x, "%.2f" % y],
                  ["diameter", "0"], ["color", "0", "0", "0", "0"],
                  ["uuid", uid()]])


def label(net, x, y, ang):
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom",
            270: "right bottom"}[ang]
    items.append(["label", q(net), ["at", "%.2f" % x, "%.2f" % y, str(ang)],
                  ["fields_autoplaced"],
                  ["effects", ["font", ["size", "1.27", "1.27"]],
                   ["justify"] + just.split()],
                  ["uuid", uid()]])


def text(s, x, y, size=1.27, bold=False):
    font = ["font", ["size", str(size), str(size)]]
    if bold:
        font.append("bold")
    items.append(["text", q(s), ["at", "%.2f" % x, "%.2f" % y, "0"],
                  ["effects", font, ["justify", "left", "bottom"]],
                  ["uuid", uid()]])


def box(x1, y1, x2, y2, title):
    items.append(["rectangle", ["start", str(x1), str(y1)],
                  ["end", str(x2), str(y2)],
                  ["stroke", ["width", "0.254"], ["type", "dash"]],
                  ["fill", ["type", "none"]], ["uuid", uid()]])
    text(title, x1 + 1.27, y1 + 3.81, 2.0, bold=True)


def prop(name, value, x, y, hide=False, ang=0, just="left"):
    eff = ["effects", ["font", ["size", "1.27", "1.27"]]]
    if just:
        eff.append(["justify", just])
    if hide:
        eff.append("hide")
    return ["property", q(name), q(value),
            ["at", "%.2f" % x, "%.2f" % y, str(ang)], eff]


def symbol_instance(lib_id, ref, value, x, y, rot=0, fields=(), pins=(),
                    in_bom=True, on_board=True, sym_uuid=None,
                    ref_xy=None, val_xy=None, mirror=False, val_just="left"):
    e = ["symbol", ["lib_id", q(lib_id)],
         ["at", "%.2f" % x, "%.2f" % y, str(rot)]]
    if mirror:
        e.append(["mirror", "y"])
    e += [["unit", "1"],
          ["in_bom", "yes" if in_bom else "no"],
          ["on_board", "yes" if on_board else "no"], ["dnp", "no"],
          ["uuid", sym_uuid or uid()]]
    rx, ry = ref_xy or (x + 3.81, y - 1.27)
    vx, vy = val_xy or (x + 3.81, y + 1.27)
    hide_ref = ref.startswith("#")
    fa = 90 if rot in (90, 270) and not ref.startswith("#") else 0
    e.append(prop("Reference", ref, rx, ry, hide=hide_ref, ang=fa))
    e.append(prop("Value", value, vx, vy, just=val_just, ang=fa))
    for k, v in fields:
        e.append(prop(k, v, x, y, hide=True))
    for pn in pins:
        e.append(["pin", q(pn), ["uuid", uid()]])
    e.append(["instances", ["project", q(D.PROJECT),
                            ["path", q("/" + ROOT), ["reference", q(ref)],
                             ["unit", "1"]]]])
    items.append(e)


def rot_pt(px, py, rot, mirror=False):
    """symbol coords (y up) rotated CCW by rot -> schematic offset (y down)."""
    a = math.radians(rot)
    rx = px * math.cos(a) - py * math.sin(a)
    ry = px * math.sin(a) + py * math.cos(a)
    if mirror:
        rx = -rx
    return rx, -ry


def power_symbol(net, x, y, outward):
    lib_id = POWER_SYM[net]
    power_n[0] += 1
    ref = "#PWR%02d" % power_n[0]
    # GND points down by default, +5V/+6V point up by default
    if net == D.NET_GND:
        rot = {"down": 0, "up": 180, "left": 270, "right": 90}[outward]
    else:
        rot = {"up": 0, "down": 180, "left": 90, "right": 270}[outward]
    vx, vy, vj = {"down": (x, y + 5.08, "center"),
                  "up": (x, y - 3.81, "center"),
                  "left": (x - 4.0, y - 1.27, "right"),
                  "right": (x + 4.0, y - 1.27, "left")}[outward]
    symbol_instance(lib_id, ref, net, x, y, rot, pins=["1"], in_bom=False,
                    on_board=True, ref_xy=(x, y), val_xy=(vx, vy),
                    val_just=None if vj == "center" else vj)


def terminate(net, x, y, outward, key):
    if net in POWER_SYM:
        power_symbol(net, x, y, PDIR.get(key, outward))
    else:
        ang_l = {"right": 0, "left": 180, "up": 90, "down": 270}[outward]
        label(net, x, y, ang_l)


used_libs = set()
STUB = 5.08
ANCH = {}          # (ref, pin) -> (ax, ay, outward, net)

for p in D.PARTS:
    ref = p["ref"]
    lib_id = p["symbol"]
    used_libs.add(lib_id)
    x, y = SCH[ref]
    rot = ROT.get(ref, 0)
    mir = ref in MIRROR
    pins = pins_of(lib_id)
    fields = [("Footprint", p["footprint"]),
              ("Datasheet", "~"),
              ("Manufacturer", p.get("mfr", "")),
              ("MPN", p.get("mpn", "")),
              ("Description", p.get("desc", "")),
              ("Rating", p.get("rating", "")),
              ("Verify", p.get("verify", ""))]
    sym_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, "masmax/" + ref))
    vjust = "left"
    if ref == "A1":
        rxy, vxy = (x + 15.24, y - 25.4), (x + 15.24, y - 22.86)
    elif ref == "U1":
        rxy, vxy = (x - 7.62, y - 8.89), (x + 1.27, y - 8.89)
    elif ref in ("J1", "J8"):
        rxy, vxy = (x - 2.54, y - 5.08), (x - 2.54, y - 7.62)
        if ref == "J8":
            rxy, vxy = (x - 7.62, y - 7.62), (x - 7.62, y - 10.16)
    elif ref.startswith("J"):
        rxy, vxy = (x + 3.81, y - 1.27), (x + 3.81, y + 1.27)
    elif rot == 90 and ref.startswith(("R", "F")):
        rxy, vxy = (x - 2.54, y - 2.54), (x - 2.54, y + 3.81)
    elif ref in ("D3", "D4"):
        rxy, vxy = (x + 5.08, y - 1.27), (x + 5.08, y + 1.27)
    elif ref in ("D1", "D2"):
        rxy, vxy = (x + 2.54, y - 3.81), (x + 2.54, y - 6.35)
        if ref == "D2":
            rxy, vxy = (x - 2.54, y + 5.08), (x - 2.54, y + 7.62)
    else:
        rxy, vxy = (x + 3.81, y - 1.27), (x + 3.81, y + 1.27)
    symbol_instance(lib_id, ref, p["value"], x, y, rot, fields,
                    pins=sorted(pins), sym_uuid=sym_uuid,
                    in_bom=p.get("bom", True), ref_xy=rxy, val_xy=vxy,
                    mirror=mir)
    for num, (px, py, ang, nm) in pins.items():
        net = p["pins"].get(num)
        ox, oy = rot_pt(px, py, rot, mir)
        ax, ay = round(x + ox, 2), round(y + oy, 2)
        dx, dy = rot_pt(-math.cos(math.radians(ang)),
                        -math.sin(math.radians(ang)), rot, mir)
        dx, dy = round(dx), round(dy)
        outward = {(1, 0): "right", (-1, 0): "left", (0, 1): "down",
                   (0, -1): "up"}[(dx, dy)]
        ANCH[(ref, num)] = (ax, ay, outward, net, dx, dy)

done = set()
# 1. direct pairs
for a, b in PAIRS.items():
    ax, ay, _, net, _, _ = ANCH[a]
    bx, by, _, netb, _, _ = ANCH[b]
    assert net == netb, (a, b, net, netb)
    assert ax == bx or ay == by, (a, b)
    wire(ax, ay, bx, by)
    mx, my = g((ax + bx) / 2), g((ay + by) / 2)
    if ay == by:
        label(net, mx, ay, 0)
    else:
        label(net, ax, my, 90)
    done.update([a, b])
# 2. bus bars
for key, bname in BUS.items():
    ax, ay, _, net, dx, dy = ANCH[key]
    bx = BUSES[bname]["x"]
    wire(ax, ay, bx, ay)
    junction(bx, ay)
    BUSES[bname]["pts"].append(ay)
    done.add(key)
for bname, bdat in BUSES.items():
    ys = sorted(bdat["pts"])
    if bdat["net"] == D.NET_GND:
        pts = ys + [ys[-1] + 5.08]
        power_symbol(D.NET_GND, bdat["x"], pts[-1], "down")
    else:
        pts = [ys[0] - 7.62] + ys
        power_symbol(bdat["net"], bdat["x"], pts[0], "up")
    for y1, y2 in zip(pts[:-1], pts[1:]):      # one segment per span
        wire(bdat["x"], y1, bdat["x"], y2)
# 3. merged groups
for grp in MERGE:
    ends = []
    for key in grp:
        ax, ay, outward, net, dx, dy = ANCH[key]
        st = 7.62 if key[0] in ("A1", "U1") else STUB
        ex, ey = ax + dx * st, ay + dy * st
        wire(ax, ay, ex, ey)
        ends.append((ex, ey))
        done.add(key)
    se = sorted(ends)
    for e1, e2 in zip(se[:-1], se[1:]):        # one segment per span
        wire(e1[0], e1[1], e2[0], e2[1])
    for e in ends[1:]:
        junction(*e)
    # terminate at the middle element if there are 3, else the first
    k = grp[1] if len(grp) == 3 else grp[0]
    ax, ay, outward, net, dx, dy = ANCH[k]
    tx, ty = ends[grp.index(k)]
    terminate(net, tx, ty, outward, k)
# 4. everything else: stub + label / power symbol / no-connect
for key, (ax, ay, outward, net, dx, dy) in ANCH.items():
    if key in done:
        continue
    if net is None:
        items.append(["no_connect", ["at", "%.2f" % ax, "%.2f" % ay],
                      ["uuid", uid()]])
        continue
    st = 7.62 if key[0] in ("A1", "U1") else STUB
    ex, ey = ax + dx * st, ay + dy * st
    wire(ax, ay, ex, ey)
    terminate(net, ex, ey, outward, key)

for net, lib_id in POWER_SYM.items():
    used_libs.add(lib_id)

# ------------------------------------------------------------- blocks
box(12.7, 25.4, 165.1, 88.9, "1. POWER INPUT, FUSE, TVS, SERVO BULK CAPACITANCE")
box(175.26, 25.4, 408.94, 88.9, "2. 5 V LOGIC SUPPLY (LT1763-5)")
box(12.7, 101.6, 190.5, 220.98, "3. CONTROLLER - ARDUINO NANO (classic, 5 V)")
box(198.12, 101.6, 330.2, 279.4, "4. SERVO OUTPUTS - 6 x MG996R")
box(12.7, 226.06, 190.5, 279.4, "5. BLUETOOTH - HC-05 BREAKOUT")
box(337.82, 101.6, 408.94, 279.4, "6. NOTES")

text("J1 pin 1 = GND (-), pin 2 = +6V (+): matches the XT60PW-M footprint silk.",
     17.78, 35.56)
text("Fuse protects board copper/connectors. Size the PSU for the servo load.",
     17.78, 39.37)
text("D2 isolates the logic supply: servo dips on +6V cannot discharge C5.",
     180.34, 35.56)
text("SHDN tied to IN (always on). SENSE tied to OUT at the package.",
     180.34, 39.37)
text("C8 (BYP) is optional for noise; C7 >= LT1763 minimum Cout (verify).",
     180.34, 43.18)
text("Servo power never passes through the Nano. VIN (pin 30) is not used.",
     17.78, 111.76)
text("+5V from U1 drives the Nano 5V pin directly; USB may stay connected",
     17.78, 115.57)
text("(the Nano's own USB diode prevents back-feed into the PC).", 17.78,
     119.38)
text("Nano D10 = SoftwareSerial RX  <-  HC-05 TXD (3.3 V logic, read as HIGH).",
     17.78, 233.68)
text("Nano D11 = SoftwareSerial TX  ->  R9/R10 divider -> 3.33 V at HC-05 RXD.",
     17.78, 237.49)
text("Each servo: 1 = signal (orange), 2 = +6V (red), 3 = GND (brown).",
     203.2, 111.76)
text("330R series resistors limit fault current into the Nano pins.",
     203.2, 115.57)
for i, s in enumerate(D.SERVOS):
    text("%s  <-  Nano %s" % (s[2], s[1]), 304.8, 132.08 + i * 22.86 + 1.27)

notes = [
    "MASMAX six-axis servo controller, rev %s" % D.REV,
    "",
    "Power nets",
    "  VIN_RAW  : XT60 (+) to fuse, unfused",
    "  +6V      : fused servo rail (copper pour)",
    "  +6V_LOGIC: after D2, LT1763 input",
    "  +5V      : LT1763 output -> Nano, HC-05",
    "  GND      : common reference, bottom plane",
    "",
    "Load basis (verify on real motors):",
    "  MG996R stall 2.5 A @ 6 V (reference",
    "  figure only), 6 x 2.5 A = 15 A worst",
    "  case. Fuse 20 A ATO; copper sized for",
    "  20 A on 2 oz Cu (see calculations).",
    "",
    "Unverified data (check before ordering):",
    "  U1 pinout drawn from datasheet (custom",
    "  symbol); connector, fuse-holder, TVS",
    "  and capacitor ratings: see BOM column",
    "  'Verify'.",
    "",
    "Simulation: Proteus cannot prove servo",
    "current capacity or mechanical",
    "performance.",
]
for i, line in enumerate(notes):
    text(line, 340.36, 111.76 + i * 3.81)
text("Mounting holes (M3, isolated)", 345.44, 241.3)

# ------------------------------------------------------------- write
doc = ["kicad_sch", ["version", "20230121"], ["generator", "eeschema"],
       ["uuid", ROOT], ["paper", q("A3")],
       ["title_block", ["title", q(D.TITLE)], ["date", q(D.DATE)],
        ["rev", q(D.REV)], ["company", q("MASMAX")],
        ["comment", "1", q("Two-layer PCB, 1.2 mm FR4, 2 oz copper, 110 x 81 mm")],
        ["comment", "2", q("Generated from design/design.py - do not "
                           "hand-edit; regenerate")]],
       ["lib_symbols"] + [embedded(l) for l in sorted(used_libs)]]
doc += items
doc.append(["sheet_instances", ["path", q("/"), ["page", q("1")]]])
open(OUT, "w").write(dump(doc) + "\n")

# project symbol library for the custom part, so the schematic can also be
# edited / updated from library inside KiCad
KD = os.path.dirname(OUT)
open(os.path.join(KD, "masmax.kicad_sym"), "w").write(
    dump(["kicad_symbol_lib", ["version", "20220914"],
          ["generator", "masmax_build_sch"]] +
         [parse(v) for v in CUSTOM.values()]) + "\n")
open(os.path.join(KD, "sym-lib-table"), "w").write(
    '(sym_lib_table\n  (lib (name "masmax")(type "KiCad")'
    '(uri "${KIPRJMOD}/masmax.kicad_sym")(options "")'
    '(descr "MASMAX custom symbols - LT1763-5 S8 (verify pinout)"))\n)\n')
print("wrote", os.path.normpath(OUT))

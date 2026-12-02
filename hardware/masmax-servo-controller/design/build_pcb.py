#!/usr/bin/python3
"""
Build the MASMAX servo-controller PCB with the KiCad 7 pcbnew Python API.

    /usr/bin/python3 build_pcb.py            (KiCad 7.0.x python)

Placement, routing and copper pours are fully defined below in board
coordinates (mm, origin = board top-left corner, +y down).  Footprints
come unchanged from the installed KiCad library.  Nets come from
design.py, so the PCB cannot silently drift from the schematic; the
pin-by-pin comparison is done by verify_netlist.py.
"""
import os
import re
import sys
import uuid

import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

OUT = os.path.join(HERE, "..", "kicad", D.PROJECT + ".kicad_pcb")
FPLIB = "/usr/share/kicad/footprints"

OX, OY = 100.0, 50.0          # page offset of the board origin
BW, BH = 110.0, 81.0          # board size (mm)


def V(x, y):
    return P.VECTOR2I(P.FromMM(OX + x), P.FromMM(OY + y))


board = P.NewBoard(OUT)

# ------------------------------------------------------------ design rules
ds = board.GetDesignSettings()
ds.m_MinClearance = P.FromMM(0.2)
ds.m_TrackMinWidth = P.FromMM(0.2)
ds.m_ViasMinSize = P.FromMM(0.6)
ds.m_MinThroughDrill = P.FromMM(0.3)
ds.m_ViasMinAnnularWidth = P.FromMM(0.15)
ds.m_HoleClearance = P.FromMM(0.25)
ds.m_HoleToHoleMin = P.FromMM(0.5)
ds.m_CopperEdgeClearance = P.FromMM(0.5)
ds.m_SilkClearance = P.FromMM(0.0)
ds.m_MinSilkTextHeight = P.FromMM(0.8)
ds.m_MinSilkTextThickness = P.FromMM(0.12)
ds.SetBoardThickness(P.FromMM(1.2))  # FLR fuse holder: PCB <= 1.5 mm
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetClearance(P.FromMM(0.2))
nc.SetTrackWidth(P.FromMM(0.3))
nc.SetViaDiameter(P.FromMM(0.8))
nc.SetViaDrill(P.FromMM(0.4))

# ------------------------------------------------------------------- nets
NETS = {}
for n in D.all_nets():
    ni = P.NETINFO_ITEM(board, n)
    board.Add(ni)
    NETS[n] = ni

# -------------------------------------------------------------- placement
xs = [52.0, 61.5, 71.0, 80.5, 90.0, 99.5]       # servo connector columns
NANO_X, NANO_Y = 40.0, 38.0                       # Nano pad 1

PLACE = {
    "J1": (17.0, 30.0, 90), "F1": (24.0, 21.5, 0),
    "D1": (36.0, 16.8, 0),
    "C1": (24.5, 10.0, 0), "C2": (11.5, 10.0, 0),
    "C3": (104.8, 25.0, 90), "C4": (104.8, 35.0, 90),
    "A1": (NANO_X, NANO_Y, 0),
    "D2": (104.8, 49.0, 90), "C5": (93.0, 60.0, 0),
    "C6": (91.5, 47.5, 90), "U1": (86.0, 52.0, 0),
    "C7": (80.5, 46.5, 90), "C8": (80.5, 53.0, 90),
    "R7": (98.0, 38.0, 180), "D3": (94.5, 38.0, 0),
    "R8": (72.0, 50.5, 270), "D4": (72.0, 54.5, 90),
    "J8": (10.0, 76.5, 90),
    "R9": (32.0, 71.02, 0), "R10": (26.5, 73.5, 180),
    "TP1": (104.8, 41.5, 0), "TP2": (66.0, 47.975, 0), "TP3": (97.5, 44.0, 0),
    "H1": (4.0, 4.0, 0), "H2": (106.0, 4.0, 0),
    "H3": (4.0, 77.0, 0), "H4": (106.0, 77.0, 0),
}
for i in range(6):
    PLACE["J%d" % (i + 2)] = (xs[i], 18.08, 180)
    PLACE["R%d" % (i + 1)] = (xs[i], 23.5, 90)

# pads that carry servo current: solid (no thermal relief) zone connection
SOLID = {"J1", "F1", "C1", "C2", "C3", "C4", "J2", "J3", "J4", "J5", "J6",
         "J7", "D1", "TP1", "TP3"}

FP = {}
for p in D.PARTS:
    lib, name = p["footprint"].split(":")
    fp = P.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    if fp is None:
        raise SystemExit("footprint not found: " + p["footprint"])
    fp.SetFPID(P.LIB_ID(lib, name))
    fp.SetReference(p["ref"])
    fp.SetValue(p["value"])
    x, y, rot = PLACE[p["ref"]]
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(rot)
    # link to schematic symbol (same deterministic UUID as build_sch.py)
    sym_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, "masmax/" + p["ref"]))
    fp.SetPath(P.KIID_PATH("/" + sym_uuid))
    for pad in fp.Pads():
        num = pad.GetNumber()
        net = p["pins"].get(num)
        if net:
            pad.SetNet(NETS[net])
        if p["ref"] in SOLID:
            pad.SetZoneConnection(P.ZONE_CONNECTION_FULL)
    if p.get("bom") is False:
        fp.SetAttributes(fp.GetAttributes() | P.FP_EXCLUDE_FROM_BOM)
    board.Add(fp)
    FP[p["ref"]] = fp


def pad_xy(ref, num):
    for pad in FP[ref].Pads():
        if pad.GetNumber() == num:
            pos = pad.GetPosition()
            return (P.ToMM(pos.x) - OX, P.ToMM(pos.y) - OY)
    raise KeyError((ref, num))


# ---------------------------------------------------------------- routing
def track(net, pts, w=0.3, layer=P.F_Cu):
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        t = P.PCB_TRACK(board)
        t.SetStart(V(x1, y1))
        t.SetEnd(V(x2, y2))
        t.SetWidth(P.FromMM(w))
        t.SetLayer(layer)
        t.SetNet(NETS[net])
        board.Add(t)


def via(net, x, y, d=0.8, drill=0.4):
    v = P.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(P.FromMM(d))
    v.SetDrill(P.FromMM(drill))
    v.SetViaType(P.VIATYPE_THROUGH)
    v.SetNet(NETS[net])
    board.Add(v)


def gnd_via(ref, num, dx, dy, w=0.5):
    """Short stub from an SMD GND pad to a via into the bottom GND plane."""
    x, y = pad_xy(ref, num)
    track(D.NET_GND, [(x, y), (x + dx, y + dy)], w)
    via(D.NET_GND, x + dx, y + dy)


# Servo signals: Nano D2..D7 -> 330R -> connector pin 1.
# Each route leaves the Nano pad to the right (under the module, between
# its two pin rows), climbs to its own horizontal channel above the Nano,
# then runs to its connector column.  The channels are nested so that no
# two routes cross and everything stays on the top layer, leaving the
# bottom GND plane unbroken.
for i in range(6):
    px, py = pad_xy("A1", str(D.SERVOS[i][0]))
    vx = 42.5 + 1.0 * i
    h = 27.0 + 1.2 * i
    rx, ry = pad_xy("R%d" % (i + 1), "1")
    track(D.pwm_net(i), [(px, py), (vx, py), (vx, h), (rx, h), (rx, ry)], 0.3)
    r2x, r2y = pad_xy("R%d" % (i + 1), "2")
    jx, jy = pad_xy("J%d" % (i + 2), "1")
    track(D.sig_net(i), [(r2x, r2y), (jx, jy)], 0.4)

# +5V : LT1763 OUT -> C7 -> TP2 -> Nano 5V pin -> HC-05 VCC
o1 = pad_xy("U1", "1")
o2 = pad_xy("U1", "2")
track(D.NET_5V, [o1, o2], 0.4)                               # SENSE to OUT
c7 = pad_xy("C7", "1")
c8b = pad_xy("C8", "2")
track(D.NET_5V, [o1, (c7[0], o1[1]), c7], 0.6)
track(D.NET_5V, [(c7[0], o1[1]), c8b], 0.4)
n5 = pad_xy("A1", "27")
track(D.NET_5V, [c7, (58.0, c7[1]), (58.0, n5[1]), n5], 0.6)
r8 = pad_xy("R8", "1")
track(D.NET_5V, [r8, (r8[0], c7[1])], 0.4)
j8v = pad_xy("J8", "2")
track(D.NET_5V, [n5, (52.0, n5[1]), (52.0, 64.67), (j8v[0], 64.67), j8v], 0.4)

# LDO BYP cap
b4 = pad_xy("U1", "4")
c8a = pad_xy("C8", "1")
track("LDO_BYP", [b4, c8a], 0.3)

# LDO GND pins 3,6,7 -> via under the package
g3, g6, g7 = pad_xy("U1", "3"), pad_xy("U1", "6"), pad_xy("U1", "7")
track(D.NET_GND, [g7, g6], 0.4)
track(D.NET_GND, [g6, g3], 0.4)
via(D.NET_GND, 86.0, g3[1])

# +6V_LOGIC : D2 cathode -> C6 / C5 -> LDO IN + SHDN
k = pad_xy("D2", "1")
i8 = pad_xy("U1", "8")
s5 = pad_xy("U1", "5")
c6 = pad_xy("C6", "1")
c5 = pad_xy("C5", "1")
track(D.NET_6VL, [k, (100.5, k[1]), (99.6, i8[1]), (c5[0], i8[1])], 0.6)
track(D.NET_6VL, [(c5[0], i8[1]), (c6[0], i8[1]), i8], 0.5)
track(D.NET_6VL, [(c6[0], i8[1]), c6], 0.5)
track(D.NET_6VL, [s5, (90.7, s5[1]), (90.7, i8[1])], 0.3)
track(D.NET_6VL, [(c5[0], i8[1]), c5], 0.6)

# LEDs
r7a, r7b = pad_xy("R7", "2"), pad_xy("R7", "1")
track(D.NET_6V, [r7b, (101.8, r7b[1])], 0.4)               # into +6V strip
track("LED6_A", [r7a, pad_xy("D3", "2")], 0.3)
gnd_via("D3", "1", -1.6, 0)
track("LED5_A", [pad_xy("R8", "2"), pad_xy("D4", "2")], 0.3)
gnd_via("D4", "1", 0, 1.6)

# GND vias for other SMD parts
gnd_via("D1", "2", 2.4, 0, 1.0)
gnd_via("C6", "2", 0, -1.6)
gnd_via("C7", "2", 0, -1.6)
gnd_via("R10", "2", -2.0, 0)
# GND stitching vias: tie isolated top-layer GND fill to the bottom plane
for x, y in [(56.75, 24.5), (66.25, 24.5), (75.75, 24.5), (85.25, 24.5),
             (94.75, 24.5), (47.0, 21.0), (10.0, 45.0), (20.0, 45.0),
             (30.0, 45.0), (10.0, 58.0), (25.0, 58.0), (62.0, 60.0),
             (62.0, 72.0), (80.0, 72.0), (100.0, 70.0), (85.0, 62.0),
             (35.0, 78.5), (60.0, 78.5), (90.0, 78.5), (12.0, 22.0),
             (70.0, 44.0), (88.0, 44.0)]:
    via(D.NET_GND, x, y)

# Bluetooth
d10 = pad_xy("A1", "13")
t4 = pad_xy("J8", "4")
track("BT_TXD", [d10, (t4[0], d10[1]), t4], 0.3)
d11 = pad_xy("A1", "14")
track("NANO_D11_TX", [d11, pad_xy("R9", "2")], 0.3)
r9a = pad_xy("R9", "1")
t5 = pad_xy("J8", "5")
track("BT_RXD", [r9a, (t5[0], r9a[1]), t5], 0.3)
r10 = pad_xy("R10", "1")
track("BT_RXD", [r10, (r10[0], r9a[1])], 0.3)

# --------------------------------------------------------------- outline
def edge(x1, y1, x2, y2):
    s = P.PCB_SHAPE(board)
    s.SetShape(P.SHAPE_T_SEGMENT)
    s.SetStart(V(x1, y1))
    s.SetEnd(V(x2, y2))
    s.SetLayer(P.Edge_Cuts)
    s.SetWidth(P.FromMM(0.1))
    board.Add(s)


def arc(cx, cy, sx, sy, ang):
    s = P.PCB_SHAPE(board)
    s.SetShape(P.SHAPE_T_ARC)
    s.SetCenter(V(cx, cy))
    s.SetStart(V(sx, sy))
    s.SetArcAngleAndEnd(P.EDA_ANGLE(ang, P.DEGREES_T), True)
    s.SetLayer(P.Edge_Cuts)
    s.SetWidth(P.FromMM(0.1))
    board.Add(s)


R = 3.0
edge(R, 0, BW - R, 0)
edge(BW, R, BW, BH - R)
edge(BW - R, BH, R, BH)
edge(0, BH - R, 0, R)
arc(BW - R, R, BW - R, 0, 90)
arc(BW - R, BH - R, BW, BH - R, 90)
arc(R, BH - R, R, BH, 90)
arc(R, R, 0, R, 90)


# ----------------------------------------------------------------- zones
def zone(net, layer, pts, prio, clear=0.3, conn=P.ZONE_CONNECTION_THERMAL,
         name=""):
    z = P.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(NETS[net])
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(P.FromMM(clear))
    z.SetMinThickness(P.FromMM(0.25))
    z.SetPadConnection(conn)
    z.SetThermalReliefGap(P.FromMM(0.4))
    z.SetThermalReliefSpokeWidth(P.FromMM(0.6))
    z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS)
    if name:
        z.SetZoneName(name)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(P.FromMM(OX + x), P.FromMM(OY + y))
    board.Add(z)
    return z


FULL = [(0.2, 0.2), (BW - 0.2, 0.2), (BW - 0.2, BH - 0.2), (0.2, BH - 0.2)]
zone(D.NET_GND, P.B_Cu, FULL, 0, name="GND plane (bottom)")
zone(D.NET_GND, P.F_Cu, FULL, 0, name="GND fill (top)")
zone(D.NET_6V, P.F_Cu,
     [(8.0, 1.5), (108.5, 1.5), (108.5, 48.6), (101.0, 48.6), (101.0, 16.6),
      (49.5, 16.6), (49.5, 26.0), (31.6, 26.0), (31.6, 17.6), (8.0, 17.6)],
     2, clear=0.4, conn=P.ZONE_CONNECTION_FULL, name="+6V servo bus")
zone(D.NET_VIN, P.F_Cu,
     [(14.6, 18.4), (29.0, 18.4), (29.0, 26.0), (14.6, 26.0)],
     2, clear=0.4, conn=P.ZONE_CONNECTION_FULL, name="VIN_RAW")


# ------------------------------------------------------------- silkscreen
def text(s, x, y, size=1.0, layer=P.F_SilkS, rot=0, thick=None, bold=False):
    t = P.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(P.VECTOR2I(P.FromMM(size), P.FromMM(size)))
    t.SetTextThickness(P.FromMM(thick or max(0.15, size * 0.15)))
    if bold:
        t.SetBold(True)
    if rot:
        t.SetTextAngleDegrees(rot)
    if layer == P.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


text("MASMAX 6-AXIS SERVO CONTROLLER", 74.0, 68.0, 1.2, bold=True)
text("rev %s  %s  2-layer 2oz Cu" % (D.REV, D.DATE), 74.0, 70.6, 0.9)
for i, (npin, apin, joint, short) in enumerate(D.SERVOS):
    text("%s %s" % (short, apin), xs[i], 10.4, 0.8)
    text("S", xs[i] - 2.3, 18.08, 0.8)
    text("+", xs[i] - 2.3, 15.54, 0.8)
    text("-", xs[i] - 2.3, 13.0, 0.8)
text("SERVO +6V BUS  (S = signal, + = 6V, - = GND)", 50.0, 3.2, 0.9)
text("6V DC IN", 8.0, 37.5, 1.0)
text("XT60", 8.0, 39.2, 0.9)
text("F1 20A ATO", 31.0, 28.6, 0.9)
text("+6V", 104.8, 44.0, 0.8)
text("+5V", 66.0, 50.2, 0.8)
text("GND", 97.5, 46.2, 0.8)
text("6V", 94.5, 36.4, 0.8)
text("5V", 74.0, 54.5, 0.8)
text("LT1763-5", 86.0, 56.2, 0.8)
for n, lab in enumerate(["EN", "VCC", "GND", "TXD", "RXD", "STATE"]):
    text(lab, 10.0 + 2.54 * n, 72.2, 0.8, rot=90)
text("HC-05 (module upright, antenna up)", 14.5, 62.6, 0.8)
text("USB", 47.6, 77.6, 1.0)
text("NANO", 47.6, 58.0, 1.2, rot=90)
text("MASMAX rev %s - GND plane" % D.REV, 80.0, 77.0, 1.0, layer=P.B_SilkS)

# ------------------------------------------------- reference designators
REFPOS = {  # ref: (x, y, rot)  board coords; None = hide
    "J1": (8.0, 41.0, 0), "F1": (24.0, 28.6, 0), "D1": (36.0, 14.0, 0),
    "C1": (27.0, 3.6, 0), "C2": (14.0, 3.6, 0), "C3": (104.8, 28.3, 0),
    "C4": (104.8, 38.4, 0), "D2": (102.0, 49.0, 90), "C5": (95.5, 66.4, 0),
    "C6": (93.6, 47.5, 90), "U1": (86.0, 48.2, 0), "C7": (78.4, 46.5, 90),
    "C8": (78.4, 53.0, 90), "R7": (98.0, 36.4, 0), "D3": (94.5, 40.0, 0),
    "R8": (70.0, 50.5, 90), "D4": (70.0, 54.5, 90), "J8": (8.0, 72.2, 90),
    "R9": (32.0, 69.6, 0), "R10": (26.5, 75.2, 0), "A1": (47.6, 44.0, 90),
    "TP1": (102.2, 41.5, 90), "TP2": (66.0, 45.6, 0), "TP3": (97.5, 41.8, 0),
    "H1": None, "H2": None, "H3": None, "H4": None,
}
for i in range(6):
    REFPOS["J%d" % (i + 2)] = (xs[i] + 2.4, 20.2, 90)
    REFPOS["R%d" % (i + 1)] = (xs[i] + 1.9, 23.5, 90)
REFPOS["J7"] = (xs[5] - 2.4, 21.6, 90)
REFPOS["R6"] = (xs[5] - 1.9, 24.6, 90)
# the stock XT60 footprint's "+" overlaps its own outline once rotated
for it in FP["J1"].GraphicalItems():
    if hasattr(it, "GetText") and it.GetText() == "+":
        it.SetPosition(V(21.0, 20.2))
for ref, pos in REFPOS.items():
    rt = FP[ref].Reference()
    if pos is None:
        rt.SetVisible(False)
        continue
    rt.SetPosition(V(pos[0], pos[1]))
    rt.SetTextAngleDegrees(pos[2])
    rt.SetTextSize(P.VECTOR2I(P.FromMM(0.8), P.FromMM(0.8)))
    rt.SetTextThickness(P.FromMM(0.13))

# ---------------------------------------------------- fill, save, DRC
filler = P.ZONE_FILLER(board)
filler.Fill(board.Zones())
board.Save(OUT)

# KiCad 7's python API cannot edit the stackup, so write the 2-layer
# 2 oz (70 um) stackup into the setup section directly.
STACKUP = """(stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.07))
      (layer "dielectric 1" (type "core") (thickness 1.04) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.07))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "HAL lead-free")
      (dielectric_constraints no)
    )
    """
src = open(OUT).read()
src = re.sub(r"\(stackup.*?\n    \)\n    ", "", src, flags=re.S)
src = src.replace("(setup\n    ", "(setup\n    " + STACKUP, 1)
open(OUT, "w").write(src)
print("wrote", os.path.normpath(OUT))

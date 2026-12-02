#!/usr/bin/python3
"""
Generate the data needed to rebuild the design in Proteus 8 (ISIS + ARES):

  proteus/kit/netlist_by_net.csv       every net and the pins on it
  proteus/kit/connections_by_part.csv  every part pin and its net
  proteus/kit/placement.csv            ARES placement (board origin = top-left)
  proteus/kit/packages/<name>.csv      pad tables of packages that are not
                                       standard in ARES (from KiCad footprints)
  proteus/kit/board_outline.dxf        board edge for ARES "Import DXF"
  proteus/kit/copper_zones.csv         power-plane outlines to redraw in ARES

Run with the KiCad python (needs pcbnew).
"""
import csv
import os
import subprocess
import sys

import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

KIT = os.path.join(HERE, "..", "proteus", "kit")
PCB = os.path.join(HERE, "..", "kicad", D.PROJECT + ".kicad_pcb")
OX, OY = 100.0, 50.0
os.makedirs(os.path.join(KIT, "packages"), exist_ok=True)

# ---------------------------------------------------------------- nets
nets = {}
for p in D.PARTS:
    for pin, net in p["pins"].items():
        if net:
            nets.setdefault(net, []).append("%s.%s" % (p["ref"], pin))
with open(os.path.join(KIT, "netlist_by_net.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Net", "Pins (REF.pin)", "Pin count"])
    for n in sorted(nets):
        w.writerow([n, " ".join(sorted(nets[n])), len(nets[n])])

with open(os.path.join(KIT, "connections_by_part.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Pin", "Net", "Value", "KiCad footprint"])
    for p in D.PARTS:
        for pin in sorted(p["pins"], key=lambda s: int(s)):
            w.writerow([p["ref"], pin, p["pins"][pin] or "(no connect)",
                        p["value"], p["footprint"]])

# ------------------------------------------------------------ placement
board = P.LoadBoard(PCB)
with open(os.path.join(KIT, "placement.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Value", "X_mm", "Y_mm (down)", "Y_mm (up, ARES)",
                "Rotation_deg (KiCad, CCW)", "Side", "KiCad footprint"])
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        x = P.ToMM(fp.GetPosition().x) - OX
        y = P.ToMM(fp.GetPosition().y) - OY
        w.writerow([fp.GetReference(), fp.GetValue(), "%.3f" % x,
                    "%.3f" % y, "%.3f" % (81.0 - y),
                    "%.1f" % fp.GetOrientationDegrees(), "top",
                    fp.GetFPIDAsString()])

# ------------------------------------------- non-standard package pad tables
CUSTOM = ["Module:Arduino_Nano",
          "Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",
          "Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165",
          "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
          "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
          "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
          "Diode_SMD:D_SMA", "Diode_SMD:D_SMB"]
SH = {P.PAD_SHAPE_CIRCLE: "circle", P.PAD_SHAPE_RECT: "rect",
      P.PAD_SHAPE_OVAL: "oval", P.PAD_SHAPE_ROUNDRECT: "roundrect"}
for fid in CUSTOM:
    lib, name = fid.split(":")
    fp = P.FootprintLoad("/usr/share/kicad/footprints/%s.pretty" % lib, name)
    with open(os.path.join(KIT, "packages", name + ".csv"), "w",
              newline="") as f:
        w = csv.writer(f)
        w.writerow(["# source: KiCad 7 library " + fid +
                    " (footprint origin = 0,0; +y down; rotation 0)"])
        w.writerow(["Pad", "X_mm", "Y_mm", "Shape", "Size_X_mm",
                    "Size_Y_mm", "Drill_mm", "Drill_slot_mm", "Type"])
        for pd in fp.Pads():
            pos = pd.GetPosition()
            sz = pd.GetSize()
            dr = pd.GetDrillSize()
            typ = {P.PAD_ATTRIB_PTH: "PTH", P.PAD_ATTRIB_SMD: "SMD",
                   P.PAD_ATTRIB_NPTH: "NPTH"}.get(pd.GetAttribute(), "?")
            slot = ""
            if dr.x and dr.y and dr.x != dr.y:
                slot = "%.2f x %.2f" % (P.ToMM(dr.x), P.ToMM(dr.y))
            w.writerow([pd.GetNumber() or "-", "%.3f" % P.ToMM(pos.x),
                        "%.3f" % P.ToMM(pos.y), SH.get(pd.GetShape(), "?"),
                        "%.2f" % P.ToMM(sz.x), "%.2f" % P.ToMM(sz.y),
                        "%.2f" % P.ToMM(dr.x) if dr.x else "", slot, typ])
        cy = [g for g in fp.GraphicalItems() if g.GetLayer() == P.F_CrtYd]
        if cy:
            bb = cy[0].GetBoundingBox()
            for g in cy[1:]:
                bb.Merge(g.GetBoundingBox())
            w.writerow(["# courtyard", "%.2f" % P.ToMM(bb.GetX()),
                        "%.2f" % P.ToMM(bb.GetY()), "to",
                        "%.2f" % P.ToMM(bb.GetRight()),
                        "%.2f" % P.ToMM(bb.GetBottom())])

# ------------------------------------------------------------ zones
with open(os.path.join(KIT, "copper_zones.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Zone", "Net", "Layer", "Priority", "Clearance_mm",
                "Pad connection", "Outline (x,y mm; y down; board origin)"])
    for z in board.Zones():
        ol = z.Outline().Outline(0)
        pts = " ".join("(%.1f,%.1f)" % (P.ToMM(ol.CPoint(i).x) - OX,
                                        P.ToMM(ol.CPoint(i).y) - OY)
                       for i in range(ol.PointCount()))
        w.writerow([z.GetZoneName(), z.GetNetname(),
                    board.GetLayerName(z.GetLayer()),
                    z.GetAssignedPriority(),
                    "%.2f" % P.ToMM(z.GetLocalClearance()),
                    "solid" if z.GetPadConnection() == P.ZONE_CONNECTION_FULL
                    else "thermal", pts])

# ------------------------------------------------------------ outline
subprocess.run(["kicad-cli", "pcb", "export", "dxf", "-l", "Edge.Cuts",
                "--ou", "mm", "-o", os.path.join(KIT, "board_outline.dxf"),
                PCB], check=True, capture_output=True)
print("Proteus kit written to", os.path.normpath(KIT))

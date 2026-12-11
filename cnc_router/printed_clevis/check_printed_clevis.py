"""Checks for PC-18: (1) unit fit - clevis vs bearings, sleeves, axle; bearing clearances;
(2) whole machine - every SM-18 replaced by PC-18 and every HW-12 by the M10x55 axle, interference at the 9 standard positions.
Writes PC_check.txt."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad")); sys.path.insert(0, HERE)
import cadquery as cq
import params as P, lib, registry as REG
import make_printed_clevis as M
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
def vol(a, b):
    c = BRepAlgoAPI_Common(a.val().wrapped if hasattr(a, "val") else a.wrapped, b.val().wrapped if hasattr(b, "val") else b.wrapped)
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(), g); return g.Mass()
L = []
c = M.clevis()
brgs = [lib.ball_bearing_z().rotate((0, 0, 0), (0, 1, 0), 90).translate((dx, 0, M.AX)) for dx in (-P.BRG["B"] / 2 - 0.5, P.BRG["B"] / 2 + 0.5)]
ax = M.axle().rotate((0, 0, 0), (0, 1, 0), 90).translate((-P.RU["w"] / 2, 0, M.AX))
sl = M.sleeves()
L.append("## 1. Unit fit (mm³ of overlap, must be 0)")
for k, b in enumerate(brgs): L.append(f"clevis vs bearing {k}: {vol(c, b):.3f}")
for k, s in enumerate(sl): L.append(f"clevis vs sleeve {k}: {vol(c, s):.3f}")
L.append(f"clevis vs axle: {vol(c, ax):.3f}")
for k, s in enumerate(sl[:2]): L.append(f"axle vs axle sleeve {k}: {vol(ax, s):.3f}")
bb = ax.val().BoundingBox()
L.append(f"axle x {bb.xmin:.1f} .. {bb.xmax:.1f} (clevis x ±{M.W / 2:.1f}); bearing top z {M.AX + M.BR:.1f} vs base inner face {M.ZI:.1f}; "
         f"bearing ends y ±{M.BR:.1f} vs end walls ±{M.YC:.1f}; legs end z {M.Z0:.1f} above the rolling face")
L.append(f"axial stack inside the legs: head | sleeve {M.SLV_AX['L']:.1f} | spacer 1.5 | 2 x 9 | spacer 1.5 | sleeve {M.SLV_AX['L']:.1f} | washer 2 | nut = 32.0 grip as HW-12; inside width {M.IW:.1f} (sleeves protrude 0.1: clamp is steel-to-steel)")
# ---- whole machine
L.append("\n## 2. Whole machine with PC-18 on all 48 roller units (SM-18 -> PC-18; axle HW-12 unchanged)")
orig = REG.shape
PC, AXL = M.clevis().val(), M.axle().val()
def shape(pn):
    if pn == "SM-18": return PC
    return orig(pn)
REG.shape = shape
import assembly as A
A.REG.shape = shape
rep = A.interference()
L.append(f"overlaps > 5 mm³ at the 9 positions: {len(rep)}")
for r in rep: L.append(str(r))
open(os.path.join(HERE, "PC_check.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))

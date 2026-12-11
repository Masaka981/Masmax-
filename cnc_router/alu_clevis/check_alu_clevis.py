"""Checks for AC-18 (aluminium-angle clevis): (1) unit fit - pieces A/B, bearings, axle at both slot ends;
(2) whole machine - every SM-18 replaced by AC-18 (axle HW-12 unchanged), interference at the 9 standard positions.
Writes AC_check.txt."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad")); sys.path.insert(0, HERE)
import cadquery as cq
import params as P, lib, registry as REG
import make_alu_clevis as M
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
def vol(a, b):
    c = BRepAlgoAPI_Common(a.val().wrapped if hasattr(a, "val") else a.wrapped, b.val().wrapped if hasattr(b, "val") else b.wrapped)
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(), g); return g.Mass()
L = []
A_, B_ = M.piece_a(), M.piece_b()
c = M.clevis()
brgs = [lib.ball_bearing_z().rotate((0, 0, 0), (0, 1, 0), 90).translate((dx, 0, M.AX)) for dx in (-P.BRG["B"] / 2 - 0.5, P.BRG["B"] / 2 + 0.5)]
ax = lib.hex_bolt_z(10.0, 40.0, grip=32.0, button=True).rotate((0, 0, 0), (0, 1, 0), 90).translate((-P.RU["w"] / 2, 0, M.AX))
L.append("## 1. Unit fit (mm³ of overlap, must be 0)")
L.append(f"piece A vs piece B: {vol(A_, B_):.3f}")
for k, b in enumerate(brgs): L.append(f"clevis vs bearing {k}: {vol(c, b):.3f}")
L.append(f"clevis vs axle (in the slots): {vol(c, ax):.3f}")
for sh in (M.SLOT[1], M.SLOT[2]):
    L.append(f"axle at slot end {sh:+.1f}: clevis vs axle {vol(c, ax.translate((0, 0, sh))):.3f}, vs bearings {sum(vol(c, b.translate((0, 0, sh))) for b in brgs):.3f}")
L.append(f"base inner face z {M.H - 2 * M.T:.2f} vs bearing top z {M.AX + 15:.1f} (at slot end +{M.SLOT[2]:.1f}: {M.AX + 15 + M.SLOT[2]:.1f}); "
         f"inside width {M.W - 2 * M.T:.2f} = 2 x 9 bearings + 1 mm centre gap + 2 spacers {M.SPACER:.2f}")
# ---- whole machine
L.append("\n## 2. Whole machine with AC-18 on all 48 roller units (SM-18 -> AC-18; axle HW-12 unchanged)")
orig = REG.shape
PC = M.clevis().val()
def shape(pn):
    if pn == "SM-18": return PC
    return orig(pn)
REG.shape = shape
import assembly as A
A.REG.shape = shape
rep = A.interference()
L.append(f"overlaps > 5 mm³ at the 9 positions: {len(rep)}")
for r in rep: L.append(str(r))
open(os.path.join(HERE, "AC_check.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))

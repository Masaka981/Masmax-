"""Checks: dovetail fit, tooth continuity across joints vs a one-piece rack, pinion rolling over a joint, gauge seating."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import modular_rack as R
import make_test_gearbox as T
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
def vol(a, b=None):
    s = a.val().wrapped if b is None else BRepAlgoAPI_Common(a.val().wrapped, b.val().wrapped).Shape()
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); return g.Mass()
out = []
def say(s): print(s, flush=True); out.append(s)
nS, nM, nE = 43, 43, 21
A, B, C = R.piece(nS, "S"), R.piece(nM, "M").translate((nS * R.PT, 0, 0)), R.piece(nE, "E").translate(((nS + nM) * R.PT, 0, 0))
say(f"pitch {R.PT:.4f} mm; S{nS} shoulder length {nS*R.PT:.3f}, printed {nS*R.PT+R.TL:.2f} mm (max 300)")
say(f"dovetail S-M overlap at butt joint: {vol(A, B):.3f} mm3;  M-E: {vol(B, C):.3f} mm3")
# X float of the joint (how far it can open before the dovetail flanks touch)
op = 0.0
for d in [0.1 * i for i in range(1, 15)]:
    if vol(A, B.translate((d, 0, 0))) > 0.01: break
    op = d
say(f"joint can open up to ≈ {op:.1f} mm (set with the gauge; then bolt)")
say(f"height play at the dovetail: {vol(A, B.translate((0, 0.1, 0))):.3f} mm3 at 0.1 mm (0 = free), {vol(A, B.translate((0, 0.3, 0))):.1f} mm3 at 0.3 mm (locked)")
say(f"slide stop: next piece slid on from the +Z side; 0.1 mm past flush: {vol(A, B.translate((0, 0, -0.1))):.2f} mm3 (> 0 = stopped by the socket end wall); 10 mm before flush (sliding): {vol(A, B.translate((0, 0, 10))):.3f} mm3")
# tooth continuity: tooth band (y > root - 0.5) of the chain vs a one-piece toothed bar
band = R.box(-1, R.Y_ROOT - 0.5, -1, (nS + nM + nE) * R.PT + 1, R.Y_TIP + 1, R.W + 1)
one = R.toothed_bar(nS + nM + nE, 1).intersect(band)
chain = A.union(B).union(C).intersect(band)
v1, v2, vc = vol(one), vol(chain), vol(one, chain)
say(f"tooth band: one-piece {v1:.1f} mm3, chain {v2:.1f} mm3, common {vc:.1f} mm3 -> mismatch {v1 + v2 - 2 * vc:.3f} mm3 (0 = pitch continuous)")
# pinion rolling over the S-M joint
pin = T.tg07_pinion(+1); rack = A.union(B)
yc = R.RPL + T.RP; xj = nS * R.PT
best = min((vol(pin.rotate((0, 0, 0), (0, 0, 1), d * 18 / 24).translate((xj - 20, yc, 0)), rack), d) for d in range(24))
phi0 = best[1] * 18 / 24
roll = [round(vol(pin.rotate((0, 0, 0), (0, 0, 1), phi0 + dg).translate((xj - 20 - T.RP * math.radians(dg), yc, 0)), rack), 3) for dg in range(0, -120, -10)]
say(f"pinion rolling across the S-M joint (x {xj-20:.0f} -> {xj-20+T.RP*math.radians(110):.0f}): overlaps {roll} mm3")
# gauge across the joint
g = R.gauge(1)
say(f"joint gauge seated across the joint: overlap {vol(g.translate((xj - 4 * R.PT, 0, 0)), rack):.3f} mm3")
say(f"the same joint opened by 0.3 mm: gauge overlap {vol(g.translate((xj - 4 * R.PT, 0, 0)), A.union(B.translate((0.3, 0, 0)))):.1f} mm3 (gauge shows the error)")
open(os.path.join(HERE, "RK_check.txt"), "w").write("\n".join(out) + "\n")

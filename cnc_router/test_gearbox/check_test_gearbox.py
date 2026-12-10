"""Checks for the printed test gearbox: part-to-part interference in the assembly, gear mesh in 3D, pinion/rack
hand and rolling, and fit on the machine in place of BP-25. Writes TG_check.txt."""
import os, sys, math, itertools
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import make_test_gearbox as T
import params as P
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
def vol(a, b):
    c = BRepAlgoAPI_Common(a.val().wrapped if hasattr(a, "val") else a.wrapped, b.val().wrapped if hasattr(b, "val") else b.wrapped)
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(), g); return g.Mass()
out = []
def say(s): print(s, flush=True); out.append(s)
ph = T.planet_phases(); T.PLANET_PHASE = [p for p, _ in ph]
say(f"ratio {T.RATIO:.2f}:1  (sun {T.ZS}T, planets 3x {T.ZP}T, ring {T.ZR}T, m {T.m})  planet phases {[round(p,2) for p,_ in ph]} 2D overlap {[round(o,4) for _,o in ph]}")
S = {n: f() for n, (f, *_ ) in T.PARTS.items() if n in ("TG-01_housing_ring","TG-02_cover_output_face","TG-03_sun_15T","TG-04_planet_15T","TG-05_carrier_output_shaft","TG-06_carrier_ring_posts","TG-07_test_pinion_m2_20T_RH","TG-07L_test_pinion_m2_20T_LH","TG-10_pinion_spacer","TG-08_rack_m2_300_RH","TG-08L_rack_m2_300_LH")}
L = T.placed(S)
# hardware for the check
hw = [("6004 bearing", T.cyl(21, -12, 0).cut(T.cyl(10, -13, 1)))]
for k, a in enumerate(T.PL_ANG):
    x, y = T.A_C*math.cos(a), T.A_C*math.sin(a)
    hw.append((f"pin#{k+1}", T.cyl(2.5, -50, -20, x, y)))
    for z0 in (T.Z_PL[0], T.Z_PL[1]-5): hw.append((f"625#{k+1}", T.cyl(8, z0, z0+5, x, y).cut(T.cyl(2.5, z0-1, z0+6, x, y))))
hw.append(("motor shaft D14", T.cyl(7, -60, -25)))
hw.append(("motor 86HS78", T.boxc(-43, -43, -60-78, 43, 43, -60).union(T.cyl(36.5, -60, -60+2))))
hw.append(("M8 bolt", T.cyl(4, -14.5, 40).union(T.cyl(6.5, -23, -14.5))))
allp = L + hw
EXPECT = {frozenset(p) for p in [("6004 bearing","TG-02_cover_output_face"),("6004 bearing","TG-05_carrier_output_shaft")]} 
bad = 0
for (na, a), (nb, b) in itertools.combinations(allp, 2):
    if a.val().BoundingBox().add(b.val().BoundingBox()) is None: pass
    ba, bb = a.val().BoundingBox(), b.val().BoundingBox()
    if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin or ba.zmax < bb.zmin or bb.zmax < ba.zmin: continue
    v = vol(a, b)
    key = frozenset((na.split("#")[0], nb.split("#")[0]))
    if key == frozenset(("motor shaft D14", "motor 86HS78")): continue
    press = ("pin" in na or "pin" in nb or "625" in na or "625" in nb or "6004" in na or "6004" in nb)
    if v > 1.0:
        tag = "press fit (expected, 0.05 mm interference)" if press and v < 90 else "CLASH"
        if tag == "CLASH": bad += 1
        say(f"  {na} x {nb}: {v:.1f} mm3  {tag}")
say(f"assembly interference: {bad} clashes")
# gear mesh in 3D at the assembly phase and after rotating the train (sun +a, planets, carrier)
sun, pl, ring = S["TG-03_sun_15T"], S["TG-04_planet_15T"], S["TG-01_housing_ring"]
for step in range(4):
    th_s = step * 7.0                                   # sun angle (deg)
    th_c = th_s / T.RATIO                               # carrier angle
    tot = 0
    for k, a in enumerate(T.PL_ANG):
        # planet spin relative to the carrier: -(Zs/Zp)*(th_s - th_c)
        spin = T.PLANET_PHASE[k] + th_c - (T.ZS / T.ZP) * (th_s - th_c)   # absolute planet angle
        ac = a + math.radians(th_c)
        p = pl.rotate((0,0,0),(0,0,1),spin).translate((T.A_C*math.cos(ac), T.A_C*math.sin(ac), 0))
        tot += vol(p, sun.rotate((0,0,0),(0,0,1),th_s)) + vol(p, ring)
    say(f"gear train at sun {th_s:4.1f} deg / carrier {th_c:5.2f} deg: overlap {tot:.2f} mm3")
# pinion on the rack: rolling check for both hands
rack = S["TG-08_rack_m2_300_RH"]
yc = T.RPL + T.RP
for hand, pn in ((+1, "TG-07_test_pinion_m2_20T_RH"), (-1, "TG-07L_test_pinion_m2_20T_LH")):
    pin = S[pn]
    def ov(phi_deg, x0):
        return vol(pin.rotate((0,0,0),(0,0,1),phi_deg).translate((x0, yc, 0)), rack)
    x_base = 150.0
    best = min((ov(d * 360 / T.ZPIN / 24, x_base), d) for d in range(24))
    phi0 = best[1] * 360 / T.ZPIN / 24
    roll = [ov(phi0 + d, x_base - T.RP * math.radians(d)) for d in (0, 4, 9, 13)]
    say(f"pinion {pn} on rack RH: best phase overlap {best[0]:.2f} mm3; rolling overlaps {[round(r,2) for r in roll]} mm3")
# machine fit: gearbox + motor in place of BP-25 (left side, gantry at mid travel), against the nearby machine parts
import assembly as A, registry as REG
ty = P.TRAVEL_Y / 2; fc = ty + P.FOOT_C_FROM_TOOL
gb = S["TG-01_housing_ring"].union(S["TG-02_cover_output_face"])
motor = hw[-2][1]
place = lambda s: s.translate((P.PINION_X, fc, P.Y_GBOX_Z0))
G = [("test gearbox", place(gb)), ("motor (60 mm higher than with BP-25)", place(motor)), ("test pinion", place(S["TG-07_test_pinion_m2_20T_RH"].translate((0,0,10))))]
insts = A.build(P.X_MID, ty, P.Z_TIP_MIN + 50)
near = [i for i in insts if abs(i.t[0] - P.PINION_X) < 400 and abs(i.t[1] - fc) < 400 and 300 < i.t[2] < 1100 and i.pn not in ("BP-25", "BP-06", "PP-02", "BP-08")]
cl = 0
for i in near:
    s = REG.shape(i.pn); s = s.val() if hasattr(s, "val") else s
    import numpy as np
    from OCP.gp import gp_Trsf
    tr = gp_Trsf(); R = i.R; t = i.t
    tr.SetValues(R[0,0],R[0,1],R[0,2],t[0],R[1,0],R[1,1],R[1,2],t[1],R[2,0],R[2,1],R[2,2],t[2])
    w = cq.Shape.cast(s.wrapped.Moved(__import__("OCP.TopLoc", fromlist=["TopLoc_Location"]).TopLoc_Location(tr)))
    for gn, g in G:
        v = vol(g, cq.Workplane().add(w))
        if v > 1.0:
            ok = (i.pn == "SM-02" and gn == "test gearbox" and v < 400) or (i.pn == "BP-09" and gn == "test pinion")
            say(f"  machine: {gn} x {i.pn}: {v:.0f} mm3 {'(spigot in the SM-02 bore / pinion mesh - expected)' if ok else 'CLASH'}")
            if not ok: cl += 1
say(f"machine fit (left Y drive, mid travel): {cl} clashes")
open(os.path.join(HERE, "TG_check.txt"), "w").write("\n".join(out) + "\n")

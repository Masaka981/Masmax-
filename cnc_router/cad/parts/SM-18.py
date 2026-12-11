"""SM-18 Roller clevis (U bracket of one roller unit, used on X, Y and Z). Rev C3 (no steel sheet): WELDED U from flat bar 30x4 -
base 30x4 L 76 + 2 legs 30x4 L 36 standing on it (leg height 30 + base 4 = 34, same as the bent part). Weld in a jig with a 22.0 mm
spacer block between the legs, both outer faces flush with the base edges.
One unit = SM-18 + 2x BP-24 (6200-2RS) side by side + HW-12 M10 axle with spacer washers.  The axle sits in 14 x 10.5 slots
(along the unit height): push the bearings onto the tube, tighten the axle nut = preload.
Local frame (= roller-unit frame): rolling face at z = 0, bearing axis along x at z = 15, travel along y,
base outer face (bolts to the carrier plate) at z = 38, 2x Ø9 base holes at y = +-27."""
import params as P, lib
U = P.RU; t = P.SM_T_CLEVIS
W, L = U["w"], 76.0
h = U["h"] - 4.0                                 # leg height from base outer face: 34 (legs end 4 mm above the rolling face)
a, b = L / 2 - U["leg_L"] / 2, L / 2 + U["leg_L"] / 2
zh = U["h"] - U["ax"]                            # axle height from the base outer face (23)
fl = [dict(edge=e, h=h, a=a, b=b, dir="up", holes=[(L / 2, zh, 10.5, U["slot"])]) for e in ("-x", "+x")]
SM = lib.SheetMetal("SM-18", "Roller clevis", W, L, t=t, flanges=fl, holes=lib.ru_holes(W / 2, L / 2, "y"), qty=P.RU_N,
                    note="WELDED from flat bar 30x4: base L 76 + 2 legs L 36 (fillet welds outside only, inside width 22.0 in a jig). Axle slots: drill 2x Ø10.5 at 3.5 mm pitch and file straight. Deburr. Axle slots: deburr. 2x M8x20 + nyloc to the carrier plate.")
PART = dict(pn="SM-18", name="Roller clevis (roller unit bracket)", material="S235 flat bar 30x4, welded (bar stock, no sheet)", size=f"base 30x4 L={L:.0f} + 2 legs 30x4 L={U['leg_L']:.0f}", qty=P.RU_N,
            source="Fabricate", subassy="SA-2 Y gantry", kind="bar")
PART["stock"], PART["cuts"] = 'S235 flat bar 30x4', [(76, 1), (36, 2)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid().rotate((0, 0, 0), (1, 0, 0), 180).translate((-W / 2, L / 2, U["h"]))

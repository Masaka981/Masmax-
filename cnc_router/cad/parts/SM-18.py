"""SM-18 Roller clevis (U bracket of one roller unit, used on X, Y and Z). 4 mm S235, 2 bends.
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
                    note="Legs bent UP 90°, inside width 22. Axle slots: deburr. 2x M8x20 + nyloc to the carrier plate.")
PART = dict(pn="SM-18", name="Roller clevis (roller unit bracket)", material="S235 mild steel, 4 mm", size=f"{W:.0f} x {L:.0f}, 2 bends, legs {h:.0f}", qty=P.RU_N,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid().rotate((0, 0, 0), (1, 0, 0), 180).translate((-W / 2, L / 2, U["h"]))

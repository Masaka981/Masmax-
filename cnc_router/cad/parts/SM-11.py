"""SM-11 Z ball-nut bracket. Rev C3: cut from equal angle 60x60x6 (same stock as AN-05; no sheet), L = 60, legs trimmed to 44 / 40 (flange down, bolted to the inner face of the Z box front plate SM-09).
Local frame: x 0..60 = world X - (tool x - 30), y 0..44 = world Y - (Yc - 148) (y = 0 at the front-plate inner face),
plate z 0..6 = world Z from box bottom + ZB_NUT_Z; flange toward -z."""
import math, params as P, lib
W = 60.0
L = (P.ZT_FRONT - 4.0) - P.ZB_FRONT[1]
ax, ay = W / 2, P.Z_SCREW_YC - P.ZB_FRONT[1]
holes = [(ax, ay, 28.5)] + [(ax + 19 * math.cos(math.radians(a)), ay + 19 * math.sin(math.radians(a)), 5.5) for a in range(0, 360, 60)]
SM = lib.SheetMetal("SM-11", "Z ball-nut bracket", W, L, t=P.SM_T_HEAVY, flanges=[
        dict(edge="-y", h=40.0, a=0, b=W, dir="down", holes=[(W / 2 - 15, 25.0, 9.0), (W / 2 + 15, 25.0, 9.0)])],
     holes=holes, qty=1, note="Angle 60x60x6, saw L 60, trim legs to 44 (top) and 40 (flange). Nut flange on top (flat toward the front plate): 6x M5x16. To SM-09: 2x M8x16 + nyloc.")
PART = dict(pn="SM-11", name="Z ball-nut bracket", material="S235 equal angle 60x60x6 (bar stock, no sheet)", size=f"L60x60x6 L={W:.0f}, legs trimmed {L:.0f} / 40", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="bar")
PART["stock"], PART["cuts"] = 'S235 angle 60x60x6', [(60, 1)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()

"""SM-21 Z box side plate with rear flange (2 per box; the right one is the same part turned upside down). 6 mm S235, 1 bend.
The side wall carries 2 side roller units; the rear flange wraps behind the Z tube (either side of the spine FB-03) and carries
2 back roller units.
Local frame: x 0..142 = world Y - (Yc - 148) (front to back), y 0..280 = world Z - box bottom, z 0..6 = world X from the outer face
(tool x - 94, left side) inward; rear flange on +x, toward +z."""
import params as P, lib
W = P.ZB_REAR[1] - P.ZB_FRONT[1]
L = P.ZB_H
T = P.SM_T_HEAVY
xs = (P.ZT_BACK + P.ZT_FRONT) / 2 - P.ZB_FRONT[1]
holes = []
for zs in P.ZB_RU_Z: holes += lib.ru_holes(xs, zs, "y")
fh = (P.ZB_SIDE + T) - P.ZB_RU_X
fl = [dict(edge="+x", h=P.ZB_SIDE + T - 16.0, a=0, b=L, dir="up", holes=[(zs + s * P.RU["bolt_dy"], fh, 9.0) for zs in P.ZB_RU_Z for s in (-1, 1)])]
SM = lib.SheetMetal("SM-21", "Z box side plate", W, L, t=T, flanges=fl, holes=holes, qty=2, note="Rear flange inner edge 6 mm clear of the spine. Holes symmetric about mid-height (part is used both ways up).")
PART = dict(pn="SM-21", name="Z box side plate (with rear flange)", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, 1 bend, flange {P.ZB_SIDE + T - 16:.0f}", qty=2,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()

"""SM-21 Z box side plate (2 per box; the right one is the same part turned upside down). Rev C: DOUBLED ACP 2 x 4 mm, FLAT (the
Rev B rear flange is now the separate rear plate SM-24). Carries 2 side roller units with steel pads FB-07 on the outer face.
Corner angles AN-03 to SM-09 (front) and SM-24 (rear), 3x M6 each.
Local frame: x 0..W = world Y - (Yc + ZB_FRONT[1]) (front to back), y 0..280 = world Z - box bottom, z 0..8 = world X from the outer
face (tool x - 96, left side) inward."""
import params as P, lib
W = P.ZB_REAR[1] - P.ZB_FRONT[1]
L = P.ZB_H
xs = (P.ZT_BACK + P.ZT_FRONT) / 2 - P.ZB_FRONT[1]
holes = []
for zs in P.ZB_RU_Z: holes += lib.ru_holes(xs, zs, "y", d=12.5)
holes += [(x, z, 10.5) for x in (P.ZB_CLIP / 2, P.ZB_REAR[0] - P.ZB_FRONT[1] - P.ZB_CLIP / 2) for z in (30.0, 140.0, 250.0)]   # AN-03
SM = lib.SheetMetal("SM-21", "Z box side plate", W, L, t=P.ZB_T, holes=holes, qty=2, note="DOUBLED ACP, sleeved. Holes symmetric about mid-height (part is used both ways up).")
PART = dict(pn="SM-21", name="Z box side plate, doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 8, flat", qty=2,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()

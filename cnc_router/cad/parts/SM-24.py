"""SM-24 Z box rear plate (Rev C, new; 2 per box, left and right of the spine FB-03; the right one is the same part turned
180° about Y). DOUBLED ACP 2 x 4 mm, flat. Carries 2 back roller units (running on the Z tube back face) with steel pads FB-07 on
its rear face. Corner angle AN-03 to the side plate SM-21. Inner edge 6 mm clear of the spine.
Local frame: x 0..72 = world X - (tool x - 88) (left plate), y 0..280 = world Z - box bottom, z 0..8 = thickness toward -Y from the
outer (rear) face."""
import params as P, lib
X_IN = P.ZSPINE["w"] / 2 + 6.0                    # 16
W = P.ZB_SIDE - X_IN
L = P.ZB_H
holes = []
for zs in P.ZB_RU_Z: holes += lib.ru_holes(P.ZB_SIDE - P.ZB_RU_X, zs, "y", d=12.5)
holes += [(P.ZB_CLIP / 2, z, 10.5) for z in (30.0, 140.0, 250.0)]
SM = lib.SheetMetal("SM-24", "Z box rear plate", W, L, t=P.ZB_T, holes=holes, qty=2, note="DOUBLED ACP, sleeved. Roller holes symmetric about mid-height.")
PART = dict(pn="SM-24", name="Z box rear plate, doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 8, flat", qty=2,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()

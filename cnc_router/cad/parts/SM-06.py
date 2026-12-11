"""SM-06 X ball-nut plate. Rev C3 (no steel sheet): 3 x ACP 4 mm bonded (12 mm), flat, cut on the ACP board.
Sits between the beam tubes inside the X carriage box (YZ plane). Stack along world +X from the nut flange face:
  ball-nut flange (-X side) | FB-08 nut adapter, flat bar 60x8 (6x M5 tapped) | SM-06 ACP 12 | 2 angles AN-06 30x30x3 at the Y edges.
The nut body passes through the adapter and this plate. The adapter carries the nut, so no small M5 holes are needed in the ACP.
4x M6 (sleeved) clamp the adapter; each AN-06 has 2x M6 into this plate and 2x M8 (sleeved) into SM-05 / SM-19.
Local frame: x 0..176 = world Y - (beam front - 38), y 0..142 = world Z - 1004, z 0..12 = world X from tool x + 46."""
import params as P, lib
T = P.XNP_T
W = P.XC_REAR_Y[0] - P.XC_FRONT_Y[1]
Z0 = P.BEAM_LO_Z0 + P.RT["h"] + 4.0
L = P.BEAM_HI_Z0 - 4.0 - Z0
ax, ay = P.X_SCREW_YB - P.XC_FRONT_Y[1], P.X_SCREW_Z - Z0
holes = [(ax, ay, 30.0)]                                                                  # nut body clearance
holes += [(ax + sx * 36.0, ay + sz * 15.0, 10.2) for sx in (-1, 1) for sz in (-1, 1)]      # FB-08 adapter, M6 + sleeve Ø10
holes += [(x, y, 10.2) for x in (17.0, W - 17.0) for y in (L / 2 - 50.0, L / 2 + 50.0)]  # AN-06 angles, M6 + sleeve Ø10
SM = lib.SheetMetal("SM-06", "X ball-nut plate", W, L, t=T, holes=holes, qty=1,
                    note="3 x ACP 4 bonded (rout the 3 layers stacked, same face up). All holes sleeved (HW-14 Ø10x1.5, L 11.9). Nut adapter FB-08 on the -X face: 4x M6x30. Angles AN-06 on the +X face.")
PART = dict(pn="SM-06", name="X ball-nut plate, 3 x ACP", material="ACP 3 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 12, flat", qty=1,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()

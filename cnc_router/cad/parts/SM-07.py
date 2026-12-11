"""SM-07 X motor plate. Rev C3 (no steel sheet): 3 x ACP 4 mm bonded (12 mm), flat, cut on the ACP board. Replaces the welded
steel U-bracket. The plate stands on 4 standoffs HW-19 (M8 rod + Ø12 tube spacer). These screw into M8 nuts welded on the two
right-hand backing bars SM-23, so the motor load goes into the steel bars and the beam clips, not into the ACP side plate.
The coupler BP-15 is reached between the standoffs.
Local frame: x 0..120 = world Y - (screw y - 60), y 0..250 = world Z - 950, z 0..12 = world X from X_MOTOR_FACE - 12."""
import params as P, lib
X = P.XMP; T = X["t"]
W, L = X["w"], X["z1"] - X["z0"]
mx, my = W / 2, P.X_SCREW_Z - X["z0"]
bs = P.NEMA34["bolt_sq"] / 2
holes = [(mx, my, P.NEMA34["pilot"] + 1.0)] + [(mx + sx * bs, my + sy * bs, 8.2) for sx in (-1, 1) for sy in (-1, 1)]   # motor M5 + sleeve Ø8
holes += [(mx + s * X["so_dy"], z, 9.0) for s in (-1, 1) for z in (X["so_dz"], L - X["so_dz"])]                         # standoffs: M8 rod, no sleeve (tube spacer bears on a Ø24 washer)
SM = lib.SheetMetal("SM-07", "X motor plate", W, L, t=T, holes=holes, qty=1,
                    note="3 x ACP 4 bonded. Motor: 4x M5x30 with sleeves Ø8x1. Standoffs: M8 rod through, Ø24 washer both faces, nyloc. Set the pilot concentric to the screw before tightening.")
PART = dict(pn="SM-07", name="X motor plate, 3 x ACP (on 4 standoffs)", material="ACP 3 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 12, flat", qty=1,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

"""SM-06 X ball-nut plate. 4 mm S235, 2 bends. Sits between the beam tubes inside the X carriage box (YZ plane at tool x + 38);
its flanges bolt to SM-05 and SM-19 (slotted: align the nut to the screw before tightening).
Local frame: x 0..176 = world Y - (beam front - 38), y 0..142 = world Z - 1004, z 0..4 = world X from tool x + 38;
flanges toward +z (+X)."""
import math, params as P, lib
T = P.SM_T_CLEVIS
W = P.XC_REAR_Y[0] - P.XC_FRONT_Y[1]
Z0 = P.BEAM_LO_Z0 + P.RT["h"] + 4.0
L = P.BEAM_HI_Z0 - 4.0 - Z0
ax, ay = P.X_SCREW_YB - P.XC_FRONT_Y[1], P.X_SCREW_Z - Z0
holes = [(ax, ay, 28.5)] + [(ax + 19 * math.cos(math.radians(a)), ay + 19 * math.sin(math.radians(a)), 5.5) for a in range(30, 360, 60)]
fl = [dict(edge=e, h=30.0, a=0, b=L, dir="up", holes=[(z, 20.0, 9.0, 4.0) for z in (L * 0.25, L * 0.75)]) for e in ("-x", "+x")]
SM = lib.SheetMetal("SM-06", "X ball-nut plate", W, L, t=T, flanges=fl, holes=holes, qty=1,
                    note="Nut flange on the -X face: 6x M5x16. Flange slots ±2 mm for screw alignment.")
PART = dict(pn="SM-06", name="X ball-nut plate", material="S235 mild steel, 4 mm", size=f"{W:.0f} x {L:.0f}, 2 bends", qty=1,
            source="Fabricate", subassy="SA-3 X carriage", kind="sheet")
def make(): return SM.solid()

"""SM-04 Gantry side gusset (2 per side form a closed box behind the beam). 3 mm S235, 2 bends.
Local frame: plate x 0..W = height (world Z up from YCAR_TOP), y 0..L = depth (world Y), flanges bend toward +z.
Flanges start above the foot tube so the tube can pass through the box."""
import params as P, lib
W = P.BEAM_TOP - P.YCAR_TOP          # 331
L = P.GUSSET_D                       # 220
FH = P.TUBE / 2 + P.SM_T            # 23: flanges of the two plates meet on the box centre line
a = P.TUBE + 2.0                     # stop above foot tube
SM = lib.SheetMetal("SM-04", "Gantry side gusset", W, L, flanges=[
        dict(edge="-y", h=FH, a=a, b=W, dir="up"), dict(edge="+y", h=FH, a=a, b=W, dir="up")],
     holes=[(W * 0.55, L / 2, 30.0)], qty=4,
     note="Pair per side: plates either side of foot tube FR-11, flanges meet on the centre line and are seam-welded. "
          "Front flange is welded to the rear faces of both beam tubes FR-10 and the end of web SM-12.")
PART = dict(pn="SM-04", name="Gantry side gusset", material="S235 mild steel, 3 mm", size=f"{W:.0f} x {L:.0f}, 2 bends", qty=4,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

"""SM-12 Gantry side-box end plate (front and rear). 6 mm S235, flat. Closes the side box into a torsion box, wipes chips
off the rail tube top and is the target of the Y limit sensors.
Local frame: x 0..176 = world X + 188 (left side), y 0..32 = world Z - 836, z 0..6 = thickness along -Y (front plate)."""
import params as P, lib
W = P.GS_IN_OUT - P.GS_OUT_IN
L = P.GS_TOP_Z - P.GS_END_Z0
SM = lib.SheetMetal("SM-12", "Side-box end plate", W, L, t=P.GS_T, qty=4, note="Weld to SM-01, SM-04, SM-08. Bottom edge 6 mm above the rail tube.")
PART = dict(pn="SM-12", name="Gantry side-box end plate", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=4,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

"""SM-08 Gantry side-box inner plate. 6 mm S235, flat. Carries the 2 inner Y roller units (running on the rail tube inner face).
Kept low (z 785..868) so the X carriage passes over it.
Local frame: x 0..420 = world Y - (foot centre - 210), y 0..83 = world Z - 785, z 0..6 = world X from -12 (left side)."""
import params as P, lib
W = 2 * P.GS_HALF
L = P.GS_TOP_Z - P.GS_INNER_Z0
holes = []
for s in (-1, 1): holes += lib.ru_holes(P.GS_HALF + s * P.RU_STATION_Y, P.GS_SIDE_RU_Z - P.GS_INNER_Z0, "x")
SM = lib.SheetMetal("SM-08", "Side-box inner plate", W, L, t=P.GS_T, holes=holes, qty=2, note="Weld to SM-04 and SM-12.")
PART = dict(pn="SM-08", name="Gantry side-box inner plate", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

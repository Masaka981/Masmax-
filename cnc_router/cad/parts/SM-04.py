"""SM-04 Gantry side-box top plate. 6 mm S235, flat. Carries the 4 top Y roller units (gravity load) underneath.
Local frame: x 0..182 = world X + 188 (left side: outer plate inner face .. inner plate outer face), y 0..420 = world Y - (foot
centre - 210), z 0..6 = world Z from 868.  Right side: rotated 180° about Z."""
import params as P, lib
W = P.GS_IN_IN - P.GS_OUT_IN
L = 2 * P.GS_HALF
holes = []
for x in P.GS_TOP_RU_X:
    for s in (-1, 1): holes += lib.ru_holes(x - P.GS_OUT_IN, P.GS_HALF + s * P.RU_STATION_Y, "y")
SM = lib.SheetMetal("SM-04", "Side-box top plate", W, L, t=P.GS_T, holes=holes, qty=2,
                    note="Weld to SM-01, SM-08, SM-12. Roller units: 2x M8x20 + nyloc each, from below.")
PART = dict(pn="SM-04", name="Gantry side-box top plate", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

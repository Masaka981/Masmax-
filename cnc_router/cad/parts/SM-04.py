"""SM-04 Gantry side-box top plate. Rev C: DOUBLED ACP 2 x 4 mm, flat. Carries the 4 top Y roller units (gravity load) underneath,
each with a steel backing pad FB-07 on top. Hangs on the two corner angles AN-01 (on SM-01 and on SM-08), 4x M6 each side.
Local frame: x 0..182 = world X + 188 (left side: outer plate inner face .. inner plate inner face), y 0..420 = world Y - (foot
centre - 210), z 0..8 = world Z from 868.  Right side: rotated 180° about Z."""
import params as P, lib
W = P.GS_IN_IN - P.GS_OUT_IN
L = 2 * P.GS_HALF
holes = []
for x in P.GS_TOP_RU_X:
    for s in (-1, 1): holes += lib.ru_holes(x - P.GS_OUT_IN, P.GS_HALF + s * P.RU_STATION_Y, "y", d=12.5)
for y in P.GS_CORNER_YS:
    holes += [(15.0, P.GS_HALF + y, 10.5), (W - 6.0 - 15.0, P.GS_HALF + y, 10.5)]      # AN-01 (outer / inner)
SM = lib.SheetMetal("SM-04", "Side-box top plate", W, L, t=P.GS_T, holes=holes, qty=2,
                    note="DOUBLED ACP 2x4 bonded. Roller units: 2x M8x35 + FB-07 pad on top + sleeves. AN-01: M6x25 + sleeves. NO welding.")
PART = dict(pn="SM-04", name="Gantry side-box top plate, doubled ACP", material="ACP 2 x 4 mm bonded (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 8, flat", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

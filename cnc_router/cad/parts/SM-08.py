"""SM-08 Gantry side-box inner plate. Rev C3: steel FLAT BAR 80x6 x 420 (no sheet; was 83 tall plate), z 788..868.
(Steel kept: the bed edge leaves no room for a backing pad.)
Carries the 2 inner Y roller units (running on the rail tube inner face). Kept low (z 785..868) so the X carriage passes over it.
Bolted (4x M6) to the inner corner angle AN-01 under the top plate; no welding.
Local frame: x 0..420 = world Y - (foot centre - 210), y 0..83 = world Z - 785, z 0..6 = world X from -12 (left side)."""
import params as P, lib
W = 2 * P.GS_HALF
L = P.GS_TOP_Z - P.GS_INNER_Z0
holes = []
for s in (-1, 1): holes += lib.ru_holes(P.GS_HALF + s * P.RU_STATION_Y, P.GS_SIDE_RU_Z - P.GS_INNER_Z0, "x")
holes += [(P.GS_HALF + y, L - 15.0, 6.6) for y in P.GS_CORNER_YS]
SM = lib.SheetMetal("SM-08", "Side-box inner plate", W, L, t=P.GS_IN_T, holes=holes, qty=2, note="Flat bar 80x6, saw L 420, drill from the 1:1 template. 4x M6 to AN-01. Roller units 2x M8x20 + nyloc.")
PART = dict(pn="SM-08", name="Gantry side-box inner plate (steel)", material="S235 flat bar 80x6 (bar stock, no sheet)", size=f"80x6 L={W:.0f}", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="bar")
PART["stock"], PART["cuts"] = 'S235 flat bar 80x6', [(420, 1)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()

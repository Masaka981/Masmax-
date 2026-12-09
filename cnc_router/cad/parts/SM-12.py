"""SM-12 Gantry side-box end plate (front and rear). Rev C: single ACP 4 mm, flat. Closes the side box, wipes chips off the rail
tube top and is the target of the Y limit sensors. Non-structural: held by 2 small clip angles HW-15 (M5 + sleeves).
Local frame: x 0..176 = world X + 188 (left side), y 0..32 = world Z - 836, z 0..4 = thickness along -Y (front plate)."""
import params as P, lib
W = P.GS_IN_OUT - P.GS_OUT_IN
L = P.GS_TOP_Z - P.GS_END_Z0
SM = lib.SheetMetal("SM-12", "Side-box end plate", W, L, t=P.ACP_T, holes=[(25.0, L / 2, 8.5), (W - 25.0, L / 2, 8.5)], qty=4,
                    note="ACP 4. 2 clip angles HW-15 to SM-01 / SM-08, M5 + sleeves. Bottom edge 6 mm above the rail tube.")
PART = dict(pn="SM-12", name="Gantry side-box end plate, ACP", material="ACP 4 mm (Al 0.5 skins, FR core)", size=f"{W:.0f} x {L:.0f} x 4, flat", qty=4,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

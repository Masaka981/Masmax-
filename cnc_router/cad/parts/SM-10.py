"""SM-10 Z motor shelf. 6 mm S235, flat. Welded on the top end of the Z tube FR-13 (caps it) and cantilevered forward over the
screw; NEMA 23 on top, shaft down to the coupler.
Local frame: x 0..90 = world X - (tool x - 45), y 0..110 = world Y - (Yc - 160), z 0..6 = world Z from ZT_Z1."""
import params as P, lib
W, L = 90.0, (P.ZT_BACK) - (P.Z_SCREW_YC - 35.0)
mx, my = W / 2, P.Z_SCREW_YC - (P.Z_SCREW_YC - 35.0)
bs = P.NEMA23["bolt_sq"] / 2
holes = [(mx, my, P.NEMA23["pilot"] + 0.4)] + [(mx + sx * bs, my + sy * bs, 5.5) for sx in (-1, 1) for sy in (-1, 1)]
SM = lib.SheetMetal("SM-10", "Z motor shelf", W, L, t=P.SM_T_HEAVY, holes=holes, qty=1, note="Weld to the tube end all round (tube end square to its axis!). Motor: 4x M5x12 + nyloc.")
PART = dict(pn="SM-10", name="Z motor shelf", material="S235 mild steel, 6 mm", size=f"{W:.0f} x {L:.0f}, flat", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="sheet")
def make(): return SM.solid()

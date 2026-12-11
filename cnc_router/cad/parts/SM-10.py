"""SM-10 Z motor shelf. Rev C3: flat bar 100x8 (no sheet), cut L = 110, the full tube width. Welded on the top end of the Z tube FR-13 (caps it) and cantilevered forward over the
screw; NEMA 23 on top, shaft down to the coupler.
Local frame: x 0..100 = world X - (tool x - 50), y 0..110 = world Y - (Yc - 160), z 0..6 = world Z from ZT_Z1."""
import params as P, lib
W, L = 100.0, (P.ZT_BACK) - (P.Z_SCREW_YC - 35.0)
mx, my = W / 2, P.Z_SCREW_YC - (P.Z_SCREW_YC - 35.0)
bs = P.NEMA23["bolt_sq"] / 2
holes = [(mx, my, P.NEMA23["pilot"] + 0.4)] + [(mx + sx * bs, my + sy * bs, 5.5) for sx in (-1, 1) for sy in (-1, 1)]
SM = lib.SheetMetal("SM-10", "Z motor shelf", W, L, t=P.ZMOTOR_SHELF_T, holes=holes, qty=1, note="Flat bar 100x8, saw L 110. Weld to the tube end all round (tube end square to its axis!). Motor: 4x M5x12 + nyloc.")
PART = dict(pn="SM-10", name="Z motor shelf", material="S235 flat bar 100x8 (bar stock, no sheet)", size=f"100x8 L={L:.0f}", qty=1,
            source="Fabricate", subassy="SA-4 Z assembly", kind="bar")
PART["stock"], PART["cuts"] = 'S235 flat bar 100x8', [(110, 1)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()

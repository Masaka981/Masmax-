"""SM-13 Leg foot plate with welded M12 nut. Rev C3: flat bar 80x6 cut into 80 mm squares (no sheet).
Local frame: x, y in the floor plane, plate centred at (40, 40)."""
import params as P, lib
SM = lib.SheetMetal("SM-13", "Leg foot plate", P.FOOT_PLATE, P.FOOT_PLATE, holes=[(P.FOOT_PLATE / 2, P.FOOT_PLATE / 2, 13.0)], t=P.FOOT_T, qty=19,
                    note="Flat bar 80x6, saw 80 long. Weld M12 nut on top, concentric; weld plate to leg bottom all round.")
import params as P
PART = dict(pn="SM-13", name="Leg foot plate", material="S235 flat bar 80x6 (bar stock, no sheet)", size="80x6 L=80", qty=len(P.LEGS),
            source="Fabricate", subassy="SA-1 Frame", kind="bar")
SM.qty = PART["qty"]
PART["stock"], PART["cuts"] = 'S235 flat bar 80x6', [(80, 1)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()

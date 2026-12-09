"""SM-13 Leg foot plate with welded M12 nut. 3 mm S235, flat.
Local frame: x, y in the floor plane, plate centred at (40, 40)."""
import params as P, lib
SM = lib.SheetMetal("SM-13", "Leg foot plate", P.FOOT_PLATE, P.FOOT_PLATE, holes=[(P.FOOT_PLATE / 2, P.FOOT_PLATE / 2, 13.0)], qty=19,
                    note="Weld M12 nut on top, concentric; weld plate to leg bottom all round.")
import params as P
PART = dict(pn="SM-13", name="Leg foot plate", material="S235 mild steel, 3 mm", size="80 x 80, flat", qty=len(P.LEGS),
            source="Fabricate", subassy="SA-1 Frame", kind="sheet")
SM.qty = PART["qty"]
def make(): return SM.solid()

"""SM-03 Gusset for Y motor bracket (2 per bracket). 3 mm S235, flat triangle, welded.
Local frame: triangle legs along +x (shelf) and +y (upright), thickness +z."""
import lib
S = 40.0
SM = lib.SheetMetal("SM-03", "Motor bracket gusset", S, S, outline=[(0, 0), (S, 0), (0, S)], qty=4,
                    note="Fillet weld both sides to SM-02 inside corner, at the two Y edges of the shelf.")
PART = dict(pn="SM-03", name="Motor bracket gusset", material="S235 mild steel, 3 mm", size="40 x 40 triangle", qty=4,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

"""SM-03 Y drive shelf gusset (2 per shelf, at its front and rear edges). 6 mm S235, flat triangle, welded in the corner
between the shelf top and the leg of SM-02.
Local frame: triangle legs along +x (shelf, world +X) and +y (leg, world +Z), thickness +z (world -Y)."""
import params as P, lib
S = P.GS_STRIP_Z - P.GS_T - (P.Y_SHELF_Z + P.Y_PLATE_T)   # 40: up to the side-plate bottom
SM = lib.SheetMetal("SM-03", "Y drive shelf gusset", S, S, t=P.Y_PLATE_T, outline=[(0, 0), (S, 0), (0, S)], qty=4,
                    note="Fillet weld both sides to SM-02 inside corner, at the two Y edges of the shelf.")
PART = dict(pn="SM-03", name="Y drive shelf gusset", material="S235 mild steel, 6 mm", size=f"{S:.0f} x {S:.0f} triangle", qty=4,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

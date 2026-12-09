"""SM-07 X motor end plate (+X end of beam). 3 mm S235, 2 bends.
Local frame: x 0..W = world Y (x=0 at beam front - 75), y 0..L = world Z from beam bottom, flanges toward +z (= world +X)."""
import params as P, lib
W, L = 118.0, P.BEAM_TOP - P.BEAM_LO_BOT
ax = 75.0 - P.BK12["h"]                       # screw axis at beam front - 25  -> local 50
ay = (P.BEAM_LO_C + P.BEAM_HI_C) / 2 - P.BEAM_LO_BOT
bs = P.NEMA32["bolt_sq"] / 2
holes = [(ax, ay, 42.0)] + [(ax + sx * bs, ay + sy * bs, 5.5) for sx in (-1, 1) for sy in (-1, 1)]
SM = lib.SheetMetal("SM-07", "X motor end plate", W, L, flanges=[
        dict(edge="-y", h=20.0, a=0, b=W, dir="up"), dict(edge="+y", h=20.0, a=0, b=W, dir="up")],
     holes=holes, qty=1, note="Welded to beam tube ends. Motor on 4x M5 hex standoffs 45 mm; coupler BP-15 inside.")
PART = dict(pn="SM-07", name="X motor end plate", material="S235 mild steel, 3 mm", size="118 x 220, 2 bends", qty=1,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

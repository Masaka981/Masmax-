"""HW-10 Y drive spacer: steel tube Ø16 x 3 cut to Y_SPACER_L, with an M8 through-bolt (bolt not modelled).
Joins SM-02 (upper plate) and SM-16 (lower plate). Local frame: axis Z, z = 0 at the SM-16 top face."""
import params as P, lib
PART = dict(pn="HW-10", name="Y drive spacer tube Ø16x3 + M8x80 bolt, nut, 2 washers", material="S235 tube Ø16x3 / 8.8 bolt", size=f"Ø16x3 L{P.Y_SPACER_L:.0f}",
            qty=8, source="Buy", subassy="SA-2 Y gantry", kind="bought", length=P.Y_SPACER_L)
def make():
    return lib.cyl_z(8.0, 0, P.Y_SPACER_L).cut(lib.cyl_z(5.0, -1, P.Y_SPACER_L + 1))

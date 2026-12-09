"""MC-01 Y pinion shaft. C45 (EN8) bright round Ø16 turned to Ø15 h6 at bearings / pinion / pulley. Two keyways 5x5.
Local frame: axis Z, z=0 at the bottom end (below bearing 2), z = L at the top of the pinion."""
import params as P, lib
Z_BOT = P.Y_LOWER_Z - P.FL15["H"] - 4.0            # 4 mm below bearing 2 housing
Z_TOP = P.Y_PINION_Z0 + P.PINION["face"]           # pinion on the shaft top, level with the rack
L = Z_TOP - Z_BOT
PART = dict(pn="MC-01", name="Y pinion shaft (turned)", material="C45 / EN8 bright bar Ø16", size=f"Ø15 h6 x {L:.0f}, 2 keyways 5x5", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="turned", length=L)
def make():
    return lib.cyl_z(7.5, 0, L)

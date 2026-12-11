"""SM-15 X limit target: horizontal steel tab bolted to the side plate inner face; the X sensors (pointing up through the
X-carriage top plate) pass under it side-on, so the carriage can over-run the trip point without touching. Rev C3: flat bar 40x3, L = 113, cold-bent 90° in a vice (no sheet); keep it steel for the inductive sensor.
Local frame: tab x 0..W = world X + 188 (left side), y 0..40 = world Y - (foot centre - 20), tab z 0..2 = world Z from XLIM_TAB_Z,
flange down along the side plate."""
import params as P, lib
W = P.XLIM_TARGET_EDGE[0] - P.GS_OUT_IN
L = 40.0
SM = lib.SheetMetal("SM-15", "X limit target", W, L, t=3.0, flanges=[dict(edge="-x", h=30.0, a=0, b=L, dir="down", holes=[(L / 2 + s * 10.0, 15.0, 5.5) for s in (-1, 1)])],
                    qty=2, note="Flat bar 40x3, saw L 113, bend 90° in a vice 30 mm from one end. 2x M5x10 + nyloc to SM-01. Tab edge sets the trip point: tool 10 mm past the travel end.")
PART = dict(pn="SM-15", name="X limit target", material="S235 flat bar 40x3, vice-bent (bar stock, no sheet)", size=f"40x3 L=113, bent {W:.0f} / 30", qty=2,
            source="Fabricate", subassy="SA-2 Y gantry", kind="bar")
PART["stock"], PART["cuts"] = 'S235 flat bar 40x3', [(113, 1)]   # saw list (bom.py -> cut_list.csv): (length mm, pieces per part)
def make(): return SM.solid()

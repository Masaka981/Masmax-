"""SM-07 X motor U-bracket. 6 mm S235, 2 bends. Welded to the OUTER face of the right gantry side plate SM-01 (fillet welds
along both flange edges): the 86HS78 motor is carried by the gantry structure, not hung off the screw. The coupler BP-15 sits
inside the U (open at front and back for the set screws).
Local frame: motor face x 0..120 = world Y - (screw y - 60), y 0..120 = world Z - (screw z - 60), face z 0..6 = world X from
X_MOTOR_FACE - 6; flanges (top and bottom) reach back to the side plate (world X = X_PLATE_OUT)."""
import params as P, lib
S = 120.0; T = P.SM_T_HEAVY
D = P.X_MOTOR_BRACKET_D
bs = P.NEMA34["bolt_sq"] / 2
holes = [(S / 2, S / 2, P.NEMA34["pilot"] + 1.0)] + [(S / 2 + sx * bs, S / 2 + sy * bs, 5.5) for sx in (-1, 1) for sy in (-1, 1)]
SM = lib.SheetMetal("SM-07", "X motor U-bracket", S, S, t=T, flanges=[dict(edge=e, h=D, a=0, b=S, dir="down") for e in ("-y", "+y")],
                    holes=holes, qty=1, note="Weld to SM-01 (right) with the pilot bore concentric to the Ø30 screw hole (use a Ø16 mandrel). Motor: 4x M5x16 + nuts.")
PART = dict(pn="SM-07", name="X motor U-bracket", material="S235 mild steel, 6 mm", size=f"{S:.0f} x {S:.0f}, 2 bends, depth {D:.0f}", qty=1,
            source="Fabricate", subassy="SA-2 Y gantry", kind="sheet")
def make(): return SM.solid()

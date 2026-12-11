"""AC-18  Roller clevis from ALUMINIUM ANGLE (2 pieces), alternative to the steel clevis SM-18. No welding, no sheet.

Same envelope and mounting as SM-18: outer width 30, base 76 long, 2x M8 base bolts at y = ±27 on the centre line,
axle HW-12 (M10x40 button head, head at x = -15, washer + nut from x = +15) at z = 15, base outer face at z = 38,
legs 36 long (|y| <= 18) so the base-bolt heads can be reached from the ends, preload slots 10.5 wide, axle travel -2.0 / +1.2
(SM-18: ±2; the doubled base leaves 0.8 mm less room above the bearings).

  piece A: angle cut 76 long. Leg 'A-up' (x -15 .. -15+t) is the -x clevis leg; leg 'A-base' (z 38-t .. 38) is the full base.
  piece B: angle cut 76 long. Leg 'B-up' (x 15-t .. 15) is the +x clevis leg; leg 'B-base' lies INSIDE on top of A-base.
  The 2 base bolts clamp A-base + B-base to the carrier plate; the axle clamps A-up + B-up. Nothing else is needed.

Stock: Al 6063-T5/T6 equal angle 1.5" x 1.5" x 1/8" (38.1 x 38.1 x 3.18), or metric 40x40x3 (set T = 3.0).
Frame: rolling face z = 0, axle along x at z = 15, travel along y (as SM-18 in assembly.roller)."""
import os, sys, json
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import params as P, lib

T = 3.18                          # angle thickness (1/8"); 3.0 for metric 40x40x3
LEG = 38.1                        # angle leg size before trimming
H = P.RU["h"]                     # 38 base outer face
W = P.RU["w"]                     # 30 outer width (as SM-18)
L = 76.0                          # length along travel (as SM-18)
YL = P.RU["leg_L"] / 2            # 18: up-legs trimmed to |y| <= 18 (bolt-head access, as SM-18)
Z0 = 4.0                          # legs end 4 mm above the rolling face
AX = P.RU["ax"]                   # 15
SLOT = (10.5, -2.0, +1.2)         # axle slot width 10.5; axle travel -2.0 (toward the tube) .. +1.2 (toward the base: bearings 0.3 clear of the doubled base)
GAP = 0.5                         # B-base end clear of A's root fillet
SPACER = (W - 2 * T - 2 * P.BRG["B"] - 1.0) / 2   # 2.32 spacer washer each side (SM-18: 1.5); bearings at x = ±5 with 1 mm between them, as SM-18

def slot_x(x0, x1):
    """Axle slot through a leg lying in the YZ plane (x0..x1), long along z."""
    return cq.Workplane("YZ").slot2D(SLOT[0] + SLOT[2] - SLOT[1], SLOT[0], 90).extrude(x1 - x0).translate((x0, 0, AX + (SLOT[1] + SLOT[2]) / 2))

def piece_a():
    up = lib.box(-W / 2, -YL, Z0, -W / 2 + T, YL, H)
    base = lib.box(-W / 2, -L / 2, H - T, W / 2, L / 2, H)
    s = up.union(base).cut(slot_x(-W / 2 - 1, -W / 2 + T + 1))
    for y in (-P.RU["bolt_dy"], P.RU["bolt_dy"]): s = s.cut(lib.cyl_z(4.5, H - T - 1, H + 1, 0, y))
    return s

def piece_b():
    up = lib.box(W / 2 - T, -YL, Z0, W / 2, YL, H - T)
    base = lib.box(-W / 2 + T + GAP, -L / 2, H - 2 * T, W / 2, L / 2, H - T)
    s = up.union(base).cut(slot_x(W / 2 - T - 1, W / 2 + 1))
    for y in (-P.RU["bolt_dy"], P.RU["bolt_dy"]): s = s.cut(lib.cyl_z(4.5, H - 2 * T - 1, H, 0, y))
    return s

def clevis(): return piece_a().union(piece_b())

def cut_sheet():
    """Saw / file / drill data per piece, measured on the finished piece."""
    return dict(
        A=dict(stock=f"Al angle {LEG}x{LEG}x{T}", length=L, up_leg_trim_to=H - Z0, base_leg_trim_to=W,
               notch=f"remove the up-leg over {L / 2 - YL:.0f} mm at each end (keep the middle {2 * YL:.0f} mm)",
               slot=f"{SLOT[0]} wide x {SLOT[0] + SLOT[2] - SLOT[1]:.1f} long (along the leg), centre {H - AX - (SLOT[1] + SLOT[2]) / 2:.1f} from the base OUTER face, mid-length",
               holes=f"2x Ø9 in the base leg, on its centre line ({W / 2:.0f} from the heel outer face), at {L / 2 - P.RU['bolt_dy']:.0f} from each end"),
        B=dict(stock=f"Al angle {LEG}x{LEG}x{T}", length=L, up_leg_trim_to=H - T - Z0, base_leg_trim_to=W - T - GAP,
               notch=f"remove the up-leg over {L / 2 - YL:.0f} mm at each end", chamfer="1.5 mm x 45° on the free edge of the base leg (clears A's root fillet)",
               slot=f"{SLOT[0]} wide x {SLOT[0] + SLOT[2] - SLOT[1]:.1f} long, centre {H - T - AX - (SLOT[1] + SLOT[2]) / 2:.1f} from the base-leg OUTER face, mid-length",
               holes=f"2x Ø9 in the base leg, {W / 2:.0f} from the heel outer face, at {L / 2 - P.RU['bolt_dy']:.0f} from each end (drill A + B together)"))

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "step"), exist_ok=True)
    a, b = piece_a(), piece_b()
    cq.exporters.export(a, os.path.join(HERE, "step", "AC-18A_angle_piece.step"))
    cq.exporters.export(b, os.path.join(HERE, "step", "AC-18B_angle_piece.step"))
    asm = cq.Assembly(name="AC-18_roller_unit")
    asm.add(a, name="AC-18A", color=cq.Color(0.78, 0.80, 0.84)); asm.add(b, name="AC-18B", color=cq.Color(0.62, 0.66, 0.72))
    for k, dx in enumerate((-P.BRG["B"] / 2 - 0.5, P.BRG["B"] / 2 + 0.5)):
        asm.add(lib.ball_bearing_z().rotate((0, 0, 0), (0, 1, 0), 90).translate((dx, 0, AX)), name=f"brg{k}", color=cq.Color(0.2, 0.3, 0.7))
    asm.add(lib.hex_bolt_z(10.0, 40.0, grip=32.0, button=True).rotate((0, 0, 0), (0, 1, 0), 90).translate((-W / 2, 0, AX)), name="axle", color=cq.Color(0.7, 0.7, 0.7))
    asm.export(os.path.join(HERE, "step", "AC-18_roller_unit.step"))
    va, vb = a.val().Volume(), b.val().Volume()
    info = dict(T=T, W=W, L=L, H=H, spacer=SPACER, mass_g=(va + vb) / 1000 * 2.70, cut=cut_sheet())
    json.dump(info, open(os.path.join(HERE, "ac_info.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))

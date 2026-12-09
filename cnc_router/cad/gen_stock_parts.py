"""Writes one part file per stock / purchased component into parts/.  (Sheet-metal and printed
parts are hand-written files in parts/ and are not touched by this script.)  Re-run after adding a row."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
SA1, SA2, SA3, SA4, SA5 = "SA-1 Frame", "SA-2 Y gantry", "SA-3 X carriage", "SA-4 Z assembly", "SA-5 Spoilboard & vacuum table"
T = "S235 steel square tube 40x40x2"
rows = [
 # pn, name, material, size expr, qty, source, subassy, make expr, kind, length expr
 ("FR-01", "Side (Y) rail tube", T, 'f"40x40x2 L={P.SIDE_L:.0f}"', 2, "Fabricate", SA1, "lib.tube_x(P.SIDE_L)", "tube", "P.SIDE_L"),
 ("FR-02", "Cross member (spoilboard grid)", T, 'f"40x40x2 L={P.CROSS_L:.0f}"', "len(P.CROSS_Y)", "Fabricate", SA1, "lib.tube_x(P.CROSS_L)", "tube", "P.CROSS_L"),
 ("FR-03", "Bed stringer (on cross members)", T, 'f"40x40x2 L={P.STRINGER_L:.0f}"', "P.STRINGER_N", "Fabricate", SA1, "lib.tube_x(P.STRINGER_L)", "tube", "P.STRINGER_L"),
 ("FR-04", "Leg", T, 'f"40x40x2 L={P.LEG_L:.0f}"', "len(P.LEGS)", "Fabricate", SA1, "lib.tube_x(P.LEG_L)", "tube", "P.LEG_L"),
 ("FR-05", "Lower stretcher (Y), outer rows", T, 'f"40x40x2 L={P.STATIONS_Y[1]-P.STATIONS_Y[0]-P.TUBE:.0f}"', 8, "Fabricate", SA1, "lib.tube_x(P.STATIONS_Y[1]-P.STATIONS_Y[0]-P.TUBE)", "tube", "P.STATIONS_Y[1]-P.STATIONS_Y[0]-P.TUBE"),
 ("FR-06", "Lower stretcher (Y), centre row", T, 'f"40x40x2 L={P.CROSS_Y[1]-P.CROSS_Y[0]-P.TUBE:.0f}"', 8, "Fabricate", SA1, "lib.tube_x(P.CROSS_Y[1]-P.CROSS_Y[0]-P.TUBE)", "tube", "P.CROSS_Y[1]-P.CROSS_Y[0]-P.TUBE"),
 ("FR-07", "Lower tie (X), end stations", T, 'f"40x40x2 L={P.X_MID-P.YRAIL_X-P.TUBE:.0f}"', 4, "Fabricate", SA1, "lib.tube_x(P.X_MID-P.YRAIL_X-P.TUBE)", "tube", "P.X_MID-P.YRAIL_X-P.TUBE"),
 ("FR-08", "Diagonal brace, side planes", T, 'f"40x40x2 L={DIAG_SIDE:.0f} (cut to fit, ends mitred {ANG_SIDE:.0f}°)"', 4, "Fabricate", SA1, "lib.tube_x(DIAG_SIDE)", "tube", "DIAG_SIDE"),
 ("FR-09", "Diagonal brace, end planes", T, 'f"40x40x2 L={DIAG_END:.0f} (cut to fit, ends mitred {ANG_END:.0f}°)"', 4, "Fabricate", SA1, "lib.tube_x(DIAG_END)", "tube", "DIAG_END"),
 ("FR-10", "Gantry beam tube (twin beam)", T, 'f"40x40x2 L={P.BEAM_L:.0f}"', 2, "Fabricate", SA2, "lib.tube_x(P.BEAM_L)", "tube", "P.BEAM_L"),
 ("FR-11", "Gantry foot tube", T, 'f"40x40x2 L={P.FOOT_L:.0f}"', 2, "Fabricate", SA2, "lib.tube_x(P.FOOT_L)", "tube", "P.FOOT_L"),
 ("FR-12", "Gantry upright stub", T, 'f"40x40x2 L={P.STUB_L:.0f}"', 2, "Fabricate", SA2, "lib.tube_x(P.STUB_L)", "tube", "P.STUB_L"),
 ("FR-13", "Z column tube", T, 'f"40x40x2 L={P.ZCOL_L:.0f}"', 2, "Fabricate", SA3, "lib.tube_x(P.ZCOL_L)", "tube", "P.ZCOL_L"),
 ("FB-01", "Y rail seat, flat bar (drill & tap M8 @80)", "S235 flat bar 40x8", 'f"40x8 L={P.SIDE_L:.0f}"', 2, "Fabricate", SA1, "lib.flatbar_x(P.SIDE_L)", "flat", "P.SIDE_L"),
 ("FB-02", "X rail seat, flat bar (drill & tap M8 @80)", "S235 flat bar 40x8", 'f"40x8 L={P.BEAM_L:.0f}"', 2, "Fabricate", SA2, "lib.flatbar_x(P.BEAM_L)", "flat", "P.BEAM_L"),
 ("FB-03", "Z rail seat, flat bar (drill & tap M5 @60)", "S235 flat bar 40x8", 'f"40x8 L={P.ZCOL_L:.0f}"', 2, "Fabricate", SA3, "lib.flatbar_x(P.ZCOL_L)", "flat", "P.ZCOL_L"),
 ("FB-04", "Rack spacer, flat bar (tap M6 to suit rack)", "S235 flat bar 30x8", 'f"30x8 L={P.RACK_L:.0f}"', 2, "Fabricate", SA1, "lib.flatbar_x(P.RACK_L, w=30)", "flat", "P.RACK_L"),
 ("FB-05", "Z bearing seat bar for BK12/BF12 (tap 2x M5)", "S235 flat bar 40x8", '"40x8 L=70"', 2, "Fabricate", SA3, "lib.flatbar_x(70)", "flat", "70"),
 ("AL-01", "Spoilboard edge frame, long side (in routed rebate)", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.BED_Y-2*(P.AL_LEG-P.AL_T):.1f}"', 2, "Fabricate", SA5, "lib.angle_x(P.BED_Y-2*(P.AL_LEG-P.AL_T))", "angle", "P.BED_Y-2*(P.AL_LEG-P.AL_T)"),
 ("AL-02", "Spoilboard edge frame, short side (in routed rebate, 5 notches)", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.BED_X+2*P.AL_T:.0f}, notches 44x3 at stringers"', 2, "Fabricate", SA5, "lib.angle_notched(P.BED_X+2*P.AL_T, [P.BED_X+P.AL_T-x for x in P.STRINGER_X], 44.0, 3.0)", "angle", "P.BED_X+2*P.AL_T"),
 ("AL-03", "Rack chip cover", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.RACK_L:.0f}"', 2, "Fabricate", SA1, "lib.angle_x(P.RACK_L)", "angle", "P.RACK_L"),
 ("AL-04", "Y drag-chain tray (2 angles = channel)", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.TRAVEL_Y/2+200:.0f}"', 2, "Fabricate", SA1, "lib.angle_x(P.TRAVEL_Y/2+200)", "angle", "P.TRAVEL_Y/2+200"),
 ("AL-05", "X drag-chain tray on beam top", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.TRAVEL_X/2+100:.0f}"', 1, "Fabricate", SA2, "lib.angle_x(P.TRAVEL_X/2+100)", "angle", "P.TRAVEL_X/2+100"),
 ("BP-01", "Linear rail HGR35, Y axis", "Hardened steel", 'f"HGR35 L={P.YRAIL_L:.0f}"', 2, "Buy", SA1, "lib.rail_x(P.YRAIL_L, P.RAIL35)", "bought", None),
 ("BP-02", "Linear rail HGR35, X axis", "Hardened steel", 'f"HGR35 L={P.XRAIL_L:.0f}"', 2, "Buy", SA2, "lib.rail_x(P.XRAIL_L, P.RAIL35)", "bought", None),
 ("BP-03", "Carriage block HGW35CC (flanged)", "Steel", '"HGW35CC, ZA preload"', 8, "Buy", SA2, "lib.block(P.BLK35)", "bought", None),
 ("BP-04", "Linear rail HGR20, Z axis", "Hardened steel", 'f"HGR20 L={P.ZRAIL_L:.0f}"', 2, "Buy", SA3, "lib.rail_x(P.ZRAIL_L, P.RAIL20)", "bought", None),
 ("BP-05", "Carriage block HGW20CC (flanged)", "Steel", '"HGW20CC, ZA preload"', 4, "Buy", SA4, "lib.block(P.BLK20)", "bought", None),
 ("BP-06", "Stepper motor NEMA 32 (86 mm frame, 8.5 Nm, 6 A)", "-", '"86 mm frame, 14 mm shaft, 118 mm long"', 3, "Buy", SA2, "lib.nema(P.NEMA32)", "bought", None),
 ("BP-07", "Stepper motor NEMA 23 (57x76, 1.9 Nm)", "-", '"57 mm frame, 8 mm shaft"', 1, "Buy", SA4, "lib.nema(P.NEMA23)", "bought", None),
 ("BP-08", "Helical pinion m2 20T 20° split anti-backlash, bore 15 H7 + key 5", "C45 steel", 'f"PD {P.PINION_PD:.2f}, face 24"', 2, "Buy", SA2, "lib.pinion_z()", "bought", None),
 ("BP-09", "Helical rack m2 20° LH/RH to match pinion", "C45 steel", '"24x24 L=1000"', 6, "Buy", SA1, "lib.rack_y(P.RACK[\'seg_len\'])", "bought", None),
 ("BP-10", "Ball screw SFU1610 (ends machined for BK12/BF12)", "Steel", 'f"d16 lead10 L={P.X_SCREW_L:.0f}"', 1, "Buy", SA2, "lib.ballscrew_z(P.X_SCREW_L)", "bought", None),
 ("BP-11", "Ball screw SFU1605 (ends machined for BK12/BF12)", "Steel", 'f"d16 lead5 L={P.Z_SCREW_L:.0f}"', 1, "Buy", SA3, "lib.ballscrew_z(P.Z_SCREW_L)", "bought", None),
 ("BP-12", "Ball nut flanged (supplied with screw)", "Steel", '"SFU16 nut, flange 48"', 2, "Buy (with screw)", SA3, "lib.ballnut_z()", "bought", None),
 ("BP-13", "Fixed support BK12", "Steel/cast", '"BK12"', 2, "Buy", SA2, "lib.bearing_block(P.BK12, P.BK12[\'L\'])", "bought", None),
 ("BP-14", "Floating support BF12", "Steel/cast", '"BF12"', 2, "Buy", SA2, "lib.bearing_block(P.BF12, P.BF12[\'L\'])", "bought", None),
 ("BP-15", "Jaw/flex coupler 14-10 (X) / 8-10 (Z)", "Al", '"D25 L40"', 2, "Buy", SA2, "lib.coupler_z()", "bought", None),
 ("BP-16", "Spindle 1.5 kW air-cooled ER11, 65 mm, 24 000 rpm max + VFD", "-", '"D65 x 185, 2.2 kg"', 1, "Buy", SA4, "lib.spindle_z()", "bought", None),
 ("BP-17", "Spindle clamp 65 mm (cast Al)", "Al", '"65 mm bore, W100 H60"', 1, "Buy", SA4, "lib.clamp_z()", "bought", None),
 ("BP-18", "Levelling foot M12, swivel, D60", "Steel/nylon", '"M12 x 60"', "len(P.LEGS)", "Buy", SA1, "lib.cyl_z(30, -P.FOOT_Z+3, -P.FOOT_Z+15).union(lib.cyl_z(6, -P.FOOT_Z+15, 0))", "bought", None),
 ("BP-19", "Inductive sensor M12, NPN NC, Sn 4 mm (LJ12A3-4-Z/AX)", "-", '"M12 x 60, 3-wire, 10-30 V"', 8, "Buy", SA1, "lib.cyl_z(6, 0, 60)", "bought", None),
 ("BP-20", "Timing pulley HTD 5M 15T, 15 mm belt, bore 14 + key (Y motor)", "Al / steel", '"PD 23.87, flanged, 2 set screws"', 2, "Buy", SA2, "lib.pulley_z(P.YPUL_S)", "bought", None),
 ("BP-21", "Timing pulley HTD 5M 45T, 15 mm belt, bore 15 + key (Y pinion shaft)", "Al / steel", '"PD 71.62, flanged"', 2, "Buy", SA2, "lib.pulley_z(P.YPUL_L)", "bought", None),
 ("BP-22", "Timing belt HTD 340-5M-15 (68 teeth), glass-fibre cord", "Neoprene/glass", '"L 340, W 15"', 2, "Buy", SA2, "lib.belt_z(P.YPUL_L[\'pd\'], P.YPUL_S[\'pd\'], P.Y_BELT_C)", "bought", None),
 ("BP-23", "Flange bearing 2-bolt KFL002 / UCFL202, 15 mm, set-screw lock", "Zinc alloy / steel", '"A113 J90 W60 H25.5"', 4, "Buy", SA2, "lib.flange_bearing_z()", "bought", None),
 ("MD-01", "Vacuum plenum board, MDF 18, grooved zones", "MDF 18 mm", 'f"{P.BED_X:.0f} x {P.BED_Y:.0f} x 18 (3 pieces)"', 1, "Fabricate", SA5, "lib.box(0, 0, 0, P.BED_X, P.BED_Y, P.MDF_T)", "board", None),
 ("MD-02", "Spoilboard / bleeder board, MDF 18, edge rebate 2.6 x 36 for AL-01/02", "MDF 18 mm (low density bleeder or std)", 'f"{P.BED_X:.0f} x {P.BED_Y:.0f} x 18 (3 pieces)"', 1, "Fabricate", SA5, "lib.box(0, 0, 0, P.BED_X, P.BED_Y, P.MDF_T).cut(lib.box(-1, -1, P.MDF_T - P.AL_T - 0.1, P.BED_X + 1, P.BED_Y + 1, P.MDF_T + 1).cut(lib.box(P.AL_LEG - P.AL_T + 0.5, P.AL_LEG - P.AL_T + 0.5, -1, P.BED_X - P.AL_LEG + P.AL_T - 0.5, P.BED_Y - P.AL_LEG + P.AL_T - 0.5, P.MDF_T + 2)))", "board", None),
]
HEAD = '''"""{pn} {name}.  Generated by gen_stock_parts.py - edit the table there, not this file.
Local frame: {frame}"""
import math
import params as P
import lib
DIAG_SIDE = math.hypot(P.STATIONS_Y[1]-P.STATIONS_Y[0], P.SIDE_BOT-P.TUBE/2-P.STRETCHER_Z) - P.TUBE
ANG_SIDE = math.degrees(math.atan2(P.SIDE_BOT-P.TUBE/2-P.STRETCHER_Z, P.STATIONS_Y[1]-P.STATIONS_Y[0]))
DIAG_END = math.hypot(P.X_MID-P.YRAIL_X, P.SIDE_BOT-P.TUBE/2-P.STRETCHER_Z) - P.TUBE
ANG_END = math.degrees(math.atan2(P.SIDE_BOT-P.TUBE/2-P.STRETCHER_Z, P.X_MID-P.YRAIL_X))
PART = dict(pn="{pn}", name="{name}", material="{material}", size={size}, qty={qty}, source="{source}",
            subassy="{subassy}", kind="{kind}", length={length})

def make():
    return {make}
'''
FRAMES = {"tube": "member along +X from x=0 to L, centred on the X axis.", "flat": "bar along +X, width centred in Y, thickness +Z.",
          "angle": "angle along +X, heel on the X axis, legs in +Y and +Z.", "bought": "see lib.py docstring of the function used.",
          "board": "board from (0,0,0) to (BED_X, BED_Y, 18)."}
for pn, name, mat, size, qty, src, sa, mk, kind, length in rows:
    open(os.path.join(HERE, "parts", f"{pn}.py"), "w").write(HEAD.format(pn=pn, name=name, material=mat, size=size, qty=qty, source=src,
        subassy=sa, kind=kind, length=length, make=mk, frame=FRAMES[kind]))
print(len(rows), "stock/purchased part files written")

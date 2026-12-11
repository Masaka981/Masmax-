"""Writes one part file per stock / purchased component into parts/.  (Sheet-metal and printed
parts are hand-written files in parts/ and are not touched by this script.)  Re-run after adding a row."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
SA1, SA2, SA3, SA4, SA5 = "SA-1 Frame", "SA-2 Y gantry", "SA-3 X carriage", "SA-4 Z assembly", "SA-5 Spoilboard & vacuum table"
T = "S235 steel square tube 40x40x2"
R = "S235 rectangular hollow section 100x50x3"
rows = [
 # pn, name, material, size expr, qty, source, subassy, make expr, kind, length expr
 ("FR-01", "Side (Y) tube under the Y rail tube", T, 'f"40x40x2 L={P.SIDE_L:.0f}"', 2, "Fabricate", SA1, "lib.tube_x(P.SIDE_L)", "tube", "P.SIDE_L"),
 ("FR-02", "Cross member (spoilboard grid)", T, 'f"40x40x2 L={P.CROSS_L:.0f}"', "len(P.CROSS_Y)", "Fabricate", SA1, "lib.tube_x(P.CROSS_L)", "tube", "P.CROSS_L"),
 ("FR-03", "Bed stringer (on cross members)", T, 'f"40x40x2 L={P.STRINGER_L:.0f}"', "P.STRINGER_N", "Fabricate", SA1, "lib.tube_x(P.STRINGER_L)", "tube", "P.STRINGER_L"),
 ("FR-04", "Leg", T, 'f"40x40x2 L={P.LEG_L:.0f}"', "len(P.LEGS)", "Fabricate", SA1, "lib.tube_x(P.LEG_L)", "tube", "P.LEG_L"),
 ("FR-05", "Lower stretcher (Y), outer rows", T, 'f"40x40x2 L={P.STATIONS_Y[1]-P.STATIONS_Y[0]-P.TUBE:.0f}"', 8, "Fabricate", SA1, "lib.tube_x(P.STATIONS_Y[1]-P.STATIONS_Y[0]-P.TUBE)", "tube", "P.STATIONS_Y[1]-P.STATIONS_Y[0]-P.TUBE"),
 ("FR-06", "Lower stretcher (Y), centre row", T, 'f"40x40x2 L={P.CROSS_Y[1]-P.CROSS_Y[0]-P.TUBE:.0f}"', 8, "Fabricate", SA1, "lib.tube_x(P.CROSS_Y[1]-P.CROSS_Y[0]-P.TUBE)", "tube", "P.CROSS_Y[1]-P.CROSS_Y[0]-P.TUBE"),
 ("FR-07", "Lower tie (X), end stations", T, 'f"40x40x2 L={P.X_MID-P.LEG_ROWS_X[0]-P.TUBE:.0f}"', 4, "Fabricate", SA1, "lib.tube_x(P.X_MID-P.LEG_ROWS_X[0]-P.TUBE)", "tube", "P.X_MID-P.LEG_ROWS_X[0]-P.TUBE"),
 ("FR-08", "Diagonal brace, side planes", T, 'f"40x40x2 L={DIAG_SIDE:.0f} (cut to fit, ends mitred {ANG_SIDE:.0f}°)"', 4, "Fabricate", SA1, "lib.tube_x(DIAG_SIDE)", "tube", "DIAG_SIDE"),
 ("FR-09", "Diagonal brace, end planes", T, 'f"40x40x2 L={DIAG_END:.0f} (cut to fit, ends mitred {ANG_END:.0f}°)"', 4, "Fabricate", SA1, "lib.tube_x(DIAG_END)", "tube", "DIAG_END"),
 ("FR-14", "Y rail tube (running faces: top, inner, outer, outboard underside)", R, 'f"RHS 100x50x3 L={P.YRAIL_L:.0f}, lying flat"', 2, "Fabricate", SA1, "lib.rect_tube_x(P.YRAIL_L)", "rhs", "P.YRAIL_L"),
 ("FR-10", "Gantry beam tube (twin beam, 100 deep along Y)", R, 'f"RHS 100x50x3 L={P.BEAM_L:.0f}"', 2, "Fabricate", SA2, "lib.rect_tube_x(P.BEAM_L)", "rhs", "P.BEAM_L"),
 ("FR-13", "Z column tube (fixed; Z roller box runs on it)", R, 'f"RHS 100x50x3 L={P.ZT_L:.0f}"', 1, "Fabricate", SA3, "lib.rect_tube_x(P.ZT_L)", "rhs", "P.ZT_L"),
 ("AN-04", "Side-plate edge angle (bolted inside the sloped edges of SM-01, 3x M5 + sleeves)", "S235 angle 30x30x3", 'f"L30x30x3 L={P.AN04_L:.0f}"', 4, "Fabricate", SA2, "lib.angle_x(P.AN04_L, leg=P.CLIP['leg'], t=P.CLIP['t'])", "angle", "P.AN04_L"),
 ("AN-01", "Side-box corner angle under the top plate (to SM-01 / SM-08), 4x M6 per leg", "S235 angle 30x30x3", 'f"L30x30x3 L={2*P.GS_HALF-2*P.ACP_T:.0f}"', 4, "Fabricate", SA2, "lib.angle_x(2*P.GS_HALF-2*P.ACP_T, leg=P.CLIP['leg'], t=P.CLIP['t'])", "angle", "2*P.GS_HALF-2*P.ACP_T"),
 ("AN-05", "Beam-end clip (FR-10 to SM-01 + SM-23), 2x M8 through the tube + 2x M8 through the side plate", "S235 angle 60x60x6", '"L60x60x6 L=50"', 8, "Fabricate", SA2, "lib.angle_x(P.CLIP_Z['L'], leg=P.CLIP_Z['leg'], t=P.CLIP_Z['t'])", "angle", "P.CLIP_Z['L']"),
 ("FB-07", "Roller backing pad (far face of the ACP wall behind each roller unit)", "S235 flat bar 40x6", '"40x6 L=90, 2 holes 9 at +-27"', 36, "Fabricate", SA2, "lib.flatbar_x(P.PAD['L'], w=P.PAD['w'], t=P.PAD['t'])", "flat", "P.PAD['L']"),
 ("FB-03", "Z spine (welded to Z tube back, 4x M10 into SM-05)", "S235 flat bar 65x20", 'f"65x20 L={P.ZT_L:.0f}, 4 holes tapped M10x25"', 1, "Fabricate", SA3, "lib.flatbar_x(P.ZT_L, w=P.ZSPINE['w'], t=P.ZSPINE['d'])", "flat", "P.ZT_L"),
 ("AN-02", "X carriage corner angle (SM-20 to SM-05 / SM-19), 3x M6 per leg", "S235 angle 30x30x3", 'f"L30x30x3 L={2*P.XC_HALF_W:.0f}"', 4, "Fabricate", SA3, "lib.angle_x(2*P.XC_HALF_W, leg=P.CLIP['leg'], t=P.CLIP['t'])", "angle", "2*P.XC_HALF_W"),
 ("FB-08", "X ball-nut adapter (Rev C3): nut flange on 6x M5 tapped, 4x M6 through the ACP nut plate SM-06", "S235 flat bar 60x8", '"60x8 L=90, bore 28.5, 6x M5 on PCD 38, 4x 6.6"', 1, "Fabricate", SA3, "lib.flatbar_x(90, w=60, t=8).cut(lib.cyl_z(14.25, -1, 20).translate((45, 0, 0)))", "flat", "90"),
 ("AN-06", "X nut-plate angle (Rev C3: joins the ACP nut plate SM-06 to SM-05 / SM-19), 2x M6 + 2x M8", "S235 angle 30x30x3", 'f"L30x30x3 L={P.BEAM_HI_Z0-P.BEAM_LO_Z0-P.RT[\'h\']-8:.0f}"', 2, "Fabricate", SA3, "lib.angle_x(P.BEAM_HI_Z0-P.BEAM_LO_Z0-P.RT['h']-8, leg=P.CLIP['leg'], t=P.CLIP['t'])", "angle", "P.BEAM_HI_Z0-P.BEAM_LO_Z0-P.RT['h']-8"),
 ("HW-19", "X motor plate standoff (Rev C3): steel tube 12x1.5 spacer + M8 threaded rod + 2 nuts + washers; M8 nut welded on the SM-23 bar", "Steel", 'f"tube 12x1.5 L={P.X_MOTOR_FACE-P.XMP[\'t\']-P.X_PLATE_OUT:.0f}, rod M8 L={P.X_MOTOR_FACE-P.X_PLATE_OUT+20:.0f}"', 4, "Fabricate", SA2, "lib.cyl_z(6, 0, P.X_MOTOR_FACE-P.XMP['t']-P.X_PLATE_OUT).cut(lib.cyl_z(4.5, -1, 200))", "flat", "P.X_MOTOR_FACE-P.XMP['t']-P.X_PLATE_OUT"),
 ("AN-03", "Z box corner angle (SM-21 to SM-09 / SM-24), 3x M6 per leg", "S235 angle 25x25x3", 'f"L25x25x3 L={P.ZB_H:.0f}"', 4, "Fabricate", SA4, "lib.angle_x(P.ZB_H, leg=P.ZB_CLIP, t=P.CLIP['t'])", "angle", "P.ZB_H"),
 ("FB-04", "Rack hanger bar (welded under the side tube, tap M6 to suit rack)", "S235 flat bar 60x8", 'f"60x8 L={P.RACK_L:.0f}"', 2, "Fabricate", SA1, "lib.flatbar_x(P.RACK_L, w=60)", "flat", "P.RACK_L"),
 ("FB-05", "Z roller packer (under the front Z roller units)", "S235 flat bar 40x10", '"40x10 L=70, 2 holes 9"', 4, "Fabricate", SA4, "lib.flatbar_x(70, w=40, t=10)", "flat", "70"),
 ("FB-06", "X screw support riser (welded on the lower beam tube, tap 4x M6)", "S235 flat bar 60x25", f'"60x25 L={36:.0f}"', 2, "Fabricate", SA2, "lib.flatbar_x(P.XRISER['L'], w=P.XRISER['w'], t=P.XRISER['t'])", "flat", "P.XRISER['L']"),
 ("AL-01", "Spoilboard edge frame, long side (in routed rebate)", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.BED_Y-2*(P.AL_LEG-P.AL_T):.1f}"', 2, "Fabricate", SA5, "lib.angle_x(P.BED_Y-2*(P.AL_LEG-P.AL_T))", "angle", "P.BED_Y-2*(P.AL_LEG-P.AL_T)"),
 ("AL-02", "Spoilboard edge frame, short side (in routed rebate, 5 notches)", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.BED_X+2*P.AL_T:.0f}, notches 44x3 at stringers"', 2, "Fabricate", SA5, "lib.angle_notched(P.BED_X+2*P.AL_T, [P.BED_X+P.AL_T-x for x in P.STRINGER_X], 44.0, 3.0)", "angle", "P.BED_X+2*P.AL_T"),
 ("AL-04", "Y drag-chain tray (2 angles = channel)", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.TRAVEL_Y/2+200:.0f}"', 2, "Fabricate", SA1, "lib.angle_x(P.TRAVEL_Y/2+200)", "angle", "P.TRAVEL_Y/2+200"),
 ("AL-05", "X drag-chain tray on the side-plate tops (2 angles = channel)", "Al 6063 angle 38.1x38.1x2.5", 'f"1.5x1.5x0.1in L={P.BEAM_L+2*P.GS_T:.0f}"', 2, "Fabricate", SA2, "lib.angle_x(P.BEAM_L+2*P.GS_T)", "angle", "P.BEAM_L+2*P.GS_T"),
 ("BP-06", "Stepper motor 86HS78-4204A14-B35 (86 mm frame, 78 mm body, 4.2 A, ~4.5 Nm), customer supplied", "-", '"86 sq, bolt sq 69.6, pilot 73, shaft 14 keyed x 35"', 3, "Buy (supplied)", SA2, "lib.nema(P.NEMA34)", "bought", None),
 ("BP-07", "Stepper motor NEMA 23 (57x76, 1.9 Nm)", "-", '"57 mm frame, 8 mm shaft"', 1, "Buy", SA4, "lib.nema(P.NEMA23)", "bought", None),
 ("BP-08", "Helical pinion m2 20T 20° split anti-backlash, bore 20 H7 + key 6 (on the gearbox shaft)", "C45 steel", 'f"PD {P.PINION_PD:.2f}, face 24"', 2, "Buy", SA2, "lib.pinion_z()", "bought", None),
 ("BP-09", "Helical rack m2 20° LH/RH to match pinion", "C45 steel", '"24x24 L=1000"', 6, "Buy", SA1, "lib.rack_y(P.RACK[\'seg_len\'])", "bought", None),
 ("BP-10", "Ball screw SFU1610 (ends machined for BK12/BF12)", "Steel", 'f"d16 lead10 L={P.X_SCREW_L:.0f}"', 1, "Buy", SA2, "lib.ballscrew_z(P.X_SCREW_L)", "bought", None),
 ("BP-11", "Ball screw SFU1605 (ends machined for BK12/BF12)", "Steel", 'f"d16 lead5 L={P.Z_SCREW_L:.0f}"', 1, "Buy", SA3, "lib.ballscrew_z(P.Z_SCREW_L)", "bought", None),
 ("BP-12", "Ball nut flanged (supplied with screw)", "Steel", '"SFU16 nut, flange 48, flat 40"', 2, "Buy (with screw)", SA3, "lib.ballnut_z()", "bought", None),
 ("BP-13", "Fixed support BK12", "Steel/cast", '"BK12"', 2, "Buy", SA2, "lib.bearing_block(P.BK12, P.BK12[\'L\'])", "bought", None),
 ("BP-14", "Floating support BF12", "Steel/cast", '"BF12"', 2, "Buy", SA2, "lib.bearing_block(P.BF12, P.BF12[\'L\'])", "bought", None),
 ("BP-15", "Jaw/flex coupler 14-10 (X) / 8-10 (Z)", "Al", '"D30 L40"', 2, "Buy", SA2, "lib.coupler_z(30.0)", "bought", None),
 ("BP-16", "Spindle 1.5 kW air-cooled ER11, 65 mm, 24 000 rpm max + VFD", "-", '"D65 x 185, 2.2 kg"', 1, "Buy", SA4, "lib.spindle_z()", "bought", None),
 ("BP-17", "Spindle clamp 65 mm (cast Al)", "Al", '"65 mm bore, W100 H60"', 1, "Buy", SA4, "lib.clamp_z()", "bought", None),
 ("BP-18", "Levelling foot M12, swivel, D60", "Steel/nylon", '"M12 x 60"', "len(P.LEGS)", "Buy", SA1, "lib.cyl_z(30, -(P.FOOT_Z-P.FOOT_T), -(P.FOOT_Z-P.FOOT_T)+12).union(lib.cyl_z(6, -(P.FOOT_Z-P.FOOT_T)+12, 0))", "bought", None),
 ("BP-19", "Inductive sensor M12, NPN NC, Sn 4 mm (LJ12A3-4-Z/AX)", "-", '"M12 x 60, 3-wire, 10-30 V"', 7, "Buy", SA1, "lib.cyl_z(6, 0, 60)", "bought", None),
 ("BP-25", "Planetary gearbox 4:1, 80 mm inline (PLE80 class), input for 86 mm motor Ø14 keyed, output Ø20x40 key 6, backlash ≤ 8 arcmin", "Steel / Al housing", '"Ø80 x 70 + adapter 86 sq x 35, 4x M6 on PCD 70, spigot Ø52"', 2, "Buy", SA2, "lib.gearbox_z()", "bought", None),
 ("BP-24", "Deep-groove ball bearing 6200-2RS (roller units, 2 per unit)", "Bearing steel, rubber seals", '"d10 D30 B9, C 5.07 kN, C0 2.36 kN"', "2 * P.RU_N", "Buy", SA2, "lib.ball_bearing_z()", "bought", None),
 ("HW-12", "Roller axle: button-head screw ISO 7380 M10x40 10.9 + nyloc + washer + 2 spacer washers 10x16x1.5", "Steel 10.9, zinc", '"M10x40 button head"', "P.RU_N", "Buy", SA2, "lib.hex_bolt_z(10.0, 40.0, grip=32.0, button=True)", "bought", None),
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
DIAG_END = math.hypot(P.X_MID-P.LEG_ROWS_X[0], P.SIDE_BOT-P.TUBE/2-P.STRETCHER_Z) - P.TUBE
ANG_END = math.degrees(math.atan2(P.SIDE_BOT-P.TUBE/2-P.STRETCHER_Z, P.X_MID-P.LEG_ROWS_X[0]))
STIFF_L = math.hypot(P.GS_HALF-P.GS_TOP_HALF, P.GS_PLATE_TOP-P.GS_KNEE_Z)
PART = dict(pn="{pn}", name="{name}", material="{material}", size={size}, qty={qty}, source="{source}",
            subassy="{subassy}", kind="{kind}", length={length})
if PART["kind"] == "rhs": PART["kind"] = "tube"

def make():
    return {make}
'''
FRAMES = {"tube": "member along +X from x=0 to L, centred on the X axis.", "flat": "bar along +X, width centred in Y, thickness +Z.",
          "angle": "angle along +X, heel on the X axis, legs in +Y and +Z.", "bought": "see lib.py docstring of the function used.",
          "board": "board from (0,0,0) to (BED_X, BED_Y, 18).", "rhs": "RHS along +X from x=0 to L, centred, 100 wide along Y, 50 high along Z."}
for pn, name, mat, size, qty, src, sa, mk, kind, length in rows:
    open(os.path.join(HERE, "parts", f"{pn}.py"), "w").write(HEAD.format(pn=pn, name=name, material=mat, size=size, qty=qty, source=src,
        subassy=sa, kind=kind, length=length, make=mk, frame=FRAMES[kind]))
print(len(rows), "stock/purchased part files written")

"""
Single source of truth for every key dimension of the 4x8 CNC router  (REV B).
Units: mm, N, kg, s.  Change a value here and re-run the build; parts, assembly, STEP, DXF, STL,
drawings and calculations all regenerate.

Rev B (customer request): DIY roller linear guides (RHS 100x50x3 "4x2" tube + 6200-2RS bearing roller
units) replace the profile rails on X, Y and Z; gantry sides, X carriage and Z carriage are 6 mm laser-cut
sheet-metal boxes; the X motor is bolted to a U-bracket welded to the gantry side plate (no hanging
motor); all three big motors are the supplied 86HS78-4204A14-B35 (86 mm frame, 78 mm body, 14 mm keyed shaft).

Machine axes (fixed decision): X = across the machine (short, carriage on gantry),
Y = along the machine (long, gantry), Z = vertical.
Origin: floor level (Z=0), at the front-left corner of the cutting bed (X=0, Y=0).
Left-side parts are defined here; right-side parts are mirrored about X = BED_X/2.
"""
import math

# ---------------------------------------------------------------- fixed decisions
TUBE = 40.0              # square steel tube 40 x 40 x 2 for the base frame members
TUBE_T = 2.0
BED_X = 1450.0           # cutting bed (spoilboard) size
BED_Y = 2700.0
TRAVEL_X = 1450.0        # tool-centre travel (fixed decision)
TRAVEL_Y = 2700.0
TRAVEL_Z = 150.0
SHEET = (1220.0, 2440.0, 18.0)
FOOTPRINT_TARGET = (1600.0, 2850.0)

# ---------------------------------------------------------------- stock sizes
FB_W, FB_T = 40.0, 8.0        # steel flat bar 40 x 8
AL_LEG, AL_T = 38.1, 2.5      # aluminium equal angle 1.5" x 1.5" x 0.1"
SM_T = 3.0                    # sheet metal, light structural parts (mild steel S235)
SM_T_LIGHT = 2.0              # sheet metal, light brackets
SM_T_HEAVY = 6.0              # Rev B: gantry side boxes, carriage boxes, Y drive plates (laser cut, 6 mm)
SM_T_CLEVIS = 4.0             # Rev B: roller-unit clevis
SM_R = 3.0                    # inside bend radius = t (used for t = 3; heavier sheet uses R = t, see lib.SheetMetal)
SM_K = 0.38                   # K-factor, air bending mild steel R/t = 1 (calibrate with a test bend)
MDF_T = 18.0
RT = dict(b=100.0, h=50.0, t=3.0, r_out=6.0)   # rectangular hollow section 100 x 50 x 3 ("4 x 2 inch") - all three linear guides

# ---------------------------------------------------------------- Rev B linear guide: roller unit
# One roller unit = SM-18 clevis (4 mm, U) + 2x BP-24 deep-groove ball bearing 6200-2RS side by side + HW-12 M10 axle bolt.
# Local frame of a unit: rolling face of the tube at z = 0, unit in +z, bearing axis along x at z = RU.ax, travel along y.
BRG = dict(name="6200-2RS", d=10.0, D=30.0, B=9.0, C=5.07e3, C0=2.36e3, n_lim=19000)   # SKF/NSK catalogue values (C, C0 in N)
RU = dict(h=38.0, ax=15.0, w=30.0, L=70.0, gap=22.0, leg_L=36.0, bolt_dy=27.0, slot=4.0)
#   h      : rolling face -> clevis base outer face (= carrier plate face).  ax: bearing axis above the rolling face (= D/2)
#   w      : clevis outer width across the legs (x); L: base length along travel (y); gap: inside width between legs
RU_N = 48                     # roller units: Y 2 x 10, X 16, Z 12 (assembly.py asserts this count)
#   leg_L  : leg length along travel; bolt_dy: base bolt holes (2x M8) at y = +-bolt_dy; slot: axle slot length (preload adjust)

# ---------------------------------------------------------------- drives
PINION = dict(z=20, mn=2.0, helix_deg=20.0, face=24.0, bore=15.0)   # bore 15 H7 + key (own shaft, MC-01)
PINION_PD = PINION["mn"] * PINION["z"] / math.cos(math.radians(PINION["helix_deg"]))  # 42.57
RACK = dict(W=24.0, H=24.0, pitch_from_back=22.0, seg_len=1000.0, n_seg=3)
X_SCREW = dict(d=16.0, lead=10.0, d_root=12.9, name="SFU1610")
Z_SCREW = dict(d=16.0, lead=5.0, d_root=13.2, name="SFU1605")
BK12 = dict(L=25.0, W=60.0, H=43.0, h=25.0, P=46.0)   # fixed support, mounts on face parallel to screw
BF12 = dict(L=20.0, W=60.0, H=43.0, h=25.0, P=46.0)   # floating support
NUT16 = dict(D=28.0, flange=48.0, L=42.0, L_flange=10.0, bolt_pcd=38.0, flat=40.0)
# Customer-supplied motor (label photographed): 86HS78-4204A14-B35-09 (HLTNC).  86 mm frame ("NEMA 34"), 78 mm body,
# 4.2 A/phase, 4 leads (A+ red, A- green, B+ yellow, B- blue), 14 mm shaft with 5 mm key ("A14"), 35 mm shaft ("B35").
# Holding torque is NOT on the label: 4.5 Nm is the usual value for an 86x78 4.2 A motor - CONFIRM with the seller / test.
NEMA34 = dict(sq=86.0, L=78.0, bolt_sq=69.6, pilot=73.0, pilot_h=2.0, shaft=14.0, shaft_L=35.0, key=5.0, hole=5.5,
              T_hold=4.5, I=4.2, model="86HS78-4204A14-B35-09")
NEMA23 = dict(sq=57.0, L=76.0, bolt_sq=47.14, pilot=38.1, pilot_h=1.6, shaft=8.0, shaft_L=21.0, hole=5.2)
SPINDLE = dict(D=65.0, L=185.0, nose_L=30.0, stickout=25.0, mass=2.2)  # 1.5 kW ER11 air-cooled
CLAMP = dict(H=60.0, W=100.0, depth=45.0)   # bought cast clamp for 65 mm spindle

# ---------------------------------------------------------------- vertical stack (Z datums)
FOOT_Z = 33.0                           # top of leveling foot + 3 mm foot plate
SIDE_TOP = 780.0                        # top of side (Y) tubes and cross members
SIDE_BOT = SIDE_TOP - TUBE              # 740
STRINGER_TOP = SIDE_TOP + TUBE          # bed stringers sit on top of cross members
BED_TOP = STRINGER_TOP + 2 * MDF_T      # plenum board + spoilboard = 856
LEG_L = SIDE_BOT - FOOT_Z
STRETCHER_Z = 150.0                     # centre height of lower stretchers
YRAIL_BOT = SIDE_TOP                    # Y rail tube (RHS 100x50, lying flat) welded on top of the side tube
YRAIL_TOP = YRAIL_BOT + RT["h"]         # 830

# ---------------------------------------------------------------- plan layout (X datums, left side)
YRAIL_X = -100.0                        # Y rail tube centreline
RAIL_IN = YRAIL_X + RT["b"] / 2         # -50 inner running face
RAIL_OUT = YRAIL_X - RT["b"] / 2        # -150 outer running face
SIDE_X = -90.0                          # side tube (40x40) centreline, under the rail tube, offset inboard
SIDE_IN = SIDE_X + TUBE / 2             # -70
SIDE_OUT = SIDE_X - TUBE / 2            # -115 (35 mm of rail-tube overhang outboard for the anti-lift rollers)
X_MID = BED_X / 2
YRAIL_SPAN = 2 * (X_MID - YRAIL_X)      # rail centre spacing across the machine (racking lever)
CROSS_L = 2 * (X_MID - SIDE_IN)         # cross member, between side-tube inner faces
LEG_ROWS_X = (SIDE_IN + TUBE / 2, X_MID, BED_X - SIDE_IN - TUBE / 2)   # outer legs just inboard of the side tube (-55)
STRINGER_N = 5
RACK_BACK_X = SIDE_OUT                  # rack bolted to the outer face of the hanger bar FB-04 (60x8, under the side tube)
RACK_Z0 = 700.0                         # rack bottom
HANGER = dict(w=60.0, t=8.0, z0=680.0)  # FB-04 hanger bar: z 680..740, x SIDE_OUT..SIDE_OUT+8
PINION_X = RACK_BACK_X - RACK["pitch_from_back"] - PINION_PD / 2     # -158.3

# ---------------------------------------------------------------- gantry side box (left side, x datums)
GS_T = SM_T_HEAVY
GS_OUT_IN = RAIL_OUT - RU["h"]          # -188 outer side plate SM-01, inner face
GS_OUT_OUT = GS_OUT_IN - GS_T           # -194
GS_IN_OUT = RAIL_IN + RU["h"]           # -12 inner plate SM-08 (face toward the rail)
GS_IN_IN = GS_IN_OUT + GS_T             # -6
GS_TOP_Z = YRAIL_TOP + RU["h"]          # 868 underside of top plate SM-04
GS_STRIP_Z = YRAIL_BOT - RU["h"]        # 742 top of anti-lift strip SM-17
GS_INNER_Z0 = 785.0                     # bottom of the inner plate (cross members end at 780)
GS_END_Z0 = YRAIL_TOP + 6.0             # end plates SM-12 sit 6 mm above the rail tube
GS_HALF = 210.0                         # half length of the side box along Y (foot length 420)
GS_TOP_HALF = 75.0                      # half width of the side plate at its top (z GS_PLATE_TOP)
GS_KNEE_Z = 880.0                       # side plate: vertical edges up to here, then tapered to the top
GS_PLATE_TOP = 1300.0
GS_WEB_X = -140.0                       # SM-14 web (x -140..-134) closes the box between top plate and lower beam tube
GS_WEB_HALF = 150.0
RU_STATION_Y = 120.0                    # Y roller stations at foot centre +- 120
GS_TOP_RU_X = (RAIL_OUT + 18.0, RAIL_IN - 18.0)     # top rollers near the tube corners (-132, -68)
GS_ANTI_RU_X = RAIL_OUT + RU["w"] / 2               # -135 anti-lift rollers under the outboard overhang (axle head 4.5 mm off the side tube)
GS_SIDE_RU_Z = YRAIL_BOT + RT["h"] / 2               # 805
GS_STRIP_X1 = SIDE_OUT - 2.0                         # -112

# ---------------------------------------------------------------- gantry beam (twin RHS 100x50, 100 deep along Y)
BEAM_LO_Z0 = 950.0
BEAM_PITCH = 200.0
BEAM_HI_Z0 = BEAM_LO_Z0 + BEAM_PITCH    # 1150
BEAM_TOP = BEAM_HI_Z0 + RT["h"]         # 1200
BEAM_X0 = GS_OUT_IN                     # beam tubes welded between the side plates' inner faces
BEAM_L = BED_X - 2 * BEAM_X0            # 1826
FOOT_C_FROM_BF = RT["b"] / 2            # side-box (foot) centre = beam centre line (symmetric side plates)

# ---------------------------------------------------------------- X carriage (box of 6 mm plates around the beam, y rel. beam front face)
XC_HALF_W = 110.0
XC_FRONT_Y = (-RU["h"] - GS_T, -RU["h"])            # SM-05 front plate y range rel. beam front
XC_REAR_Y = (RT["b"] + RU["h"], RT["b"] + RU["h"] + GS_T)   # SM-19 rear plate
XC_BOT_Z = (BEAM_LO_Z0 - RU["h"] - GS_T, BEAM_LO_Z0 - RU["h"])   # SM-20 bottom (906..912)
XC_TOP_Z = (BEAM_TOP + RU["h"], BEAM_TOP + RU["h"] + GS_T)       # SM-20 top (1238..1244)
XC_FRONT_Z1 = 1400.0                    # front plate top (carries the Z spine and the Z home sensor)
XC_RU_DX = 65.0                         # X roller stations at carriage centre +- 65 (unit bases stay inside the 220 plates)
XC_RU_Y = (18.0, RT["b"] - 18.0)        # top/bottom rollers near the tube corners
X_SCREW_Z = 1050.0
X_SCREW_YB = RT["b"] / 2                # screw on the beam centre line
XRISER = dict(w=60.0, t=25.0, L=36.0)   # FB-06 riser under BK12/BF12 on the lower tube top
X_NUT_DX = 40.0                         # X nut plate SM-06 at tool x + 40
OVERTRAVEL = 20.0
XBF_X0 = -173.0                         # BF riser x range start (BF block -165..-145)
XBF_XC = -155.0
XBK_X0 = BED_X - BEAM_X0 - 28.0         # 1610 BK block x start (BK 1610..1635, plate inner face 1638)
X_PLATE_OUT = BED_X - GS_OUT_OUT        # 1644 right side plate outer face
X_MOTOR_FACE = 1705.0                   # motor flange face (on SM-07 U-bracket)
X_SCREW_X0 = XBF_XC - BF12["L"] / 2 - 10.0
X_SCREW_X1 = X_MOTOR_FACE - NEMA34["shaft_L"]       # screw end meets motor shaft tip inside the coupler
X_SCREW_L = X_SCREW_X1 - X_SCREW_X0
X_SCREW_UNSUP = (XBK_X0 + BK12["L"] / 2) - XBF_XC
X_COUPLER_X0 = X_SCREW_X1 - 20.0
X_MOTOR_BRACKET_D = X_MOTOR_FACE - X_PLATE_OUT      # 61

# ---------------------------------------------------------------- Z axis (fixed RHS 100x50 column, moving roller box)
# y datum Yc = X-carriage front-plate front face = beam front face - 44
ZSPINE = dict(w=20.0, d=50.0)           # FB-03 flat bar 50 x 20 welded to the Z tube back, bolted to SM-05
ZT_BACK = -ZSPINE["d"]                  # Z tube back face, rel. Yc
ZT_FRONT = ZT_BACK - RT["h"]            # -100
ZPACK = 10.0                            # FB-05 packers under the front rollers (room for the nut flange)
ZB_FRONT = (ZT_FRONT - RU["h"] - ZPACK - GS_T, ZT_FRONT - RU["h"] - ZPACK)   # SM-09 front plate (-154..-148)
ZB_REAR = (ZT_BACK + RU["h"], ZT_BACK + RU["h"] + GS_T)                     # rear flanges of SM-21 (-12..-6)
ZB_SIDE = RT["b"] / 2 + RU["h"]         # 88 side plate inner face (x, rel. tool)
ZB_H = 280.0
ZB_RU_Z = (60.0, ZB_H - 60.0)           # roller stations, symmetric (side plates are flipped L/R); clamp bolts below the lower one
ZB_RU_X = 35.0                          # front/back rollers at x +-35
ZB_NUT_Z = ZB_H / 2                     # nut bracket (SM-11) underside, rel. box bottom
Z_SCREW_YC = ZT_FRONT - BK12["h"]       # -125
SPINDLE_Y_FROM_YC = ZB_FRONT[0] - 10.0 - SPINDLE["D"] / 2   # clamp: 10 mm web + bore radius
BEAM_FRONT_FROM_TOOL = -SPINDLE_Y_FROM_YC - XC_FRONT_Y[0]  # 240.5: beam front face is this far behind (+Y) the tool
FOOT_C_FROM_TOOL = BEAM_FRONT_FROM_TOOL + FOOT_C_FROM_BF

Z_TIP_MIN = BED_TOP - 3.0                                  # cut 3 mm into spoilboard (through-cut allowance)
Z_TIP_MAX = Z_TIP_MIN + TRAVEL_Z
SPINDLE_BOT_FROM_TIP = SPINDLE["nose_L"] + SPINDLE["stickout"]
CLAMP_UP = 20.0                                            # clamp bottom above spindle body bottom = Z box bottom
ZB_Z0_MIN = Z_TIP_MIN + SPINDLE_BOT_FROM_TIP + CLAMP_UP    # 928
ZB_Z1_MAX = ZB_Z0_MIN + TRAVEL_Z + ZB_H                    # 1318
ZBF_Z0 = ZB_Z0_MIN - 8.0 - BF12["L"]                       # 900
ZT_Z0 = ZBF_Z0 - 5.0                                       # 895
ZBK_Z0 = ZB_Z1_MAX + 7.0                                   # 1325
ZBK_Z1 = ZBK_Z0 + BK12["L"]
ZT_Z1 = ZBK_Z1 + 45.0                                      # tube top = Z motor shelf (SM-10) underside (coupler room)
ZT_L = ZT_Z1 - ZT_Z0
Z_SCREW_Z0 = ZBF_Z0 - 10.0
Z_SCREW_Z1 = ZBK_Z1 + 22.0
Z_SCREW_L = Z_SCREW_Z1 - Z_SCREW_Z0
Z_SCREW_UNSUP = (ZBK_Z0 + BK12["L"] / 2) - (ZBF_Z0 + BF12["L"] / 2)
ZMOTOR_SHELF_Z = ZT_Z1
ZMOTOR_SHELF_T = SM_T_HEAVY

# ---------------------------------------------------------------- Y drive (4:1 HTD 5M reduction, own pinion shaft)
Y_RATIO = 4.0
HTD_P = 5.0
YPUL_S = dict(z=15, pd=15 * HTD_P / math.pi, w=21.0, bore=14.0)    # PD 23.87 on the motor (14 mm keyed shaft)
YPUL_L = dict(z=60, pd=60 * HTD_P / math.pi, w=21.0, bore=15.0)    # PD 95.49 on the pinion shaft
Y_BELT_L = 425.0                                                   # 425-5M-15 (85 teeth), stock length
def _centre(L, D, d):
    b = L / 2 - math.pi * (D + d) / 4
    return (b + math.sqrt(b * b - (D - d) ** 2 / 2)) / 2
Y_BELT_C = _centre(Y_BELT_L, YPUL_L["pd"], YPUL_S["pd"])          # ≈ 113.1 mm nominal, +-5 slot for tension
FL15 = dict(A=113.0, J=90.0, W=60.0, T=11.5, H=25.5, boss=38.0, bolt=11.5)  # 2-bolt flange bearing KFL002 / UCFL202 (15 mm)
Y_SHELF_Z = 690.0            # underside of SM-02 shelf (bearing 1 under it), shelf 6 mm
Y_LOWER_Z = 620.0            # underside of SM-16 lower plate (bearing 2 and motor flange under it)
Y_PLATE_T = SM_T_HEAVY
Y_SPACER_L = Y_SHELF_Z - (Y_LOWER_Z + Y_PLATE_T)                  # 64
Y_BRG2_ANG = 0.0             # bearing-2 bolt line along Y (425 belt gives 13 mm to the motor flange)
Y_PUL_Z0 = Y_LOWER_Z + Y_PLATE_T + 8.0                            # bottom of both pulleys (634)
Y_PINION_Z0 = RACK_Z0                                              # pinion on top of the shaft, level with the rack
Y_SHELF_X = (GS_OUT_OUT - Y_PLATE_T, SIDE_OUT - 3.0)              # shelf: leg on the side plate outer face .. 3 mm short of the hanger
Y_LOWER_X = (-205.0, -103.0)
Y_PLATE_Y = (-70.0, Y_BELT_C + 70.0)                               # both plates, rel. pinion axis
Y_SPACERS = [(x, y) for y in (-60.0, Y_BELT_C + 55.0) for x in (-190.0, -126.0)]   # world x (left), y rel. pinion
Y_LEG_TOP = 790.0            # top of the SM-02 leg (bolted to SM-01 with 2x M10 at z 763), clear of the outer roller nuts
Y_LEG_BOLT_Z = 763.0
YCHAIN_TRAY_Z = 500.0        # Y drag-chain tray (AL-04), below the Y motor (motor bottom = Y_LOWER_Z - 78 = 542)

# ---------------------------------------------------------------- lengths derived from travel (Y)
FOOT_C_MIN = FOOT_C_FROM_TOOL
FOOT_C_MAX = FOOT_C_FROM_TOOL + TRAVEL_Y
YLIM_POST = dict(W=40.0, D=30.0, bump=15.0, sensor_dx=10.0)       # PP-04 post + PP-08 bumper on the rail tube top
YLIM_SENSOR_Z = GS_END_Z0 + 16.0                                   # sensor axis at end-plate centre height (852)
YLIM_FRONT_FACE = FOOT_C_MIN - GS_HALF - 0.8 * OVERTRAVEL           # bumper face, front
YLIM_REAR_FACE = FOOT_C_MAX + GS_HALF + 0.8 * OVERTRAVEL
FRAME_Y0 = min(-TUBE, YLIM_FRONT_FACE - YLIM_POST["bump"] - YLIM_POST["D"] - 5)
FRAME_Y1 = max(BED_Y + TUBE, YLIM_REAR_FACE + YLIM_POST["bump"] + YLIM_POST["D"] + 5)
SIDE_L = FRAME_Y1 - FRAME_Y0
YRAIL_L = SIDE_L                                                   # rail tube welded full length on the side tube
N_STATIONS = 5                                            # leg stations along Y
STATIONS_Y = [FRAME_Y0 + TUBE / 2 + i * (SIDE_L - TUBE) / (N_STATIONS - 1) for i in range(N_STATIONS)]
CROSS_Y = sorted(set(STATIONS_Y + [(a + b) / 2 for a, b in zip(STATIONS_Y, STATIONS_Y[1:])]))
STRINGER_Y0 = FRAME_Y0
STRINGER_Y1 = min(c for c in CROSS_Y if c + TUBE / 2 >= BED_Y) + TUBE / 2
STRINGER_L = STRINGER_Y1 - STRINGER_Y0
STRINGER_X = [TUBE / 2 + i * (BED_X - TUBE) / (STRINGER_N - 1) for i in range(STRINGER_N)]

FIX_CENTRE_LEGS_ALL_CROSS = True   # centre leg under EVERY cross member (else only at leg stations)
LEGS = [(x, y) for x in (LEG_ROWS_X[0], LEG_ROWS_X[2]) for y in STATIONS_Y] + \
       [(LEG_ROWS_X[1], y) for y in (CROSS_Y if FIX_CENTRE_LEGS_ALL_CROSS else STATIONS_Y)]

RACK_L = RACK["seg_len"] * RACK["n_seg"]
RACK_Y0 = FOOT_C_FROM_TOOL - RACK_L / 2 + TRAVEL_Y / 2     # rack centred on pinion travel (pinion at foot centre)

# ---------------------------------------------------------------- limit switches (M12 inductive, NC, Sn = 4 mm)
# X: 2 sensors pointing UP through the X-carriage top plate (tool x +-95); they pass side-on under SM-15 tabs on the side plates
XLIM_SENSOR_DX = 95.0
XLIM_SENSOR_FACE_Z = 1287.0                  # sensor face; SM-15 tab underside 3 mm above
XLIM_TAB_Z = XLIM_SENSOR_FACE_Z + 3.0
XLIM_TARGET_EDGE = (-0.5 * OVERTRAVEL - XLIM_SENSOR_DX, BED_X + 0.5 * OVERTRAVEL + XLIM_SENSOR_DX)
# Z: one home/limit sensor at the top (through SM-05, pointing forward at the Z-box rear flange); the bottom is a soft limit
ZLIM_SENSOR_Z = ZB_Z1_MAX + 6.0
ZLIM_SENSOR_DX = 60.0

# ---------------------------------------------------------------- loads & materials
F_CUT = 240.0            # peak full-slot cutting force (fixed decision)
F_CHECK = 250.0          # member check load (requirement 2)
DEFL_LIMIT = 1.0         # mm, requirement 2
E_STEEL, G_STEEL, RHO_STEEL = 200e3, 80e3, 7.85e-6   # MPa, MPa, kg/mm^3
E_AL, G_AL, RHO_AL = 69e3, 26e3, 2.70e-6
E_MDF, RHO_MDF = 3000.0, 0.75e-6

MOTOR_COVER_H = 28.0     # PP-02 printed rear cover
FOOT_PLATE = 80.0        # SM-13 square

# ---------------------------------------------------------------- footprint (computed)
def footprint():
    r_pul = (YPUL_L["pd"] - 1.14) / 2 + 3.0
    x_min = min(PINION_X - r_pul, Y_SHELF_X[0], Y_LOWER_X[0], GS_OUT_OUT)
    x_max = max(X_MOTOR_FACE + NEMA34["L"] + MOTOR_COVER_H, BED_X - (PINION_X - r_pul))
    y_min, y_max = FRAME_Y0 - (FOOT_PLATE - TUBE) / 2, FRAME_Y1 + (FOOT_PLATE - TUBE) / 2     # foot plates overhang the legs
    return x_min, x_max, y_min, y_max

if __name__ == "__main__":
    for k, v in sorted(globals().items()):
        if k.isupper() and not callable(v):
            print(f"{k:24s} {v}")
    fx = footprint(); print("footprint X %.0f  Y %.0f" % (fx[1]-fx[0], fx[3]-fx[2]))

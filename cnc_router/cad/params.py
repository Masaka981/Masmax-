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
# Rev C (stage 1): box panels in Alucobond-type aluminium composite panel (ACP), NO welding anywhere on the gantry.
#   ACP 4 mm = 2 x 0.5 mm Al skins (EN AW-5005, E 70 GPa) on a 3 mm core (FR mineral core recommended; PE core creeps).
#   Roller-carrying panels are DOUBLED: two 4 mm sheets bonded face to face (structural PU / MS-polymer adhesive) + through-bolted.
#   Every bolt through ACP gets a steel compression sleeve (HW-14) so the clamp load does not crush the core.
ACP_T = 4.0                   # single ACP sheet (covers, end plates, web)
ACP2_T = 2 * ACP_T            # doubled ACP (roller-carrying walls)
ACP = dict(t_skin=0.5, t_core=3.0, E=70e3, G_core=None, mass_m2=7.6, rho_eq=7.6 / 4.0 * 1e-6)   # FR core: ~7.6 kg/m2 per 4 mm sheet (⚠ supplier)
PAD = dict(w=40.0, t=6.0, L=90.0)   # FB-07 steel backing pad (flat bar 40x6) behind every roller unit on an ACP wall (far face)
CLIP = dict(leg=30.0, t=3.0)        # AN-01..03 steel corner angles 30x30x3 (box edges, bolted M6 + sleeves)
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
PINION = dict(z=20, mn=2.0, helix_deg=20.0, face=24.0, bore=20.0)   # bore 20 H7 + key 6 (on the gearbox output shaft)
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
FOOT_T = 6.0                            # Rev C3: foot plate SM-13 cut from flat bar 80x6 (no steel sheet)
FOOT_Z = 30.0 + FOOT_T                  # leg bottom = top of levelling foot (30) + foot plate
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
GS_T = ACP2_T                           # Rev C: side plate SM-01 and top plate SM-04 = doubled ACP (8 mm)
GS_IN_T = SM_T_HEAVY                    # Rev C: inner plate SM-08 stays 6 mm steel (no room for a backing pad at the bed edge)
GS_STRIP_T = SM_T_HEAVY                 # Rev C: anti-lift strip SM-17 = 6 mm steel angle (bent), bolted to SM-01
GS_OUT_IN = RAIL_OUT - RU["h"]          # -188 outer side plate SM-01, inner face
GS_OUT_OUT = GS_OUT_IN - GS_T           # -194
GS_IN_OUT = RAIL_IN + RU["h"]           # -12 inner plate SM-08 (face toward the rail)
GS_IN_IN = GS_IN_OUT + GS_IN_T          # -6
GS_TOP_Z = YRAIL_TOP + RU["h"]          # 868 underside of top plate SM-04
GS_STRIP_Z = YRAIL_BOT - RU["h"]        # 742 top of anti-lift strip SM-17
GS_Z0 = GS_STRIP_Z - GS_STRIP_T         # 736 bottom of SM-01 and of the SM-17 angle
GS_INNER_Z0 = 788.0                     # bottom of the inner plate (cross members end at 780); Rev C3: flat bar 80x6 -> 788..868
GS_END_Z0 = YRAIL_TOP + 6.0             # end plates SM-12 sit 6 mm above the rail tube
GS_HALF = 210.0                         # half length of the side box along Y (foot length 420)
GS_TOP_HALF = 75.0                      # half width of the side plate at its top (z GS_PLATE_TOP)
GS_KNEE_Z = 880.0                       # side plate: vertical edges up to here, then tapered to the top
GS_PLATE_TOP = 1300.0
GS_WEB_X = -162.0                       # SM-14 web (ACP 4, x -162..-158) closes the box between top plate and lower beam tube (Rev C: moved out, clear of the top-roller pads)
GS_WEB_HALF = 150.0
RU_STATION_Y = 120.0                    # Y roller stations at foot centre +- 120
GS_TOP_RU_X = (RAIL_OUT + 18.0, RAIL_IN - 18.0)     # top rollers near the tube corners (-132, -68)
GS_ANTI_RU_X = RAIL_OUT + RU["w"] / 2               # -135 anti-lift rollers under the outboard overhang (axle head 4.5 mm off the side tube)
GS_SIDE_RU_Z = YRAIL_BOT + RT["h"] / 2               # 805
GS_STRIP_X1 = SIDE_OUT - 2.0
GS_FLANGE_H = 46.0                                   # SM-17 up-flange (on the SM-01 inner face) z 736..782
GS_CORNER_YS = (-195.0, -60.0, 60.0, 195.0)          # AN-01 bolt stations along the side box (rel. foot centre), clear of the pads
CLIP_Z = dict(leg=60.0, t=6.0, L=50.0)               # AN-05 beam-end clip L60x60x6, 50 long (tube height)
AN04_START = 45.0                                    # AN-04 edge angles start this far up the sloped edge (clear of SM-04)
AN04_L = (1140.0 - GS_KNEE_Z) / (GS_PLATE_TOP - GS_KNEE_Z) * math.hypot(GS_HALF - GS_TOP_HALF, GS_PLATE_TOP - GS_KNEE_Z) - AN04_START   # ends at z 1140, under the upper beam clips
ZB_CLIP = 25.0                                       # AN-03 Z-box corner angles 25x25x3                         # -112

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
XC_T = ACP2_T                           # Rev C: carriage walls doubled ACP
XC_FRONT_Y = (-RU["h"] - XC_T, -RU["h"])            # SM-05 front plate y range rel. beam front
XC_REAR_Y = (RT["b"] + RU["h"], RT["b"] + RU["h"] + XC_T)   # SM-19 rear plate
XC_BOT_Z = (BEAM_LO_Z0 - RU["h"] - XC_T, BEAM_LO_Z0 - RU["h"])   # SM-20 bottom (906..912)
XC_TOP_Z = (BEAM_TOP + RU["h"], BEAM_TOP + RU["h"] + XC_T)       # SM-20 top (1238..1244)
XC_FRONT_Z1 = 1400.0                    # front plate top (carries the Z spine and the Z home sensor)
XC_RU_DX = 65.0                         # X roller stations at carriage centre +- 65 (unit bases stay inside the 220 plates)
XC_RU_Y = (18.0, RT["b"] - 18.0)        # top/bottom rollers near the tube corners
X_SCREW_Z = 1050.0
X_SCREW_YB = RT["b"] / 2                # screw on the beam centre line
XRISER = dict(w=60.0, t=25.0, L=36.0)   # FB-06 riser under BK12/BF12 on the lower tube top
X_NUT_DX = 40.0                         # X nut plate SM-06 at tool x + 40
XNP_T = 3 * ACP_T                       # Rev C3: X nut plate SM-06 = 3 x ACP 4 bonded (12 mm) + 2 angles AN-06 30x30x3
X_NUT_FLANGE_DX = X_NUT_DX - 2.0 + XNP_T + 17.0   # AN-06 bolt line in SM-05 / SM-19, rel. tool x
OVERTRAVEL = 20.0
XBF_X0 = -173.0                         # BF riser x range start (BF block -165..-145)
XBF_XC = -155.0
XBK_X0 = BED_X - BEAM_X0 - 28.0         # 1610 BK block x start (BK 1610..1635, plate inner face 1638)
SM23 = dict(t=SM_T_HEAVY, half=115.0, w=50.0, z0=935.0, z1=1215.0)   # Rev C3: backing = 2 flat bars 50x6 x 230 per side (one per beam tube)
XMP = dict(t=3 * ACP_T, w=120.0, z0=950.0, z1=1200.0, so_dy=45.0, so_dz=25.0, so_d=12.0)   # Rev C3: X motor plate SM-07 = 3 x ACP 4 bonded, on 4 standoffs into the SM-23 bars
X_PLATE_OUT = BED_X - GS_OUT_OUT + SM23["t"]   # right backing plate SM-23 outer face (X motor bracket seat)
X_MOTOR_FACE = 1705.0                   # motor flange face (on SM-07 U-bracket)
X_SCREW_X0 = XBF_XC - BF12["L"] / 2 - 10.0
X_SCREW_X1 = X_MOTOR_FACE - NEMA34["shaft_L"]       # screw end meets motor shaft tip inside the coupler
X_SCREW_L = X_SCREW_X1 - X_SCREW_X0
X_SCREW_UNSUP = (XBK_X0 + BK12["L"] / 2) - XBF_XC
X_COUPLER_X0 = X_SCREW_X1 - 20.0
X_MOTOR_BRACKET_D = X_MOTOR_FACE - X_PLATE_OUT      # 61

# ---------------------------------------------------------------- Z axis (fixed RHS 100x50 column, moving roller box)
# y datum Yc = X-carriage front-plate front face = beam front face - 44
ZSPINE = dict(w=20.0, d=65.0)           # FB-03 flat bar 65 x 20, welded to the Z tube back (steel-steel), bolted to SM-05 (Rev C: +15 for the pads)
ZT_BACK = -ZSPINE["d"]                  # Z tube back face, rel. Yc
ZT_FRONT = ZT_BACK - RT["h"]            # -100
ZPACK = 10.0                            # FB-05 packers under the front rollers (room for the nut flange)
ZB_T = ACP2_T                           # Rev C: Z box walls doubled ACP
ZB_FRONT = (ZT_FRONT - RU["h"] - ZPACK - ZB_T, ZT_FRONT - RU["h"] - ZPACK)   # SM-09 front plate (-154..-148)
ZB_REAR = (ZT_BACK + RU["h"], ZT_BACK + RU["h"] + ZB_T)                     # rear flanges of SM-21 (-12..-6)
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
ZMOTOR_SHELF_T = 8.0          # Rev C3: Z motor shelf SM-10 = flat bar 100x8 (no steel sheet)

# ---------------------------------------------------------------- Y drive (Rev C2: 4:1 PLANETARY GEARBOX on the motor, pinion on the gearbox shaft)
# The belt reduction (HTD 5M 15T/60T), the pinion shaft MC-01, its 2 flange bearings, the lower plate SM-16 and the spacers are gone.
# Gearbox: PLE80-class inline planetary, 1 stage 4:1, round output face Ø80 with 4x M6 tapped on PCD 70, centring Ø52 h7,
# output shaft Ø20 x 40 with key 6; input adapter for the 86 mm motor (Ø14 keyed shaft). ⚠ dimensions typical - check the seller's drawing.
Y_RATIO = 4.0
GBOX = dict(ratio=4.0, D=80.0, L=70.0, cen=52.0, cen_h=3.0, pcd=70.0, bolt=6.0, shaft=20.0, shaft_L=40.0, key=6.0,
            ad_sq=86.0, ad_L=35.0, eta=0.96, backlash_arcmin=8.0, T_rated=40.0, F_rad=1200.0, mass=2.6,
            name="planetary gearbox 4:1, 80 mm (PLE80 class), backlash ≤ 8 arcmin")
FL15 = dict(A=113.0, J=90.0, W=60.0, T=11.5, H=25.5, boss=38.0, bolt=11.5)  # (Rev B flange bearing, kept for lib defaults only)
Y_SHELF_Z = 690.0            # underside of SM-02 shelf = gearbox output face
Y_PLATE_T = 8.0              # Rev C3: Y drive shelf SM-02 = equal angle 100x100x8, legs trimmed (no steel sheet)
Y_GBOX_Z0 = Y_SHELF_Z                                              # gearbox output face (bolted up under the shelf)
Y_MOTOR_Z = Y_GBOX_Z0 - GBOX["L"] - GBOX["ad_L"]                   # motor flange face (585), motor body below
Y_PINION_Z0 = RACK_Z0                                              # pinion on the gearbox shaft, level with the rack
Y_SHELF_X = (GS_OUT_OUT - Y_PLATE_T, SIDE_OUT - 3.0)              # shelf: leg on the side plate outer face .. 3 mm short of the hanger
GUARD_TAB_Y = 42.0                                                 # PP-07 guard screws (M4) in SM-02, rel. pinion axis
Y_PLATE_Y = (-70.0, 183.0)                                         # shelf extent rel. pinion axis (leg bolts at +40 / +150)
Y_LEG_TOP = 782.0            # top of the SM-02 leg (bolted to SM-01 with 2x M10 at z 763), clear of the outer roller nuts
Y_LEG_BOLT_Z = 763.0
YCHAIN_TRAY_Z = 420.0        # Y drag-chain tray (AL-04), below the Y motor cover (cover bottom z 479; tray top 458)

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
    r_m = max(GBOX["ad_sq"], NEMA34["sq"]) / 2
    x_min = min(PINION_X - r_m, Y_SHELF_X[0], GS_OUT_OUT - SM23["t"])
    x_max = max(X_MOTOR_FACE + NEMA34["L"] + MOTOR_COVER_H, BED_X - (PINION_X - r_m), BED_X - x_min)
    y_min, y_max = FRAME_Y0 - (FOOT_PLATE - TUBE) / 2, FRAME_Y1 + (FOOT_PLATE - TUBE) / 2     # foot plates overhang the legs
    return x_min, x_max, y_min, y_max

if __name__ == "__main__":
    for k, v in sorted(globals().items()):
        if k.isupper() and not callable(v):
            print(f"{k:24s} {v}")
    fx = footprint(); print("footprint X %.0f  Y %.0f" % (fx[1]-fx[0], fx[3]-fx[2]))

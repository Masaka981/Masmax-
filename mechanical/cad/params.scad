// =====================================================================
//  PORT-CRANE mechanical design: shared dimensions (mm)
//  Every printed part reads these values. Change a bought part here and
//  re-run mechanical/make_stl.sh to regenerate all STLs.
// =====================================================================

$fn = 56;
CLR = 0.25;                 // printing clearance for fits

// ---- aluminium extrusion (V-slot) ----
E = 20;                     // 2020 profile; the boom is 2040 (E x 2E)
SLOT_W = 6.2;               // slot opening
M5 = 5.4;  M5_HEAD = 9.5;   // clearance hole / socket head
M4 = 4.4;
M3 = 3.3;  M3_HEAD = 6.0;  M3_NUT = 6.4;   // nut across corners (+clearance)
M2 = 2.2;

// ---- mini V-wheel (OpenBuilds-type, 2 x 625 bearings) ----
VW_OD = 15.23;              // over the V ridge
VW_W  = 8.8;                // wheel width
VW_SPAN_20 = 39.7;          // axle spacing straddling a 20 mm face
VW_ECC = 7.2;               // hole for an eccentric spacer
VW_BOSS = 6.6;              // wheel face -> plate (6.35 spacer + washer)

// ---- NEMA17 stepper ----
NEMA = 42.3;  NEMA_HOLES = 31;  NEMA_PILOT = 22;  NEMA_LEN = 40;  NEMA_SHAFT = 24;

// ---- GT2 belt and pulleys ----
GT2_W = 6;  GT2_T = 1.4;
PULLEY_PR = 6.37;           // 20T pitch radius
PULLEY_OD = 16;  PULLEY_FL = 18;  PULLEY_HUB = 7;  PULLEY_TEETH = 9;
IDLER_PR = 6.8;  IDLER_FL = 18;  IDLER_H = 9;    // smooth 20T-size idler, bore 3

// ---- bearings ----
B608 = [8, 22, 7];          // d, D, width
B623 = [3, 10, 4];

// ---- hoist: worm set module 1, ratio 1:20 (bought) ----
WHEEL_PD = 20;  WHEEL_OD = 22;  WHEEL_W = 8;  WHEEL_BORE = 8;
WORM_PD  = 12;  WORM_OD  = 14;  WORM_L  = 14; WORM_BORE = 5;
WORM_CD  = (WHEEL_PD + WORM_PD) / 2;          // 16 mm centre distance
DRUM_PR  = 10;              // rope pitch radius (core 19.7 + 0.3 rope)
SHAFT    = 8;               // drum shaft

// ---- rope and sheaves ----
ROPE = 0.3;                 // braided Dyneema
ROPE_Y = 30;                // the two ropes run at Y = +-30
SHEAVE_X = 21;              // trolley sheave centres at X = t +- 21
TSHEAVE_PR = 8.2;  TSHEAVE_OD = 20;  SHEAVE_W = 6;
SSHEAVE_PR = SHEAVE_X - TSHEAVE_PR;          // 12.8: makes the falls vertical
SSHEAVE_OD = 2 * SSHEAVE_PR + 2.4;

// ---- electromagnet P20/15 and switches ----
MAG_D = 20;  MAG_H = 15;
KW12 = [20, 6.4, 10];       // micro-switch body L x W x H, M2 holes 9.5 apart
KW12_HOLES = 9.5;

// ---- crane layout (world, Z up, desk = 0) ----
DECK_Z  = 40;               // quay deck
RAIL_X  = [200, 500];       // land-side and sea-side rails (along Y)
LEG_Y   = 125;              // legs at Y = +-125 from the crane centre
BOOM_Z  = 500;              // boom (2040) centre height
BOOM_X0 = -110;  BOOM_X1 = 780;               // boom ends
ROPE_Z  = -52;              // rope line, relative to the boom centre
BELT_Y_TROLLEY = 25.5;      // trolley belt plane (outside the trolley plate)
HOIST_X = -55;              // drum axis X (world)
DRUM_Z  = ROPE_Z - DRUM_PR; // drum axis, relative to the boom centre

// gantry omega drive, local to a rail (rail top centre = origin)
G_BELT_X = -34;             // straight belt line, outside the rail
G_BELT_Z = 10;              // belt centre height above the rail top

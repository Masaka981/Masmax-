# Parameters

| Name | Value | Tag | Note |
|---|---|---|---|
| BODY_LEN | 280.00 | GIVEN | main body only (owner, Q3) |
| BODY_WID | 105.00 | GIVEN | main body width |
| THIGH_LEN | 75.00 | GIVEN | hip axis -> knee pivot (owner, Q2) |
| PCB_L | 105.00 | GIVEN | main PCB long side |
| PCB_W | 70.00 | GIVEN | main PCB short side |
| BRG_D | 22.00 | STD | 608 outer diameter (M10) |
| BRG_d | 8.00 | STD | 608 bore (M10) |
| BRG_B | 7.00 | STD | 608 width (M10) |
| BRG_INNER_LAND | 11.00 | PROV | max OD of parts touching the inner race only |
| BRG_OUTER_LAND | 19.00 | PROV | housing shoulder ID: touches outer race only |
| SV_L | 40.70 | STD | case length (M1) |
| SV_W | 20.00 | STD | case width (user drawings: 20) |
| SV_H_CASE | 37.00 | PROV | case bottom -> case top (M2) |
| SV_H_SPLINE | 42.90 | STD | case bottom -> spline top (M3) |
| SV_EAR_LEN | 53.40 | STD | overall length across ears (user drawing 2: 53.4; drawing 1: 52.8) |
| SV_EAR_T | 2.50 | STD | ear thickness (user drawing 2) |
| SV_EAR_Z | 26.70 | STD | case bottom -> ear underside (user drawing 2: 26.7; drawing 1: 26.5) |
| SV_HOLE_L | 48.00 | STD | ear hole pitch along the case (drawings 47.8 / 48.2 -> mount holes slotted +/-0.4) |
| SV_HOLE_W | 10.00 | STD | ear hole pitch across the case (drawings 10.2 / 9.9) |
| SV_HOLE_D | 4.40 | STD | ear hole diameter (drawing 2); fixed with M3 screws + nuts |
| SV_SPLINE_OFF | 10.00 | PROV | spline centre -> nearest case end (M6) |
| HORN_D | 24.00 | PROV | round disc horn diameter (M8) |
| HORN_ABOVE_SPLINE | 2.00 | PROV | horn outer face above spline top (M8) |
| HORN_SCREW_HEAD_H | 2.60 | PROV | horn centre-screw head height (M8) |
| HORN_SCREW_HEAD_D | 6.00 | PROV | horn centre-screw head dia (M8) |
| HORN_HOLE_R | 7.50 | PROV | radius of horn holes used by coupler screws (M8) |
| M6_HEAD_AF | 10.00 | STD | ISO 4017 M6 hex head across flats |
| M6_HEAD_H | 4.00 | STD | M6 hex head height |
| M6_NUT_AF | 10.00 | STD | ISO 4032 M6 nut across flats |
| M6_NUT_H | 5.20 | STD | ISO 4032 M6 nut height |
| HIP_BOLT_L | 30.00 | PROV | hip bolt: M6x30 ISO 4017 (fully threaded OK) |
| SLEEVE_OD | 8.00 | PROV | 8 mm OD metal tube = true bearing seat (ID >= 6.1) |
| SLEEVE_ID | 6.20 | PROV | tube ID |
| M3_NUT_AF | 5.50 | STD | ISO 4032 M3 nut across flats |
| M3_NUT_H | 2.40 | STD | ISO 4032 M3 nut height |
| M3_TRAP_AF | 5.80 | PROV | printed M3 nut trap across flats (coupon) |
| M3_TRAP_T | 2.70 | PROV | printed M3 nut trap / slot thickness (coupon) |
| M3_HEAD_D | 5.50 | STD | M3 socket head diameter (ISO 4762) |
| M3_HEAD_H | 3.00 | STD | M3 socket head height |
| M3_CLR | 3.40 | STD | M3 clearance hole |
| M2_CLR | 2.20 | STD | M2 clearance hole |
| FIT_BRG_BORE | 22.10 | PROV | CAD bore for 608 press fit - set from coupon |
| FIT_SLIDE | 0.25 | PROV | per-side clearance for sliding/locating fits |
| FIT_HEX | 0.20 | PROV | added to hex across-flats for captive pockets |
| FIT_SLEEVE | 8.10 | PROV | CAD hole for 8 mm sleeve ends |
| WALL | 3.00 | PROV | general wall |
| SERVO_CENTRE_GAP | 2.00 | PROV | rib between L/R hip servo backs |
| Y_SV_BOTTOM | 1.00 | DERIVED |  |
| Y_SPLINE_TOP | 43.90 | DERIVED |  |
| Y_HORN | 45.90 | DERIVED | horn outer face |
| STATION_WALL_T | 5.00 | PROV | station side wall (holds M3 inserts) |
| Y_WALL_OUT | 52.50 | DERIVED |  |
| Y_WALL_IN | 47.50 | DERIVED |  |
| SPIGOT_D | 30.00 | PROV | locating spigot (stage 1-4 cartridge; unused since stage 5) |
| SPIGOT_L | 1.50 | PROV | spigot / counterbore depth |
| CPL_RECESS | 2.90 | DERIVED | coupler recess over horn screw head |
| CPL_FLOOR | 2.50 | PROV | coupler floor outboard of nut |
| CPL_D | 20.00 | PROV | coupler OD |
| NOSE | 0.50 | PROV | inner-race contact nose length |
| Y_NUT0 | 48.80 | DERIVED | nut inner face |
| Y_CPL_END | 56.50 | DERIVED |  |
| Y_B1 | 57.00 | DERIVED | inner bearing inner face |
| SHOULDER | 4.00 | PROV | housing shoulder between bearings |
| PRELOAD | 0.10 | PROV | spacer shorter than shoulder by this |
| Y_B2 | 68.00 | DERIVED | outer bearing inner face |
| Y_CART_END | 75.00 | DERIVED | boss outer face = outer bearing outer face (stage 5: no cartridge) |
| HUB_GAP | 0.80 | PROV | hub to boss end clearance |
| Y_HUB0 | 75.80 | DERIVED |  |
| Y_HEAD | 79.00 | DERIVED | bolt head bearing face (bolt end 0.2 into nut) |
| Y_HUB1 | 83.20 | DERIVED | hub outer face |
| SLEEVE_SOCKET | 1.50 | PROV | sleeve end socket depth in coupler/hub noses |
| SLEEVE_L | 20.80 | DERIVED |  |
| CART_FLANGE | 38.00 | PROV | square flange size |
| CART_FLANGE_T | 3.00 | PROV |  |
| CART_SCREW | 13.50 | PROV | flange screw offset (x,z) from axis |
| CART_OD | 30.00 | PROV |  |
| HIP_Z | 20.00 | PROV | hip axis height above station underside |
| STATION_H | 40.00 | PROV |  |
| POCKET_CLR | 0.20 | PROV | servo pocket per-side clearance |
| STN_END_WALL | 6.00 | PROV | station inner end wall (stage 5: holds tray and cap inserts clear of the servo pockets) |
| ST_X_FRONT | 22.35 | DERIVED | station local: axis -> outer end face |
| ST_X_BACK | 43.05 | DERIVED | station local: axis -> inner end face |
| STATION_LEN | 65.40 | DERIVED |  |
| HIP_X | 117.65 | DERIVED | hip axis x (front +, rear -) |
| TRAY_LEN | 149.20 | DERIVED |  |
| CAP_T | 3.00 | PROV | station top cap |
| HUB_D | 34.00 | PROV |  |
| KNEE_BOSS_D | 16.00 | PROV |  |
| KNEE_PIN_HOLE | 4.10 | PROV | for 4 mm OD brass tube bushing (M18) |
| HIP_SWING | 90.00 | PROV | +/- range checked in sweep |
| PCB_T | 1.60 | PROV | PCB thickness (M24) |
| PCB_UNDER | 5.00 | PROV | clearance below PCB for solder joints (M24) |
| BUCK_L | 51.00 | PROV | XL4015 module length (M26) |
| BUCK_W | 26.00 | PROV | XL4015 module width (M26) |
| HC05_L | 37.50 | PROV | HC-05 length (M27) |
| HC05_W | 16.00 | PROV | HC-05 width (M27) |
| Y_A | 33.00 | PROV | abduction axis lateral position |y| |
| Z_A | 20.00 | DERIVED | abduction & hip-pitch axis height |
| J_INSET | 14.00 | PROV | stage 5: abduction stack moved into the station; the 608 pair sits in the station end wall |
| X_J0 | 73.50 | DERIVED | J-frame Yj=0 maps to this body x (front) |
| STN_H | 61.00 | PROV | station / body height (standing abduction servos with ears) |
| X_HSG0 | 127.50 | DERIVED | stage 5: thick station end wall (608 housings) starts here |
| X_EW_IN | 135.00 | DERIVED | end wall inner face between the housings |
| X_SV_BOT | 74.50 | DERIVED | abduction servo case bottom x |
| STN_LEN | 71.50 | DERIVED | station length |
| TRAY_LEN2 | 137.00 | DERIVED |  |
| X_HUB1 | 156.70 | DERIVED | shoulder-bracket hub outer face |
| HOLDER_WALL | 2.50 | PROV |  |
| X_H | 132.00 | PROV | hip-pitch axis |x| (stage 4: beside the body corner, was 183.25 in front of it) |
| W_STN | 47.50 | PROV | station half-width beside the leg pods (body narrows from 52.5 here) |
| YS0 | 60.00 | PROV | hip-pitch servo case bottom |y| (pod clears the W_STN station wall over the abduction range) |
| Y_T0 | 104.90 | DERIVED | thigh inner face = hip horn face |
| THIGH_T | 10.00 | PROV | thigh plate thickness |
| Y_T1 | 114.90 | DERIVED |  |
| NOSE2 | 1.50 | PROV | inner-race nose on thigh (hip & knee) |
| LIP | 1.00 | PROV | 608 retaining lip in cheek/shank |
| Y_BRG | 116.40 | DERIVED | 608 inner face (hip cheek & knee) |
| Y_P0 | 115.40 | DERIVED | cheek / shank plane inner face |
| Y_P1 | 123.40 | DERIVED | cheek / shank plane outer face |
| WASHER_T | 1.60 | STD | M6 washer DIN 433 (OD 11) |
| NYLOC6_H | 6.00 | STD | M6 nyloc DIN 985 |
| L2_BOLT | 25.00 | PROV | hip-pitch bolt M6x25 ISO 4017 / knee bolt M6x25 ISO 4762 |
| KNEE_HEAD_D | 10.00 | STD | ISO 4762 M6 socket head dia |
| KNEE_HEAD_H | 6.00 | STD | ISO 4762 M6 socket head height |
| D_KS_NEAR | 24.50 | PROV | knee-servo case end distance from hip axis (clearance) |
| D_KS | 34.50 | DERIVED | knee-servo axis distance from hip axis |
| YK0 | 75.70 | DERIVED | knee servo case bottom y (ears on thigh inner face) |
| Y_KHORN | 120.60 | DERIVED | knee horn outer face |
| CRANK_T | 3.50 | PROV |  |
| CRANK_R | 16.00 | PROV | parallelogram crank radius (servo and shank) |
| BETA | 175.00 | PROV | shank crank angle from shank axis (deg) |
| Y_CPL0 | 124.60 | DERIVED | coupler inner face |
| COUPLER_T | 4.00 | PROV |  |
| L2 | 75.00 | GIVEN | thigh: hip-pitch axis -> knee axis |
| L3 | 80.00 | PROV | shank: knee axis -> foot centre (M13) |
| FOOT_D | 20.00 | PROV | rubber foot cap diameter |
| L1 | 86.40 | DERIVED | lateral hip link: abduction axis -> leg plane |
| PCB_X0 | -52.50 | PROV | PCB rear edge x (stage 5: centred in the rounded tray) |
| PCB_Y0 | -35.00 | PROV | PCB right edge y (centred) |
| PCB_LIFT | 4.00 | PROV | stage 5: PCB raised above the curved belly floor |
| SHELF_Z | 34.00 | PROV | stage 5: top of the electronics shelf (bucks + HC-05 above the PCB) |
| SHELF_T | 2.50 | PROV | electronics shelf thickness |
| HC05_X0 | 44.00 | PROV | stage 7: HC-05 moved in front of the battery, turned ACROSS the body (long side along Y): x of its rear edge |
| HC05_Y0 | -18.75 | PROV | stage 7: HC-05 y of its right end (pins at the +Y end) |
| GUIDE_SLOT | 2.00 | DERIVED | card-guide groove width |
| SG_L | 22.50 | STD | SG90 case length (M11) |
| SG_W | 11.80 | STD | SG90 case width (M11) |
| SG_H | 22.70 | STD | SG90 case bottom -> case top (M11) |
| SG_H_SPL | 26.70 | PROV | SG90 case bottom -> spline top (M11) |
| SG_EAR_LEN | 32.20 | STD | SG90 length across ears (M11) |
| SG_EAR_Z | 15.90 | PROV | SG90 case bottom -> ear underside (M11) |
| SG_EAR_T | 2.50 | PROV | SG90 ear thickness (M11) |
| SG_SPL_OFF | 5.90 | PROV | SG90 spline centre -> nearest case end (M11) |
| SG_HORN_T | 1.50 | PROV | SG90 horn plate thickness |
| NECK_X | 150.00 | PROV | yaw axis x |
| NECK_Z0 | 64.00 | DERIVED | neck base plate underside = front cap top |
| YAW_SPL_Z | 100.00 | PROV | yaw servo spline top z |
| YAW_SV_Z0 | 73.30 | DERIVED | yaw servo case bottom z |
| YAW_EAR_Z | 89.20 | DERIVED | neck housing top (ears rest here) |
| YOKE_Z0 | 101.50 | DERIVED | yoke plate underside |
| RING_ID | 46.00 | PROV | lazy-susan tube on the neck (clears SG90 ears) |
| PITCH_X | 164.00 | PROV | head pitch axis x |
| PITCH_Z | 136.00 | PROV | head pitch axis z (jaw clears the yoke plate at pitch -30) |
| HEAD_HW | 25.30 | PROV | head half-width at the pitch axis (cheek faces) |
| YOKE_ARM_IN | 30.80 | DERIVED | yoke arm inner face |y| |
| YOKE_ARM_OUT | 35.10 | DERIVED | arm outer face = ear seat |
| HEAD_WALL | 1.80 | PROV | head shell wall |
| TAIL_N | 10.00 | PROV | tail segments |
| TAIL_Q | 0.92 | PROV | geometric scale ratio segment to segment (log-spiral taper) |
| TAIL_L0 | 24.00 | PROV | first segment length (joint to joint) |
| TAIL_D0 | 26.00 | PROV | tail diameter at joint 0 |
| TAIL_STOP | 16.00 | PROV | max bend per joint (deg, any direction) = wedge gap angle |
| TAIL_RK | 0.30 | PROV | ball-joint knob radius / local diameter |
| TAIL_RC | 0.36 | PROV | cable radius / local diameter |
| TAIL_CORE_D0 | 6.00 | PROV | TPU core diameter at the base (tapers with TAIL_Q) |
| TAIL_ANGLE | 0.00 | PROV | tail root axis rise above horizontal (deg) |
| TAIL_Z | 46.00 | PROV | tail root axis height (between the rear bosses) |
| TAIL_BASE_L | 16.00 | PROV | rear end wall -> joint 0 |
| TAIL_DRUM_R | 12.00 | PROV | tail servo cable drum radius |
| MG_BOOT_ZC | 3.00 | PROV | MG996R lead boot centre above the case bottom (photos: 0..4.6) |
| MG_BOOT_H | 4.60 | PROV | MG996R boot height (towards the spline axis), photos |
| MG_BOOT_W | 7.00 | PROV | MG996R boot width (across the case): NOT visible in the photos, measure |
| MG_BOOT_P | 6.20 | PROV | MG996R boot protrusion from the end face (flange 1.5 + nozzle 4.7) |
| LEAD_W | 4.00 | PROV | servo lead ribbon width (3 x 22-26 AWG, bonded) |
| LEAD_T | 1.40 | PROV | servo lead ribbon thickness |
| LEAD_BEND_R | 3.00 | PROV | min. inside bend radius used for the lead routes |
| SV_LEAD_LEN | 300.00 | PROV | MG996R lead length out of the boot (typ. 300; measure) |
| SG_LEAD_LEN | 250.00 | PROV | SG90 / MG90S lead length (typ. 250; measure) |
| BATT_L | 70.00 | PROV | battery 2S1P 18650 Li-ion + BMS: length (lies across the body, y) |
| BATT_W | 38.00 | PROV | battery width (x) |
| BATT_H | 20.00 | PROV | battery height (z) |
| BATT_X0 | 4.00 | PROV | battery rear face x (front half of the shelf) |
| CHG_HOLE_D | 8.00 | GIVEN | charging-port hole (owner): DC-022B 5.5 x 2.1 jack, M8 x 0.75 thread |
| CHG_X | 55.00 | PROV | charging port x (left tray flank, between the battery and the front leg) |
| CHG_Z | 45.00 | PROV | charging port axis height |
| CHG_SPOT_D | 14.00 | PROV | spot face (flat) for the jack flange / nut, inside and outside |
| CHG_Y_OUT | 52.00 | PROV | outer spot-face plane |y| (tray outer surface 52.2..52.5 there) |
| CHG_Y_IN | 49.60 | PROV | inner spot-face plane |y|: 2.4 mm flat panel (DC-022B takes <= 4) |

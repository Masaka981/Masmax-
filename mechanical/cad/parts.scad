// =====================================================================
//  PORT-CRANE: 3D-printed parts (PETG recommended, 0.2 mm layers)
//  Each module is drawn in its ASSEMBLY frame (see the comment above it).
//  print_part(name) puts it flat on the bed for slicing.
// =====================================================================
include <params.scad>

// ---------- helpers ----------
module rbox(size, r = 2) {        // box with rounded vertical edges
  hull() for (x = [r, size[0] - r], y = [r, size[1] - r]) translate([x, y, 0]) cylinder(r = r, h = size[2], $fn = 24);
}
module slot2d(len, d) { hull() for (s = [-1, 1]) translate([s * len / 2, 0]) circle(d = d); }
module hslot(len, d, h) { linear_extrude(h) slot2d(len, d); }      // slot along X
module nema_holes(slot = 0, h = 20) {                                // NEMA17 face pattern on XY, centred
  for (x = [-1, 1], y = [-1, 1]) translate([x * NEMA_HOLES / 2, y * NEMA_HOLES / 2, -1]) hslot(slot, M3, h);
  translate([0, 0, -1]) hslot(slot, NEMA_PILOT + 1, h);
}
module m3_nut_trap(depth = 3) { cylinder(d = M3_NUT, h = depth, $fn = 6); }
// GT2 belt grip: a slot with teeth on one side, belt enters along X
module belt_grip(len, depth_h) {
  translate([-len / 2, -0.8, -depth_h / 2]) cube([len, 1.6, depth_h]);
  for (i = [0 : 2 : len - 1]) translate([-len / 2 + i, 0.8, -depth_h / 2]) cube([0.8, 0.75, depth_h]);
}

// =====================================================================
// 1. GANTRY BOGIE (x4)  frame: rail top centre, rail along Y, Z up
//    4 mini V-wheels ride in the two side grooves of a 2020 rail lying
//    flat on the quay (fixed side: 6.35 mm spacer + washer; other side:
//    eccentric spacer for preload). The 2020 sill beam sits in the U-channel.
// =====================================================================
GSW_Y = -30;  GSW_Z = [13, 13 + KW12_HOLES];      // gantry home switch on the +X wall
module bogie() {
  wx = VW_SPAN_20 / 2;
  difference() {
    union() {
      translate([-27, -35, 1]) rbox([54, 70, 6], 4);
      for (s = [-1, 1]) translate([s > 0 ? E / 2 + CLR : -E / 2 - CLR - 5, -35, 7]) cube([5, 70, 14]);
      translate([E / 2 + CLR, -35, 7]) cube([5, 16, 23]);                         // tab for the gantry home switch
    }
    for (z = GSW_Z) translate([E / 2 - 5, GSW_Y, z]) rotate([0, 90, 0]) cylinder(d = M2, h = 20);   // KW12, lever toward -Y
    for (y = [-25, 25]) {
      translate([-wx, y, -10]) cylinder(d = M5, h = 30);                         // fixed wheel axle
      translate([wx, y, -10]) cylinder(d = VW_ECC, h = 30);                      // eccentric spacer
      translate([-wx, y, 7 - 3.5]) cylinder(d = M5_HEAD, h = 10);                // head recess (sill sits on it)
      translate([wx, y, 7 - 1]) cylinder(d = 12, h = 10);
    }
    for (y = [-20, 20]) translate([-30, y, 17]) rotate([0, 90, 0]) cylinder(d = M5, h = 60);   // into sill side slots (T-nuts)
  }
}

// =====================================================================
// 2. GANTRY OMEGA DRIVE MOUNT (x2)  frame: as bogie, at the sill centre
//    NEMA17 shaft-down; GT2 pulley + 2 idlers make an omega loop in the
//    belt that is fixed along the rail. Slots tension/align the motor.
// =====================================================================
G_IDLER_X  = G_BELT_X - IDLER_PR;          // -40.8
G_PULLEY_X = G_BELT_X - IDLER_PR - 22;     // -62.8
G_IDLER_Y  = 25;
G_PLATE_Z  = 22;  G_PLATE_T = 8;
module omega_mount() {
  difference() {
    union() {
      translate([-92, -32, G_PLATE_Z]) rbox([92 - E / 2 - CLR, 64, G_PLATE_T], 4);   // motor plate (8 mm)
      translate([-E / 2 - CLR - 6, -26, 7]) cube([6, 52, G_PLATE_Z - 7 + G_PLATE_T]); // flange on the sill side face
      for (y = [-G_IDLER_Y, G_IDLER_Y]) translate([G_IDLER_X, y, G_BELT_Z + IDLER_H / 2 + 0.5]) cylinder(d = 7, h = G_PLATE_Z - (G_BELT_Z + IDLER_H / 2 + 0.5) + 0.1);
    }
    translate([G_PULLEY_X, 0, G_PLATE_Z]) nema_holes(slot = 3);
    translate([G_PULLEY_X, 0, G_PLATE_Z + 3]) cylinder(d = NEMA - 4, h = 10);      // motor face pocket, 5 mm of plate under it
    for (y = [-G_IDLER_Y, G_IDLER_Y]) translate([G_IDLER_X, y, 0]) cylinder(d = M3, h = 40);
    for (y = [-10, 10]) translate([-40, y, 17]) rotate([0, 90, 0]) cylinder(d = M5, h = 40);
    for (y = [-10, 10]) translate([-E / 2 - CLR - 6 - 10, y, 17]) rotate([0, 90, 0]) cylinder(d = M5_HEAD, h = 10);
  }
}

// =====================================================================
// 3. RAIL BELT-END CLAMP (x4)  frame: rail top centre at the rail END face,
//    rail lies at Y < 0. One M5 into the tapped extrusion end.
// =====================================================================
module rail_belt_clamp() {
  difference() {
    union() {
      translate([-E / 2, 0, -E]) cube([E, 6, E]);
      translate([G_BELT_X - 7, 0, G_BELT_Z - 8]) rbox([E / 2 - G_BELT_X + 7, 14, 16], 2);
      translate([-E / 2, 0, -2]) cube([E / 2 - G_BELT_X - 30, 6, G_BELT_Z + 2]);
      translate([-E / 2, 0, -E]) cube([E / 2 + 25, 6, E + 28]);                    // striker tab: trips the bogie's home switch
    }
    translate([0, -1, -E / 2]) rotate([-90, 0, 0]) cylinder(d = M5, h = 20);
    translate([0, 3, -E / 2]) rotate([-90, 0, 0]) cylinder(d = M5_HEAD, h = 20);
    translate([G_BELT_X, 7, G_BELT_Z]) rotate([0, 0, 90]) belt_grip(16, GT2_W + 1);  // belt runs along Y
    translate([G_BELT_X - 10, 10, G_BELT_Z]) rotate([0, 90, 0]) cylinder(d = M3, h = 20);       // pinch screw
    translate([G_BELT_X - 8, 10, G_BELT_Z]) rotate([0, 90, 0]) rotate([0, 0, 30]) m3_nut_trap(3);
  }
}

// =====================================================================
// 4. TROLLEY PLATE (x1)  frame: boom (2040) centre at the trolley centre,
//    boom along X, plate on the +Y face. Top wheels fixed, bottom eccentric.
// =====================================================================
TP_Y0 = E / 2 + 1;                 // plate inner face
WZ = (2 * E + VW_SPAN_20 - E) / 2; // 29.85: wheel axle height above/below the boom centre
BELT_Z_T = 4;                      // trolley belt height (Z) on the plate
TSW_X = -40;  TSW_Z = [-33, -33 + KW12_HOLES];     // trolley home switch (outer face), lever toward -X
module trolley_plate() {
  difference() {
    union() {
      translate([-45, TP_Y0, -40]) rotate([90, 0, 0]) mirror([0, 0, 1]) rbox([90, 80, 6], 6);
      translate([-30, TP_Y0 + 6 - 0.1, -40]) cube([60, 12.1, 6]);                        // foot flange, the yoke bolts up into it
      for (s = [-1, 1]) translate([s > 0 ? 31 : -45, TP_Y0 + 6, BELT_Z_T - 7]) cube([14, BELT_Y_TROLLEY - TP_Y0 - 6 + 6, 14]);
    }
    for (x = [-25, 25]) {
      translate([x, 40, WZ]) rotate([90, 0, 0]) cylinder(d = M5, h = 80);
      translate([x, 40, -WZ]) rotate([90, 0, 0]) cylinder(d = VW_ECC, h = 80);
    }
    for (s = [-1, 1]) translate([s * 38, BELT_Y_TROLLEY, BELT_Z_T]) rotate([90, 0, 0]) belt_grip(16, GT2_W + 1);  // flat belt along X
    for (x = [-12, 12]) translate([x, TP_Y0 + 12, -45]) { cylinder(d = M3, h = 20); translate([0, 0, 8.5]) rotate([0, 0, 30]) m3_nut_trap(4); }
    for (s = [-1, 1]) translate([s * 38, BELT_Y_TROLLEY, BELT_Z_T - 7.1]) cylinder(d = 2.6, h = 20);  // zip-tie/pin hole
    for (z = TSW_Z) translate([TSW_X, 0, z]) rotate([-90, 0, 0]) cylinder(d = M2, h = 40);              // trolley home switch
  }
}

// =====================================================================
// 5. TROLLEY YOKE (x1)  same frame. Hangs under the boom and carries the
//    4 rope sheaves (2 per rope) and the hoist-top limit switch.
// =====================================================================
SHEAVE_AXLE_Z = ROPE_Z - TSHEAVE_PR;   // -60.2
module trolley_yoke() {
  difference() {
    union() {
      translate([-32, -40, -46]) rbox([64, TP_Y0 + 18 + 40, 6], 4);                     // bridge under the boom and the plate flange
      for (y0 = [-38, -26, 22, 34]) hull() {                                            // sheave cheeks
        translate([-32, y0, -46]) cube([64, 4, 1]);
        for (x = [-SHEAVE_X, SHEAVE_X]) translate([x, y0, SHEAVE_AXLE_Z]) rotate([-90, 0, 0]) cylinder(r = 5, h = 4);
      }
      translate([-8, -4, -52]) cube([16, 8, 6]);                                         // switch boss
    }
    for (x = [-SHEAVE_X, SHEAVE_X]) translate([x, -50, SHEAVE_AXLE_Z]) rotate([-90, 0, 0]) cylinder(d = M3, h = 100);
    for (x = [-12, 12]) translate([x, TP_Y0 + 12, -60]) { cylinder(d = M3, h = 30); cylinder(d = M3_HEAD + 0.5, h = 11); }
    for (x = [-KW12_HOLES / 2, KW12_HOLES / 2]) translate([x, -10, -49.5]) rotate([-90, 0, 0]) cylinder(d = M2, h = 20);
    // window so the ropes can be seen and threaded
    translate([-14, -20, -50]) cube([28, 12, 10]);
  }
}

// =====================================================================
// 6. ROPE SHEAVE, trolley (x4) and 11. spreader (x2)  axis along Y
//    623 bearing pressed in; U-groove for 0.3 mm rope.
// =====================================================================
module sheave(od, pr) {
  rotate([90, 0, 0]) difference() {
    rotate_extrude($fn = 64) polygon([
      [B623[1] / 2, -SHEAVE_W / 2], [od / 2, -SHEAVE_W / 2], [od / 2, -1.2], [pr + 0.2, -0.45],
      [pr - 0.15, 0], [pr + 0.2, 0.45], [od / 2, 1.2], [od / 2, SHEAVE_W / 2], [B623[1] / 2, SHEAVE_W / 2]]);
    translate([0, 0, -SHEAVE_W]) cylinder(d = B623[1] - 0.1, h = 2 * SHEAVE_W);
  }
}
module rope_sheave()     { difference() { sheave(TSHEAVE_OD, TSHEAVE_PR); } }
module spreader_sheave() { sheave(SSHEAVE_OD, SSHEAVE_PR); }

// =====================================================================
// 7. HOIST FRAME (x1)  frame: boom frame (X world, boom centre Z=0).
//    Hangs under the boom root. Two 608 bearings carry the 8 mm drum shaft;
//    the motor plate has vertical slots to set the worm mesh.
// =====================================================================
HF_CHEEK = 44;                      // inner face of the cheeks (Y)
WORM_Z = DRUM_Z + WORM_CD;          // -46
WORM_Y = HF_CHEEK + 7 + 1 + WHEEL_W / 2 + 1;   // worm-wheel plane
MOTOR_FACE_X = -73;
module hoist_frame() {
  difference() {
    union() {
      translate([-73, -HF_CHEEK - 7, -E - 6]) cube([45, 2 * HF_CHEEK + 14, 6]);                  // top plate
      for (s = [-1, 1]) translate([0, s > 0 ? HF_CHEEK : -HF_CHEEK - 7, 0]) hull() {               // cheeks
        translate([HOIST_X - 17, 0, -E - 1]) cube([34, 7, 1]);
        translate([HOIST_X, 0, DRUM_Z]) rotate([-90, 0, 0]) cylinder(r = 15, h = 7);
      }
      translate([MOTOR_FACE_X, HF_CHEEK, -E - 6]) cube([6, WORM_Y + NEMA / 2 + 2 - HF_CHEEK, 6]);  // arm to motor plate
      translate([MOTOR_FACE_X, WORM_Y - NEMA / 2 - 2, WORM_Z - NEMA / 2 - 2]) cube([6, NEMA + 4, -E - WORM_Z + NEMA / 2 + 2]);
    }
    for (s = [-1, 1]) translate([HOIST_X, s > 0 ? HF_CHEEK - 1 : -HF_CHEEK - 7 - 1, DRUM_Z]) rotate([-90, 0, 0]) {
      cylinder(d = B608[1] + 0.1, h = B608[2] + 1.1);                                              // bearing seat
      cylinder(d = SHAFT + 3, h = 20);
    }
    for (x = [-60, -36]) translate([x, 0, -40]) cylinder(d = M5, h = 40);            // M5 + T-nut into the boom's bottom slot
    // NEMA17 pattern on the YZ plane, slotted vertically +-2 mm for the worm mesh
    translate([MOTOR_FACE_X - 1, WORM_Y, WORM_Z]) rotate([0, 90, 0]) nema_holes(slot = 4);
  }
}

// =====================================================================
// 8. HOIST DRUM (x1)  axis along Y, centred. Two rope compartments at
//    Y = +-30, 2 M3 set screws (nut traps) onto the 8 mm shaft.
// =====================================================================
module hoist_drum() {
  core = 2 * DRUM_PR - ROPE;
  rotate([-90, 0, 0]) difference() {
    union() {
      translate([0, 0, -40]) cylinder(d = core, h = 80);
      for (z = [-40, -21, 19, 38]) translate([0, 0, z]) cylinder(d = 28, h = 2);
      translate([0, 0, -8]) cylinder(d = 26, h = 16);                                     // set-screw hub
    }
    translate([0, 0, -50]) cylinder(d = SHAFT + 0.3, h = 100);
    for (a = [0, 180]) rotate([0, 0, a]) {
      translate([0, 0, 0]) rotate([0, 90, 0]) cylinder(d = M3, h = 20);
      translate([7.5, 0, 0]) rotate([0, 90, 0]) rotate([0, 0, 30]) hull() { m3_nut_trap(2.6); translate([-10, 0, 0]) m3_nut_trap(2.6); }
    }
    for (z = [-36, 36]) translate([0, 0, z]) rotate([90, 0, 0]) cylinder(d = 1.6, h = 30, center = true);  // rope anchor
  }
}

// =====================================================================
// 9. TROLLEY MOTOR MOUNT (x1)  boom frame, bolted to the +Y face of the
//    boom root. Motor slides along X in the slots to tension the belt.
// =====================================================================
T_PULLEY_X = -85;
T_PULLEY_Z = BELT_Z_T + PULLEY_PR;   // the trolley is clamped to the lower belt run
module trolley_motor_mount() {
  y1 = BELT_Y_TROLLEY + PULLEY_TEETH / 2 + 3;     // plate inner face (motor face on the outer face)
  difference() {
    union() {
      translate([-112, E / 2, -E]) cube([52, 6, 2 * E]);                                  // flange on the boom side
      translate([-110, y1, T_PULLEY_Z - NEMA / 2 - 2]) cube([50, 6, NEMA + 4]);           // motor plate
      for (x = [-112, -64]) translate([x, E / 2, -E]) cube([4, y1 - E / 2 + 6, T_PULLEY_Z + NEMA / 2 + 2 + E]);
    }
    for (x = [-104, -72], z = [-10, 10]) translate([x, 0, z]) rotate([-90, 0, 0]) cylinder(d = M5, h = 40);
    translate([T_PULLEY_X, y1 - 1, T_PULLEY_Z]) rotate([-90, 0, 0]) nema_holes(slot = 4);
  }
}

// =====================================================================
// 10. BOOM TIP BRACKET (x1)  boom frame at the boom end (X = BOOM_X1).
//     Belt idler with tension screw, and the two rope dead-ends.
// =====================================================================
TIP_IDLER_X = BOOM_X1 + 20;
TIP_IDLER_Z = BELT_Z_T + IDLER_PR;
module boom_tip_bracket() {
  x0 = BOOM_X1;
  difference() {
    union() {
      translate([x0, -E / 2 - 8, -E]) cube([6, E + 16 + 20, 2 * E]);                    // end plate
      for (y = [BELT_Y_TROLLEY - IDLER_H / 2 - 4.5, BELT_Y_TROLLEY + IDLER_H / 2 + 0.5])  // idler fork
        translate([x0, y, TIP_IDLER_Z - 7]) cube([30, 4, 14]);
      translate([x0, -ROPE_Y - 6, ROPE_Z - 8]) cube([6, 2 * ROPE_Y + 12, -E - ROPE_Z + 8 + 0.1]);   // drop arm
      for (y = [-ROPE_Y, ROPE_Y]) translate([x0, y - 5, ROPE_Z - 8]) cube([14, 10, 8]);          // rope posts
    }
    for (z = [-10, 10]) translate([x0 - 1, 0, z]) rotate([0, 90, 0]) { cylinder(d = M5, h = 10); translate([0, 0, 4]) cylinder(d = M5_HEAD, h = 10); }
    translate([TIP_IDLER_X, 0, TIP_IDLER_Z]) rotate([-90, 0, 0]) hslot(8, M3, 60);       // idler axle slot: slide to tension
    for (y = [-ROPE_Y, ROPE_Y]) translate([x0 + 9, y, ROPE_Z - 10]) cylinder(d = 2.6, h = 12);   // M3 tie screw (self-tapping)
  }
}

// =====================================================================
// 12. SPREADER (x1)  frame: bottom centre, long axis along Y (40 ft box).
//     Electromagnet pocket, 2 sheaves, landed switch, guide tabs, striker.
// =====================================================================
SP_AXLE_Z = 22;
STRIKER_Y = 7.2;  STRIKER_H = 50;     // under the trolley's hoist-top switch
module spreader() {
  difference() {
    union() {
      translate([-15, -72.5, 0]) rbox([30, 145, 5], 3);
      cylinder(d = 27, h = MAG_H + 2);
      for (y0 = [-ROPE_Y - 8, -ROPE_Y + 4, ROPE_Y - 8, ROPE_Y + 4]) hull() {                 // sheave cheeks
        translate([-9, y0, 4]) cube([18, 4, 1]);
        translate([0, y0, SP_AXLE_Z]) rotate([-90, 0, 0]) cylinder(r = 5, h = 4);
      }
      translate([0, STRIKER_Y, MAG_H]) cylinder(d = 8, h = STRIKER_H - MAG_H);              // striker for the hoist-top switch
      translate([-6.4 - 0.2, 38, 4]) difference() { cube([12.8 + 0.4, 24, 12]); translate([3.2 - 0.2 + 0.2, 1.8, 1]) cube([KW12[1] + 0.4, KW12[0] + 0.4, 12]); }
    }
    translate([0, 0, -1]) cylinder(d = MAG_D + 0.3, h = MAG_H + 1);                           // magnet pocket
    cylinder(d = M4, h = 50);
    for (y = [-ROPE_Y, ROPE_Y]) translate([0, y - 12, SP_AXLE_Z]) rotate([-90, 0, 0]) cylinder(d = M3, h = 24);
    translate([-2.5, 43, -1]) cube([5, 14, 8]);                                               // lever slot
    for (y = [50 - KW12_HOLES / 2, 50 + KW12_HOLES / 2]) translate([-10, y, 12.5]) rotate([0, 90, 0]) cylinder(d = M2, h = 20);
    translate([8, 0, -1]) cylinder(d = 3.5, h = 10);                                          // wires
    for (x = [-11, 11], y = [-68, 68]) translate([x, y, -1]) cylinder(d = 1.8, h = 10);       // guide clip screws (M2 self-tapping)
  }
}

// 12b. SPREADER GUIDE CLIP (x4): screws onto a spreader corner, the flap hangs
//      2 mm outside the container and centres the spreader as it lands.
module spreader_guide() {      // frame: spreader frame, +X +Y corner
  difference() {
    union() {
      translate([6, 63, 5]) cube([9, 9.5, 2.4]);
      translate([15, 63, -6]) cube([1.6, 9.5, 13.4]);
      translate([6, 72.5, -6]) cube([10.6, 1.6, 13.4]);
    }
    translate([11, 68, 0]) cylinder(d = 2.3, h = 20);
    translate([14.2, 62, -7]) rotate([0, -20, 0]) cube([2, 12, 5]);       // lead-in chamfer
  }
}

// =====================================================================
// 13. CONTAINER 40 ft, 1:87 (as many as you like)  frame: bottom centre
//     A 15 mm steel washer is glued into the roof recess for the magnet.
// =====================================================================
module container40() {
  L = 139; W = 28; H = 30; w = 1.6;
  difference() {
    translate([-W / 2, -L / 2, 0]) cube([W, L, H]);
    translate([-W / 2 + w, -L / 2 + w, -1]) cube([W - 2 * w, L - 2 * w, H - w + 1]);
    translate([0, 0, H - 1.3]) cylinder(d = 15.6, h = 2);                                  // washer recess
    for (y = [-L / 2 + 6 : 3 : L / 2 - 6]) for (x = [-W / 2 - 0.5, W / 2 - 0.1]) translate([x, y, 3]) cube([0.6, 1.4, H - 6]);   // corrugation
  }
}

// =====================================================================
// 14. ELECTRONICS TRAY (x1): Arduino Uno + CNC shield, screws to the base board
// =====================================================================
module electronics_tray() {
  holes = [[14, 2.5], [15.3, 50.7], [66.1, 7.6], [66.1, 35.5]];
  difference() {
    union() {
      translate([-8, -8, 0]) rbox([84.6, 69.3, 3], 4);
      for (h = holes) translate([h[0], h[1], 0]) cylinder(d = 6, h = 9);
    }
    for (h = holes) translate([h[0], h[1], 1]) cylinder(d = 2.8, h = 10);
    for (p = [[-3, 28], [73, 28]]) translate([p[0], p[1], -1]) hslot(0.1, 4.2, 5);
  }
}


// =====================================================================
// 15. BOOM HANGER (x2)  boom frame, centred on a rail X. The boom hangs
//     from the portal's top cross beam (Z 550..570) by its -Y face, so
//     the trolley (which wraps the +Y face, top and bottom) passes freely.
// =====================================================================
HANG_Z = 50;                         // cross-beam underside, relative to the boom centre
module boom_hanger() {
  y0 = -E / 2;                       // boom -Y face
  difference() {
    union() {
      translate([-22, y0 - 8, -18]) rbox([44, 8, HANG_Z + 18], 3);                      // plate on the boom face
      translate([-22, y0 - 34, HANG_Z - 8]) cube([44, 34, 8]);                           // flange under the cross beam
      for (x = [-22, 18]) hull() {                                                       // gussets
        translate([x, y0 - 8, E + 2]) cube([4, 1, HANG_Z - 8 - E - 2]);
        translate([x, y0 - 33, HANG_Z - 8]) cube([4, 25, 1]);
      }
    }
    for (x = [-11, 11], z = [-10, 10]) translate([x, y0 - 20, z]) rotate([-90, 0, 0]) cylinder(d = M5, h = 30);    // into the boom's 2 slots
    for (y = [y0 - 26, y0 - 14]) translate([0, y, HANG_Z - 20]) cylinder(d = M5, h = 30);                       // up into the cross beam
    for (y = [y0 - 26, y0 - 14]) translate([0, y, HANG_Z - 30]) cylinder(d = M5_HEAD + 0.5, h = 30 - 8 + 0.01);
  }
}

// =====================================================================
//  Print orientation (flat face on the bed) for every part
// =====================================================================
module print_part(name) {
  if (name == "bogie")               bogie();
  if (name == "omega_mount")         rotate([180, 0, 0]) omega_mount();
  if (name == "rail_belt_clamp")     rotate([90, 0, 0]) rail_belt_clamp();
  if (name == "trolley_plate")       rotate([90, 0, 0]) translate([0, -TP_Y0, 0]) trolley_plate();
  if (name == "trolley_yoke")        rotate([180, 0, 0]) translate([0, 0, 40]) trolley_yoke();
  if (name == "rope_sheave")         rotate([90, 0, 0]) rope_sheave();
  if (name == "spreader_sheave")     rotate([90, 0, 0]) spreader_sheave();
  if (name == "hoist_frame")         rotate([180, 0, 0]) translate([0, 0, E]) hoist_frame();
  if (name == "hoist_drum")          rotate([90, 0, 0]) translate([0, 41, 0]) hoist_drum();
  if (name == "trolley_motor_mount") rotate([90, 0, 0]) translate([0, -E / 2, 0]) trolley_motor_mount();
  if (name == "boom_tip_bracket")    rotate([0, -90, 0]) translate([-BOOM_X1, 0, 0]) boom_tip_bracket();
  if (name == "spreader")            spreader();
  if (name == "spreader_guide")      rotate([0, 90, 0]) spreader_guide();
  if (name == "container40")         rotate([180, 0, 0]) translate([0, 0, -30]) container40();
  if (name == "electronics_tray")    electronics_tray();
  if (name == "boom_hanger")         rotate([180, 0, 0]) boom_hanger();
}

// assembly-frame selector (used for the renders)
module asm_part(name) {
  if (name == "bogie") bogie();
  if (name == "omega_mount") omega_mount();
  if (name == "rail_belt_clamp") rail_belt_clamp();
  if (name == "trolley_plate") trolley_plate();
  if (name == "trolley_yoke") trolley_yoke();
  if (name == "rope_sheave") rope_sheave();
  if (name == "spreader_sheave") spreader_sheave();
  if (name == "hoist_frame") hoist_frame();
  if (name == "hoist_drum") hoist_drum();
  if (name == "trolley_motor_mount") trolley_motor_mount();
  if (name == "boom_tip_bracket") boom_tip_bracket();
  if (name == "spreader") spreader();
  if (name == "spreader_guide") spreader_guide();
  if (name == "container40") container40();
  if (name == "electronics_tray") electronics_tray();
  if (name == "boom_hanger") boom_hanger();
}

part = "";
mode = "print";   // "print" or "asm"
if (part != "") { if (mode == "print") print_part(part); else asm_part(part); }

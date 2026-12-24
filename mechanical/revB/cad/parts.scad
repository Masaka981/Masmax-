// =====================================================================
//  PORT-CRANE Rev B: 3D-printed parts (PETG, 0.2 mm layers, 3 perimeters, 15 % infill)
//  Plates and walls are WALL = 3 mm by default; thicker only where a part
//  carries a bearing, an axle or a set screw, thinner only for small pieces.
//  Each module is drawn in its ASSEMBLY frame (comment above it):
//    rail frame    : x from the rail centre, y from the crane centre, z from the rail top
//    crane frame   : world x and z, y from the crane centre
//    trolley frame : x from the trolley centre t, y from the crane centre, world z
//    spreader frame: as trolley, z from the spreader underside
//  print_part(name) lays it flat for slicing.
// =====================================================================
include <params.scad>

// ---------------- helpers ----------------
module rbox(size, r = 2) {
  hull() for (x = [r, size[0] - r], y = [r, size[1] - r]) translate([x, y, 0]) cylinder(r = r, h = size[2], $fn = 24);
}
module cbox(c, s) translate(c - s / 2) cube(s);          // box by centre and size
module slot2d(len, d) { hull() for (s = [-1, 1]) translate([s * len / 2, 0]) circle(d = d); }
module nut_trap(d = M3_NUT, h = 3) cylinder(d = d / cos(30), h = h, $fn = 6);
// set screw into a tube pocket: M3 hole + nut slot, along -z from the outer face at height zt
module set_screw(zt) {
  translate([0, 0, zt - 6]) cylinder(d = M3, h = 8);
  translate([0, 0, zt - JW + 0.4]) rotate([0, 0, 30]) hull() { nut_trap(h = 2.6); translate([0, 20, 0]) nut_trap(h = 2.6); }
}
// thread cleat: D1.5 thread hole along +y through a block, M3 self-tap pilot
// (wind the thread 3 turns round the screw under a washer and tighten)
module thread_hole(len) rotate([-90, 0, 0]) cylinder(d = 1.5, h = len, $fn = 12);
module d_bore(h, d = TT_SH[0] + 0.25, f = TT_SH[1] + 0.2) {
  intersection() { cylinder(d = d, h = h, $fn = 32); translate([-d / 2, -f / 2, 0]) cube([d, f, h]); }
}
// pocket for a horizontal tube along +X (centred): narrow side across, wide side vertical
module pocket_x(len = 200) cube([len, TPW, TPH], center = true);

// ---- TT motor cradle (TT frame): plate on the ENCODER side + sensor post ----
module tt_cradle_solid() {
  translate([-TT_SX - 1, -TT_GB[1] / 2 - 1, TT_GB[2]]) cube([TT_GB[0] + 2, TT_GB[1] + 2, CR_T]);
  translate([-5, SENS_Y - SENS_PCB[2] - WALL, TT_GB[2]]) cube([10, WALL + 2 + SENS_PCB[2] + 6, CR_T]);        // neck to the post
  translate([-5, SENS_Y - SENS_PCB[2] - WALL, TT_GB[2]]) cube([10, WALL, CR_T + 0.5 + 28]);                    // sensor post
}
module tt_cradle_cut() {
  translate([0, 0, TT_GB[2] - 1]) cylinder(d = 8, h = CR_T + 2);                       // shaft + boss
  for (h = TT_HOLES) translate([h[0], h[1], -1]) cylinder(d = M3, h = 40);
  translate([0, SENS_Y + 1, TT_GB[2] + CR_T + 0.5 + 26]) rotate([90, 0, 0]) cylinder(d = 2.8, h = 12);   // sensor board screw
  for (x = [-TT_SX + 4, TT_GB[0] - TT_SX - 5]) translate([x, -6, TT_GB[2] - 1]) cube([1.01, 12, CR_T + 2]);   // (cable tie slots)
}

// =====================================================================
// 1. BOGIE (x4)  rail frame, at y = -+LEG_Y.
//    Two 608 load rollers run on top of the rail tube (M8 axles along X)
//    between two 3 mm cheeks. On the LAND rail four 608 guide rollers run
//    on the rail sides (vertical M8 bolts in hollow bosses); the sea-rail
//    bogies leave them out so the sea side can float. The sill tube passes
//    through, the leg plugs in on top. Land -Y bogie: gantry home switch.
// =====================================================================
GSW = [16, -21, BG_PLATE[1]];        // KW12 corner: lever face toward -y
module bogie() {
  ch = B_W / 2 + 0.6;                // cheek inner face |x|
  difference() {
    union() {
      translate([-28, -32, BG_PLATE[0]]) rbox([56, 64, WALL], 4);                                         // 3 mm plate
      for (s = [-1, 1]) translate([s > 0 ? ch : -ch - WALL, -30, 2]) cube([WALL, 60, BG_PLATE[0] - 2 + 0.01]);   // roller cheeks
      for (s = [-1, 1], y = [-BG_WY, BG_WY]) translate([s * ch, y, B_R]) rotate([0, s * -90, 0]) cylinder(d = RACE_D, h = 0.6);
      for (sx = [-1, 1], y = [-BG_WY, BG_WY]) translate([sx * (W2 + B_R), y, -H2 + B_W / 2 + 0.4]) {      // hollow guide bosses
        cylinder(d = RACE_D, h = 1); translate([0, 0, 1]) cylinder(d = M8 + 2 * WALL, h = BG_PLATE[0] + H2 - B_W / 2 - 1.4 + 0.01);
      }
      cbox([0, 0, BG_PLATE[1] + (TPH + JW) / 2], [2 * JBW, 30, TPH + JW]);                            // sill sleeve
      cbox([0, 0, BG_PLATE[1] + TPH + JW + SOCK / 2], [2 * JBH, 2 * JBW, SOCK]);                        // leg socket (wide side along X)
      translate([GSW[0] - WALL, GSW[1] - 11, BG_PLATE[1]]) cube([WALL, 12, 21]);                         // switch tab
    }
    for (s = [-1, 1]) translate([s * (ch + WALL / 2), 0, 12]) cube([WALL + 2, 22, 13], center = true); // cheek windows
    translate([0, 0, SILL_Z]) rotate([0, 0, 90]) pocket_x();                                            // sill through
    translate([0, 0, BG_PLATE[1] + TPH + JW]) cbox([0, 0, SOCK / 2 + 0.5], [TPH, TPW, SOCK + 1.01]);   // leg socket
    for (y = [-BG_WY, BG_WY]) translate([-40, y, B_R]) rotate([0, 90, 0]) cylinder(d = M8, h = 80);   // load axles
    for (sx = [-1, 1], y = [-BG_WY, BG_WY]) translate([sx * (W2 + B_R), y, -30]) cylinder(d = M8, h = 80);   // guide bolts
    for (y = [-10, 10]) translate([0, y, BG_PLATE[1] + TPH / 2]) rotate([0, 90, 0]) translate([0, 0, -20]) cylinder(d = M4, h = 40);  // sill pins
    translate([0, 0, BG_PLATE[1] + TPH + JW + SOCK / 2]) rotate([0, 90, 0]) translate([0, 0, -20]) cylinder(d = M4, h = 40);   // leg pin
    for (z = [GSW[2] + 5.25, GSW[2] + 5.25 + KW12_HOLES]) translate([GSW[0] - 5, GSW[1] - 5, z]) rotate([0, 90, 0]) cylinder(d = M2, h = 10);
  }
}

// =====================================================================
// 2. RAIL END (x4)  rail frame, at the -Y end of a rail (rail runs +y).
//    The other end uses the same part turned 180 deg about Z. Caps the rail,
//    screws to the base board, and anchors the gantry drive thread in a
//    cleat (one each side, so the drive can be on either side). The post at
//    +x is the striker for the gantry home switch.
// =====================================================================
module rail_end() {
  difference() {
    union() {
      translate([-JBW, -WALL, -TUBE_H]) cube([2 * JBW, SOCK + WALL, TUBE_H + JW]);               // cap
      translate([-44, -WALL, -TUBE_H]) cube([88, 22, WALL]);                                       // foot
      for (s = [-1, 1]) translate([s * -G_TH_X - 4, -WALL, -TUBE_H]) cube([8, 10, TUBE_H + G_TH_Z + 5]);   // thread cleats
      translate([15, 16, -TUBE_H]) cube([9, WALL, TUBE_H + 70]);                                     // home striker
    }
    translate([-TPW / 2, 0, -TUBE_H - 1]) cube([TPW, SOCK + 1, TUBE_H + 1 + CLR]);                     // rail pocket (open bottom)
    for (s = [-1, 1]) {
      translate([s * -G_TH_X, -WALL - 1, G_TH_Z]) thread_hole(20);
      translate([s * -G_TH_X, 2, G_TH_Z]) cylinder(d = 2.8, h = 20);                             // M3 x 12 cleat screw
    }
    for (x = [-28, 28]) translate([x, 8, -TUBE_H - 1]) cylinder(d = 4, h = 10);                   // wood screws
  }
}

// =====================================================================
// 3. GANTRY DRIVE (x2)  rail frame, at the sill centre (y = 0).
//    Clamps the sill tube. A TT motor hangs under the 3 mm cradle plate
//    (encoder disc on top); its capstan is tangent to the drive thread that
//    is fixed at both rail ends, so no idlers are needed. One per rail; the
//    firmware keeps the land and sea motors in step from their encoders.
// =====================================================================
module gantry_drive() {
  pz = G_TT_Z + TT_GB[2];
  x0 = G_CAP_X + TT_SX + 1;          // inner end of the cradle plate (rotated)
  difference() {
    union() {
      cbox([0, 0, SILL_Z], [2 * JBW, 24, 2 * JBH]);                                             // sill sleeve
      translate([G_CAP_X, 0, G_TT_Z]) rotate([0, 0, 180]) tt_cradle_solid();
      translate([x0 - 0.01, -12, pz]) cube([-JBW - x0 + 0.02, 24, CR_T]);                          // bridge
      for (y = [-12, 12 - WALL]) hull() {                                                          // 2 gusset ribs
        translate([x0, y, pz + CR_T - 0.01]) cube([1, WALL, 0.01]);
        translate([-JBW - 1, y, pz + CR_T - 0.01]) cube([1, WALL, SILL_Z + JBH - 3 - pz - CR_T]);
      }
    }
    translate([0, 0, SILL_Z]) rotate([0, 0, 90]) pocket_x();
    translate([0, 0, SILL_Z + JBH]) set_screw(0);
    translate([G_CAP_X, 0, G_TT_Z]) rotate([0, 0, 180]) tt_cradle_cut();
  }
}

// =====================================================================
// 4. TEE  generic: through pocket along X (narrow side across), blind socket below (-Z).
//    tee_top (x4):    leg tops: top tie through, leg plugged in (socket wide side along local y)
//    tee_portal (x4): leg passes through, portal beam plugged in (socket wide side along local x)
// =====================================================================
module tee(sock) {
  difference() {
    union() { cbox([0, 0, 0], [2 * JBH, 2 * JBW, 2 * JBH]); cbox([0, 0, -JBH - SOCK / 2], [sock[0] + 2 * JW, sock[1] + 2 * JW, SOCK]); }
    pocket_x();
    translate([0, 0, -JBH - SOCK - 1]) cbox([0, 0, (SOCK + 1) / 2], [sock[0], sock[1], SOCK + 1.01]);
    translate([0, 0, JBH]) set_screw(0);
    translate([0, -sock[1] / 2 - JW, -JBH - SOCK / 2]) rotate([90, 0, 0]) set_screw(0);
  }
}
module tee_top()    tee([TPW, TPH]);
module tee_portal() tee([TPH, TPW]);

// =====================================================================
// 5. CROSS CLAMP (x4)  generic: tube along X on top, tube along Y CC_DZ (24.55) below.
//    Girder ends onto the end ties.
// =====================================================================
module cross_clamp() {
  difference() {
    union() { cbox([0, 0, 0], [2 * JBH, 2 * JBW, 2 * JBH]); cbox([0, 0, -CC_DZ], [2 * JBW, 2 * JBH, 2 * JBH]); }
    pocket_x();
    translate([0, 0, -CC_DZ]) rotate([0, 0, 90]) pocket_x();
    translate([0, 0, JBH]) set_screw(0);
    translate([JBW, 0, -CC_DZ]) rotate([0, 90, 0]) set_screw(0);
  }
}

// =====================================================================
// 6. GIRDER SADDLE (x4)  crane frame for the +Y leg on the land rail;
//    the leg passes through, the girder lies in an open U (its top stays
//    clear for the trolley wheels) and is pinned by an M4 bolt across.
//    Other legs: turn 180 deg about Z / mirror in X (symmetric part).
// =====================================================================
module girder_saddle() {
  difference() {
    union() {
      cbox([0, LEG_Y, GIRDER_Z], [2 * JBH, 2 * JBW, 2 * JBH]);
      translate([-JBH, GY - JBW, GIRDER_Z - JBH]) cube([2 * JBH, LEG_Y - GY + 0.01, JBH]);
    }
    translate([0, LEG_Y, GIRDER_Z]) cbox([0, 0, 0], [TPH, TPW, 60]);
    translate([0, GY, GIRDER_Z]) pocket_x();
    translate([0, GY - 20, GIRDER_Z - 5]) rotate([-90, 0, 0]) cylinder(d = M4, h = 60);   // M4 x 60 through girder and leg
    translate([JBH, LEG_Y, GIRDER_Z + 5]) rotate([0, 90, 0]) set_screw(0);
  }
}

// =====================================================================
// 7. TROLLEY TRUCK (x2)  trolley frame, the +Y truck (the -Y truck is the
//    same part turned 180 deg about Z). Two flanged 608 wheels (part 8) on
//    cantilevered M8 axles run on the girder top; their inner flanges keep
//    the trolley on gauge. The cross tubes pass through the two blocks.
//    Thread cleats on the inner cheek (used on the +Y truck); home switch
//    at the -X end. The 5 mm cheek carries the cantilever axles.
// =====================================================================
TSW = [-60, 83];                    // KW12 body corner (x, y): lever face toward -X
module trolley_truck() {
  cy = GY - W2 - 0.75 - 2 - 0.6;   // inner cheek outer face (76.9)
  ct = 5;                          // cheek thickness (axle clamp)
  difference() {
    union() {
      translate([-42, 70, TP_Z]) rbox([84, T_OUT_Y - 70, WALL], 4);
      translate([TSW[0], 79, TP_Z]) cube([-42 - TSW[0] + 1, T_OUT_Y - 79, WALL]);                                    // switch arm
      translate([-42, cy - ct, GIRDER_Z + H2 + 1.5]) cube([84, ct, TP_Z - GIRDER_Z - H2 - 1.5 + 0.01]);   // inner cheek
      for (x = [-TW_X, TW_X]) translate([x, cy, TW_Z]) rotate([-90, 0, 0]) cylinder(d = RACE_D, h = GY - 3.5 - cy);   // race boss
      for (x = [-CT_X, CT_X]) translate([x - JBW, 70, TP_Z + WALL - 0.01]) cube([2 * JBW, T_OUT_Y - 70, TPH + JW + 0.01]);
      for (s = [-1, 1]) hull() {                                                                            // thread cleats
        translate([s * 38 - 4, cy - ct - 0.01, THREAD_Z - 8]) cube([8, 0.01, 18]);
        translate([s * 38 - 4, T_ANCH_Y - 2, THREAD_Z - 4]) cube([8, cy - ct - T_ANCH_Y + 2, 8]);
      }
      translate([TSW[0], TSW[1] - WALL, TSW_Z]) cube([10, WALL, TP_Z - TSW_Z + 0.01]);                     // switch tab
    }
    translate([-12, cy - ct - 1, THREAD_Z - 4]) cube([24, ct + 2, TP_Z - THREAD_Z + 1]);                   // cheek window
    for (x = [-CT_X, CT_X]) translate([x, 0, CT_Z]) rotate([0, 0, 90]) pocket_x(300);
    for (x = [-CT_X, CT_X]) translate([x, (70 + T_OUT_Y) / 2, CT_Z + JBH]) set_screw(0);
    for (x = [-TW_X, TW_X]) translate([x, 40, TW_Z]) rotate([-90, 0, 0]) cylinder(d = M8, h = 80);
    for (x = [-TW_X, TW_X]) translate([x, cy - ct - 1, TW_Z]) rotate([-90, 0, 0]) rotate([0, 0, 30]) cylinder(d = M8_NUT / cos(30), h = 4, $fn = 6);
    for (s = [-1, 1]) {
      translate([s * 38 - 6, T_ANCH_Y, THREAD_Z]) rotate([0, 90, 0]) cylinder(d = 1.5, h = 12, $fn = 12);   // thread hole
      translate([s * 38, T_ANCH_Y - 3, THREAD_Z - 9]) cylinder(d = 2.8, h = 14);                            // M3 cleat screw (from below)
    }
    for (z = [TSW_Z + 10.25, TSW_Z + 10.25 + KW12_HOLES]) translate([TSW[0] + 5, TSW[1] - 5, z]) rotate([-90, 0, 0]) cylinder(d = M2, h = 10);
  }
}

// =====================================================================
// 8. TROLLEY WHEEL (x4)  axis along Y, centred on the bearing; the flange
//    is on -y (the girder's inner face side of the +Y truck).
// =====================================================================
module trolley_wheel() {
  rotate([-90, 0, 0]) difference() {
    union() {
      translate([0, 0, -(W2 + 0.75)]) cylinder(r = TW_R, h = W2 + 0.75 + 4.5);
      translate([0, 0, -(W2 + 0.75) - 2]) cylinder(r = TW_FL, h = 2);
      translate([0, 0, -(W2 + 0.75) - 2]) cylinder(r1 = TW_FL, r2 = TW_R, h = 2 + 1.2);
    }
    translate([0, 0, -B_W / 2]) cylinder(d = B608[1] - 0.05, h = 20);              // 608 press fit
    translate([0, 0, -30]) cylinder(d = B608[1] - 3, h = 60);
  }
}

// =====================================================================
// 9. SHEAVE (x6)  grooved tyre pressed on a 608; axis along Y, centred.
// =====================================================================
module sheave() {
  rotate([-90, 0, 0]) difference() {
    rotate_extrude($fn = 72) polygon([[B_R - 0.6, -SHEAVE_W / 2], [SHEAVE_R, -SHEAVE_W / 2], [SHEAVE_R, -3.4], [SHEAVE_PR + 0.3, -0.9], [SHEAVE_PR - 0.2, 0],
                                      [SHEAVE_PR + 0.3, 0.9], [SHEAVE_R, 3.4], [SHEAVE_R, SHEAVE_W / 2], [B_R - 0.6, SHEAVE_W / 2]]);
    translate([0, 0, -B_W / 2]) cylinder(d = B608[1] - 0.05, h = B_W + 0.01);
    translate([0, 0, -10]) cylinder(d = B608[1] - 3, h = 20);
  }
}

// =====================================================================
// 10. CAPSTAN (x3)  TT frame: drive face of the motor at z = 0, capstan
//     below it on the output shaft (D-bore). Helical groove, pitch 1.2 mm,
//     for the 0.6 mm drive thread: 4 wraps + the walk over the full travel.
//     2 gantry + 1 trolley.
// =====================================================================
module capstan() {
  z1 = -0.5;  z0 = z1 - CAP_L - 2;
  difference() {
    union() {
      translate([0, 0, z1 - 1]) cylinder(r = CAP_FL, h = 1);
      translate([0, 0, z0 + 1]) linear_extrude(CAP_L, twist = -360 * CAP_L / CAP_PITCH, slices = round(CAP_L / 0.25), convexity = 4)
        difference() { circle(r = CAP_R + 0.6, $fn = 48); translate([CAP_R + 0.6, 0]) circle(r = 0.6, $fn = 12); }
      translate([0, 0, z0]) cylinder(r = CAP_FL, h = 1);
    }
    translate([0, 0, -TT_SH[2] - 0.5]) d_bore(TT_SH[2] + 1);
    translate([0, 0, z0 - 1]) cylinder(d = 2.6, h = CAP_L - 8);       // core relief (and M3 screw to stop it sliding off)
  }
}

// =====================================================================
// 12. ENCODER DISC (x4)  20 slots; TT frame (disc above the cradle plate).
// =====================================================================
module enc_disc() {
  z0 = TT_GB[2] + CR_T + 0.5;
  difference() {
    union() {
      translate([0, 0, z0]) cylinder(d = 9, h = ENC_Z - z0 + ENC_T);
      translate([0, 0, ENC_Z]) cylinder(d = ENC_D, h = ENC_T, $fn = 80);
    }
    translate([0, 0, z0 - 1]) d_bore(ENC_Z - z0 + 1);
    for (i = [0 : ENC_SLOTS - 1]) rotate(i * 360 / ENC_SLOTS) translate([7.5, -0.9, ENC_Z - 1]) cube([4.6, 1.8, ENC_T + 2]);
  }
}

// =====================================================================
// 13. TROLLEY DRIVE (x1)  crane frame. Slides on the +Y girder behind the
//     hoist (slide it back to tension the trolley thread, then lock the set
//     screw). The TT motor stands under the cradle plate, capstan at the
//     thread height.
// =====================================================================
module trolley_drive() {
  pz = T_TT_Z + TT_GB[2];
  difference() {
    union() {
      cbox([T_CAP_X, GY, GIRDER_Z], [24, 2 * JBW, 2 * JBH]);
      translate([T_CAP_X - 12, GY - JBW, GIRDER_Z + JBH - 0.01]) cube([24, WALL, pz + CR_T - GIRDER_Z - JBH]);         // upright
      translate([T_CAP_X - 12, THREAD_Y + 6, pz]) cube([24, GY - JBW + WALL - THREAD_Y - 6, CR_T]);                   // bridge
      translate([T_CAP_X, THREAD_Y, T_TT_Z]) rotate([0, 0, 180]) tt_cradle_solid();
      for (x = [T_CAP_X - 12, T_CAP_X + 12 - WALL]) hull() {                                                        // gussets
        translate([x, GY - JBW + WALL - 0.01, pz - 0.01]) cube([WALL, 0.01, 0.01]);
        translate([x, GY - JBW + WALL - 0.01, pz - 14]) cube([WALL, 0.01, 14]);
        translate([x, GY - JBW + WALL - 12, pz - 0.01]) cube([WALL, 12, 0.01]);
      }
    }
    translate([0, GY, GIRDER_Z]) pocket_x(400);
    translate([T_CAP_X, GY + JBW, GIRDER_Z]) rotate([-90, 0, 0]) set_screw(0);
    translate([T_CAP_X, THREAD_Y, T_TT_Z]) rotate([0, 0, 180]) tt_cradle_cut();
  }
}

// =====================================================================
// 14. TIP BRACKET (x1)  crane frame, on the sea-end tie: three short rings on
//     the tie joined by a 3 mm strip, the two rope dead-end posts and the
//     fork for the horizontal tip sheave (a standard sheave on a 608).
// =====================================================================
module tip_bracket() {
  tx = TIE_X[1];
  zl = THREAD_Z - SHEAVE_W / 2 - 1;          // lower arm top
  zu = THREAD_Z + SHEAVE_W / 2 + 1;          // upper arm bottom
  xu = TIP_IDLER_X + SHEAVE_R + 2;           // upright behind the sheave
  difference() {
    union() {
      for (y = [-ROPE_Y, ROPE_Y, THREAD_Y]) cbox([tx, y, TIE_Z], [2 * JBW, 10, 2 * JBH]);
      translate([tx - JBW, -ROPE_Y - 5, TIE_Z + TPH / 2]) cube([2 * JBW, THREAD_Y + ROPE_Y + 10, JW]);       // strip
      for (y = [-ROPE_Y, ROPE_Y]) translate([tx - 5, y - WALL, TIE_Z + JBH - 0.01]) cube([10, 2 * WALL, ROPE_Z + 6 - TIE_Z - JBH]);  // rope posts
      translate([xu, THREAD_Y - 5, TIE_Z + JBH - 0.01]) cube([WALL, 10, zu + WALL - TIE_Z - JBH]);         // upright
      for (z = [zl - WALL, zu]) hull() {
        translate([xu, THREAD_Y - 5, z]) cube([WALL, 10, WALL]);
        translate([TIP_IDLER_X, THREAD_Y, z]) cylinder(d = 16, h = WALL);
      }
      translate([TIP_IDLER_X, THREAD_Y, zl - 0.01]) cylinder(d = RACE_D, h = THREAD_Z - B_W / 2 - zl + 0.01);      // inner-race spacers
      translate([TIP_IDLER_X, THREAD_Y, THREAD_Z + B_W / 2]) cylinder(d = RACE_D, h = zu - THREAD_Z - B_W / 2 + 0.01);
    }
    translate([tx, 0, TIE_Z]) rotate([0, 0, 90]) pocket_x(300);
    translate([tx, THREAD_Y, TIE_Z - JBH]) rotate([180, 0, 0]) set_screw(0);
    for (y = [-ROPE_Y, ROPE_Y]) {
      translate([tx - 10, y, ROPE_Z]) rotate([0, 90, 0]) cylinder(d = 1.6, h = 30);            // rope hole
      translate([tx, y - 10, ROPE_Z - 4]) rotate([-90, 0, 0]) cylinder(d = 2.8, h = 20);       // M3 pinch screw
    }
    translate([TIP_IDLER_X, THREAD_Y, THREAD_Z - 30]) cylinder(d = M8, h = 60);
  }
}

// =====================================================================
// 15. HOIST BLOCK (x2)  crane frame, +Y girder at HOIST_X (the -Y one is
//     the same part turned 180 deg about the X axis). Slides on the girder,
//     holds a 608 for the drum shaft (drill the girder D9 through both
//     walls). The 3 mm rib on top is the trolley home striker.
// =====================================================================
HB_HOLES = [[-9, -15], [9, -15], [-9, 15], [9, 15]];     // (x, z) from the shaft
module hoist_block() {
  difference() {
    union() {
      cbox([HOIST_X, GY, GIRDER_Z], [24, 2 * JBW, 2 * JBH]);
      translate([HOIST_X - 14, HB_Y - 0.01, GIRDER_Z - 19]) rbox([28, HB_F - HB_Y + 0.01, 38], 4);
      translate([HOIST_X + 12, GY - 10, GIRDER_Z + JBH - 0.01]) cube([WALL, 20, 12]);
    }
    translate([0, GY, GIRDER_Z]) pocket_x(400);
    translate([HOIST_X - 6, GY, GIRDER_Z + JBH]) set_screw(0);
    translate([HOIST_X, 0, GIRDER_Z]) rotate([-90, 0, 0]) cylinder(d = 10, h = 200);
    translate([HOIST_X, HB_F - B_W, GIRDER_Z]) rotate([-90, 0, 0]) cylinder(d = B608[1] + 0.1, h = 10);
    translate([HOIST_X, HB_Y - 1, GIRDER_Z]) rotate([-90, 0, 0]) cylinder(d = 16, h = 10);
    for (h = HB_HOLES) translate([HOIST_X + h[0], HB_Y - 2, GIRDER_Z + h[1]]) rotate([-90, 0, 0]) {
      cylinder(d = M3, h = 20); translate([0, 0, -1]) rotate([0, 0, 30]) nut_trap(h = 3.6);
    }
  }
}

// =====================================================================
// 16. HOIST DRUM (x1)  crane frame. On the M8 threaded-rod shaft, locked by
//     two M8 nuts in hex pockets at the ends; hollow in between (3 mm wall).
//     Two winding zones, rope ends tied through the D1.6 holes at y -+ROPE_Y.
// =====================================================================
module hoist_drum() {
  difference() {
    union() {
      translate([HOIST_X, -44, DRUM_Z]) rotate([-90, 0, 0]) cylinder(r = DRUM_PR - 0.2, h = 88);
      for (y = [-46, -21, 19, 44]) translate([HOIST_X, y, DRUM_Z]) rotate([-90, 0, 0]) cylinder(r = 15, h = 2);
    }
    translate([HOIST_X, -60, DRUM_Z]) rotate([-90, 0, 0]) cylinder(d = M8, h = 120);
    for (y = [-46.01, 46 - 7]) translate([HOIST_X, y, DRUM_Z]) rotate([-90, 0, 0]) rotate([0, 0, 30]) cylinder(d = M8_NUT / cos(30), h = 7.01, $fn = 6);
    translate([HOIST_X, -46 + 7 + WALL, DRUM_Z]) rotate([-90, 0, 0]) cylinder(r = DRUM_PR - 0.2 - WALL, h = 92 - 2 * (7 + WALL));   // hollow core
    for (y = [-ROPE_Y, ROPE_Y]) translate([HOIST_X - 20, y, DRUM_Z + 7.4]) rotate([0, 90, 0]) cylinder(d = 1.6, h = 40);
  }
}

// =====================================================================
// 17. HOIST MOTOR MOUNT (x1)  crane frame: bolts to the +Y hoist block;
//     TT motor (encoder side out) drives the shaft through the coupler.
// =====================================================================
module hoist_motor_mount() {
  pz = HM_TT_Y + TT_GB[2];
  difference() {
    union() {
      translate([HOIST_X - 14, HB_F, GIRDER_Z - 19]) cube([28, WALL, 38]);
      for (x = [HOIST_X - 14, HOIST_X + 14 - WALL]) translate([x, HB_F, GIRDER_Z - 19]) cube([WALL, pz + CR_T - HB_F, 38]);
      translate([HOIST_X - 14, pz, GIRDER_Z - TT_SX - 1]) cube([28, CR_T, TT_GB[0] + 2]);
      translate([HOIST_X, HM_TT_Y, GIRDER_Z]) multmatrix([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]) tt_cradle_solid();
    }
    translate([HOIST_X, HB_F - 1, GIRDER_Z]) rotate([-90, 0, 0]) cylinder(d = 20, h = 10);
    for (h = HB_HOLES) translate([HOIST_X + h[0], HB_F - 1, GIRDER_Z + h[1]]) rotate([-90, 0, 0]) cylinder(d = M3, h = 10);
    for (x = [HOIST_X - 15, HOIST_X + 14 - WALL - 1]) translate([x, HB_F + WALL + 4, GIRDER_Z - 12]) cube([WALL + 2, pz - HB_F - WALL - 8, 24]);   // side windows
    translate([HOIST_X, HM_TT_Y, GIRDER_Z]) multmatrix([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]) tt_cradle_cut();
  }
}

// =====================================================================
// 18. SHAFT COUPLER (x1)  crane frame: TT D-shaft to the M8 rod.
// =====================================================================
module shaft_coupler() {
  y0 = HB_F + 0.5;
  translate([HOIST_X, 0, GIRDER_Z]) rotate([-90, 0, 0]) difference() {
    translate([0, 0, y0]) cylinder(d = 16, h = HM_TT_Y - 0.5 - y0);
    translate([0, 0, y0 - 1]) cylinder(d = 8.3, h = 11);
    translate([0, 0, HM_TT_Y - TT_SH[2]]) d_bore(10);
    for (z = [y0 + 5, HM_TT_Y - 4]) translate([0, 0, z]) rotate([0, 90, 0]) {
      cylinder(d = M3, h = 10); translate([0, 0, 4]) rotate([0, 0, 30]) hull() { nut_trap(h = 2.6); translate([-10, 0, 0]) nut_trap(h = 2.6); }
    }
  }
}

// =====================================================================
// 19. HOIST LIMIT (x1) + 20. LIMIT SLIDER (x1)  crane frame, on the -Y hoist
//     block. A screw limit switch as on real hoists: the M8 nut in the
//     slider rides the threaded drum shaft, the tail in the slot stops it
//     turning, so it walks 1.25 mm per drum turn and presses the KW12 when
//     the spreader reaches the top. Set the trip height by turning the
//     slider on the rod before you fit the tail into the slot.
// =====================================================================
LIM_Y = [-(HB_F), -170];
module hoist_limit() {
  difference() {
    union() {
      translate([HOIST_X - 14, LIM_Y[0] - WALL, GIRDER_Z - 19]) cube([28, WALL, 49]);
      translate([HOIST_X - 8, LIM_Y[1], GIRDER_Z + 24]) cube([16, LIM_Y[0] - LIM_Y[1], 6]);       // guide bar
      translate([HOIST_X - 8, LIM_Y[1], GIRDER_Z]) cube([16, WALL, 30]);                            // end wall
      translate([HOIST_X + 3.2, LIM_Y[1], GIRDER_Z + 4]) cube([WALL, 14, 26]);                     // switch tab
    }
    translate([HOIST_X, LIM_Y[0] - 10, GIRDER_Z]) rotate([-90, 0, 0]) cylinder(d = 12, h = 20);
    for (h = HB_HOLES) translate([HOIST_X + h[0], LIM_Y[0] - 10, GIRDER_Z + h[1]]) rotate([-90, 0, 0]) cylinder(d = M3, h = 20);
    translate([HOIST_X - 2.4, LIM_Y[1] + 4, GIRDER_Z + 23]) cube([4.8, LIM_Y[0] - LIM_Y[1] - 12, 8]);  // tail slot
    for (z = [GIRDER_Z + 10.25, GIRDER_Z + 10.25 + KW12_HOLES]) translate([HOIST_X, LIM_Y[1] + 9, z]) rotate([0, 90, 0]) cylinder(d = M2, h = 10);
  }
}
LIMIT_SLIDER_Y = -132;               // drawn at about mid travel
module limit_slider() {
  translate([HOIST_X, LIMIT_SLIDER_Y, GIRDER_Z]) difference() {
    union() { cbox([0, 0, 2], [16, 10, 20]); cbox([0, 0, 20], [4, 8, 18]); }
    rotate([90, 0, 0]) translate([0, 0, -10]) cylinder(d = M8 + 0.6, h = 20);
    rotate([90, 0, 0]) translate([0, 0, -3.5]) rotate([0, 0, 30]) cylinder(d = (M8_NUT - 1.6) / cos(30), h = 7, $fn = 6);
  }
}

// =====================================================================
// 21. SHEAVE HANGER (x4)  trolley frame, on the +X cross tube at y = +16.
//     A-frame of two 3 mm legs from the tube sleeve to the axle boss; the
//     M8 axle carries a sheave outboard of each hanger.
// =====================================================================
module sheave_hanger() {
  t = 10;
  difference() {
    union() {
      cbox([CT_X, 16, CT_Z], [2 * JBW, t, 2 * JBH]);
      for (s = [-1, 1]) hull() {
        translate([CT_X + s * (JBW - WALL / 2), 16, CT_Z - JBH + 1]) cube([WALL, t, 2], center = true);
        translate([CT_X, 16 - t / 2, SHEAVE_Z]) rotate([-90, 0, 0]) cylinder(d = 8, h = t);
      }
      translate([CT_X, 16 - t / 2, SHEAVE_Z]) rotate([-90, 0, 0]) cylinder(d = 18, h = t);
      translate([CT_X, 16 + t / 2 - 0.01, SHEAVE_Z]) rotate([-90, 0, 0]) cylinder(d = RACE_D + 2, h = ROPE_Y - B_W / 2 - 16 - t / 2 + 0.01);   // spacer to the inner race
    }
    translate([CT_X, 0, CT_Z]) rotate([0, 0, 90]) pocket_x(300);
    translate([CT_X, 16, CT_Z + JBH]) set_screw(0);
    translate([CT_X, -10, SHEAVE_Z]) rotate([-90, 0, 0]) cylinder(d = M8, h = 60);
    translate([CT_X, 16 - t / 2 - 0.01, SHEAVE_Z]) rotate([-90, 0, 0]) rotate([0, 0, 30]) cylinder(d = M8_NUT / cos(30), h = 6.5, $fn = 6);
  }
}

// =====================================================================
// 22. SPREADER (x1)  spreader frame. 3 mm plate; an MG996R servo hangs
//     upside down in the middle, its tabs screwed onto ledges of the inner
//     sheave cheeks. Two 608 sheaves on M8 axles ABOVE the servo, so the
//     spreader's centre of mass hangs below the axle line and it stays level.
//     The servo drives the two twistlocks (y -+TL_Y) through parallelogram
//     links; KW12 "landed" switch at -Y with its lever through the plate.
// =====================================================================
LSW = [8.6, -68];                    // landed switch body corner (x, y)
module ycheek(y0, t) hull() {
  translate([-7, y0, WALL - 0.01]) cube([14, t, 1]);
  translate([0, y0, SP_AXLE_Z]) rotate([-90, 0, 0]) cylinder(r = 7, h = t);
}
module spreader() {
  tz = SV_Z + MG[2] - MG_TAB[2] - MG_TAB[1];     // tab face on the ledge (21.9)
  yi = ROPE_Y - SHEAVE_W / 2 - 1;                // inner cheek face toward the sheave (30.5)
  yo = ROPE_Y + SHEAVE_W / 2 + 1;                // outer cheek face (41.5)
  yl = MG[0] / 2 + 1;                            // ledge starts just past the servo body
  difference() {
    union() {
      translate([-SP_W / 2, -SP_L / 2, 0]) rbox([SP_W, SP_L, WALL], 3);
      for (s = [-1, 1]) {
        translate([-10.5, s > 0 ? yl : -yi, WALL - 0.01]) cube([21, yi - yl, tz - WALL + 0.01]);     // servo ledge
        mirror([0, s > 0 ? 0 : 1, 0]) { ycheek(yi - WALL, WALL); ycheek(yo, WALL); }
        translate([0, s * yi, SP_AXLE_Z]) rotate([s * -90, 0, 0]) cylinder(d = RACE_D, h = ROPE_Y - B_W / 2 - yi);
        translate([0, s * yo, SP_AXLE_Z]) rotate([s * 90, 0, 0]) cylinder(d = RACE_D, h = yo - ROPE_Y - B_W / 2);
      }
      for (y = [-TL_Y, TL_Y]) translate([0, y, 0]) cylinder(d = 12, h = 5.5);
      translate([LSW[0] - WALL, LSW[1], 0]) cube([WALL, 20, 14]);                                    // switch tab
    }
    for (y = [-TL_Y, TL_Y]) translate([0, y, -1]) cylinder(d = 6.4, h = 10);
    translate([0, -60, SP_AXLE_Z]) rotate([-90, 0, 0]) cylinder(d = M8, h = 120);                   // M8 axles
    for (x = [-MG_HOLES[1] / 2, MG_HOLES[1] / 2], y = [-MG_HOLES[0] / 2, MG_HOLES[0] / 2]) translate([x, y, tz - 10]) cylinder(d = 2.5, h = 11);   // tab screws
    translate([-8, -yi + 2, WALL + 2]) cube([16, yi - yl - 4, tz - WALL - 5]);                    // hollow ledges
    translate([-8, yl + 2, WALL + 2]) cube([16, yi - yl - 4, tz - WALL - 5]);
    translate([LSW[0] + 1.4, LSW[1] + 2, -1]) cube([4, 16, 7]);                                   // lever slot
    for (y = [LSW[1] + 5.25, LSW[1] + 5.25 + KW12_HOLES]) translate([LSW[0] - 5, y, 9]) rotate([0, 90, 0]) cylinder(d = M2, h = 10);
    translate([-9, -16, -1]) cylinder(d = 4, h = 10);                                              // cable
    for (x = [-11, 11], y = [-68, 68]) translate([x, y, -1]) cylinder(d = 1.8, h = 10);           // guide clip screws
  }
}

// 23. SPREADER GUIDE CLIP (x4)  spreader frame, +X +Y corner (as Rev A).
module spreader_guide() {
  difference() {
    union() {
      translate([6, 63, 4]) cube([9, 9.5, 2.4]);
      translate([15, 63, -6]) cube([1.6, 9.5, 12.4]);
      translate([6, 72.5, -6]) cube([10.6, 1.6, 12.4]);
    }
    translate([11, 68, 0]) cylinder(d = 2.3, h = 20);
    translate([14.2, 62, -7]) rotate([0, -20, 0]) cube([2, 12, 5]);
  }
}

// 24. TWISTLOCK (x2)  spreader frame at y = +TL_Y, unlocked (head along X).
//     T-head under the container roof, D-flat top for the crank.
module twistlock() {
  translate([0, TL_Y, 0]) difference() {
    union() {
      translate([-5.5, -2.8, -5]) cube([11, 5.6, 3]);
      translate([0, 0, -2.01]) cylinder(d = 6, h = LOCK_Z + WALL + 2.01, $fn = 32);
    }
    translate([-5, 2.2, 5.6]) cube([10, 5, 10]);                                     // D flat for the crank
    translate([0, 0, LOCK_Z - 3]) cylinder(d = 1.8, h = 10);                         // M2 retaining screw
  }
}
// 25. LOCK CRANK (x2)  spreader frame at y = +TL_Y, shown unlocked (arm at -45 deg).
module lock_crank() {
  translate([0, TL_Y, 0]) rotate([0, 0, -45]) difference() {
    union() {
      translate([0, 0, 5.6]) cylinder(d = 10, h = LOCK_Z + WALL - 5.6);
      hull() { translate([0, 0, LOCK_Z]) cylinder(d = 8, h = WALL); translate([HORN_R, 0, LOCK_Z]) cylinder(d = 6, h = WALL); }
    }
    rotate([0, 0, 45]) intersection() { translate([0, 0, 5]) cylinder(d = 6.3, h = 10); translate([-5, -5, 5]) cube([10, 2.2 + 5 + 0.15, 10]); }
    translate([HORN_R, 0, 0]) cylinder(d = 2.1, h = 20);
  }
}
// 26. LOCK LINK (x1 + x1)  spreader frame, unlocked position, for the side
//     whose horn pin is at y = hy: lock_link (+Y side, long) and lock_link_b
//     (-Y side, short; the servo shaft is 10 mm off centre).
module lock_link(hy = SP_HY) {
  a = -45; p = [HORN_R * cos(a), HORN_R * sin(a)];
  translate([p[0], p[1], LOCK_Z - WALL - 0.2]) difference() {
    hull() { translate([0, hy, 0]) cylinder(d = 6, h = WALL); translate([0, TL_Y, 0]) cylinder(d = 6, h = WALL); }
    for (y = [hy, TL_Y]) translate([0, y, -1]) cylinder(d = 2.3, h = WALL + 2);
  }
}

// =====================================================================
// 27. CONTAINER 40 ft 1:87 (any number)  bottom centre. Two twistlock slots
//     in the roof at y -+TL_Y.
// =====================================================================
module container40() {
  L = 139; W = 28; H = 30; w = 1.6;
  difference() {
    translate([-W / 2, -L / 2, 0]) cube([W, L, H]);
    translate([-W / 2 + w, -L / 2 + w, -1]) cube([W - 2 * w, L - 2 * w, H - w + 1]);
    for (y = [-TL_Y, TL_Y]) translate([0, y, H - w - 1]) linear_extrude(4) slot2d(6, 6.6);
    for (y = [-L / 2 + 6 : 3 : L / 2 - 6]) for (x = [-W / 2 - 0.5, W / 2 - 0.1]) translate([x, y, 3]) cube([0.6, 1.4, H - 6]);
  }
}

// =====================================================================
// 28. ELECTRONICS TRAY (x1)  Arduino Mega 2560 + half-size breadboard
//     (2 x TB6612FNG, buck converter); 3 mm frame with windows, screws to
//     the base board.
// =====================================================================
module electronics_tray() {
  holes = [[13.97, 2.54], [15.24, 50.8], [66.04, 7.62], [66.04, 35.56], [90.17, 50.8], [96.52, 2.54]];
  difference() {
    union() {
      translate([-8, -8, 0]) rbox([118, 135, WALL], 4);
      for (h = holes) translate([h[0], h[1], 0]) cylinder(d = 6, h = 9);
      translate([-2, 60, 0]) difference() { cube([88, 61, 6]); translate([2, 2, 2]) cube([84, 57, 6]); }   // breadboard pocket
    }
    for (h = holes) translate([h[0], h[1], 1]) cylinder(d = 2.8, h = 10);
    for (p = [[-3, 30], [105, 30], [-3, 110], [105, 110]]) translate([p[0], p[1], -1]) cylinder(d = 4.2, h = 5);
    for (w = [[22, 8, 38, 38], [72, 13, 14, 33], [4, 66, 78, 49]]) translate([w[0], w[1], -1]) rbox([w[2], w[3], 10], 4);   // windows
  }
}

// =====================================================================
//  Print orientation
// =====================================================================
module print_part(name) {
  if (name == "bogie")             rotate([180, 0, 0]) bogie();
  if (name == "rail_end")          rail_end();
  if (name == "gantry_drive")      gantry_drive();
  if (name == "tee_top")           tee_top();
  if (name == "tee_portal")        tee_portal();
  if (name == "cross_clamp")       cross_clamp();
  if (name == "girder_saddle")     rotate([90, 0, 0]) girder_saddle();
  if (name == "trolley_truck")     rotate([180, 0, 0]) trolley_truck();
  if (name == "trolley_wheel")     rotate([90, 0, 0]) trolley_wheel();
  if (name == "sheave")            rotate([90, 0, 0]) sheave();
  if (name == "capstan")           rotate([180, 0, 0]) capstan();
  if (name == "enc_disc")          rotate([180, 0, 0]) enc_disc();
  if (name == "trolley_drive")     trolley_drive();
  if (name == "tip_bracket")       rotate([0, 90, 0]) tip_bracket();
  if (name == "hoist_block")       rotate([-90, 0, 0]) hoist_block();
  if (name == "hoist_drum")        rotate([90, 0, 0]) hoist_drum();
  if (name == "hoist_motor_mount") rotate([0, 90, 0]) hoist_motor_mount();
  if (name == "shaft_coupler")     rotate([90, 0, 0]) shaft_coupler();
  if (name == "hoist_limit")       rotate([-90, 0, 0]) hoist_limit();
  if (name == "limit_slider")      rotate([90, 0, 0]) limit_slider();
  if (name == "sheave_hanger")     rotate([90, 0, 0]) sheave_hanger();
  if (name == "spreader")          spreader();
  if (name == "spreader_guide")    rotate([0, 90, 0]) spreader_guide();
  if (name == "twistlock")         twistlock();
  if (name == "lock_crank")        rotate([180, 0, 0]) lock_crank();
  if (name == "lock_link")         lock_link(SP_HY);
  if (name == "lock_link_b")       lock_link(-SP_HY);
  if (name == "container40")       rotate([180, 0, 0]) container40();
  if (name == "electronics_tray")  electronics_tray();
}
module asm_part(name) {
  if (name == "bogie") bogie();
  if (name == "rail_end") rail_end();
  if (name == "gantry_drive") gantry_drive();
  if (name == "tee_top") tee_top();
  if (name == "tee_portal") tee_portal();
  if (name == "cross_clamp") cross_clamp();
  if (name == "girder_saddle") girder_saddle();
  if (name == "trolley_truck") trolley_truck();
  if (name == "trolley_wheel") trolley_wheel();
  if (name == "sheave") sheave();
  if (name == "capstan") capstan();
  if (name == "enc_disc") enc_disc();
  if (name == "trolley_drive") trolley_drive();
  if (name == "tip_bracket") tip_bracket();
  if (name == "hoist_block") hoist_block();
  if (name == "hoist_drum") hoist_drum();
  if (name == "hoist_motor_mount") hoist_motor_mount();
  if (name == "shaft_coupler") shaft_coupler();
  if (name == "hoist_limit") hoist_limit();
  if (name == "limit_slider") limit_slider();
  if (name == "sheave_hanger") sheave_hanger();
  if (name == "spreader") spreader();
  if (name == "spreader_guide") spreader_guide();
  if (name == "twistlock") twistlock();
  if (name == "lock_crank") lock_crank();
  if (name == "lock_link") lock_link(SP_HY);
  if (name == "lock_link_b") lock_link(-SP_HY);
  if (name == "container40") container40();
  if (name == "electronics_tray") electronics_tray();
}

part = "";
mode = "print";
if (part != "") { if (mode == "print") print_part(part); else asm_part(part); }

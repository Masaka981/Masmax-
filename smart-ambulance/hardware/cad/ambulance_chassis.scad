/* Smart ambulance, Phase 1: 1:18 tabletop chassis with a 2-axis leveling patient deck.
   Units: mm. X forward, Y left, Z up. Origin: on the table, below the deck pivot.

   Show the assembly:   open in OpenSCAD and press F5
   Export everything:   hardware/build.sh
   Bought parts (wheels, servos, joints, boards) are drawn for reference only. */

part = "assembly";   // assembly | base | bracket | deck | tray | clip | body | clash
demo_roll  = 0;      // tilt the deck in the assembly view, degrees
demo_pitch = 0;
show_body  = false;

/* [Overall] */
L = 300;  W = 120;  T = 4;          // base plate
wheel_d = 40;  wheel_w = 12;
axle_d = 3;    track = 104;         // wheel centre to wheel centre
wheelbase = 190;
base_z = 24;                        // table to the bottom of the base plate

/* [Leveling: must match firmware Config.h] */
horn        = 14;                   // HORN_MM
roll_lever  = 35;                   // ROLL_LEVER_MM
pitch_lever = 45;                   // PITCH_LEVER_MM

/* [Heights above the base plate] */
pivot_h = 54;                       // centre of the universal joint
axis_z  = 25;                       // servo shafts
ujoint  = 12;                       // half length of the universal joint

/* [Patient deck] */
deck_l = 150;  deck_w = 90;  deck_t = 3;
tray_l = 130;  tray_w = 60;
damper_h = 8;                       // M3 rubber standoffs

/* [Servo: SG90 / MG90S] */
servo_l = 23.2;  servo_w = 12.6;    // body with clearance
servo_hole = 28;                    // screw spacing
shaft_off = 5.7;                    // shaft from the middle of the body
horn_plane = 11;                    // bracket face to the middle of the horn
clear = 0.3;
$fn = 40;

base_top = base_z + T;
piv = [0, 0, base_top + pivot_h];
rod_len = pivot_h - axis_z;         // pushrod, ball centre to ball centre
echo(str("Pushrod length, ball centre to ball centre: ", rod_len, " mm"));

module rounded(l, w, h, r = 8)
  linear_extrude(h) offset(r) square([l - 2*r, w - 2*r], center = true);
module hole(d, h = 40) translate([0, 0, -h/2]) cylinder(d = d, h = h);

// ---------- Parts to print or cut ----------
module base() difference() {
  union() {
    rounded(L, W, T);
    for (x = [-wheelbase/2, wheelbase/2], y = [-34, 34])     // axle carriers, below
      translate([x - 6, y - 4, -9]) cube([12, 8, 9.01]);
    translate([0, 0, T - 0.01]) cylinder(d1 = 20, d2 = 11, h = pivot_h - ujoint);  // pivot post
  }
  for (x = [-wheelbase/2, wheelbase/2]) {
    translate([x, 0, wheel_d/2 - base_z]) rotate([90, 0, 0]) hole(axle_d + clear, 200);
    for (s = [-1, 1])                                        // wheel arches
      translate([x, s * track/2, 0]) cube([wheel_d + 8, wheel_w + 6, 30], center = true);
  }
  translate([0, 0, T + pivot_h - ujoint - 25]) cylinder(d = 4.1, h = 40);  // 4 mm rod, glued
  // Arduino Uno at the back, USB socket towards the rear doors
  for (p = [[14, 2.5], [15.3, 50.8], [66.1, 7.6], [66.1, 35.5]])
    translate([-128 + p[0], -26.7 + p[1], 0]) hole(3.2);
  at_brackets() for (x = [-14, 14]) translate([x, 14, 0]) hole(3.2);
  for (x = [-24, -8.5]) translate([x, -28, 0]) hole(2.7);    // chassis IMU
  translate([-wheelbase/2, 0, 0]) cube([32, 9, 30], center = true);  // encoder disc
  translate([66, -30, 0]) hole(8);                           // cables
  for (y = [-22, 22]) translate([122, y, 0]) cube([4, 16, 30], center = true); // battery strap
}

// Bracket frame: shaft along -Y at x = 0, front face at y = 0, horn plane at y = -horn_plane.
module at_roll()  translate([-horn_plane, roll_lever - horn, 0]) rotate(90) children();
module at_pitch() translate([pitch_lever - horn, horn_plane, 0]) children();
module at_brackets() { at_roll() children(); at_pitch() children(); }

module bracket() difference() {     // print two, face down
  union() {
    translate([-20, 0, 0]) cube([40, 22, 4]);
    translate([-20, 0, 0]) cube([40, 3, 40]);
    for (x = [-20, 17]) hull() {
      translate([x, 0, 0]) cube([3, 22, 4]);  translate([x, 0, 0]) cube([3, 3, 30]);
    }
  }
  translate([-servo_w/2, -1, axis_z - shaft_off - servo_l/2]) cube([servo_w, 10, servo_l]);
  for (s = [-1, 1]) translate([0, 0, axis_z - shaft_off + s * servo_hole/2])
    rotate([90, 0, 0]) hole(1.8, 14);
  for (x = [-14, 14]) translate([x, 14, 0]) { hole(3.2); translate([0, 0, 4]) cylinder(d = 5.8, h = 30); }
}

module deck() difference() {        // origin = pivot
  union() {
    translate([0, 0, ujoint]) rounded(deck_l, deck_w, deck_t);
    for (p = [[0, roll_lever], [pitch_lever, 0]])            // carry the ball studs at pivot height
      translate([p[0], p[1], 4]) cylinder(d1 = 7, d2 = 12, h = ujoint - 3.99);
  }
  hole(4.2, 60);                                             // M4 screw into the universal joint
  for (p = [[0, roll_lever], [pitch_lever, 0]]) translate([p[0], p[1], 0]) hole(1.8, 60);
  for (x = [-55, 55], y = [-36, 36]) translate([x, y, 0]) hole(3.2, 60);  // rubber standoffs
}

// Stretcher tray: rides on four rubber standoffs, which absorb what the servos are too slow for.
module tray() translate([0, 0, ujoint + deck_t + damper_h]) difference() {
  union() {
    rounded(tray_l, tray_w, 2);
    difference() { rounded(tray_l, tray_w, 9); translate([0, 0, -1]) rounded(tray_l - 4, tray_w - 4, 20, 6); }
    for (x = [-55, 55], s = [-1, 1]) translate([x, s * 34, 1]) cube([12, 14, 2], center = true);
  }
  for (x = [-55, 55], y = [-36, 36]) translate([x, y, 0]) hole(3.2);
  for (y = [-7.75, 7.75]) translate([54, y, 0]) hole(2.7);                 // deck IMU, head end
  for (x = [-40, 10], s = [-1, 1]) translate([x, s * 25, 0]) cube([14, 3, 10], center = true); // straps
}

module clip() difference() {        // phone holder jaw: print two; phones up to 11 mm thick
  cube([30, 22, 20]);
  translate([-1, 5, 5]) cube([40, 11.5, 20]);
  translate([15, 10.7, 0]) hole(3.2);
}

module shell_shape(t) rotate([90, 0, 0]) linear_extrude(W - 2*t, center = true) offset(delta = -t)
  polygon([[-L/2, -t], [L/2, -t], [L/2, 44], [L/2 - 14, 52], [L/2 - 52, 120], [-L/2, 120]]);
module body() difference() {        // lift-off shell, 2 mm wall, open underneath
  shell_shape(0);
  shell_shape(2);
  translate([0, 0, -1]) cube([L - 4, W - 4, 6], center = true);
  for (s = [-1, 1]) translate([-35, s * W/2, 74]) cube([150, 10, 62], center = true);  // see the deck
  translate([-L/2, 0, 62]) cube([10, 88, 86], center = true);                          // rear doors
  translate([L/2 - 33, 0, 86]) rotate([0, 60.8, 0]) cube([52, 94, 16], center = true); // windscreen
  for (x = [-wheelbase/2, wheelbase/2])
    translate([x, 0, wheel_d/2 - base_top]) rotate([90, 0, 0]) cylinder(d = wheel_d + 8, h = 200, center = true);
  for (y = [-38, 38]) translate([-20, y, 120]) hole(3.2, 10);                          // phone clips
}

// ---------- Bought parts ----------
module servo_unit(horn_deg) translate([0, 0, axis_z]) {     // in the bracket frame
  color("#2b6cb0") {
    translate([-6, -6.5, -shaft_off - 11.3]) cube([12, 22.5, 22.6]);
    translate([-6, -2.4, -shaft_off - 16.2]) cube([12, 2.4, 32.4]);
  }
  color("white") rotate([0, -horn_deg, 0]) translate([-3, -horn_plane - 1, -2.5]) cube([horn + 5, 2, 5]);
}
module rod(a, b) color("#c0392b") hull() { translate(a) sphere(d = 4); translate(b) sphere(d = 4); }

module tilt() translate(piv) rotate([0, demo_pitch, 0]) rotate([demo_roll, 0, 0]) children();
function tilted(p) = let (r = demo_roll, q = demo_pitch,
    a = [p[0], p[1]*cos(r) - p[2]*sin(r), p[1]*sin(r) + p[2]*cos(r)])
    piv + [a[0]*cos(q) + a[2]*sin(q), a[1], -a[0]*sin(q) + a[2]*cos(q)];
// Horn angles as in firmware/AmbulanceChassis/Leveling.h (pitch: nose down is positive)
hr =  asin(roll_lever  * sin(demo_roll)  / horn);
hp = -asin(pitch_lever * sin(demo_pitch) / horn);

module fixed() {
  color("#dfe6ee") translate([0, 0, base_z]) base();
  translate([0, 0, base_top]) {
    color("#aebccb") at_brackets() bracket();
    at_roll() servo_unit(hr);
    at_pitch() servo_unit(hp);
    color("#0a7f86") translate([-128, -26.7, 8]) cube([68.6, 53.4, 12]);   // Uno on 8 mm spacers
    color("#444") translate([88, -32, 0]) cube([58, 64, 16]);              // 4x AA holder
    color("#7b3fa0") translate([-27, -36, 2]) cube([21, 16, 3]);           // chassis IMU
  }
}
module moving() tilt() {
  color("#f6c915") deck();
  color("white") tray();
  color("#7b3fa0") translate([46, -10.5, ujoint + deck_t + damper_h + 3]) cube([16, 21, 3]);
  color("#222") for (x = [-55, 55], y = [-36, 36])
    translate([x, y, ujoint + deck_t]) cylinder(d = 8, h = damper_h);
}
module assembly() {
  fixed(); moving();
  color("#8a8f96") translate(piv) { translate([0, 0, -ujoint]) cylinder(d = 9, h = ujoint - 2); sphere(d = 8); }
  color("#8a8f96") tilt() translate([0, 0, 2]) cylinder(d = 9, h = ujoint - 2.2);
  for (x = [-wheelbase/2, wheelbase/2]) {
    color("silver") translate([x, 0, wheel_d/2]) rotate([90, 0, 0]) cylinder(d = axle_d, h = track + wheel_w, center = true);
    color("#222") for (s = [-1, 1]) translate([x, s * track/2, wheel_d/2]) rotate([90, 0, 0])
      cylinder(d = wheel_d, h = wheel_w, center = true);
  }
  color("#111") translate([-wheelbase/2, 0, wheel_d/2]) rotate([90, 0, 0]) cylinder(d = 26, h = 1.5, center = true); // encoder disc
  s_r = [0, roll_lever - horn, base_top + axis_z];
  s_p = [pitch_lever - horn, 0, base_top + axis_z];
  rod(s_r + horn * [0, cos(hr), sin(hr)], tilted([0, roll_lever, 0]));
  rod(s_p + horn * [cos(hp), 0, sin(hp)], tilted([pitch_lever, 0, 0]));
  if (show_body) color("white", 0.4) translate([0, 0, base_top]) body();
}

if (part == "base") base();
else if (part == "bracket") bracket();
else if (part == "deck") translate([0, 0, ujoint + deck_t]) rotate([180, 0, 0]) deck();
else if (part == "tray") translate([0, 0, -ujoint - deck_t - damper_h]) tray();
else if (part == "clip") clip();
else if (part == "body") translate([0, 0, 120]) rotate([180, 0, 0]) body();
else if (part == "clash") intersection() { union() { fixed(); translate([0, 0, base_top]) body(); } moving(); }
else assembly();

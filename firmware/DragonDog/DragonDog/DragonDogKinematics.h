// =====================================================================================================================
//  DragonDog kinematics + creep gait, reference C++ (header only, C++11, no dynamic memory; runs on AVR and on a PC).
//  Same equations as cad/dragondog/kinematics.py + gait.py and the MATLAB files in cad/dragondog/matlab.
//  Manual: cad/dragondog/out/DragonDog_Kinematics_Gaits_Manual.pdf. Host test: test/host_test.cpp.
//
//  Body frame: X forward, Y left, Z up, origin on the body centreline at the underside of the hip stations (mm).
//  Legs 0..3 = FL, FR, RL, RR. Joint angles (deg), same meaning on every leg:
//    th1 abduction (+ = foot away from the body), th2 hip pitch (+ = thigh swings backward), th3 knee (0 straight,
//    negative = flexed, knee points backward).
//  Values marked PROV are provisional: measure / calibrate on the robot.
// =====================================================================================================================
#pragma once
#include <math.h>

#ifndef DD_REAL
#define DD_REAL float              // float on the MCU; the host test also builds with double
#endif

namespace dd {
typedef DD_REAL real;

struct Vec3 { real x, y, z; };
struct Joints { real th1, th2, th3; };

// ---- geometry (cad/dragondog/params.py) ----
const real L1 = 86.4, L2 = 75.0, L3 = 80.0;      // abduction link, thigh, shank (L3 PROV)
const real XH = 132.0, YA = 33.0, ZA = 20.0;     // hip-pitch |x|, abduction |y|, axes z
const real BETA = 175.0;                           // knee parallelogram crank offset (deg)
const signed char SX[4] = {1, 1, -1, -1};           // FL FR RL RR
const signed char SY[4] = {1, -1, 1, -1};
// joint limits from the CAD collision sweep (deg)
const real LIM_MIN[3] = {-40.0, -30.0, -135.0};
const real LIM_MAX[3] = {30.0, 130.0, -20.0};

const real DEG = 3.14159265358979323846 / 180.0;
inline real clampr(real v, real lo, real hi) { return v < lo ? lo : (v > hi ? hi : v); }

// ---- forward kinematics: joint angles -> body-frame foot centre ----
inline Vec3 fk(int leg, const Joints &q) {
  real a1 = q.th1 * DEG, a2 = q.th2 * DEG, a3 = q.th3 * DEG;
  real u = L2 * sin(a2) + L3 * sin(a2 + a3);         // backward in the leg plane
  real v = L2 * cos(a2) + L3 * cos(a2 + a3);         // down in the leg plane
  real y = L1 * cos(a1) + v * sin(a1);
  real z = L1 * sin(a1) - v * cos(a1);
  Vec3 p = {SX[leg] * XH - u, SY[leg] * YA + SY[leg] * y, ZA + z};
  return p;
}

// ---- inverse kinematics: body-frame target -> joint angles (knee-flexed branch). false = out of reach ----
inline bool ik(int leg, const Vec3 &p, Joints &q) {
  real x = -(p.x - SX[leg] * XH);                    // u, backward from the hip axis
  real y = SY[leg] * (p.y - SY[leg] * YA);           // outward from the abduction axis
  real z = p.z - ZA;
  real d2 = y * y + z * z;
  if (d2 < L1 * L1) return false;
  real v = sqrt(d2 - L1 * L1);
  real t1 = atan2(z, y) - atan2(-v, L1);
  if (t1 > 3.14159265358979323846) t1 -= 6.28318530717958647693;
  if (t1 < -3.14159265358979323846) t1 += 6.28318530717958647693;
  real c3 = (x * x + v * v - L2 * L2 - L3 * L3) / (2 * L2 * L3);
  if (c3 > 1 || c3 < -1) return false;
  real t3 = -acos(c3);
  real t2 = atan2(x, v) - atan2(L3 * sin(t3), L2 + L3 * cos(t3));
  q.th1 = t1 / DEG; q.th2 = t2 / DEG; q.th3 = t3 / DEG;
  return true;
}

inline bool withinLimits(const Joints &q) {
  return q.th1 >= LIM_MIN[0] && q.th1 <= LIM_MAX[0] && q.th2 >= LIM_MIN[1] && q.th2 <= LIM_MAX[1] &&
         q.th3 >= LIM_MIN[2] && q.th3 <= LIM_MAX[2];
}

inline Joints clampJoints(const Joints &q) {
  Joints c = {clampr(q.th1, LIM_MIN[0], LIM_MAX[0]), clampr(q.th2, LIM_MIN[1], LIM_MAX[1]),
              clampr(q.th3, LIM_MIN[2], LIM_MAX[2])};
  return c;
}

// ---- servo mapping: logical joints -> servo command (deg, 90 = neutral). dir/off from calibration ----
//  s1 = 90 + dir1 th1 + off1;  s2 = 90 + dir2 (th2 - 40) + off2;  s3 = 90 + dir3 (th3 + BETA - 90) + off3
struct Cal { signed char dir[3]; real off[3]; };
inline void jointsToServo(const Joints &q, const Cal &c, real s[3]) {
  s[0] = 90 + c.dir[0] * q.th1 + c.off[0];
  s[1] = 90 + c.dir[1] * (q.th2 - 40) + c.off[1];
  s[2] = 90 + c.dir[2] * (q.th3 + BETA - 90) + c.off[2];
  for (int j = 0; j < 3; j++) s[j] = clampr(s[j], 0, 180);
}
// servo angle -> PCA9685 counts at 50 Hz (4096 per 20 ms). PROV pulse range 500..2500 us: measure your servos.
const real PULSE0 = 500.0, PULSE180 = 2500.0;
inline unsigned int servoToCounts(real s) {
  real us = PULSE0 + clampr(s, 0, 180) / 180.0 * (PULSE180 - PULSE0);
  return (unsigned int)(us * 4096.0 / 20000.0 + 0.5);
}

// ---- creep gait (gait.py): stateless foot targets ----
struct Gait { real T, s, h, sway; real lift[4]; };   // lift-off phase per leg FL FR RL RR
const Gait CREEP = {3.0, 1.0 / 6.0, 20.0, 24.0, {1.0 / 6.0, 4.0 / 6.0, 0.0, 3.0 / 6.0}};
const real WALK_Y_OUT = 20.0, WALK_DEPTH = 155.0;  // WALK stance: feet (+-132, +-53, -135), PROV

inline Vec3 walkFoot(int leg) {
  Vec3 n = {SX[leg] * XH, SY[leg] * (YA + WALK_Y_OUT), ZA - WALK_DEPTH};
  return n;
}
inline real smooth01(real x) { x = clampr(x, 0, 1); return x * x * (3 - 2 * x); }
inline real fmod1(real a) { a = a - floor(a); return a; }

// lateral body sway (mm, + = left) at phase phi
inline real sway(real phi, const Gait &g) {
  real A = g.sway;
  phi = fmod1(phi);
  if (phi < 2.0 / 6) return -A;
  if (phi < 3.0 / 6) return -A + 2 * A * smooth01((phi - 2.0 / 6) * 6);
  if (phi < 5.0 / 6) return A;
  return A - 2 * A * smooth01((phi - 5.0 / 6) * 6);
}

// foot targets at time t (s) for body twist vx, vy (mm/s), wz (deg/s). swingMask bit i = leg i in the air.
// swayGain 0..1 scales the body sway: fade it in before the first lift-off and out after the last touch-down.
inline void gaitFeet(real t, real vx, real vy, real wzDeg, const Gait &g, Vec3 out[4], unsigned char &swingMask,
                     real swayGain = 1) {
  const real EPS = 1e-6;
  real beta = 1 - g.s, phi = fmod1(t / g.T), ys = g.sway > 0 ? swayGain * sway(phi, g) : 0;
  real wz = wzDeg * DEG;
  swingMask = 0;
  for (int leg = 0; leg < 4; leg++) {
    Vec3 n = walkFoot(leg);
    real dx = (vx - wz * n.y) * beta * g.T, dy = (vy + wz * n.x) * beta * g.T;
    real psi = fmod1(phi - g.lift[leg]);
    if (psi > 1 - EPS) psi = 0;
    Vec3 p;
    if (psi < g.s - EPS) {
      real u = psi / g.s, c = u - sin(2 * 3.14159265358979323846 * u) / (2 * 3.14159265358979323846);
      p.x = n.x - dx / 2 + dx * c; p.y = n.y - dy / 2 + dy * c;
      p.z = n.z + g.h * (1 - cos(2 * 3.14159265358979323846 * u)) / 2;
      swingMask |= (unsigned char)(1 << leg);
    } else {
      real w = (psi - g.s > 0 ? psi - g.s : 0) / (1 - g.s);
      p.x = n.x + dx * (0.5 - w); p.y = n.y + dy * (0.5 - w); p.z = n.z;
    }
    p.y -= ys;
    out[leg] = p;
  }
}
}  // namespace dd

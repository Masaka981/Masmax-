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
// ---- stances. "Level frame" = body frame of an unrotated body at WALK height: the ground is at z = ZA - WALK_DEPTH.
const real WALK_Y_OUT = 20.0, WALK_DEPTH = 155.0;  // WALK stance: feet (+-132, +-53, -135), PROV
const real CRAWL_Y_OUT = 40.0;                     // CRAWL stance: feet (+-132, +-73) ...           (PROV)
const real CRAWL_DROP = 20.0;                      // ... and the body 20 mm lower: feet at z = -115 (PROV)
const real CRAWL_SPEED = 2.0 / 3.0;                // crawl speeds = 2/3 of the walk speeds (torque <= 73 % of stall)

inline Vec3 stanceFoot(int leg, real yOut) {
  Vec3 n = {SX[leg] * XH, SY[leg] * (YA + yOut), ZA - WALK_DEPTH};
  return n;
}
inline Vec3 walkFoot(int leg) { return stanceFoot(leg, WALK_Y_OUT); }
inline real smooth01(real x) { x = clampr(x, 0, 1); return x * x * (3 - 2 * x); }
inline real fmod1(real a) { a = a - floor(a); return a; }
inline real cyc(real u) { return u - sin(2 * 3.14159265358979323846 * u) / (2 * 3.14159265358979323846); }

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
// gaitFeetN: the same for any nominal feet nom[4] (level frame); gaitFeet uses the WALK stance.
inline void gaitFeetN(real t, real vx, real vy, real wzDeg, const Gait &g, const Vec3 nom[4], Vec3 out[4],
                      unsigned char &swingMask, real swayGain = 1) {
  const real EPS = 1e-6;
  real beta = 1 - g.s, phi = fmod1(t / g.T), ys = g.sway > 0 ? swayGain * sway(phi, g) : 0;
  real wz = wzDeg * DEG;
  swingMask = 0;
  for (int leg = 0; leg < 4; leg++) {
    Vec3 n = nom[leg];
    real dx = (vx - wz * n.y) * beta * g.T, dy = (vy + wz * n.x) * beta * g.T;
    real psi = fmod1(phi - g.lift[leg]);
    if (psi > 1 - EPS) psi = 0;
    Vec3 p;
    if (psi < g.s - EPS) {
      real u = psi / g.s, c = cyc(u);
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
inline void gaitFeet(real t, real vx, real vy, real wzDeg, const Gait &g, Vec3 out[4], unsigned char &swingMask,
                     real swayGain = 1) {
  Vec3 nom[4];
  for (int leg = 0; leg < 4; leg++) nom[leg] = walkFoot(leg);
  gaitFeetN(t, vx, vy, wzDeg, g, nom, out, swingMask, swayGain);
}

// ---- body pose with the feet planted (manual, chapter 6) ----
//  roll (+ = left side up), pitch (+ = nose up), yaw (+ = nose left) in deg; z (mm, + = body up).
//  R = Rz(yaw) Ry(-pitch) Rx(roll); a level-frame point p is seen from the body at  R^T (p - (0, 0, z)).
struct Pose { real roll, pitch, yaw, z; };
inline Vec3 rotT(const Vec3 &p, const Pose &b) {             // R^T p
  real cy = cos(b.yaw * DEG), sy = sin(b.yaw * DEG), cp = cos(b.pitch * DEG), sp = sin(b.pitch * DEG);
  real cr = cos(b.roll * DEG), sr = sin(b.roll * DEG);
  real x1 = cy * p.x + sy * p.y, y1 = -sy * p.x + cy * p.y;  // Rz(yaw)^T
  real x2 = cp * x1 + sp * p.z, z2 = -sp * x1 + cp * p.z;    // Ry(-pitch)^T = Ry(pitch)
  Vec3 o = {x2, cr * y1 + sr * z2, -sr * y1 + cr * z2};      // Rx(roll)^T
  return o;
}
inline Vec3 poseFoot(const Vec3 &p, const Pose &b) {
  Vec3 d = {p.x, p.y, p.z - b.z};
  return rotT(d, b);
}
// static joint torques (N m) of a leg whose foot pushes on the ground with the body-frame force F (N): J^T F / 1000
inline void legTorque(int leg, const Joints &q, const Vec3 &F, real tau[3]) {
  real a1 = q.th1 * DEG, a2 = q.th2 * DEG, a3 = q.th3 * DEG;
  real s1 = sin(a1), c1 = cos(a1), s23 = sin(a2 + a3), c23 = cos(a2 + a3);
  real u = L2 * sin(a2) + L3 * s23, v = L2 * cos(a2) + L3 * c23;
  real J[3][3] = {{0, v, L3 * c23}, {-L1 * s1 + v * c1, -u * s1, -L3 * s23 * s1}, {L1 * c1 + v * s1, u * c1, L3 * s23 * c1}};
  for (int j = 0; j < 3; j++) { J[0][j] = -J[0][j]; J[1][j] *= SY[leg]; }   // body frame: diag(-1, sy, 1) Jq
  for (int j = 0; j < 3; j++) tau[j] = (J[0][j] * F.x + J[1][j] * F.y + J[2][j] * F.z) / 1000;
}
inline real approach(real cur, real target, real step) {   // move cur towards target by at most step (lands exactly)
  real d = target - cur;
  return d > step ? cur + step : (d < -step ? cur - step : target);
}

// ---- the controller: the whole firmware state machine, independent of the hardware (host-testable) ----
//  Commands (one character): w s forward / back, q e sideways, a d turn, x h stop, c crawl on / off,
//  i k pitch up / down, j l roll left-up / right-up, u o yaw left / right (2 deg per key, standing only), b level.
//  Sequence: IDLE -> SWAY_IN (1 s) -> WALKING -> (stop: speed ramps to 0, every leg steps once at zero speed, the
//  cycle ends) -> SWAY_OUT (1 s) -> IDLE.
//  Crawl on:  one step-in-place cycle moves the feet out to CRAWL_Y_OUT, then the body lowers CRAWL_DROP mm.
//  Crawl off: the body rises first, then one step-in-place cycle moves the feet back to WALK_Y_OUT.
//  Feet are stateful: a stance foot stays where it touched down (it moves only against the body motion), a swing
//  foot travels from where it lifted off to N + d/2. At a constant speed this is exactly gaitFeetN (manual ch. 9),
//  and a change of speed or stance does not drag the stance feet.
enum Mode : unsigned char { IDLE, SWAY_IN, WALKING, SWAY_OUT };
const real POSE_MAX[2][3] = {{15, 7, 12}, {20, 12, 12}};    // |roll|, |pitch|, |yaw| caps (deg): WALK, CRAWL
const real BODY_WEIGHT = 2.983 * 9.81;                       // N (mass budget, PROV)
const real TAU_MAX = 0.75 * 1.08;                            // N m: 75 % of the MG996R stall torque at 6 V
struct Controller {
  Mode mode;
  real vCmd[3], v[3];                 // commanded and ramped body twist (mm/s, mm/s, deg/s)
  real tGait, swayGain;               // gait clock (s) and sway fade 0..1
  bool stopping, walkReq;             // stop when every foot is home / walk as soon as the stance is ready
  bool crawl;                         // wanted stance: false WALK, true CRAWL
  bool restance;                      // a stance-change cycle is running
  real yOut;                          // stance: foot y offset outboard of the abduction axis (mm)
  Pose pose, poseCmd;                 // current (ramped) and commanded body pose
  Vec3 foot[4];                       // feet in the level frame without the sway (stateful)
  Vec3 swingFrom[4];                  // lift-off point of a foot in the air
  Vec3 level[4], body[4];             // foot targets: level frame (with the sway), body frame (after the pose)
  Joints q[4];                        // joint angles sent to the servos (clamped)
  unsigned char swingMask, homeMask;  // legs in the air; legs standing on their stance point after a stop
  unsigned char swingFlags;           // legs whose swing has started (lift-off point recorded)
  unsigned int ikFail, clampHits;     // counters for testing: unreachable targets, joint-limit clamps
  real ACC[3], SWAY_TIME, POSE_RATE, Z_RATE, POSE_STEP;

  void begin() {
    mode = IDLE; tGait = 0; swayGain = 0; stopping = walkReq = crawl = restance = false;
    for (int i = 0; i < 3; i++) vCmd[i] = v[i] = 0;
    yOut = WALK_Y_OUT;
    Pose z0 = {0, 0, 0, 0}; pose = poseCmd = z0;
    ikFail = clampHits = 0; swingMask = swingFlags = 0; homeMask = 15;
    ACC[0] = 12; ACC[1] = 4; ACC[2] = 2;   // mm/s^2, mm/s^2, deg/s^2: full walk speed in 2.5 s (see below)
    SWAY_TIME = 1.0; POSE_RATE = 15; Z_RATE = 10; POSE_STEP = 2;
    for (int leg = 0; leg < 4; leg++) { Joints h = {0, 40, -80}; q[leg] = h; foot[leg] = stanceFoot(leg, yOut); }
    feet(0);
  }
  bool settled() const {              // stance reached and body level: walking may start
    return !restance && yOut == (crawl ? CRAWL_Y_OUT : WALK_Y_OUT) && pose.z == (crawl ? -CRAWL_DROP : 0) &&
           pose.roll == 0 && pose.pitch == 0 && pose.yaw == 0 && poseCmd.roll == 0 && poseCmd.pitch == 0 &&
           poseCmd.yaw == 0;
  }
  // a standing pose is accepted if it is inside the caps and every leg is reachable, inside its joint limits and
  // below TAU_MAX with a quarter of the weight (four feet down, symmetric stance: the share stays W/4 when the body
  // turns, because the feet do not move)
  bool poseOk(const Pose &b) const {
    int st = yOut == CRAWL_Y_OUT ? 1 : 0;
    if (fabs(b.roll) > POSE_MAX[st][0] + 1e-3 || fabs(b.pitch) > POSE_MAX[st][1] + 1e-3 ||
        fabs(b.yaw) > POSE_MAX[st][2] + 1e-3) return false;
    Vec3 down = {0, 0, -BODY_WEIGHT / 4};
    Vec3 F = rotT(down, b);
    for (int leg = 0; leg < 4; leg++) {
      Joints t; real tau[3];
      if (!ik(leg, poseFoot(stanceFoot(leg, yOut), b), t) || !withinLimits(t)) return false;
      legTorque(leg, t, F, tau);
      for (int j = 0; j < 3; j++) if (fabs(tau[j]) > TAU_MAX) return false;
    }
    return true;
  }
  // returns false if the command was refused (busy or outside the limits)
  bool command(char c) {
    real f[3] = {0, 0, 0};
    real k = crawl ? CRAWL_SPEED : 1;
    switch (c) {
      case 'w': f[0] = 30 * k; break;
      case 's': f[0] = -30 * k; break;
      case 'q': f[1] = 10 * k; break;
      case 'e': f[1] = -10 * k; break;
      case 'a': f[2] = 5 * k; break;
      case 'd': f[2] = -5 * k; break;
      case 'x': case 'h':
        walkReq = false;
        if (mode == IDLE) { poseCmd.roll = poseCmd.pitch = poseCmd.yaw = 0; } else stopping = true;
        return true;
      case 'c':
        if (mode != IDLE || restance || walkReq) return false;
        crawl = !crawl;
        poseCmd.roll = poseCmd.pitch = poseCmd.yaw = 0;
        return true;
      case 'b':
        poseCmd.roll = poseCmd.pitch = poseCmd.yaw = 0;
        return true;
      case 'i': case 'k': case 'j': case 'l': case 'u': case 'o': {
        if (mode != IDLE || restance || walkReq || !settledStance()) return false;
        Pose n = poseCmd;
        real d = (c == 'i' || c == 'j' || c == 'u') ? POSE_STEP : -POSE_STEP;
        if (c == 'i' || c == 'k') n.pitch += d; else if (c == 'j' || c == 'l') n.roll += d; else n.yaw += d;
        if (!poseOk(n)) return false;
        poseCmd = n;
        return true;
      }
      default: return false;
    }
    if (restance) return false;
    for (int i = 0; i < 3; i++) vCmd[i] = f[i];
    stopping = false;
    if (mode == IDLE) { walkReq = true; poseCmd.roll = poseCmd.pitch = poseCmd.yaw = 0; }
    if (mode == SWAY_OUT) { mode = SWAY_IN; tGait = 0; }
    return true;
  }
  bool settledStance() const {        // feet and height of the wanted stance reached (rotation may be non-zero)
    return !restance && yOut == (crawl ? CRAWL_Y_OUT : WALK_Y_OUT) && pose.z == (crawl ? -CRAWL_DROP : 0) &&
           poseCmd.z == pose.z;
  }
  void startRestance(real target) {   // the swing targets move to the new stance; each leg gets there in its swing
    yOut = target; restance = true; stopping = true; homeMask = 0;
    for (int i = 0; i < 3; i++) vCmd[i] = 0;
    mode = SWAY_IN; tGait = 0;
  }
  void tick(real dt) {
    // body pose ramps (rotation and height)
    pose.roll = approach(pose.roll, poseCmd.roll, POSE_RATE * dt);
    pose.pitch = approach(pose.pitch, poseCmd.pitch, POSE_RATE * dt);
    pose.yaw = approach(pose.yaw, poseCmd.yaw, POSE_RATE * dt);
    pose.z = approach(pose.z, poseCmd.z, Z_RATE * dt);
    switch (mode) {
      case IDLE:                          // stance sequencing, then start walking when everything is ready
        if (crawl) {
          if (yOut != CRAWL_Y_OUT) { if (pose.z == 0) startRestance(CRAWL_Y_OUT); }
          else poseCmd.z = -CRAWL_DROP;
        } else {
          poseCmd.z = 0;
          if (yOut != WALK_Y_OUT && pose.z == 0) startRestance(WALK_Y_OUT);
        }
        if (mode == IDLE && walkReq && settled()) { walkReq = false; mode = SWAY_IN; tGait = 0; }
        break;
      case SWAY_IN:                       // clock held at 0, speed 0: the feet stay, the body shifts sideways
        swayGain += dt / SWAY_TIME;
        if (swayGain >= 1) { swayGain = 1; mode = WALKING; }
        break;
      case WALKING: {
        for (int i = 0; i < 3; i++) {     // ramp the body twist over >= 2.5 s: a foot that has not stepped yet since
          real target = stopping ? 0 : vCmd[i];   // the start then travels less than its normal half stride
          v[i] += clampr(target - v[i], -ACC[i] * dt, ACC[i] * dt);
        }
        real tOld = tGait;
        tGait += dt;
        bool still = v[0] == 0 && v[1] == 0 && v[2] == 0;
        if (!still) homeMask = 0;
        if (stopping && still && homeMask == 15 && floor(tGait / CREEP.T) > floor(tOld / CREEP.T)) {
          tGait = 0; mode = SWAY_OUT;     // every foot stands on its stance point, all four down
          restance = false;
        }
        break;
      }
      case SWAY_OUT:
        swayGain -= dt / SWAY_TIME;
        if (swayGain <= 0) { swayGain = 0; mode = IDLE; stopping = false; }
        break;
    }
    feet(dt);
  }
  void feet(real dt) {                  // stateful gait -> level-frame feet -> body pose -> IK -> clamp
    const real EPS = 1e-6, PI2 = 2 * 3.14159265358979323846;
    real phi = fmod1(tGait / CREEP.T), beta = 1 - CREEP.s, wz = v[2] * DEG;
    bool still = v[0] == 0 && v[1] == 0 && v[2] == 0;
    real ys = swayGain * sway(phi, CREEP);
    swingMask = 0;
    for (int leg = 0; leg < 4; leg++) {
      Vec3 n = stanceFoot(leg, yOut);
      real dx = (v[0] - wz * n.y) * beta * CREEP.T, dy = (v[1] + wz * n.x) * beta * CREEP.T;
      Vec3 e = {n.x + dx / 2, n.y + dy / 2, n.z};          // touch-down point: mid-stance on N
      real psi = fmod1(phi - CREEP.lift[leg]);
      if (psi > 1 - EPS) psi = 0;
      bool air = mode == WALKING && psi < CREEP.s - EPS;
      Vec3 &p = foot[leg];
      if (air) {
        if (!swinging(leg)) {             // lift-off: finish the stance up to the lift-off moment, (dt - psi T) ago
          real tau = dt - psi * CREEP.T;
          if (tau > 0) { real x = p.x, y = p.y; p.x += (-v[0] + wz * y) * tau; p.y += (-v[1] - wz * x) * tau; }
          swingFrom[leg] = p;
          setSwinging(leg, true);
        }
        real u = psi / CREEP.s, c = cyc(u);
        p.x = swingFrom[leg].x + (e.x - swingFrom[leg].x) * c;
        p.y = swingFrom[leg].y + (e.y - swingFrom[leg].y) * c;
        p.z = n.z + CREEP.h * (1 - cos(PI2 * u)) / 2;
        swingMask |= (unsigned char)(1 << leg);
      } else {
        real tau = dt;                    // stance time of this tick
        if (swinging(leg)) {              // touch-down: from e, already (psi - s) T into the stance
          setSwinging(leg, false);
          p = e;
          tau = (psi - CREEP.s) * CREEP.T;
          if (still) homeMask |= (unsigned char)(1 << leg);
        }
        if (mode == WALKING) {            // stance: the foot moves against the body motion (stays on the ground)
          real x = p.x, y = p.y;
          p.x += (-v[0] + wz * y) * tau;
          p.y += (-v[1] - wz * x) * tau;
        }
      }
      level[leg] = p;
      level[leg].y -= ys;
      body[leg] = poseFoot(level[leg], pose);
      Joints t;
      if (!ik(leg, body[leg], t)) { ikFail++; continue; }   // unreachable: keep the last command
      if (!withinLimits(t)) clampHits++;
      q[leg] = clampJoints(t);
    }
  }
  bool swinging(int leg) const { return swingFlags >> leg & 1; }
  void setSwinging(int leg, bool on) {
    if (on) swingFlags |= (unsigned char)(1 << leg); else swingFlags &= (unsigned char)~(1 << leg);
  }
};
}  // namespace dd

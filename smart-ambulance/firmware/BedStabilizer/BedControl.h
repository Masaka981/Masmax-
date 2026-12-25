// Tilt estimation, bed control and measurement for the three-legged bed.
// No Arduino calls here, so firmware/test runs the same code on a PC.
//
// Vehicle axes: X forward, Y left, Z up. +roll = left side up, +pitch = nose down.
#pragma once
#include <math.h>
#include <stdint.h>

const float RAD2DEG = 57.29578f;
const float G_MS2 = 9.80665f;

inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

struct ImuSample { float ax, ay, az;    // g
                   float gx, gy, gz; }; // deg/s

// Turns chip axes into vehicle axes. See BED_AXES in Config.h.
inline ImuSample mountedAs(const ImuSample& m, const int8_t axes[3]) {
  const float a[3] = { m.ax, m.ay, m.az }, w[3] = { m.gx, m.gy, m.gz };
  float ao[3], wo[3];
  for (uint8_t i = 0; i < 3; i++) {
    const int8_t n = axes[i];
    const uint8_t k = (n < 0 ? -n : n) - 1;
    ao[i] = n < 0 ? -a[k] : a[k];
    wo[i] = n < 0 ? -w[k] : w[k];
  }
  return { ao[0], ao[1], ao[2], wo[0], wo[1], wo[2] };
}

inline float accRoll(const ImuSample& m)  { return atan2f(m.ay, m.az) * RAD2DEG; }
inline float accPitch(const ImuSample& m) {
  return atan2f(-m.ax, sqrtf(m.ay * m.ay + m.az * m.az)) * RAD2DEG;
}

// Complementary filter that is not fooled by a short stop: 0.2 g of braking looks like an
// 11 degree slope to the accelerometer, so readings that disagree with the gyro count 10x less.
class TiltFilter {
 public:
  float roll = 0, pitch = 0;
  void update(const ImuSample& m, float dt, float tau, float gate) {
    const float r = accRoll(m), p = accPitch(m);
    roll += m.gx * dt;
    pitch += m.gy * dt;
    // The first readings count as a plain average, so one noisy sample can't set the start angle.
    if (count < 60000) count++;
    const float k = dt / (tau + dt), first = 1.0f / count;
    const bool starting = first > k;
    roll  += starting ? first * (r - roll)  : k * trust(r - roll, gate);
    pitch += starting ? first * (p - pitch) : k * trust(p - pitch, gate);
  }
  void reset() { count = 0; }
 private:
  uint16_t count = 0;
  static float trust(float e, float gate) { return fabsf(e) > gate ? 0.1f * e : e; }
};

// Acceleration of the floor along the vehicle, in g, with gravity taken out. Braking is negative.
inline float forwardAccel(const ImuSample& floor, float floorPitchDeg) {
  return floor.ax + sinf(floorPitchDeg / RAD2DEG);
}

// The pitch at which a push from braking no longer slides the patient along the bed.
class BrakeLean {
 public:
  float deg = 0;
  float update(float forwardG, float dt, float tau, float deadband, float maxDeg) {
    slow += dt / (tau + dt) * (forwardG - slow);
    const float a = slow > deadband ? slow - deadband : (slow < -deadband ? slow + deadband : 0);
    return deg = clampf(atanf(a) * RAD2DEG, -maxDeg, maxDeg);
  }
  void reset() { slow = deg = 0; }
 private:
  float slow = 0;
};

struct AxisGains { float kp, ki, kd, lead, maxDeg; };

// One axis. output = bed angle relative to the floor, in degrees.
class BedAxis {
 public:
  float output = 0;
  float update(float target, float bed, float bedRate, bool haveFloor, float floor, float floorRate,
               float dt, float maxSlew, const AxisGains& g) {
    const float err = target - bed;
    // Without the floor sensor, the integral has to do all the work.
    integral = clampf(integral + (haveFloor ? g.ki : 6 * g.ki) * err * dt, -g.maxDeg, g.maxDeg);
    float want = integral + g.kp * err - g.kd * bedRate;
    if (haveFloor) want += target - floor - g.lead * floorRate;
    return moveTo(clampf(want, -g.maxDeg, g.maxDeg), dt, maxSlew);
  }
  float release(float dt, float maxSlew) { integral = 0; return moveTo(0, dt, maxSlew); }
 private:
  float integral = 0;
  float moveTo(float want, float dt, float maxSlew) {
    return output += clampf(want - output, -maxSlew * dt, maxSlew * dt);
  }
};

struct LegGeometry { float arm, frontX, sideY, maxDeg; };

// Bed roll and pitch relative to the floor -> horn angles (front, left, right). Horn up is positive.
inline void legAngles(float rollDeg, float pitchDeg, const LegGeometry& g, float out[3]) {
  const float p = g.frontX * sinf(pitchDeg / RAD2DEG), r = g.sideY * sinf(rollDeg / RAD2DEG);
  const float rise[3] = { -p, p + r, p - r };
  const float limit = sinf(g.maxDeg / RAD2DEG);
  for (uint8_t i = 0; i < 3; i++) out[i] = asinf(clampf(rise[i] / g.arm, -limit, limit)) * RAD2DEG;
}

// Vertical shaking in m/s^2 after removing gravity and slow movement (below about 1 Hz).
// Unweighted: compares bed and floor. It is not an ISO 2631 ride-comfort value.
class Shake {
 public:
  float now = 0;                              // latest high-passed value
  void update(const ImuSample& m, float dt) {
    if (!started) { slow = m.az; started = true; }
    slow += dt / (0.16f + dt) * (m.az - slow);
    now = (m.az - slow) * G_MS2;
    meanSq += dt / (0.5f + dt) * (now * now - meanSq);
  }
  float rms() const { return sqrtf(meanSq); }
 private:
  float slow = 0, meanSq = 0;
  bool started = false;
};

// Adds up one measuring run. Everything comes in pairs: bed and floor.
class RunStats {
 public:
  void start() { n = 0; for (uint8_t i = 0; i < 2; i++) { tilt[i] = shake[i] = push[i] = 0; pushSlow[i] = 0; } }
  // tilts from level (deg), shaking (m/s^2), push along the bed / floor (g)
  void add(uint8_t which, float roll, float pitch, float shakeNow, float ax, float dt) {
    tilt[which] += roll * roll + pitch * pitch;
    shake[which] += shakeNow * shakeNow;
    pushSlow[which] += dt / (0.05f + dt) * (ax - pushSlow[which]);
    if (fabsf(pushSlow[which]) > push[which]) push[which] = fabsf(pushSlow[which]);
    if (which == 0) n++;
  }
  float tiltRms(uint8_t w) const  { return n ? sqrtf(tilt[w] / n) : 0; }
  float shakeRms(uint8_t w) const { return n ? sqrtf(shake[w] / n) : 0; }
  float pushPeak(uint8_t w) const { return push[w]; }
  uint16_t samples() const { return n; }
 private:
  float tilt[2], shake[2], push[2], pushSlow[2];
  uint16_t n = 0;
};

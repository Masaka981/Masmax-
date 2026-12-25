// Tilt estimation, vibration measurement and deck control.
// No Arduino calls here, so firmware/test can run the same code on a PC.
//
// Axes: X forward, Y left, Z up. +roll = left side up, +pitch = nose down.
#pragma once
#include <math.h>
#include <stdint.h>

const float RAD2DEG = 57.29578f;
const float G_MS2 = 9.80665f;

inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

struct ImuSample { float ax, ay, az;   // g
                   float gx, gy, gz; };// deg/s

// Complementary filter: integrates the gyro and slowly corrects it with gravity.
class TiltFilter {
 public:
  float roll = 0, pitch = 0;
  void update(const ImuSample& m, float dt, float tau) {
    const float accRoll  = atan2f(m.ay, m.az) * RAD2DEG;
    const float accPitch = atan2f(-m.ax, sqrtf(m.ay * m.ay + m.az * m.az)) * RAD2DEG;
    if (!started) { roll = accRoll; pitch = accPitch; started = true; return; }
    roll += m.gx * dt;
    pitch += m.gy * dt;
    // During a bump or hard braking the accelerometer is not measuring gravity: skip it.
    const float g = sqrtf(m.ax * m.ax + m.ay * m.ay + m.az * m.az);
    if (g > 0.85f && g < 1.15f) {
      const float k = dt / (tau + dt);
      roll += k * (accRoll - roll);
      pitch += k * (accPitch - pitch);
    }
  }
  void reset() { started = false; }
 private:
  bool started = false;
};

// RMS acceleration (m/s^2) after removing gravity and slow tilt.
// Unweighted: a comparison figure for this model, not an ISO 2631 ride-comfort value.
class VibrationMeter {
 public:
  void update(const ImuSample& m, float dt) {
    const float a[3] = { m.ax, m.ay, m.az };
    if (!started) { for (int i = 0; i < 3; i++) slow[i] = a[i]; started = true; return; }
    const float kSlow = dt / (0.16f + dt);  // about 1 Hz
    float sum = 0;
    for (int i = 0; i < 3; i++) {
      slow[i] += kSlow * (a[i] - slow[i]);
      const float d = a[i] - slow[i];
      sum += d * d;
    }
    meanSq += dt / (0.5f + dt) * (sum - meanSq);
  }
  float rms() const { return sqrtf(meanSq) * G_MS2; }
 private:
  float slow[3] = {0, 0, 0}, meanSq = 0;
  bool started = false;
};

struct LevelGains { float kp, ki, lead, maxTilt, maxSlew, deadband; };

// One axis. Output is the deck angle relative to the chassis, in degrees.
class AxisLeveler {
 public:
  float output = 0;
  // haveChassis: feed-forward from the chassis IMU, and the deck IMU trims what is left.
  // otherwise:   PI feedback from the deck IMU alone.
  float update(float deck, bool haveChassis, float chassis, float chassisRate, float dt,
               const LevelGains& g) {
    integral = clampf(integral - g.ki * deck * dt * (haveChassis ? 0.3f : 1.0f),
                      -g.maxTilt, g.maxTilt);
    float want = haveChassis ? integral - (chassis + g.lead * chassisRate)
                             : integral - g.kp * deck;
    return moveTo(clampf(want, -g.maxTilt, g.maxTilt), dt, g);
  }
  // Used when leveling is off or the IMU has failed: return gently to centre.
  float release(float dt, const LevelGains& g) { integral = 0; return moveTo(0, dt, g); }
 private:
  float integral = 0;
  float moveTo(float want, float dt, const LevelGains& g) {
    const float d = want - output;
    if (fabsf(d) < g.deadband) return output;
    return output += clampf(d, -g.maxSlew * dt, g.maxSlew * dt);
  }
};

// Deck angle -> servo horn angle, for a vertical pushrod and a horizontal horn at rest.
inline float deckToHornDeg(float deckDeg, float leverMm, float hornMm) {
  return asinf(clampf(leverMm * sinf(deckDeg / RAD2DEG) / hornMm, -0.95f, 0.95f)) * RAD2DEG;
}

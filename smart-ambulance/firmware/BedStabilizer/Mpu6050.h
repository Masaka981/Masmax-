// Minimal MPU-6050 driver, so no extra library is needed.
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include "BedControl.h"

class Mpu6050 {
 public:
  explicit Mpu6050(uint8_t address) : addr(address) {}
  bool ok = false;
  float biasX = 0, biasY = 0, biasZ = 0;   // gyro bias, deg/s

  bool begin() {
    ok = write(0x6B, 0x01)     // wake up, clock from the X gyro
      && write(0x1A, 0x03)     // low-pass filter at 44 Hz
      && write(0x1B, 0x08)     // gyro +/-500 deg/s
      && write(0x1C, 0x08);    // accelerometer +/-4 g
    failures = 0;
    return ok;
  }
  bool read(ImuSample& m) {
    if (!ok) return false;
    Wire.beginTransmission(addr);
    Wire.write(0x3B);
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(addr, (uint8_t)14) != 14) {
      if (++failures >= 5) ok = false;     // the main loop will try begin() again
      return false;
    }
    failures = 0;
    int16_t v[7];
    for (uint8_t i = 0; i < 7; i++) {
      const uint8_t hi = Wire.read();      // two statements: read order must be fixed
      const uint8_t lo = Wire.read();
      v[i] = (int16_t)(((uint16_t)hi << 8) | lo);
    }
    m.ax = v[0] / 8192.0f; m.ay = v[1] / 8192.0f; m.az = v[2] / 8192.0f;
    m.gx = v[4] / 65.5f - biasX; m.gy = v[5] / 65.5f - biasY; m.gz = v[6] / 65.5f - biasZ;
    return true;
  }
 private:
  uint8_t addr, failures = 0;
  bool write(uint8_t reg, uint8_t value) {
    Wire.beginTransmission(addr); Wire.write(reg); Wire.write(value);
    return Wire.endTransmission() == 0;
  }
};

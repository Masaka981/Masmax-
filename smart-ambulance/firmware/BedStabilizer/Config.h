// All values you may need to change live in this file.
#pragma once
#include <stdint.h>

// ---------- Pins (Arduino Uno / Nano) ----------
const uint8_t PIN_SERVO[3] = { 9, 10, 11 };  // front, left, right (facing forward)
const uint8_t PIN_BTN_CAL  = 7;              // push button to GND: hold 1 s to calibrate
// I2C: SDA = A4, SCL = A5, shared by both sensors.

const uint32_t SERIAL_BAUD  = 115200;
const uint8_t  TELEMETRY_HZ = 20;
const uint16_t LOOP_HZ      = 100;

// ---------- Motion sensors (two MPU-6050 / GY-521) ----------
const uint8_t IMU_BED_ADDR   = 0x68;  // AD0 left open or to GND: under the bed
const uint8_t IMU_FLOOR_ADDR = 0x69;  // AD0 to 3.3 V: under the floor
// How each board is mounted. As designed: chip side DOWN, the printed Y arrow to the front,
// the X arrow to the left. Entries say which chip axis points forward, left and up:
// 1 = X, 2 = Y, 3 = Z, minus = the opposite way. Chip side UP, Y to the front: { 2, -1, 3 }.
const int8_t BED_AXES[3]   = { 2, 1, -3 };
const int8_t FLOOR_AXES[3] = { 2, 1, -3 };

// ---------- Leg geometry (mm): must match the 3D model ----------
const float ARM_MM      = 20.0f;   // servo shaft to strut pin
const float LEG_FRONT_X = 93.5f;   // front leg / rear legs to the point midway between them
const float LEG_SIDE_Y  = 50.0f;   // rear legs to the centre line
const float MAX_HORN_DEG = 40.0f;  // the arms touch the struts beyond this

// ---------- Servos ----------
const int8_t  SERVO_DIR[3]    = { +1, +1, +1 };       // -1 for a leg that moves the wrong way
const int16_t SERVO_CENTRE_US = 1500;                 // fine trim per leg: monitor page or TRIM command, saved in EEPROM
const float   SERVO_US_PER_DEG = 10.3f;               // typical MG90S; measure with LEG,F,30

// ---------- Control ----------
const float FILTER_TAU_S = 3.0f;    // gyro short-term, gravity long-term
const float FILTER_GATE_DEG = 4.0f; // braking fools the accelerometer: trust it 10x less beyond this
const float LEAD_S  = 0.07f;        // looks ahead by about one servo delay
const float KP      = 0.40f;        // reacts to the bed's own tilt
const float KD_S    = 0.04f;        // calms the bed on its springs. Lower it if the bed trembles
const float KI      = 0.30f;        // 1/s, removes the last bit of lean
const float MAX_ROLL_DEG  = 10.0f;
const float MAX_PITCH_DEG = 7.8f;
const float MAX_LEAN_DEG  = 7.0f;   // most the bed leans to counter braking
const float LEAN_DEADBAND_G = 0.05f;
const float LEAN_FILTER_S   = 0.04f;
const float MAX_SLEW_DPS  = 150.0f; // fastest bed movement asked for
const float START_SLEW_DPS = 10.0f; // gentle for the first 2 s, and when leveling is switched

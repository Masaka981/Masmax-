// All values you may need to change live in this file.
#pragma once
#include <stdint.h>

// ---------- Pins (Arduino Uno / Nano) ----------
const uint8_t PIN_ENCODER     = 2;   // slotted IR sensor on the rear axle (interrupt pin)
const uint8_t PIN_LED_PRIO    = 6;   // on while the next crossing shows green for us
const uint8_t PIN_BTN_CAL     = 7;   // push button to GND: hold 1 s to calibrate
const uint8_t PIN_SERVO_ROLL  = 9;
const uint8_t PIN_SERVO_PITCH = 10;
// I2C: SDA = A4, SCL = A5. Pins 0/1 are USB serial, shared with the optional HC-05.

// ---------- Telemetry ----------
const uint32_t SERIAL_BAUD  = 115200;  // factory HC-05 modules use 9600: see docs/03
const uint8_t  TELEMETRY_HZ = 20;      // use 5 at 9600 baud

// ---------- IMUs ----------
const uint8_t IMU_DECK_ADDR    = 0x68; // AD0 to GND, on the patient deck (required)
const uint8_t IMU_CHASSIS_ADDR = 0x69; // AD0 to 3.3 V, on the lower chassis (optional)
const uint16_t LOOP_HZ = 100;

// ---------- Leveling ----------
const float FILTER_TAU_S = 0.5f;   // complementary filter: gyro short-term, gravity long-term
const float LEVEL_KP     = 0.25f;  // used only when the chassis IMU is absent
const float LEVEL_KI     = 3.0f;   // 1/s
const float LEAD_S       = 0.06f;  // looks ahead by about one servo delay
const float MAX_TILT_DEG = 12.0f;  // linkage travel limit
const float MAX_SLEW_DPS = 120.0f; // fastest deck movement
const float DEADBAND_DEG = 0.20f;  // stops servo buzz when already level

// ---------- Linkage (mm): must match hardware/cad/ambulance_chassis.scad ----------
const float HORN_MM        = 14.0f;  // servo axis to pushrod hole
const float ROLL_LEVER_MM  = 35.0f;  // pivot to roll pushrod, sideways
const float PITCH_LEVER_MM = 45.0f;  // pivot to pitch pushrod, forward
const int8_t ROLL_DIR  = +1;         // flip to -1 if the deck moves the wrong way
const int8_t PITCH_DIR = +1;
const int16_t ROLL_CENTRE_US  = 1500; // trim until the horn is horizontal
const int16_t PITCH_CENTRE_US = 1500;
const float SERVO_US_PER_DEG = 10.3f; // typical for SG90 / MG90S

// ---------- Wheel encoder ----------
const float WHEEL_DIAMETER_MM = 40.0f;
const uint8_t ENCODER_SLOTS   = 20;
const uint16_t ENCODER_MIN_US = 2000; // ignores pulses closer than this (contact noise)

// ---------- Route and V2X ----------
// Distances along the route in mm. test/core.test.js checks these against core/city.js.
#define ROUTE_CROSSINGS { {1, 420.0f, 711.3f}, {2, 1051.3f, 1411.3f}, {3, 1751.3f, 2111.3f} }
const uint8_t CROSSING_COUNT    = 3;
const float ROUTE_LENGTH_MM     = 2281.3f;
const float TRIGGER_DISTANCE_MM = 400.0f; // request priority this far before the stop line
const float SIM_SPEED_MM_S      = 80.0f;

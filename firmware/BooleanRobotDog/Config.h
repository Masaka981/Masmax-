// =====================================================================
//  BOOLEAN ROBOT DOG — HARDWARE CONFIGURATION
//  Edit this file to match your wiring. Everything else (offsets,
//  servo directions, limits, geometry, gait, nozzle, safety) is a
//  runtime parameter: edit it from the BOOLEAN MOTION STUDIO app
//  (More -> Robot Parameters) and press "Save to robot" to store it
//  in EEPROM. No re-upload needed.
// =====================================================================
#pragma once

// ---------- Servo pins (joint order: FL hip, FL knee, FR hip, FR knee,
//                                      BL hip, BL knee, BR hip, BR knee)
#define PIN_FL_HIP    2
#define PIN_FL_KNEE   3
#define PIN_FR_HIP    4
#define PIN_FR_KNEE   5
#define PIN_BL_HIP    6
#define PIN_BL_KNEE   7
#define PIN_BR_HIP    8
#define PIN_BR_KNEE   9

// ---------- Firefighting
#define PIN_NOZZLE    10     // nozzle servo
#define PIN_PUMP      12     // relay input that switches the pump

// Most blue relay modules switch ON when their input is LOW.
// 1 = relay ON when pin LOW (active-low module)
// 0 = relay ON when pin HIGH (active-high module / MOSFET)
// GET THIS RIGHT: a wrong value turns the pump ON at power-up.
#define PUMP_ACTIVE_LOW 1

// ---------- Bluetooth (HC-05 / HC-06)
// 0 = HC-05 on the hardware serial pins 0 (RX) / 1 (TX).
//     Most reliable with servos. Unplug the HC-05 TX/RX wires while uploading.
// 1 = HC-05 on SoftwareSerial pins below (no unplugging needed to upload).
#define BT_USE_SOFTSERIAL 0
#define BT_SOFT_RX    A0     // Arduino RX  <- HC-05 TXD
#define BT_SOFT_TX    A1     // Arduino TX  -> HC-05 RXD (use a 1k/2k divider)
#define BT_BAUD       9600   // HC-05/HC-06 factory default

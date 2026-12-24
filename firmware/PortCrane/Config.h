// ---------------------------------------------------------------------------
// PORT-CRANE firmware - hardware configuration
// Target: Arduino Uno R3 + "CNC Shield V3" + 4x A4988 / DRV8825 / TMC2208.
//
//   Shield slot   Crane axis                      Pins (fixed by the shield)
//   X             Gantry travel (land-side leg)    STEP D2  DIR D5
//   A (cloned X)  Gantry travel (water-side leg)   jumpers on "A" header -> X
//   Y             Trolley travel along the boom    STEP D3  DIR D6
//   Z             Hoist (worm drive + rope drum)   STEP D4  DIR D7
//   EN            All drivers enable (LOW = on)    D8
//   X- endstop    Gantry home switch               D9
//   Y- endstop    Trolley home switch (backreach)  D10
//   Z+ endstop    Hoist top switch                 D11
//   SpnEn         Spreader electromagnet MOSFET    D12
//   SpnDir        Amber warning beacon (+LED13)    D13
//   Abort         E-stop sense (NC contact to GND) A0
//   Hold          Spreader "landed" switch         A1
//   Resume        Local reset button              A2
//   CoolEn        Buzzer                          A3
//   D0/D1         USB or HC-05 Bluetooth (SPP)
// ---------------------------------------------------------------------------
#pragma once

#define FW_NAME "PORT-CRANE"
#define FW_VERSION "1.0"

// HC-05 modules ship at 9600 baud. Use 115200 if you only use the USB cable.
#define SERIAL_BAUD 9600

#define PIN_EN 8
#define PIN_LIM_G 9       // gantry home (min end)
#define PIN_LIM_T 10      // trolley home (backreach end)
#define PIN_LIM_H 11      // hoist top
#define PIN_MAGNET 12
#define PIN_BEACON 13
#define PIN_ESTOP A0
#define PIN_LANDED A1
#define PIN_RESET A2
#define PIN_BUZZER A3

// Stepper STEP bits on PORTD (D2,D3,D4) and DIR bits (D5,D6,D7).
#define STEP_BIT_G 2
#define STEP_BIT_T 3
#define STEP_BIT_H 4
#define DIR_BIT_G 5
#define DIR_BIT_T 6
#define DIR_BIT_H 7

// Switch polarity. All inputs use INPUT_PULLUP.
// Endstops: normally-open microswitch to GND -> LOW when pressed.
#define LIMIT_ACTIVE LOW
// E-stop: normally-CLOSED contact to GND -> HIGH when pressed OR when a wire breaks (fail-safe).
#define ESTOP_ACTIVE HIGH
// Landed switch: normally-open to GND -> LOW when the spreader sits on a container/deck.
#define LANDED_ACTIVE LOW
#define MAGNET_ON HIGH

// Step pulse timer (Timer1). 20 kHz -> up to 20 000 steps/s per axis.
#define STEP_TICK_HZ 20000UL
// Motion control loop period.
#define CTRL_MS 10
// Input-shaper delay line: CTRL_MS * SHAPER_LEN = longest half-period (0.8 s -> rope up to ~0.63 m).
#define SHAPER_LEN 80

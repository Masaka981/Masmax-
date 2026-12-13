// ---------------------------------------------------------------------------
// PORT-CRANE Rev B firmware - hardware configuration
// Target: Arduino Mega 2560 + 2 x TB6612FNG dual H-bridge, 4 yellow "TT"
// DC gear motors (1:48) with 20-slot encoder discs and LM393 slot sensors,
// MG996R servo for the twistlocks (own 5-6 V / 3 A UBEC, common GND).
// Gantry and trolley are thread capstan drives. See mechanical/revB/README.md.
//
//   Motor (TB6612 channel)        PWM   IN1  IN2   Encoder (INT pin)
//   M0 gantry, land rail (U1 A)   D5    D22  D23   D2
//   M1 gantry, sea rail  (U1 B)   D6    D24  D25   D3
//   M2 trolley           (U2 A)   D7    D26  D27   D21
//   M3 hoist             (U2 B)   D8    D28  D29   D20
//   STBY (both TB6612)            D30   (HIGH = drivers on)
//
//   Gantry home switch    D31      Twistlock servo (MG996R)   D9
//   Trolley home switch   D32      Amber beacon (+LED13)      D13
//   Hoist top (screw lim) D33      E-stop (NC to GND)         A0
//   Landed switch         D34      Reset button               A2
//   Buzzer                A3       USB or HC-05 on D0/D1
// ---------------------------------------------------------------------------
#pragma once

#define FW_NAME "PORT-CRANE"
#define FW_VERSION "2.1B"

#define SERIAL_BAUD 9600

#define NMOT 4
#define PIN_PWM0 5
#define PIN_PWM1 6
#define PIN_PWM2 7
#define PIN_PWM3 8
#define PIN_IN0A 22
#define PIN_ENC0 2
#define PIN_ENC1 3
#define PIN_ENC2 21
#define PIN_ENC3 20
#define PIN_STBY 30
#define PIN_LIM_G 31
#define PIN_LIM_T 32
#define PIN_LIM_H 33
#define PIN_LANDED 34
#define PIN_SERVO 9
#define PIN_BEACON 13
#define PIN_ESTOP A0
#define PIN_RESET A2
#define PIN_BUZZER A3

// Switch polarity. All inputs use INPUT_PULLUP.
#define LIMIT_ACTIVE LOW     // normally-open microswitch to GND
#define ESTOP_ACTIVE HIGH    // normally-CLOSED contact: HIGH when pressed or a wire breaks
#define LANDED_ACTIVE LOW

// Motion control loop period.
#define CTRL_MS 10
// Input-shaper delay line: CTRL_MS * SHAPER_LEN = longest half-period (0.8 s).
#define SHAPER_LEN 80

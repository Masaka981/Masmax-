// MASMAX six-axis robotic arm controller firmware
// Board: MASMAX servo controller rev A (Arduino Nano classic, ATmega328P, 5 V)
//
//   Servos (MG996R)      D2 base, D3 shoulder, D4 elbow,
//                        D5 wrist pitch, D6 wrist rotation, D7 gripper
//   HC-05 Bluetooth      D10 = RX (from HC-05 TXD), D11 = TX (to HC-05 RXD
//                        through the 1k/2k divider on the board)
//   USB serial           115200 baud, same command set (for bench tests)
//
// Current-limiting behaviour (the board is designed for 6 x 2.5 A worst case,
// but the supply should not see every servo start at once):
//   * servos are attached one at a time, SERVO_ATTACH_GAP_MS apart, each
//     already commanded to its home angle;
//   * every move is slew-rate limited (default 60 deg/s, command V);
//   * R relaxes (detaches) all servos, E engages them again (staggered).
//
// Commands (ASCII, one per line, '\n' or '\r' terminated):
//   J<n> <deg>        move joint n (0..5) to deg       e.g. "J0 120"
//   A <d0> .. <d5>    move all six joints              e.g. "A 90 90 90 90 90 60"
//   H                 go to home pose
//   S                 stop: hold the current position
//   V <deg/s>         set slew rate (5..360)
//   R                 relax: detach all servos (no holding torque, low current)
//   E                 engage: re-attach (staggered)
//   ?                 status:  "POS p0 .. p5 SPD v ENG 0|1"
// Replies: "OK ..." or "ERR ...".
//
// Note: SoftwareSerial disables interrupts while it receives a byte, which can
// lengthen a servo pulse being generated at that moment (visible as a small
// twitch). Keep Bluetooth traffic to short commands; for jitter-free motion
// with heavy traffic, move the HC-05 to the hardware UART (D0/D1) on a later
// board revision.

#include <Servo.h>
#include <SoftwareSerial.h>

#define NJ 6
#define BT_RX_PIN 10
#define BT_TX_PIN 11
#define BT_BAUD 9600          // HC-05 factory default data-mode baud rate (check your module)
#define USB_BAUD 115200
#define SERVO_ATTACH_GAP_MS 250
#define UPDATE_MS 20

static const uint8_t SERVO_PIN[NJ] = {2, 3, 4, 5, 6, 7};
static const uint8_t LIM_LO[NJ] = {0, 15, 0, 0, 0, 10};       // mechanical limits:
static const uint8_t LIM_HI[NJ] = {180, 165, 180, 180, 180, 120}; // adjust to your arm
static const uint8_t HOME[NJ] = {90, 90, 90, 90, 90, 60};

Servo servo[NJ];
SoftwareSerial bt(BT_RX_PIN, BT_TX_PIN);

float pos[NJ];               // current commanded angle (deg)
float target[NJ];            // requested angle (deg)
float speedDps = 60.0f;      // slew rate
bool engaged = false;
uint8_t nextAttach = 0;      // staggered attach state
uint32_t lastAttachMs = 0, lastUpdateMs = 0;

struct LineBuf { char b[40]; uint8_t n; };
LineBuf usbLine = {{0}, 0}, btLine = {{0}, 0};

static int clampJoint(int j, long deg) {
  if (deg < LIM_LO[j]) deg = LIM_LO[j];
  if (deg > LIM_HI[j]) deg = LIM_HI[j];
  return (int)deg;
}

static void engage() {
  engaged = true;
  nextAttach = 0;
  lastAttachMs = millis() - SERVO_ATTACH_GAP_MS;  // first one immediately
}

static void relax() {
  for (uint8_t j = 0; j < NJ; j++) if (servo[j].attached()) servo[j].detach();
  engaged = false;
  nextAttach = NJ;
}

static void serviceAttach() {
  if (!engaged || nextAttach >= NJ) return;
  if (millis() - lastAttachMs < SERVO_ATTACH_GAP_MS) return;
  uint8_t j = nextAttach++;
  servo[j].write((int)(pos[j] + 0.5f));   // pulse width is set before the first pulse
  servo[j].attach(SERVO_PIN[j]);
  lastAttachMs = millis();
}

static void serviceMotion() {
  uint32_t now = millis();
  if (now - lastUpdateMs < UPDATE_MS) return;
  float dt = (now - lastUpdateMs) / 1000.0f;
  lastUpdateMs = now;
  float step = speedDps * dt;
  for (uint8_t j = 0; j < NJ; j++) {
    float d = target[j] - pos[j];
    if (d > step) d = step;
    if (d < -step) d = -step;
    pos[j] += d;
    if (servo[j].attached()) servo[j].write((int)(pos[j] + 0.5f));
  }
}

template <class P> static void status(P &out) {
  out.print("POS");
  for (uint8_t j = 0; j < NJ; j++) { out.print(' '); out.print((int)(pos[j] + 0.5f)); }
  out.print(" SPD ");
  out.print((int)speedDps);
  out.print(" ENG ");
  out.println(engaged ? 1 : 0);
}

// strtol wrapper: parse next integer, return false if none
static bool nextInt(char *&p, long &v) {
  while (*p == ' ' || *p == ',') p++;
  if (!*p) return false;
  char *e;
  v = strtol(p, &e, 10);
  if (e == p) return false;
  p = e;
  return true;
}

template <class P> static void execute(char *s, P &out) {
  while (*s == ' ') s++;
  char c = toupper(*s);
  char *p = s + 1;
  long v;
  switch (c) {
    case 0: return;
    case 'J': {
      long j, d;
      if (!nextInt(p, j) || j < 0 || j >= NJ || !nextInt(p, d)) { out.println("ERR J<n> <deg>"); return; }
      target[j] = clampJoint((int)j, d);
      out.print("OK J"); out.print((int)j); out.print(' '); out.println((int)target[j]);
      return;
    }
    case 'A': {
      long d[NJ];
      for (uint8_t j = 0; j < NJ; j++) if (!nextInt(p, d[j])) { out.println("ERR A needs 6 angles"); return; }
      for (uint8_t j = 0; j < NJ; j++) target[j] = clampJoint(j, d[j]);
      out.println("OK A");
      return;
    }
    case 'H':
      for (uint8_t j = 0; j < NJ; j++) target[j] = HOME[j];
      out.println("OK H");
      return;
    case 'S':
      for (uint8_t j = 0; j < NJ; j++) target[j] = pos[j];
      out.println("OK S");
      return;
    case 'V':
      if (!nextInt(p, v) || v < 5 || v > 360) { out.println("ERR V 5..360"); return; }
      speedDps = v;
      out.print("OK V "); out.println((int)v);
      return;
    case 'R': relax(); out.println("OK R"); return;
    case 'E': engage(); out.println("OK E"); return;
    case '?': status(out); return;
    default: out.println("ERR ?");
  }
}

template <class P> static void pollPort(P &port, LineBuf &lb) {
  while (port.available()) {
    char c = (char)port.read();
    if (c == '\n' || c == '\r') {
      lb.b[lb.n] = 0;
      if (lb.n) execute(lb.b, port);
      lb.n = 0;
    } else if (lb.n < sizeof(lb.b) - 1) {
      lb.b[lb.n++] = c;
    } else {
      lb.n = 0;                       // overlong line: drop it
      port.println("ERR long");
    }
  }
}

void setup() {
  Serial.begin(USB_BAUD);
  bt.begin(BT_BAUD);
  for (uint8_t j = 0; j < NJ; j++) pos[j] = target[j] = HOME[j];
  lastUpdateMs = millis();
  engage();
  Serial.println("MASMAX ARM 1.0");
  bt.println("MASMAX ARM 1.0");
}

void loop() {
  pollPort(Serial, usbLine);
  pollPort(bt, btLine);
  serviceAttach();
  serviceMotion();
}

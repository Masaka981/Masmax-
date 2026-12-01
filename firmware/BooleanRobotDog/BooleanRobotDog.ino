// =====================================================================
//  BOOLEAN ROBOT DOG FIRMWARE  v2.0
//  Quadruped firefighting robot: 8 leg servos (hip + knee per leg),
//  nozzle servo, pump relay, HC-05/HC-06 Bluetooth.
//
//  Companion app: BOOLEAN MOTION STUDIO (Android)
//
//  LEGACY COMMANDS (single characters, unchanged):
//    F  forward trot        B  backward trot
//    E  forward crawl       L  backward crawl
//    S  stop / home pose
//    J0..J255 body height   G0..G255 body pitch (128 = level)
//    Q  pitch up step       P  pitch down step
//    H  nozzle up           K  nozzle down
//    M  pump ON             n  pump OFF
//
//  EXTENSION COMMANDS (one line, start with '$', end with newline):
//    see docs/PROTOCOL.md. The app only sends these after "$?" has
//    been answered with "@INFO BOOLEAN-DOG ...", so an old firmware
//    never receives them.
//
//  Wiring: Config.h        Editable parameters: Params.h (+ app)
// =====================================================================
#include <Servo.h>
#include <EEPROM.h>
#include <math.h>
#include "Config.h"
#include "Params.h"
#include "RobotTypes.h"

#if BT_USE_SOFTSERIAL
#include <SoftwareSerial.h>
SoftwareSerial btSerial(BT_SOFT_RX, BT_SOFT_TX);
#define BT btSerial
#else
#define BT Serial
#endif

#define FW_VERSION "2.0"

// ---------------------------------------------------------------------
//  Parameter table (names + limits in flash, values in RAM/EEPROM)
// ---------------------------------------------------------------------
#define PARAM_NAME(n, mn, mx, df) const char PN_##n[] PROGMEM = #n;
PARAM_LIST(PARAM_NAME)
#define PARAM_DEF(n, mn, mx, df) {PN_##n, mn, mx, df},
const ParamDef PDEF[PARAM_COUNT] PROGMEM = {PARAM_LIST(PARAM_DEF)};

int16_t P[PARAM_COUNT];

#define EE_MAGIC0 0xB0
#define EE_MAGIC1 0x0D
#define EE_VER 1

// ---------------------------------------------------------------------
//  Robot state
// ---------------------------------------------------------------------
enum { FL = 0, FR = 1, BL = 2, BR = 3 };
const uint8_t SERVO_PINS[8] = {PIN_FL_HIP, PIN_FL_KNEE, PIN_FR_HIP, PIN_FR_KNEE,
                               PIN_BL_HIP, PIN_BL_KNEE, PIN_BR_HIP, PIN_BR_KNEE};
// Gait phase offsets. Trot pairs the diagonals FL+BR and FR+BL.
const float TROT_OFS[4] = {0.0f, 0.5f, 0.5f, 0.0f};
// Crawl (creep) order FL -> BR -> FR -> BL, one leg in the air at a time.
const float CRAWL_OFS[4] = {0.0f, 0.5f, 0.75f, 0.25f};

Servo legServo[8];
Servo nozzleServo;
LegState leg[4];

Mode mode = MODE_STAND;
uint8_t heightVal = 128;   // last accepted J value
float pitchDeg = 0;        // body pitch, + = nose up
float rollDeg = 0;         // body roll,  + = left side up (lean right)
float phase = 0;           // gait phase 0..1
uint32_t gaitStart = 0;
uint32_t lastTick = 0;
uint32_t lastRx = 0;
int16_t rawAngle[9];       // $RAW overrides in calibration mode (-1 = none)
float lastServo[8];

bool pumpOn = false;
uint32_t pumpSince = 0;

float nzAngle = 90, nzTarget = 90;
bool nzSweep = false;

// serial parser
char lineBuf[72];
uint8_t lineLen = 0;
bool inLine = false;
char pendCmd = 0;          // 'J' or 'G' waiting for digits
int16_t pendVal = 0;
uint8_t pendDigits = 0;
uint32_t pendTime = 0;

// ---------------------------------------------------------------------
//  Parameters
// ---------------------------------------------------------------------
void readDef(uint8_t i, ParamDef &d) { memcpy_P(&d, &PDEF[i], sizeof(ParamDef)); }

void loadDefaults() {
  ParamDef d;
  for (uint8_t i = 0; i < PARAM_COUNT; i++) { readDef(i, d); P[i] = d.df; }
}

uint8_t eeChecksum() {
  uint8_t c = 0x5A;
  for (uint8_t i = 0; i < PARAM_COUNT; i++) {
    c ^= (uint8_t)(P[i] & 0xFF);
    c = (uint8_t)((c << 1) | (c >> 7));
    c ^= (uint8_t)(P[i] >> 8);
  }
  return c;
}

void saveParams() {
  EEPROM.update(0, EE_MAGIC0);
  EEPROM.update(1, EE_MAGIC1);
  EEPROM.update(2, EE_VER);
  EEPROM.update(3, PARAM_COUNT);
  for (uint8_t i = 0; i < PARAM_COUNT; i++) {
    EEPROM.update(4 + 2 * i, P[i] & 0xFF);
    EEPROM.update(5 + 2 * i, (P[i] >> 8) & 0xFF);
  }
  EEPROM.update(4 + 2 * PARAM_COUNT, eeChecksum());
}

bool loadParams() {
  if (EEPROM.read(0) != EE_MAGIC0 || EEPROM.read(1) != EE_MAGIC1 ||
      EEPROM.read(2) != EE_VER || EEPROM.read(3) != PARAM_COUNT) return false;
  ParamDef d;
  for (uint8_t i = 0; i < PARAM_COUNT; i++) {
    P[i] = (int16_t)(EEPROM.read(4 + 2 * i) | (EEPROM.read(5 + 2 * i) << 8));
  }
  if (EEPROM.read(4 + 2 * PARAM_COUNT) != eeChecksum()) { loadDefaults(); return false; }
  for (uint8_t i = 0; i < PARAM_COUNT; i++) {
    readDef(i, d);
    P[i] = constrain(P[i], d.mn, d.mx);
  }
  return true;
}

int findParam(const char *name) {
  ParamDef d;
  for (uint8_t i = 0; i < PARAM_COUNT; i++) {
    readDef(i, d);
    if (strcmp_P(name, d.name) == 0) return i;
  }
  return -1;
}

void printParam(uint8_t i) {
  ParamDef d;
  readDef(i, d);
  BT.print(F("@P "));
  BT.print((const __FlashStringHelper *)d.name);
  BT.print(' '); BT.print(P[i]);
  BT.print(' '); BT.print(d.mn);
  BT.print(' '); BT.println(d.mx);
}

// ---------------------------------------------------------------------
//  Kinematics
// ---------------------------------------------------------------------
float bodyZ() {
  return P[P_zMin] + (P[P_zMax] - P[P_zMin]) * (heightVal / 255.0f);
}

uint8_t heightFromZ(float z) {
  float span = P[P_zMax] - P[P_zMin];
  if (span <= 0) return 128;
  return (uint8_t)constrain((int)((z - P[P_zMin]) / span * 255.0f + 0.5f), 0, 255);
}

// Distance hip -> foot (down) for one leg at the given posture.
float legBaseZ(uint8_t l, float zb, float pitch, float roll) {
  float h = (P[P_bodyLen] * 0.5f) * tan(pitch * DEG_TO_RAD);
  float w = (P[P_bodyWid] * 0.5f) * tan(roll * DEG_TO_RAD);
  float z = zb;
  z += (l == FL || l == FR) ? h : -h;
  z += (l == FL || l == BL) ? w : -w;
  return z;
}

bool reachable(float x, float z) {
  float d = sqrt(x * x + z * z);
  return d > fabs((float)(P[P_L1] - P[P_L2])) + 2.0f && d < (P[P_L1] + P[P_L2]) - 2.0f && z > 5.0f;
}

// Safety validation for a requested posture: every leg must stay inside
// the configured height window and be able to walk (full step + lift).
bool postureOk(float zb, float pitch, float roll) {
  float half = P[P_stepLen] * 0.5f;
  for (uint8_t l = 0; l < 4; l++) {
    float z = legBaseZ(l, zb, pitch, roll);
    if (z < P[P_zMin] - 0.5f || z > P[P_zMax] + 0.5f) return false;
    if (!reachable(P[P_xNeu] + half, z) || !reachable(P[P_xNeu] - half, z)) return false;
    if (!reachable(P[P_xNeu], z - P[P_stepHt])) return false;
  }
  return true;
}

// 2-link planar IK. x forward, z down from the hip axis.
// hip: thigh angle from vertical (+ forward). knee: interior angle (180 = straight).
bool solveIK(uint8_t l, float x, float z, float &hip, float &knee) {
  if (!reachable(x, z)) return false;
  float L1 = P[P_L1], L2 = P[P_L2];
  float d2 = x * x + z * z, d = sqrt(d2);
  float ck = constrain((L1 * L1 + L2 * L2 - d2) / (2 * L1 * L2), -1.0f, 1.0f);
  float ca = constrain((L1 * L1 + d2 - L2 * L2) / (2 * L1 * d), -1.0f, 1.0f);
  float bend = P[P_FL_bend + l];
  hip = (atan2(x, z) - bend * acos(ca)) * RAD_TO_DEG;
  knee = acos(ck) * RAD_TO_DEG;
  return true;
}

// Logical joint angle -> servo angle using offset, direction and limits.
// Hip: 90 = thigh vertical.  Knee: 90 = shin at right angle to thigh.
float jointToServo(uint8_t j, float logical) {
  uint8_t b = j * 4;  // FLh_off, FLh_dir, FLh_min, FLh_max ...
  float s = 90.0f + P[b + 1] * logical + P[b];
  return constrain(s, (float)P[b + 2], (float)P[b + 3]);
}

void writeServo(Servo &s, float a) {
  a = constrain(a, 0.0f, 180.0f);
  s.writeMicroseconds(544 + (int)(a * (1856.0f / 180.0f)));
}

void gaitFoot(float ph, float swing, float dir, float &x, float &z) {
  float S = P[P_stepLen], H = P[P_stepHt];
  if (ph < swing) {
    float s = ph / swing;
    x = (-0.5f + s) * S * dir;
    z = H * sin(PI * s);
  } else {
    float s = (ph - swing) / (1.0f - swing);
    x = (0.5f - s) * S * dir;
    z = 0;
  }
}

bool isGait(Mode m) { return m >= MODE_TROT_F && m <= MODE_CRAWL_B; }

// ---------------------------------------------------------------------
//  Rendering (called every tickMs)
// ---------------------------------------------------------------------
void renderLegs(uint32_t now) {
  if (mode == MODE_CAL) {
    for (uint8_t j = 0; j < 8; j++) {
      float a = rawAngle[j] >= 0 ? rawAngle[j] : jointToServo(j, 0);
      writeServo(legServo[j], a);
      lastServo[j] = a;
    }
    return;
  }
  float zb = bodyZ();
  float ramp = 1.0f, dir = 1.0f, swing = 0.5f;
  const float *ofs = TROT_OFS;
  if (isGait(mode)) {
    uint16_t period = (mode <= MODE_TROT_B) ? P[P_trotMs] : P[P_crawlMs];
    phase += (float)P[P_tickMs] / period;
    if (phase >= 1.0f) phase -= 1.0f;
    ramp = constrain((now - gaitStart) / (period * 0.5f), 0.0f, 1.0f);
    dir = (mode == MODE_TROT_B || mode == MODE_CRAWL_B) ? -1.0f : 1.0f;
    if (mode >= MODE_CRAWL_F) { swing = 0.25f; ofs = CRAWL_OFS; }
  }
  for (uint8_t l = 0; l < 4; l++) {
    LegState &L = leg[l];
    float ox = L.x.at(now), oz = L.z.at(now);
    if (isGait(mode)) {
      float ph = phase + ofs[l];
      if (ph >= 1.0f) ph -= 1.0f;
      float gx, gz;
      gaitFoot(ph, swing, dir, gx, gz);
      ox += gx * ramp;
      oz += gz * ramp;
    }
    L.curX = ox;
    L.curZ = oz;
    float hip, knee;
    if (!solveIK(l, P[P_xNeu] + ox, legBaseZ(l, zb, pitchDeg, rollDeg) - oz, hip, knee)) continue;
    hip += L.dh.at(now);
    knee += L.dk.at(now);
    float sh = jointToServo(l * 2, hip);
    float sk = jointToServo(l * 2 + 1, knee - 90.0f);
    writeServo(legServo[l * 2], sh);
    writeServo(legServo[l * 2 + 1], sk);
    lastServo[l * 2] = sh;
    lastServo[l * 2 + 1] = sk;
  }
}

float nzUpLimit() { return P[P_nzRev] ? P[P_nzMin] : P[P_nzMax]; }
float nzDownLimit() { return P[P_nzRev] ? P[P_nzMax] : P[P_nzMin]; }

void renderNozzle() {
  float lo = min(P[P_nzMin], P[P_nzMax]), hi = max(P[P_nzMin], P[P_nzMax]);
  nzTarget = constrain(nzTarget, lo, hi);
  if (nzSweep && fabs(nzAngle - nzTarget) < 0.5f)
    nzTarget = (fabs(nzTarget - hi) < 0.5f) ? lo : hi;
  float step = P[P_nzSpeed];
  if (nzAngle < nzTarget) nzAngle = min(nzAngle + step, nzTarget);
  else if (nzAngle > nzTarget) nzAngle = max(nzAngle - step, nzTarget);
  float a = (mode == MODE_CAL && rawAngle[8] >= 0) ? rawAngle[8] : nzAngle;
  writeServo(nozzleServo, a);
}

// ---------------------------------------------------------------------
//  Actions
// ---------------------------------------------------------------------
void setPump(bool on) {
  pumpOn = on;
  pumpSince = millis();
  digitalWrite(PIN_PUMP, (on ^ (PUMP_ACTIVE_LOW != 0)) ? HIGH : LOW);
}

// Freeze the rendered foot positions into the tweens (leaving a gait).
void freezeLegs() {
  for (uint8_t l = 0; l < 4; l++) {
    leg[l].x.set(leg[l].curX);
    leg[l].z.set(leg[l].curZ);
  }
}

void leaveCal() {
  if (mode == MODE_CAL) {
    for (uint8_t j = 0; j < 9; j++) rawAngle[j] = -1;
  }
}

void stopHome(uint16_t ms) {
  leaveCal();
  if (isGait(mode)) freezeLegs();
  uint32_t now = millis();
  for (uint8_t l = 0; l < 4; l++) {
    leg[l].x.go(0, ms, now);
    leg[l].z.go(0, ms, now);
    leg[l].dh.go(0, ms, now);
    leg[l].dk.go(0, ms, now);
  }
  mode = MODE_STAND;
  phase = 0;
}

void startGait(Mode m) {
  if (mode == m) return;
  leaveCal();
  if (isGait(mode)) freezeLegs();
  uint32_t now = millis();
  uint16_t period = (m <= MODE_TROT_B) ? P[P_trotMs] : P[P_crawlMs];
  for (uint8_t l = 0; l < 4; l++) {   // blend any training pose out
    leg[l].x.go(0, period / 2, now);
    leg[l].z.go(0, period / 2, now);
    leg[l].dh.go(0, P[P_trn], now);
    leg[l].dk.go(0, P[P_trn], now);
  }
  mode = m;
  phase = 0;
  gaitStart = now;
}

void enterManual() {
  leaveCal();
  if (isGait(mode)) freezeLegs();
  mode = MODE_MANUAL;
}

void event(const __FlashStringHelper *tag, long v, bool withValue) {
  if (!P[P_echo]) return;
  BT.print(tag);
  if (withValue) BT.print(v);
  BT.println();
}

void applyHeight(int v) {
  v = constrain(v, 0, 255);
  uint8_t old = heightVal;
  heightVal = v;
  if (!postureOk(bodyZ(), pitchDeg, rollDeg)) {
    heightVal = old;
    event(F("@ERR posture J"), v, true);
    return;
  }
  event(F("@EV J"), v, true);
}

bool applyPitch(float deg) {
  if (!postureOk(bodyZ(), deg, rollDeg)) return false;
  pitchDeg = deg;
  return true;
}

bool applyRoll(float deg) {
  if (!postureOk(bodyZ(), pitchDeg, deg)) return false;
  rollDeg = deg;
  return true;
}

void printStatus() {
  BT.print(F("@ST m=")); BT.print(mode);
  BT.print(F(" h=")); BT.print(heightVal);
  BT.print(F(" p=")); BT.print((int)lround(pitchDeg * 10));
  BT.print(F(" r=")); BT.print((int)lround(rollDeg * 10));
  BT.print(F(" pu=")); BT.print(pumpOn ? 1 : 0);
  BT.print(F(" nz=")); BT.print((int)lround(nzAngle));
  BT.print(F(" sw=")); BT.println(nzSweep ? 1 : 0);
}

void printInfo() {
  BT.print(F("@INFO BOOLEAN-DOG " FW_VERSION " params="));
  BT.print(PARAM_COUNT);
  BT.println(F(" legs=4 joints=8 nozzle=1 pump=1"));
}

void printJoints() {
  BT.print(F("@J"));
  for (uint8_t j = 0; j < 8; j++) { BT.print(' '); BT.print((int)lround(lastServo[j])); }
  BT.println();
}

// ---------------------------------------------------------------------
//  Legacy single-character commands
// ---------------------------------------------------------------------
void legacyCommand(char c) {
  switch (c) {
    case 'F': startGait(MODE_TROT_F); event(F("@EV F"), 0, false); break;
    case 'B': startGait(MODE_TROT_B); event(F("@EV B"), 0, false); break;
    case 'E': startGait(MODE_CRAWL_F); event(F("@EV E"), 0, false); break;
    case 'L': startGait(MODE_CRAWL_B); event(F("@EV L"), 0, false); break;
    case 'S':
      stopHome(P[P_trn]);
      if (P[P_stopPump]) setPump(false);
      event(F("@EV S"), 0, false);
      break;
    case 'Q':
      if (applyPitch(min(pitchDeg + P[P_pitchStep], (float)P[P_pitchMax]))) event(F("@EV Q"), 0, false);
      else event(F("@ERR posture Q"), 0, false);
      break;
    case 'P':
      if (applyPitch(max(pitchDeg - P[P_pitchStep], -(float)P[P_pitchMax]))) event(F("@EV P"), 0, false);
      else event(F("@ERR posture P"), 0, false);
      break;
    case 'H':
    case 'K': {
      bool up = (c == 'H');
      float sign = (up ? 1.0f : -1.0f) * (P[P_nzRev] ? -1.0f : 1.0f);
      if (P[P_nzMode] == 0) { nzSweep = false; nzTarget = nzAngle + sign * P[P_nzStep]; }
      else if (P[P_nzMode] == 1) { nzSweep = false; nzTarget = up ? nzUpLimit() : nzDownLimit(); }
      else { nzSweep = true; nzTarget = up ? nzUpLimit() : nzDownLimit(); }
      event(up ? F("@EV H") : F("@EV K"), 0, false);
      break;
    }
    case 'M': setPump(true); event(F("@EV M"), 0, false); break;
    case 'n': setPump(false); event(F("@EV n"), 0, false); break;
    default: break;  // whitespace, newlines and unknown bytes are ignored
  }
}

void finishPending() {
  if (!pendCmd) return;
  char c = pendCmd;
  pendCmd = 0;
  if (pendDigits == 0) return;
  if (c == 'J') applyHeight(pendVal);
  else {
    int v = constrain(pendVal, 0, 255);
    float deg = (v - 128) / 127.0f * P[P_pitchMax];
    if (applyPitch(constrain(deg, -(float)P[P_pitchMax], (float)P[P_pitchMax]))) event(F("@EV G"), v, true);
    else event(F("@ERR posture G"), v, true);
  }
}

// ---------------------------------------------------------------------
//  Extension ($) commands
// ---------------------------------------------------------------------
long argL(char *&rest, long def) {
  char *t = strtok_r(NULL, " ,", &rest);
  return t ? atol(t) : def;
}

void ok(const __FlashStringHelper *what) { BT.print(F("@OK ")); BT.println(what); }
void err(const __FlashStringHelper *what) { BT.print(F("@ERR ")); BT.println(what); }

void extCommand(char *line) {
  char *rest;
  char *cmd = strtok_r(line, " ,", &rest);
  if (!cmd) return;
  for (char *p = cmd; *p; p++) *p = toupper(*p);

  if (!strcmp(cmd, "?") || !strcmp(cmd, "INFO")) { printInfo(); return; }
  if (!strcmp(cmd, "PING")) { BT.println(F("@PONG")); return; }
  if (!strcmp(cmd, "STATUS")) { printStatus(); return; }
  if (!strcmp(cmd, "JOINTS")) { printJoints(); return; }

  if (!strcmp(cmd, "LIST")) {
    for (uint8_t i = 0; i < PARAM_COUNT; i++) printParam(i);
    BT.println(F("@END LIST"));
    return;
  }
  if (!strcmp(cmd, "GET") || !strcmp(cmd, "SET")) {
    char *name = strtok_r(NULL, " ,", &rest);
    int i = name ? findParam(name) : -1;
    if (i < 0) { err(F("param")); return; }
    if (cmd[0] == 'S') {
      char *val = strtok_r(NULL, " ,", &rest);
      if (!val) { err(F("value")); return; }
      ParamDef d;
      readDef(i, d);
      P[i] = constrain(atoi(val), d.mn, d.mx);
    }
    printParam(i);
    return;
  }
  if (!strcmp(cmd, "SAVE")) { saveParams(); ok(F("SAVE")); return; }
  if (!strcmp(cmd, "LOAD")) { if (loadParams()) ok(F("LOAD")); else err(F("no saved params")); return; }
  if (!strcmp(cmd, "DEFAULTS")) { loadDefaults(); ok(F("DEFAULTS")); return; }

  if (!strcmp(cmd, "ROLL")) {
    int v = constrain((int)argL(rest, 128), 0, 255);
    float deg = (v - 128) / 127.0f * P[P_rollMax];
    if (applyRoll(deg)) { BT.print(F("@EV ROLL ")); BT.println(v); }
    else err(F("posture ROLL"));
    return;
  }

  // $LEG mask x z [ms] : foot offset from neutral (x forward mm, z lift mm)
  if (!strcmp(cmd, "LEG")) {
    uint8_t mask = argL(rest, 0) & 0x0F;
    float x = argL(rest, 0), z = argL(rest, 0);
    uint16_t ms = constrain(argL(rest, P[P_trn]), 0L, 10000L);
    float zb = bodyZ();
    for (uint8_t l = 0; l < 4; l++)
      if ((mask & (1 << l)) && !reachable(P[P_xNeu] + x, legBaseZ(l, zb, pitchDeg, rollDeg) - z)) {
        err(F("reach"));
        return;
      }
    enterManual();
    uint32_t now = millis();
    for (uint8_t l = 0; l < 4; l++)
      if (mask & (1 << l)) { leg[l].x.go(x, ms, now); leg[l].z.go(z, ms, now); }
    ok(F("LEG"));
    return;
  }
  // $JNT mask dhip dknee [ms] : extra joint angles on top of the IK pose
  if (!strcmp(cmd, "JNT")) {
    uint8_t mask = argL(rest, 0) & 0x0F;
    float dh = constrain(argL(rest, 0), -60L, 60L), dk = constrain(argL(rest, 0), -60L, 60L);
    uint16_t ms = constrain(argL(rest, P[P_trn]), 0L, 10000L);
    enterManual();
    uint32_t now = millis();
    for (uint8_t l = 0; l < 4; l++)
      if (mask & (1 << l)) { leg[l].dh.go(dh, ms, now); leg[l].dk.go(dk, ms, now); }
    ok(F("JNT"));
    return;
  }
  if (!strcmp(cmd, "NEUTRAL")) { stopHome(constrain(argL(rest, P[P_trn]), 0L, 10000L)); ok(F("NEUTRAL")); return; }

  if (!strcmp(cmd, "NZ")) { nzSweep = false; nzTarget = argL(rest, P[P_nzHome]); ok(F("NZ")); return; }
  if (!strcmp(cmd, "NZH")) { nzSweep = false; nzTarget = nzAngle; ok(F("NZH")); return; }
  if (!strcmp(cmd, "SWEEP")) {
    nzSweep = argL(rest, 1) != 0;
    if (nzSweep) nzTarget = nzUpLimit();
    else nzTarget = nzAngle;
    ok(F("SWEEP"));
    return;
  }

  if (!strcmp(cmd, "CAL")) {
    if (isGait(mode)) freezeLegs();
    for (uint8_t j = 0; j < 9; j++) rawAngle[j] = -1;
    mode = MODE_CAL;
    ok(F("CAL"));
    return;
  }
  if (!strcmp(cmd, "RAW")) {
    if (mode != MODE_CAL) { err(F("RAW needs $CAL")); return; }
    int j = argL(rest, -1), a = argL(rest, -1);
    if (j < 0 || j > 8) { err(F("joint")); return; }
    rawAngle[j] = (a < 0) ? -1 : constrain(a, 0, 180);
    ok(F("RAW"));
    return;
  }
  err(F("unknown"));
}

// ---------------------------------------------------------------------
//  Serial input
// ---------------------------------------------------------------------
void handleByte(char c) {
  if (inLine) {
    if (c == '\n' || c == '\r') {
      lineBuf[lineLen] = 0;
      inLine = false;
      extCommand(lineBuf);
    } else if (lineLen < sizeof(lineBuf) - 1) {
      lineBuf[lineLen++] = c;
    }
    return;
  }
  if (pendCmd) {
    if (c >= '0' && c <= '9' && pendDigits < 4) {
      pendVal = pendVal * 10 + (c - '0');
      pendDigits++;
      pendTime = millis();
      return;
    }
    finishPending();
  }
  if (c == '$') { inLine = true; lineLen = 0; return; }
  if (c == 'J' || c == 'G') {
    pendCmd = c; pendVal = 0; pendDigits = 0; pendTime = millis();
    return;
  }
  legacyCommand(c);
}

// ---------------------------------------------------------------------
void setup() {
  // Pump OFF before anything else.
  digitalWrite(PIN_PUMP, PUMP_ACTIVE_LOW ? HIGH : LOW);
  pinMode(PIN_PUMP, OUTPUT);
  setPump(false);

  BT.begin(BT_BAUD);
  if (!loadParams()) loadDefaults();
  for (uint8_t j = 0; j < 9; j++) rawAngle[j] = -1;

  heightVal = heightFromZ(P[P_zDef]);
  if (!postureOk(bodyZ(), 0, 0)) heightVal = 128;
  nzAngle = nzTarget = P[P_nzHome];

  // Compute the home pose before attaching so the servos start there.
  uint32_t now = millis();
  for (uint8_t l = 0; l < 4; l++) {
    leg[l].x.set(0); leg[l].z.set(0); leg[l].dh.set(0); leg[l].dk.set(0);
  }
  renderLegs(now);
  renderNozzle();
  for (uint8_t j = 0; j < 8; j++) legServo[j].attach(SERVO_PINS[j]);
  nozzleServo.attach(PIN_NOZZLE);

  lastTick = lastRx = now;
  printInfo();
}

void loop() {
  while (BT.available()) {
    lastRx = millis();
    handleByte((char)BT.read());
  }
  uint32_t now = millis();
  // "J128" without a terminator: finish once the digits stop arriving.
  if (pendCmd && now - pendTime > 40) finishPending();

  if (P[P_btWdMs] > 0 && isGait(mode) && now - lastRx > (uint32_t)P[P_btWdMs]) {
    stopHome(P[P_trn]);
    event(F("@EV WATCHDOG"), 0, false);
  }
  if (pumpOn && P[P_pumpMaxS] > 0 && now - pumpSince > (uint32_t)P[P_pumpMaxS] * 1000UL) {
    setPump(false);
    event(F("@EV PUMP TIMEOUT"), 0, false);
  }
  if (now - lastTick >= (uint32_t)P[P_tickMs]) {
    lastTick = now;
    renderLegs(now);
    renderNozzle();
  }
}

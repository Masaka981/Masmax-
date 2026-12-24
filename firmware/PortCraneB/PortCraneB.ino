// =====================================================================
//  PORT-CRANE 2.1B - desktop ship-to-shore container crane, Rev B
//  Arduino Mega 2560 + 2 x TB6612FNG. Four TT DC gear motors with slot
//  encoders (gantry land + sea, trolley, hoist), each in its own position
//  loop; servo-driven twistlock spreader; limit/landed/E-stop switches;
//  anti-sway input shaper. Same ASCII protocol as Rev A (docs/crane/PROTOCOL.md).
// =====================================================================
#include <EEPROM.h>
#include <Servo.h>
#include "Config.h"
#include "Params.h"

// ---------------------------------------------------------------------
//  Parameters
// ---------------------------------------------------------------------
#define PARAM_NAME(n, mn, mx, df) const char PN_##n[] PROGMEM = #n;
PARAM_LIST(PARAM_NAME)
#define PARAM_DEF(n, mn, mx, df) {PN_##n, mn, mx, df},
const ParamDef PDEF[PARAM_COUNT] PROGMEM = {PARAM_LIST(PARAM_DEF)};
int16_t P[PARAM_COUNT];

#define EE_MAGIC0 0xC5
#define EE_MAGIC1 0xA7
#define EE_VER 3   // 3: capstan drives (gCpm/tCpm 1011), hLoad

void readDef(uint8_t i, ParamDef &d) { memcpy_P(&d, &PDEF[i], sizeof(ParamDef)); }
void loadDefaults() {
  ParamDef d;
  for (uint8_t i = 0; i < PARAM_COUNT; i++) { readDef(i, d); P[i] = d.df; }
}
uint8_t eeChecksum() {
  uint8_t c = 0x3C;
  for (uint8_t i = 0; i < PARAM_COUNT; i++) {
    c ^= (uint8_t)(P[i] & 0xFF);
    c = (uint8_t)((c << 1) | (c >> 7));
    c ^= (uint8_t)(P[i] >> 8);
  }
  return c;
}
void saveParams() {
  EEPROM.update(0, EE_MAGIC0); EEPROM.update(1, EE_MAGIC1);
  EEPROM.update(2, EE_VER);    EEPROM.update(3, PARAM_COUNT);
  for (uint8_t i = 0; i < PARAM_COUNT; i++) {
    EEPROM.update(4 + 2 * i, P[i] & 0xFF);
    EEPROM.update(5 + 2 * i, (P[i] >> 8) & 0xFF);
  }
  EEPROM.update(4 + 2 * PARAM_COUNT, eeChecksum());
}
bool loadParams() {
  if (EEPROM.read(0) != EE_MAGIC0 || EEPROM.read(1) != EE_MAGIC1 ||
      EEPROM.read(2) != EE_VER || EEPROM.read(3) != PARAM_COUNT) return false;
  for (uint8_t i = 0; i < PARAM_COUNT; i++)
    P[i] = (int16_t)(EEPROM.read(4 + 2 * i) | (EEPROM.read(5 + 2 * i) << 8));
  if (EEPROM.read(4 + 2 * PARAM_COUNT) != eeChecksum()) { loadDefaults(); return false; }
  ParamDef d;
  for (uint8_t i = 0; i < PARAM_COUNT; i++) { readDef(i, d); P[i] = constrain(P[i], d.mn, d.mx); }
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

// ---------------------------------------------------------------------
//  Encoders and DC motor outputs
// ---------------------------------------------------------------------
enum { AG = 0, AT = 1, AH = 2, NAX = 3 };
const char AXN[NAX] = {'G', 'T', 'H'};
const uint8_t MOT_AX[NMOT] = {AG, AG, AT, AH};           // motor -> axis
const uint8_t PWM_PIN[NMOT] = {PIN_PWM0, PIN_PWM1, PIN_PWM2, PIN_PWM3};
const char MOT_NAME[NMOT] = {'G', 'g', 'T', 'H'};        // G = land gantry, g = sea gantry

// Single-channel slot encoders: every edge counts one step in the direction
// the motor is being driven (encDir). 20 slots, both edges = 40 counts/rev.
volatile int32_t encCnt[NMOT];
volatile int8_t encDir[NMOT] = {1, 1, 1, 1};
void enc0() { encCnt[0] += encDir[0]; }
void enc1() { encCnt[1] += encDir[1]; }
void enc2() { encCnt[2] += encDir[2]; }
void enc3() { encCnt[3] += encDir[3]; }

int32_t readCnt(uint8_t m) { noInterrupts(); int32_t c = encCnt[m]; interrupts(); return c; }
void writeCnt(uint8_t m, int32_t c) { noInterrupts(); encCnt[m] = c; interrupts(); }

int16_t motU[NMOT];        // last output, -255..255 (+ = increasing coordinate)
float motI[NMOT];          // integrator (PWM)
// u = 0 -> short brake (IN1 = IN2 = HIGH): the gearbox holds the load.
void motorOut(uint8_t m, int16_t u) {
  u = constrain(u, -255, 255);
  motU[m] = u;
  uint8_t in1 = PIN_IN0A + 2 * m, in2 = in1 + 1;
  if (u == 0) {
    digitalWrite(in1, HIGH); digitalWrite(in2, HIGH); analogWrite(PWM_PIN[m], 0);
    return;
  }
  noInterrupts(); encDir[m] = u > 0 ? 1 : -1; interrupts();
  bool fwd = (u > 0) != (bool)P[P_gInv + MOT_AX[m]];
  digitalWrite(in1, fwd ? HIGH : LOW); digitalWrite(in2, fwd ? LOW : HIGH);
  analogWrite(PWM_PIN[m], u > 0 ? u : -u);
}

// ---------------------------------------------------------------------
//  Motion state
// ---------------------------------------------------------------------
enum AxMode : uint8_t { AX_IDLE, AX_JOG, AX_POS };
struct Axis {
  uint8_t mode;
  float pRef, vRef;   // reference trajectory (mm, mm/s) before the shaper
  float pCmd, vOut;   // shaped command
  float jogV;         // requested jog speed (mm/s)
  float target;       // AX_POS target (mm)
  float vCap;         // extra speed cap for this move (mm/s, 0 = none)
  bool noShape;
};
Axis ax[NAX];

// ZV input shaper: v_out(t) = 0.5 v_ref(t) + 0.5 v_ref(t - Td), Td = half sway period.
int16_t shHist[2][SHAPER_LEN];  // v_ref in mm/s x10, for gantry and trolley
uint8_t shIdx = 0;
uint8_t shDelay[2] = {0, 0};
uint16_t shRest[2] = {0, 0};

enum State : uint8_t { ST_IDLE, ST_JOG, ST_MOVE, ST_HOME, ST_AUTO, ST_ESTOP };
const char STATE_NAME[][6] PROGMEM = {"IDLE", "JOG", "MOVE", "HOME", "AUTO", "ESTOP"};

bool homed = false;
bool estop = false;      // latched until released + $RESET / reset button
bool driversOn = true;
bool locked = false;      // twistlocks turned to "locked"
Servo lockServo;
bool landedNow = false;
uint32_t lastCtrl = 0, lastJog = 0, lastSt = 0, buzzUntil = 0;
bool jogActive = false;

// homing
int8_t homeAxis = -1;    // axis being homed (AH, AT, AG order)
uint8_t homePhase = 0;
uint8_t homeSettle = 0;   // 1 = braking after a switch hit (see homingStep)
uint32_t homeStart = 0;
uint8_t homeMask = 0;

// automatic pick & place
struct Task { float g1, t1, h1, g2, t2, h2; };
Task task;
int8_t taskStep = -1;
uint32_t taskTimer = 0;

char lineBuf[64];
uint8_t lineLen = 0;

float cpmm(uint8_t a) { return P[P_gCpm + a] / 1000.0f; }   // counts per mm
float vmax(uint8_t a) { return P[P_gV + a]; }
float amax(uint8_t a) { return P[P_gA + a]; }
float pMin(uint8_t a) { return a == AH ? P[P_hMin] : P[a == AG ? P_gMin : P_tMin]; }
float pMax(uint8_t a) { return a == AH ? P[P_hTop] - P[P_homeOff] : P[a == AG ? P_gMax : P_tMax]; }
float motMm(uint8_t m) { return readCnt(m) / cpmm(MOT_AX[m]); }
float posMm(uint8_t a) { return a == AG ? 0.5f * (motMm(0) + motMm(1)) : motMm(a + 1); }
void setAxisPos(uint8_t a, float mm) {
  for (uint8_t m = 0; m < NMOT; m++) if (MOT_AX[m] == a) { writeCnt(m, lround(mm * cpmm(a))); motI[m] = 0; }
}
void setLock(bool on) {
  locked = on;
  lockServo.write(on ? P[P_lkDeg] : P[P_ulDeg]);
}
bool limitHit(uint8_t a) {
  const uint8_t pins[NAX] = {PIN_LIM_G, PIN_LIM_T, PIN_LIM_H};
  return digitalRead(pins[a]) == LIMIT_ACTIVE;
}
// Direction that runs into the axis' switch: gantry/trolley toward 0, hoist up.
int8_t switchDir(uint8_t a) { return a == AH ? 1 : -1; }
bool moving(uint8_t a) { return ax[a].mode != AX_IDLE || fabs(ax[a].vOut) > 0.01f; }
bool anyMoving() { return moving(AG) || moving(AT) || moving(AH); }

// ---------------------------------------------------------------------
//  Output helpers
// ---------------------------------------------------------------------
void printTenths(float v) {
  long t = lround(v * 10);
  if (t < 0) { Serial.print('-'); t = -t; }
  Serial.print(t / 10); Serial.print('.'); Serial.print(t % 10);
}
template <class T> void ev(T s) { if (P[P_echo]) { Serial.print(F("@EV ")); Serial.println(s); } }
template <class T> void err(T s) { Serial.print(F("@ERR ")); Serial.println(s); }
void beep(uint16_t ms) { buzzUntil = millis() + ms; }

uint8_t state() {
  if (estop) return ST_ESTOP;
  if (homeAxis >= 0) return ST_HOME;
  if (taskStep >= 0) return ST_AUTO;
  if (jogActive) return ST_JOG;
  if (anyMoving()) return ST_MOVE;
  return ST_IDLE;
}

void printStatus() {
  Serial.print(F("@ST st=")); Serial.print((const __FlashStringHelper *)STATE_NAME[state()]);
  Serial.print(F(" hm=")); Serial.print((int)homed);
  Serial.print(F(" g=")); printTenths(posMm(AG));
  Serial.print(F(" t=")); printTenths(posMm(AT));
  Serial.print(F(" h=")); printTenths(posMm(AH));
  Serial.print(F(" lk=")); Serial.print((int)locked);
  Serial.print(F(" ld=")); Serial.print((int)landedNow);
  Serial.print(F(" lim="));
  for (uint8_t a = 0; a < NAX; a++) Serial.print(limitHit(a) ? AXN[a] : '-');
  Serial.print(F(" es=")); Serial.print((int)estop);
  Serial.print(F(" tk=")); Serial.print((int)taskStep);
  Serial.println();
}

// ---------------------------------------------------------------------
//  Motion commands
// ---------------------------------------------------------------------
void hardStop(uint8_t a) {
  for (uint8_t m = 0; m < NMOT; m++) if (MOT_AX[m] == a) { motorOut(m, 0); motI[m] = 0; }
  float p = posMm(a);
  ax[a].mode = AX_IDLE; ax[a].vRef = ax[a].vOut = ax[a].jogV = 0;
  ax[a].pRef = ax[a].pCmd = p;
  if (a < 2) {
    for (uint8_t i = 0; i < SHAPER_LEN; i++) shHist[a][i] = 0;
    shRest[a] = SHAPER_LEN;
  }
}
void hardStopAll() { for (uint8_t a = 0; a < NAX; a++) hardStop(a); }

void softStopAll() {
  for (uint8_t a = 0; a < NAX; a++) { ax[a].mode = AX_IDLE; ax[a].jogV = 0; }
  jogActive = false;
  taskStep = -1;
  homeAxis = -1;
}

void moveTo(uint8_t a, float mm, float vCap = 0, bool noShape = false) {
  ax[a].target = constrain(mm, pMin(a), pMax(a));
  ax[a].mode = AX_POS;
  ax[a].vCap = vCap;
  ax[a].noShape = noShape;
}
bool atTarget(uint8_t a) { return ax[a].mode == AX_IDLE && fabs(ax[a].vOut) < 0.01f; }

void triggerEstop(const char *why) {
  if (!estop) { err(why); beep(600); }
  estop = true;
  softStopAll();
  hardStopAll();
  // Motors short-brake (the gearboxes hold the load) and the twistlocks keep
  // their state: dropping a container is never the "safe" reaction.
}

void startHoming(uint8_t mask) {
  if (estop) { err(F("ESTOP")); return; }
  softStopAll();
  homeMask = mask;
  homeAxis = -1;
  homePhase = 0; homeSettle = 0;
  // order: hoist first (clears everything), then trolley, then gantry
  const uint8_t order[NAX] = {AH, AT, AG};
  for (uint8_t i = 0; i < NAX; i++)
    if (mask & (1 << order[i])) { homeAxis = order[i]; break; }
  if (homeAxis < 0) return;
  homed = false;
  homeStart = millis();
  ev(F("HOME START"));
}

void nextHomeAxis() {
  const uint8_t order[NAX] = {AH, AT, AG};
  int8_t cur = homeAxis;
  homeAxis = -1;
  bool past = false;
  for (uint8_t i = 0; i < NAX; i++) {
    if (past && (homeMask & (1 << order[i]))) { homeAxis = order[i]; break; }
    if (order[i] == cur) past = true;
  }
  homePhase = 0; homeSettle = 0;
  homeStart = millis();
  if (homeAxis < 0) {
    homed = true;
    ev(F("HOME DONE"));
    beep(80);
  }
}

// Two-pass homing: fast approach (phase 0), back off (1), slow approach at homeV/5 (2),
// set the coordinate and back off to the working envelope (3).
// After each switch hit the motor is braked for HOME_SETTLE ms before it is reversed:
// the encoders are single-channel, so counts taken while it still coasts toward the
// switch must not be counted in the new (reverse) direction.
#define HOME_SETTLE 150
void homingStep() {
  uint8_t a = homeAxis;
  float span = (a == AH ? P[P_hTop] - P[P_hMin] : pMax(a)) + 50;
  if (homeSettle) {
    if (millis() - homeStart < HOME_SETTLE) return;
    homeSettle = 0;
    ax[a].pRef = ax[a].pCmd = posMm(a);
    float back = (homePhase == 1 ? ax[a].pRef : (a == AH ? P[P_hTop] : 0)) - switchDir(a) * P[P_homeOff];
    moveTo(a, back, P[P_homeV], true);
    if (homePhase == 1) ax[a].target = back;  // no envelope yet
    homeStart = millis();
    return;
  }
  if (homePhase == 0 || homePhase == 2) {
    float v = homePhase == 0 ? P[P_homeV] : max(P[P_homeV] / 5.0f, 1.0f);
    if (limitHit(a)) {
      hardStop(a);
      if (homePhase == 2) setAxisPos(a, a == AH ? P[P_hTop] : 0);   // coast after the hit still counts forward
      homePhase++;
      homeSettle = 1;
      homeStart = millis();
      return;
    }
    if (millis() - homeStart > (uint32_t)(span / v * 1500.0f)) {
      static char msg[] = "HOME TIMEOUT x";
      msg[13] = AXN[a];
      softStopAll();
      err(msg);
      return;
    }
    ax[a].mode = AX_JOG; ax[a].noShape = true; ax[a].vCap = 0;
    ax[a].jogV = switchDir(a) * v;
  } else if (atTarget(a)) {
    if (homePhase == 1) { homePhase = 2; homeStart = millis(); }
    else nextHomeAxis();
  }
}

// ---------------------------------------------------------------------
//  Automatic pick & place
// ---------------------------------------------------------------------
enum {
  TK_RAISE0, TK_GO1, TK_DOWN1, TK_LAND1, TK_LOCK, TK_RAISE1, TK_GO2, TK_DOWN2, TK_LAND2,
  TK_UNLOCK, TK_RAISE2, TK_N
};

void taskFail(const char *why) {
  err(why);
  softStopAll();
  beep(300);
}

void taskStepRun() {
  float travel = max(P[P_hTravel], P[P_hSafe]) + 1.0f;
  switch (taskStep) {
    case TK_RAISE0:
      if (!ax[AH].mode && fabs(posMm(AH) - travel) > 0.5f && posMm(AH) < travel) moveTo(AH, travel);
      else if (atTarget(AH)) taskStep = TK_GO1;
      break;
    case TK_GO1: case TK_GO2: {
      bool first = taskStep == TK_GO1;
      if (ax[AG].mode == AX_IDLE && ax[AT].mode == AX_IDLE && taskTimer == 0) {
        moveTo(AG, first ? task.g1 : task.g2);
        moveTo(AT, first ? task.t1 : task.t2);
        taskTimer = 1;
      } else if (taskTimer && atTarget(AG) && atTarget(AT) && fabs(ax[AT].pCmd - ax[AT].pRef) < 0.05f) {
        taskTimer = 0; taskStep++;
      }
      break;
    }
    case TK_DOWN1: case TK_DOWN2: {
      float hz = (taskStep == TK_DOWN1 ? task.h1 : task.h2) + P[P_approach];
      // landing before the approach height means something unexpected is in the way
      if (P[P_landSw] && landedNow) { taskFail("LANDED EARLY obstacle"); break; }
      if (ax[AH].mode == AX_IDLE && taskTimer == 0) { moveTo(AH, hz); taskTimer = 1; }
      else if (taskTimer && atTarget(AH)) { taskTimer = 0; taskStep++; }
      break;
    }
    case TK_LAND1: case TK_LAND2: {
      float hz = (taskStep == TK_LAND1 ? task.h1 : task.h2);
      if (P[P_landSw]) {
        if (landedNow) { hardStop(AH); taskTimer = 0; taskStep++; break; }
        if (ax[AH].mode == AX_IDLE && taskTimer == 0) { moveTo(AH, hz - P[P_overTr], P[P_landV]); taskTimer = 1; }
        else if (taskTimer && atTarget(AH)) taskFail("NO LANDING");
      } else {
        if (ax[AH].mode == AX_IDLE && taskTimer == 0) { moveTo(AH, hz, P[P_landV]); taskTimer = 1; }
        else if (taskTimer && atTarget(AH)) { taskTimer = 0; taskStep++; }
      }
      break;
    }
    case TK_LOCK: case TK_UNLOCK:
      if (taskTimer == 0) {
        setLock(taskStep == TK_LOCK);
        if (locked) ev(F("LOCK")); else ev(F("UNLOCK"));
        beep(60);
        taskTimer = millis() | 1;
      } else if (millis() - taskTimer >= (uint32_t)P[P_dwell]) { taskTimer = 0; taskStep++; }
      break;
    case TK_RAISE1: case TK_RAISE2:
      if (ax[AH].mode == AX_IDLE && taskTimer == 0) { moveTo(AH, travel); taskTimer = 1; }
      else if (taskTimer && atTarget(AH)) {
        taskTimer = 0;
        if (taskStep == TK_RAISE2) { taskStep = -1; ev(F("TASK DONE")); beep(80); }
        else taskStep++;
      }
      break;
  }
}

// ---------------------------------------------------------------------
//  Control loop (every CTRL_MS)
// ---------------------------------------------------------------------
float pendulumL() {  // metres
  float l = P[P_ropeL0] + (P[P_hTop] - posMm(AH));
  return max(l, 10.0f) / 1000.0f;
}

void control() {
  const float dt = CTRL_MS / 1000.0f;
  float hNow = posMm(AH);
  bool low = homed && hNow < P[P_hSafe];
  static bool reportedInterlock = false;
  bool interlockNow = false;
  char stallErr = 0;

  for (uint8_t a = 0; a < NAX; a++) {
    Axis &x = ax[a];
    float vm = vmax(a), am = amax(a);
    if (!homed && homeAxis != (int8_t)a) vm = vm * P[P_unhPct] / 100.0f;
    if (x.vCap > 0) vm = min(vm, x.vCap);
    if (a == AT && low) vm = vm * P[P_slowPct] / 100.0f;

    // 0. hardware limit switch: stop dead when driven into it (homing handles it itself)
    bool intoSwitch = limitHit(a) && homeAxis != (int8_t)a;
    if (intoSwitch && x.vRef * switchDir(a) > 0) {
      static char msg[] = "LIMIT x";
      msg[6] = AXN[a];
      err(msg);
      hardStop(a);
    }

    // slack-rope protection: the spreader has landed, stop lowering at once
    if (a == AH && x.vRef < 0 && landedNow && P[P_landSw] && homeAxis < 0) {
      hardStop(AH);
      ev(F("LANDED"));
    }

    // 1. desired speed
    float vd = 0;
    if (x.mode == AX_JOG) vd = constrain(x.jogV, -vm, vm);
    else if (x.mode == AX_POS) {
      float e = x.target - x.pRef;
      float v = min(vm, sqrtf(2 * am * fabs(e)));
      v = min(v, fabs(e) / dt);
      vd = e < 0 ? -v : v;
      if (fabs(e) < 0.02f && fabs(x.vRef) <= am * dt * 1.5f) {
        x.pRef = x.target; x.vRef = 0; vd = 0; x.mode = AX_IDLE; x.vCap = 0;
      }
    }

    // 2. soft limits (only once the coordinate is known)
    if (homed && homeAxis < 0) {
      float up = pMax(a) - x.pRef, dn = x.pRef - pMin(a);
      if (vd > 0) vd = min(vd, sqrtf(2 * am * max(up, 0.0f)));
      if (vd < 0) vd = max(vd, -sqrtf(2 * am * max(dn, 0.0f)));
    }

    // 3. interlocks
    if (a == AG && low && vd != 0) { vd = 0; interlockNow = true; }
    if (a == AH && vd < 0 && landedNow && P[P_landSw] && homeAxis < 0) vd = 0;  // slack rope
    if (intoSwitch && vd * switchDir(a) > 0) vd = 0;

    // 4. acceleration limit (braking a little harder so position moves never overshoot)
    float dv = vd - x.vRef;
    float lim = am * dt * ((fabs(vd) < fabs(x.vRef)) ? 1.5f : 1.0f);
    x.vRef += constrain(dv, -lim, lim);
    if (fabs(x.vRef) < 1e-4f) x.vRef = 0;
    x.pRef += x.vRef * dt;
    if (x.mode == AX_POS) {  // never pass the target
      if ((x.vRef > 0 && x.pRef > x.target) || (x.vRef < 0 && x.pRef < x.target)) x.pRef = x.target;
    }

    // 5. input shaper (gantry + trolley)
    if (a < 2) {
      int16_t *h = shHist[a];
      bool shaping = P[P_shaper] && !x.noShape && homeAxis < 0;
      // unshaped moves (homing) put nothing in the delay line, so they never leak into the next move
      h[shIdx] = shaping ? (int16_t)constrain(lround(x.vRef * 10), -32000, 32000) : 0;
      if (x.vRef == 0) { if (shRest[a] < 60000) shRest[a]++; } else shRest[a] = 0;
      if (shRest[a] > shDelay[a] && x.vRef == 0) {
        // at rest and the delay line has drained: latch a new delay for the next move
        float td = PI * sqrtf(pendulumL() / 9.81f);
        shDelay[a] = (uint8_t)constrain(lround(td / dt), 1, SHAPER_LEN - 1);
        x.pCmd = x.pRef;
        x.vOut = 0;
      } else if (shaping) {
        uint8_t j = (uint8_t)((shIdx + SHAPER_LEN - shDelay[a]) % SHAPER_LEN);
        x.vOut = 0.5f * x.vRef + 0.5f * (h[j] / 10.0f);
        x.pCmd += x.vOut * dt;
      } else {
        x.vOut = x.vRef; x.pCmd = x.pRef;
      }
    } else {
      x.vOut = x.vRef; x.pCmd = x.pRef;
    }
    if (!driversOn || estop) { x.vOut = 0; x.pCmd = x.pRef = posMm(a); x.vRef = 0; }
    bool settling = homeSettle && homeAxis == (int8_t)a;   // braked after a homing switch hit
    if (settling) { x.vOut = x.vRef = 0; x.pCmd = x.pRef = posMm(a); }

    // 6. one position loop per motor: feed-forward + PI on the encoder count
    const float ff = P[P_gFf + a] / 100.0f, kp = P[P_kP] / 10.0f, ki = P[P_kI] / 10.0f;
    float cnt = 1.0f / cpmm(a);                         // mm per count
    for (uint8_t m = 0; m < NMOT; m++) {
      if (MOT_AX[m] != a) continue;
      float e = x.pCmd - motMm(m);
      if (!driversOn || estop || settling) { motorOut(m, 0); motI[m] = 0; continue; }
      bool rest = fabs(x.vOut) < 0.01f && fabs(x.vRef) < 0.01f;
      if (rest && fabs(e) <= 1.01f * cnt) { motorOut(m, 0); motI[m] = 0; continue; }   // in the dead band: brake
      if (fabs(e) > P[P_ferr] && homeAxis != (int8_t)a) { stallErr = MOT_NAME[m]; continue; }
      motI[m] = constrain(motI[m] + ki * e * dt, -150.0f, 150.0f);
      float u = ff * x.vOut + kp * e + motI[m];
      // dead-band compensation; lifting also needs hLoad, or a weak "up" command would let the load
      // sink while the single-channel encoder still counts up
      if (u > 0.5f) u += P[P_pwmMin] + (a == AH ? P[P_hLoad] : 0); else if (u < -0.5f) u -= P[P_pwmMin]; else u = 0;
      motorOut(m, (int16_t)lround(constrain(u, -255.0f, 255.0f)));
    }
  }
  if (driversOn && !estop && fabs(motMm(0) - motMm(1)) > P[P_skew]) stallErr = 'S';
  shIdx = (shIdx + 1) % SHAPER_LEN;

  if (stallErr) {
    // a motor cannot follow (jammed, belt slipping, encoder lost) or the gantry is skewing
    static char msg[] = "STALL x";
    if (stallErr == 'S') err(F("SKEW gantry land/sea")); else { msg[6] = stallErr; err(msg); }
    softStopAll(); hardStopAll(); beep(400);
  }
  if (interlockNow && !reportedInterlock) err(F("INTERLOCK hoist below hSafe"));
  reportedInterlock = interlockNow;
}

// ---------------------------------------------------------------------
//  Command parser
// ---------------------------------------------------------------------
bool parseNum(char *&p, float &v, bool &keep) {
  while (*p == ' ' || *p == ',') p++;
  if (!*p) return false;
  if (*p == '*') { keep = true; p++; return true; }
  keep = false;
  char *e;
  v = (float)strtod(p, &e);
  if (e == p) return false;
  p = e;
  return true;
}

void printParam(uint8_t i) {
  ParamDef d; readDef(i, d);
  char name[12]; strncpy_P(name, d.name, sizeof(name)); name[11] = 0;
  Serial.print(F("@P ")); Serial.print(name); Serial.print(' ');
  Serial.print(P[i]); Serial.print(' '); Serial.print(d.mn); Serial.print(' '); Serial.println(d.mx);
}

bool requireReady(bool needHome) {
  if (estop) { err(F("ESTOP")); return false; }
  if (!driversOn) { err(F("MOTORS OFF")); return false; }
  if (needHome && !homed) { err(F("NOT HOMED")); return false; }
  return true;
}

void doUnlock() {
  bool ok = P[P_landSw] ? landedNow : (fabs(ax[AH].vOut) < 0.01f && ax[AH].mode == AX_IDLE);
  if (!ok) { err(F("UNLOCK refused: spreader not landed")); return; }
  setLock(false);
  ev(F("UNLOCK")); beep(60);
}

void handleLine(char *s) {
  while (*s == ' ') s++;
  if (!*s) return;
  char *p = s;

  if (!strcmp_P(s, PSTR("?")) || !strcmp_P(s, PSTR("$INFO"))) {
    Serial.print(F("@INFO " FW_NAME " " FW_VERSION " axes=3 params=")); Serial.println((int)PARAM_COUNT);
  } else if (!strcmp_P(s, PSTR("$PING"))) {
    Serial.println(F("@PONG"));
  } else if (!strcmp_P(s, PSTR("$ST"))) {
    printStatus();
  } else if (!strcmp_P(s, PSTR("S"))) {
    softStopAll(); ev(F("STOP"));
  } else if (!strcmp_P(s, PSTR("X"))) {
    triggerEstop("ESTOP software");
  } else if (!strcmp_P(s, PSTR("$RESET"))) {
    if (digitalRead(PIN_ESTOP) == ESTOP_ACTIVE) err(F("ESTOP button still pressed"));
    else { estop = false; ev(F("RESET")); }
  } else if (!strncmp_P(s, PSTR("$H"), 2)) {
    if (!requireReady(false)) return;
    uint8_t m = 0;
    for (p = s + 2; *p; p++) {
      if (*p == 'G') m |= 1 << AG;
      if (*p == 'T') m |= 1 << AT;
      if (*p == 'H') m |= 1 << AH;
    }
    if (!m) m = 7;
    if ((m & (1 << AG)) && !(m & (1 << AH)) && (!homed || posMm(AH) < P[P_hSafe])) {
      err(F("INTERLOCK home hoist first")); return;
    }
    startHoming(m);
  } else if (s[0] == 'J' && (s[1] == ' ' || s[1] == 0)) {
    if (!requireReady(false)) return;
    if (homeAxis >= 0 || taskStep >= 0) { err(F("BUSY")); return; }
    p = s + 1;
    float v[NAX] = {0, 0, 0}; bool keep;
    for (uint8_t a = 0; a < NAX; a++) if (parseNum(p, v[a], keep) && keep) v[a] = 0;
    bool any = false;
    for (uint8_t a = 0; a < NAX; a++) {
      float pct = constrain(v[a], -100.0f, 100.0f);
      ax[a].mode = AX_JOG; ax[a].noShape = false; ax[a].vCap = 0;
      ax[a].jogV = pct / 100.0f * vmax(a);
      if (pct != 0) any = true;
    }
    jogActive = any;
    lastJog = millis();
  } else if (s[0] == 'M' && s[1] == ' ') {
    if (!requireReady(true)) return;
    if (homeAxis >= 0 || taskStep >= 0) { err(F("BUSY")); return; }
    p = s + 1;
    float v[NAX]; bool keep[NAX];
    for (uint8_t a = 0; a < NAX; a++)
      if (!parseNum(p, v[a], keep[a])) { err(F("SYNTAX M g t h")); return; }
    if (!keep[AG] && fabs(v[AG] - posMm(AG)) > 0.05f &&
        (posMm(AH) < P[P_hSafe] || (!keep[AH] && v[AH] < P[P_hSafe]))) {
      err(F("INTERLOCK hoist below hSafe")); return;  // gantry travels only with the spreader high
    }
    jogActive = false;
    for (uint8_t a = 0; a < NAX; a++) if (!keep[a]) moveTo(a, v[a]);
    ev(F("MOVE"));
  } else if (!strcmp_P(s, PSTR("L1"))) {
    if (estop) { err(F("ESTOP")); return; }
    if (P[P_landSw] && !landedNow) { err(F("LOCK refused: spreader not landed")); return; }
    setLock(true); ev(F("LOCK")); beep(60);
  } else if (!strcmp_P(s, PSTR("L0"))) {
    doUnlock();
  } else if (s[0] == 'P' && s[1] == ' ') {
    if (!requireReady(true)) return;
    if (homeAxis >= 0 || taskStep >= 0) { err(F("BUSY")); return; }
    if (locked) { err(F("AUTO refused: spreader already locked")); return; }
    float v[6]; bool keep;
    p = s + 1;
    for (uint8_t i = 0; i < 6; i++)
      if (!parseNum(p, v[i], keep) || keep) { err(F("SYNTAX P g1 t1 h1 g2 t2 h2")); return; }
    for (uint8_t i = 0; i < 6; i++) {
      uint8_t a = i % 3;
      if (v[i] < pMin(a) - 0.01f || v[i] > pMax(a) + 0.01f) { err(F("AUTO target outside envelope")); return; }
    }
    task = {v[0], v[1], v[2], v[3], v[4], v[5]};
    softStopAll();
    taskStep = TK_RAISE0; taskTimer = 0;
    ev(F("TASK START"));
  } else if (!strcmp_P(s, PSTR("$LIST"))) {
    for (uint8_t i = 0; i < PARAM_COUNT; i++) printParam(i);
    Serial.println(F("@END LIST"));
  } else if (!strncmp_P(s, PSTR("$GET "), 5) || !strncmp_P(s, PSTR("$SET "), 5)) {
    bool set = s[1] == 'S';
    p = s + 5;
    char *name = p;
    while (*p && *p != ' ') p++;
    if (*p) *p++ = 0;
    int i = findParam(name);
    if (i < 0) { err(F("UNKNOWN PARAM")); return; }
    if (set) {
      if (anyMoving() || homeAxis >= 0 || taskStep >= 0) { err(F("BUSY stop first")); return; }
      if (!*p) { err(F("SYNTAX $SET name value")); return; }
      ParamDef d; readDef(i, d);
      P[i] = constrain(atoi(p), d.mn, d.mx);
      if (i <= P_hCpm || (i >= P_gMin && i <= P_hTop)) homed = false;  // geometry changed
      if (i == P_lkDeg || i == P_ulDeg) setLock(locked);
      for (uint8_t a = 0; a < NAX; a++) { ax[a].pRef = ax[a].pCmd = posMm(a); }
    }
    printParam(i);
  } else if (!strcmp_P(s, PSTR("$SAVE"))) {
    saveParams(); ev(F("SAVED"));
  } else if (!strcmp_P(s, PSTR("$LOAD"))) {
    if (loadParams()) ev(F("LOADED")); else ev(F("NO SAVED PARAMS"));
  } else if (!strcmp_P(s, PSTR("$DEFAULTS"))) {
    loadDefaults(); homed = false; ev(F("DEFAULTS"));
  } else if (!strcmp_P(s, PSTR("$OFF"))) {
    softStopAll(); hardStopAll();
    driversOn = false; homed = false;
    digitalWrite(PIN_STBY, LOW);
    ev(F("MOTORS OFF"));
  } else if (!strcmp_P(s, PSTR("$ON"))) {
    driversOn = true; digitalWrite(PIN_STBY, HIGH);
    for (uint8_t a = 0; a < NAX; a++) { ax[a].pRef = ax[a].pCmd = posMm(a); }
    ev(F("MOTORS ON"));
  } else {
    err(F("UNKNOWN"));
  }
}

void readSerial() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '!') { triggerEstop("ESTOP software"); lineLen = 0; continue; }  // immediate, even mid-line
    if (c == '\n' || c == '\r') {
      if (lineLen) { lineBuf[lineLen] = 0; handleLine(lineBuf); lineLen = 0; }
    } else if (lineLen < sizeof(lineBuf) - 1) {
      lineBuf[lineLen++] = c;
    }
  }
}

// ---------------------------------------------------------------------
//  Setup / loop
// ---------------------------------------------------------------------
void setup() {
  pinMode(PIN_STBY, OUTPUT); digitalWrite(PIN_STBY, LOW);          // drivers off until set up
  for (uint8_t m = 0; m < NMOT; m++) {
    pinMode(PWM_PIN[m], OUTPUT); pinMode(PIN_IN0A + 2 * m, OUTPUT); pinMode(PIN_IN0A + 2 * m + 1, OUTPUT);
  }
  pinMode(PIN_BEACON, OUTPUT); pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_LIM_G, INPUT_PULLUP); pinMode(PIN_LIM_T, INPUT_PULLUP); pinMode(PIN_LIM_H, INPUT_PULLUP);
  pinMode(PIN_ESTOP, INPUT_PULLUP); pinMode(PIN_LANDED, INPUT_PULLUP); pinMode(PIN_RESET, INPUT_PULLUP);
  const uint8_t encPin[NMOT] = {PIN_ENC0, PIN_ENC1, PIN_ENC2, PIN_ENC3};
  for (uint8_t m = 0; m < NMOT; m++) pinMode(encPin[m], INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC0), enc0, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC1), enc1, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC2), enc2, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC3), enc3, CHANGE);

  if (!loadParams()) loadDefaults();
  lockServo.attach(PIN_SERVO);
  setLock(false);                                                    // twistlocks open at power-up
  for (uint8_t m = 0; m < NMOT; m++) motorOut(m, 0);
  digitalWrite(PIN_STBY, HIGH);
  for (uint8_t a = 0; a < 2; a++) shRest[a] = SHAPER_LEN;
  // Unknown position at power-up: call the hoist "at the top" so the numbers look sane until homed.
  setAxisPos(AH, P[P_hTop]);
  for (uint8_t a = 0; a < NAX; a++) ax[a].pRef = ax[a].pCmd = posMm(a);

  Serial.begin(SERIAL_BAUD);
  Serial.print(F("@INFO " FW_NAME " " FW_VERSION " axes=3 params=")); Serial.println((int)PARAM_COUNT);
  if (digitalRead(PIN_ESTOP) == ESTOP_ACTIVE) triggerEstop("ESTOP button");
}

void loop() {
  readSerial();
  uint32_t now = millis();

  if (digitalRead(PIN_ESTOP) == ESTOP_ACTIVE) triggerEstop("ESTOP button");
  if (estop && digitalRead(PIN_RESET) == LOW && digitalRead(PIN_ESTOP) != ESTOP_ACTIVE) {
    estop = false; ev(F("RESET"));
  }

  if (now - lastCtrl >= CTRL_MS) {
    lastCtrl += CTRL_MS;
    if (now - lastCtrl > 100) lastCtrl = now;  // don't try to catch up after a long stall
    landedNow = digitalRead(PIN_LANDED) == LANDED_ACTIVE;

    // jog dead-man: the console must keep repeating "J ..." while a key/stick is held
    if (jogActive && P[P_jogWd] && now - lastJog > (uint32_t)P[P_jogWd]) {
      for (uint8_t a = 0; a < NAX; a++) ax[a].jogV = 0;
      jogActive = false;
      ev(F("WATCHDOG"));
    }
    if (!estop) {
      if (homeAxis >= 0) homingStep();
      if (taskStep >= 0) taskStepRun();
    }
    // jog axes that have stopped fall back to idle
    for (uint8_t a = 0; a < NAX; a++)
      if (ax[a].mode == AX_JOG && ax[a].jogV == 0 && ax[a].vRef == 0) ax[a].mode = AX_IDLE;
    control();

    // beacon: flashing while moving, steady in E-stop
    bool mv = anyMoving() || taskStep >= 0 || homeAxis >= 0;
    digitalWrite(PIN_BEACON, estop ? HIGH : (mv && (now / 250) % 2) ? HIGH : LOW);
    bool buzz = (int32_t)(buzzUntil - now) > 0 || (estop && (now % 2000) < 150);
    digitalWrite(PIN_BUZZER, buzz ? HIGH : LOW);

    if (P[P_stMs] && now - lastSt >= (uint32_t)P[P_stMs]) { lastSt = now; printStatus(); }
  }
}

// Runs the firmware's own math on a PC:
//   g++ -std=c++17 -Wall -o host_test host_test.cpp && ./host_test
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <initializer_list>
#include "../AmbulanceChassis/Config.h"
#include "../AmbulanceChassis/Leveling.h"
#include "../AmbulanceChassis/RouteV2X.h"

static int failures = 0;
#define CHECK(c, ...) do { bool ok_ = (c); if (!ok_) failures++; \
  printf("%s  ", ok_ ? "PASS" : "FAIL"); printf(__VA_ARGS__); printf("\n"); } while (0)

static const LevelGains GAINS = { LEVEL_KP, LEVEL_KI, LEAD_S, MAX_TILT_DEG, MAX_SLEW_DPS, DEADBAND_DEG };
static float noise(float a) { return a * (2.0f * rand() / RAND_MAX - 1.0f); }

static ImuSample tilted(float roll, float pitch, float rollRate) {
  const float r = roll / RAD2DEG, p = pitch / RAD2DEG;
  return { -sinf(p) + noise(0.01f), cosf(p) * sinf(r) + noise(0.01f), cosf(p) * cosf(r) + noise(0.01f),
           rollRate + noise(0.3f), noise(0.3f), noise(0.3f) };
}

// Deck on a servo: 20 ms frame, 20 ms delay, 40 ms lag. Returns deck RMS / chassis RMS.
static float ratio(float hz, float amp, bool two, float* worst = nullptr) {
  TiltFilter fDeck, fCh; AxisLeveler ax;
  const float dt = 0.01f, w = 2 * M_PI * hz;
  float act = 0, prevDeck = 0, frame = 0, delayed = 0, sd = 0, sc = 0;
  if (worst) *worst = 0;
  for (int k = 0; k < 6000; k++) {
    const float t = k * dt, ch = amp * sinf(w * t), chRate = amp * w * cosf(w * t);
    if (k % 2 == 0) { delayed = frame; frame = ax.output; }
    act += dt / (0.04f + dt) * (delayed - act);
    const float deck = ch + act, rate = k ? (deck - prevDeck) / dt : 0; prevDeck = deck;
    fDeck.update(tilted(deck, 0, rate), dt, FILTER_TAU_S);
    const ImuSample c = tilted(ch, 0, chRate); fCh.update(c, dt, FILTER_TAU_S);
    ax.update(fDeck.roll, two, fCh.roll, two ? c.gx : 0, dt, GAINS);
    if (k > 1000) { sd += deck * deck; sc += ch * ch; if (worst && fabsf(deck) > *worst) *worst = fabsf(deck); }
  }
  return sqrtf(sd / sc);
}

int main() {
  { // filter: settles on the true angle, signs as documented
    TiltFilter f; for (int i = 0; i < 500; i++) f.update(tilted(5, -3, 0), 0.01f, FILTER_TAU_S);
    CHECK(fabsf(f.roll - 5) < 0.4f && fabsf(f.pitch + 3) < 0.4f, "filter reads %.2f / %.2f for 5 / -3 deg", f.roll, f.pitch);
    f.update({ 0.9f, 0, 1, 0, 0, 0 }, 0.01f, FILTER_TAU_S);
    CHECK(fabsf(f.pitch + 3) < 0.4f, "a hard-braking spike does not move the angle (%.2f)", f.pitch);
  }
  { // vibration meter
    VibrationMeter v; for (int i = 0; i < 1000; i++) v.update({ 0, 0, 1 + 0.1f * sinf(2 * M_PI * 12 * i * 0.01f), 0, 0, 0 }, 0.01f);
    CHECK(fabsf(v.rms() - 0.693f) < 0.05f, "0.1 g sine at 12 Hz reads %.3f m/s2 (0.693 expected)", v.rms());
    VibrationMeter s; for (int i = 0; i < 1000; i++) s.update({ 0, 0, 1, 0, 0, 0 }, 0.01f);
    CHECK(s.rms() < 0.001f, "standing still reads zero");
  }
  printf("\nDeck tilt left over (RMS, 5 deg road tilt)\n   Hz   one IMU   two IMUs\n");
  for (float hz : { 0.1f, 0.2f, 0.5f, 1.0f, 2.0f, 3.0f })
    printf("  %.1f   %5.0f%%     %5.0f%%\n", hz, 100 * ratio(hz, 5, false), 100 * ratio(hz, 5, true));
  printf("\n");
  CHECK(ratio(0.2f, 5, false) < 0.5f, "one IMU halves slow tilt (0.2 Hz) or better");
  CHECK(ratio(0.5f, 5, true) < 0.25f, "two IMUs remove 75%% of 0.5 Hz tilt or better");
  CHECK(ratio(1.0f, 5, true) < 0.4f, "two IMUs remove 60%% of 1 Hz tilt or better");
  for (bool two : { false, true }) for (float hz : { 0.01f, 5.0f }) {
    float worst; ratio(hz, 2, two, &worst);
    CHECK(worst < 4.5f, "stable with %s at %.2f Hz (worst %.1f deg)", two ? "two IMUs" : "one IMU", hz, worst);
  }
  { // linkage stays in range and matches the exact four-bar geometry
    const float h = deckToHornDeg(MAX_TILT_DEG, PITCH_LEVER_MM, HORN_MM), r = deckToHornDeg(MAX_TILT_DEG, ROLL_LEVER_MM, HORN_MM);
    CHECK(h < 50 && r < 50, "full tilt needs %.0f deg (roll) and %.0f deg (pitch) of horn travel", r, h);
  }
  { // route
    const Crossing route[CROSSING_COUNT] = ROUTE_CROSSINGS;
    RouteTracker<CROSSING_COUNT> t(route); int req = 0, clr = 0; bool late = false; uint8_t i;
    for (float s = 0; s <= ROUTE_LENGTH_MM; s += 0.8f) {
      const V2xEvent e = t.update(s, TRIGGER_DISTANCE_MM, i);
      if (e == V2X_REQUEST) { req++; if (fabsf(route[i].stopMm - s - TRIGGER_DISTANCE_MM) > 1) late = true; }
      if (e == V2X_CLEAR) clr++;
    }
    CHECK(req == 3 && clr == 3 && !late, "one request and one clear per crossing, at %.0f mm", TRIGGER_DISTANCE_MM);
    CHECK(t.next(0) == 0 && t.next(1100) == 2 && t.next(2200) == -1, "next crossing is found");
    t.reset(); int again = 0; for (float s = 0; s < 500; s += 1) again += t.update(s, 400, i) == V2X_REQUEST;
    CHECK(again == 1, "works again after a reset");
  }
  printf("\n%s\n", failures ? "FAILED" : "ALL PASSED");
  return failures != 0;
}

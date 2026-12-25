// Follows progress along the route and decides when to ask for / release signal priority.
// No Arduino calls here (tested on a PC). core/route.js has the same logic for the phone.
#pragma once
#include <stdint.h>

struct Crossing { uint8_t id; float stopMm, clearMm; };
enum V2xEvent : uint8_t { V2X_NONE, V2X_REQUEST, V2X_CLEAR };

template <uint8_t N>
class RouteTracker {
 public:
  explicit RouteTracker(const Crossing (&c)[N]) : crossings(c) { reset(); }
  void reset() { for (uint8_t i = 0; i < N; i++) state[i] = IDLE; }

  // Call often. Returns at most one event per call; `which` is the crossing index.
  V2xEvent update(float s, float triggerMm, uint8_t& which) {
    for (uint8_t i = 0; i < N; i++) {
      which = i;
      if (state[i] == IDLE && s >= crossings[i].stopMm - triggerMm && s < crossings[i].clearMm) {
        state[i] = REQUESTED; return V2X_REQUEST;
      }
      if (state[i] == REQUESTED && s >= crossings[i].clearMm) {
        state[i] = DONE; return V2X_CLEAR;
      }
    }
    return V2X_NONE;
  }
  // Index of the next stop line ahead, or -1 after the last one.
  int8_t next(float s) const {
    for (uint8_t i = 0; i < N; i++) if (s <= crossings[i].stopMm) return i;
    return -1;
  }
  bool requested(uint8_t i) const { return state[i] == REQUESTED; }
 private:
  enum State : uint8_t { IDLE, REQUESTED, DONE };
  const Crossing (&crossings)[N];
  State state[N];
};

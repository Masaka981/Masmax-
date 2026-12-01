#pragma once
#include <cstdint>
struct FakeEEPROM {
  uint8_t mem[1024];
  FakeEEPROM() { for (auto &b : mem) b = 0xFF; }
  uint8_t read(int a) { return mem[a]; }
  void update(int a, uint8_t v) { mem[a] = v; }
};
extern FakeEEPROM EEPROM;

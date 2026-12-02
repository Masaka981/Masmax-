#!/usr/bin/env bash
# Build MasmaxArmController.ino.hex without the Arduino IDE (for Proteus or avrdude).
# Needs: gcc-avr, avr-libc, arduino-core-avr (Ubuntu packages) and the Arduino
# Servo library source:  git clone -b 1.2.2 https://github.com/arduino-libraries/Servo
#   ./build_hex.sh /path/to/Servo [outdir]
# The Arduino IDE gives the same result: Sketch > Export compiled Binary,
# board "Arduino Nano", processor "ATmega328P".
set -euo pipefail
SV=${1:?path to Servo library}/src; OUT=${2:-build}; HERE=$(cd "$(dirname "$0")" && pwd)
A=/usr/share/arduino/hardware/arduino/avr
CORE=$A/cores/arduino; VAR=$A/variants/eightanaloginputs; SS=$A/libraries/SoftwareSerial/src
F="-mmcu=atmega328p -DF_CPU=16000000L -DARDUINO=10819 -DARDUINO_AVR_NANO -DARDUINO_ARCH_AVR -Os -ffunction-sections -fdata-sections -I$CORE -I$VAR -I$SS -I$SV"
mkdir -p "$OUT"; cd "$OUT"
for f in $CORE/*.c; do avr-gcc $F -c "$f" -o "$(basename "$f").o"; done
for f in $CORE/*.cpp $SS/SoftwareSerial.cpp $SV/avr/Servo.cpp; do
  avr-g++ $F -std=gnu++11 -fno-exceptions -fno-threadsafe-statics -c "$f" -o "$(basename "$f").o"; done
for f in $CORE/*.S; do avr-gcc $F -x assembler-with-cpp -c "$f" -o "$(basename "$f").o"; done
( echo '#include <Arduino.h>'; cat "$HERE/MasmaxArmController.ino" ) > sketch.cpp
avr-g++ $F -std=gnu++11 -Wall -Wextra -fno-exceptions -fno-threadsafe-statics -c sketch.cpp -o sketch.o
avr-gcc -mmcu=atmega328p -Os -Wl,--gc-sections -o MasmaxArmController.elf sketch.o ./*.cpp.o ./*.c.o ./*.S.o -lm
avr-objcopy -O ihex -R .eeprom MasmaxArmController.elf MasmaxArmController.ino.hex
avr-size -C --mcu=atmega328p MasmaxArmController.elf

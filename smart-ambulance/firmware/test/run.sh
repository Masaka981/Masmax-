#!/usr/bin/env bash
# All firmware checks: math on the PC, then the compiled sketches in an emulated Uno.
# Needs g++, node (after npm install) and arduino-cli with arduino:avr and the Servo library.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
cli=${ARDUINO_CLI:-arduino-cli}
g++ -std=c++17 -Wall -Wextra -O1 -o "$out/host" test/host_test.cpp && "$out/host" & a=$!
"$cli" compile -b arduino:avr:uno --output-dir "$out/car" AmbulanceChassis & b=$!
"$cli" compile -b arduino:avr:uno --output-dir "$out/city" CityTrafficLights & c=$!
wait $a; wait $b; wait $c
mkdir -p build
cp "$out/car/AmbulanceChassis.ino.hex" "$out/city/CityTrafficLights.ino.hex" build/
node test/emulator.mjs

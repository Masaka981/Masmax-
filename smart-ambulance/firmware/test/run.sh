#!/usr/bin/env bash
# All firmware checks: math on the PC, then the compiled sketches in an emulated Uno.
# Needs g++, node (after npm install) and arduino-cli with arduino:avr and the Servo library.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
cli=${ARDUINO_CLI:-arduino-cli}
cmp AmbulanceChassis/Protocol.h BedStabilizer/Protocol.h     # both sketches carry the same copy
g++ -std=c++17 -Wall -Wextra -O1 -o "$out/host" test/host_test.cpp && "$out/host" & jobs=($!)
for s in AmbulanceChassis CityTrafficLights BedStabilizer; do
  "$cli" compile -b arduino:avr:uno --output-dir "$out/$s" "$s" & jobs+=($!)
done
for j in "${jobs[@]}"; do wait "$j"; done
mkdir -p build
cp "$out"/*/*.ino.hex build/
rm -f build/*with_bootloader*
jobs=()
node test/emulator.mjs & jobs+=($!)
node test/bed.mjs & jobs+=($!)
failed=0; for j in "${jobs[@]}"; do wait "$j" || failed=1; done
exit $failed

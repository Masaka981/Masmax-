#!/usr/bin/env bash
# Regenerate every printable STL (print orientation) from cad/parts.scad.
# Needs OpenSCAD 2021.01 or newer. Usage: ./make_stl.sh [assembly]
set -e
cd "$(dirname "$0")"
MODE=print; OUT=stl
if [ "$1" = "assembly" ]; then MODE=asm; OUT=build/asm; fi
mkdir -p "$OUT"
PARTS="spreader_guide bogie omega_mount rail_belt_clamp trolley_plate trolley_yoke rope_sheave spreader_sheave hoist_frame hoist_drum trolley_motor_mount boom_tip_bracket spreader container40 electronics_tray boom_hanger"
for p in $PARTS; do
  echo "  $p"
  openscad -q -o "$OUT/$p.stl" -D "part=\"$p\"" -D "mode=\"$MODE\"" cad/parts.scad
done

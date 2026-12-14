#!/usr/bin/env bash
# Regenerate every printable STL (print orientation) from cad/parts.scad.
# Needs OpenSCAD 2021.01 or newer. Usage: ./make_stl.sh [assembly] [part ...]
set -e
cd "$(dirname "$0")"
MODE=print; OUT=stl
if [ "$1" = "assembly" ]; then MODE=asm; OUT=build/asm; shift; fi
mkdir -p "$OUT"
PARTS="bogie rail_end gantry_drive tee_top tee_portal cross_clamp girder_saddle trolley_truck trolley_wheel sheave capstan enc_disc trolley_drive tip_bracket hoist_block hoist_drum hoist_motor_mount shaft_coupler hoist_limit limit_slider sheave_hanger spreader spreader_guide twistlock lock_crank lock_link lock_link_b container40 electronics_tray"
[ $# -gt 0 ] && PARTS="$*"
for p in $PARTS; do
  echo "  $p"
  openscad -q -o "$OUT/$p.stl" -D "part=\"$p\"" -D "mode=\"$MODE\"" cad/parts.scad
done

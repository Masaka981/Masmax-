#!/usr/bin/env bash
# Exports the STL files, checks for clashes at full tilt and renders the pictures.
# Needs OpenSCAD. On a machine without a screen, also xvfb.
set -euo pipefail
cd "$(dirname "$0")"
scad=cad/ambulance_chassis.scad
mkdir -p stl drawings
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
run() { if [ -n "${DISPLAY:-}" ]; then openscad "$@"; else xvfb-run -a openscad "$@"; fi; }

jobs=()
for p in base bracket deck tray clip body; do
  openscad -q -D "part=\"$p\"" -o "stl/$p.stl" $scad & jobs+=($!)
done
for j in "${jobs[@]}"; do wait "$j"; done

for t in "0 0" "12 0" "-12 0" "0 12" "0 -12" "12 12" "12 -12" "-12 12" "-12 -12"; do
  set -- $t
  ( openscad -D 'part="clash"' -D "demo_roll=$1" -D "demo_pitch=$2" -o "$tmp/c$1_$2.stl" $scad >"$tmp/c$1_$2.log" 2>&1 || true
    if grep -q "is empty" "$tmp/c$1_$2.log"; then echo "no clash at roll $1, pitch $2"
    else echo "CLASH at roll $1, pitch $2"; touch "$tmp/clash"; fi ) &
done; wait
[ ! -e "$tmp/clash" ]

view() { run -q --colorscheme=Tomorrow --imgsize=1400,900 "$@" $scad; }
view --camera=0,0,58,66,0,35,700                          -o drawings/assembly.png
view --camera=0,0,58,66,0,35,700 -D show_body=true        -o drawings/with-body.png
view --camera=0,0,60,90,0,90,480 -D demo_roll=12          -o drawings/roll-12.png
view --camera=0,0,60,90,0,0,640  -D demo_pitch=12         -o drawings/pitch-12.png
echo done

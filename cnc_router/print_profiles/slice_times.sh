#!/bin/bash
# usage: slice_times.sh <profile.ini> <file.stl>...   -> prints estimated time per part (Kobra 3 Max, PETG)
P=$1; shift
D=$(dirname "$0")
for f in "$@"; do
  out=$(mktemp --suffix=.gcode)
  prusa-slicer --export-gcode --load "$D/kobra3max_petg_base.ini" --load "$D/$P" --center 210,210 --output "$out" "$f" >/dev/null 2>&1
  t=$(grep -m1 "estimated printing time (normal mode)" "$out" | sed 's/.*= //')
  g=$(grep -m1 "filament used \[g\]" "$out" | sed 's/.*= //')
  echo "$(basename "$f") | $P | $t | ${g} g"
  rm -f "$out"
done

#!/usr/bin/env bash
# Write build/params.json (dimensions shared by cad/*.scad) for the renderer.
cd "$(dirname "$0")/../.." && mkdir -p build
openscad -o build/.params.stl tools/render/export_params.scad 2>&1 | grep '"P:' | sed 's/.*"P:\(.*\)"/\1/' |
python3 -c "
import sys, json
d = {}
for l in sys.stdin:
    k, v = l.strip().split('=', 1); d[k] = json.loads(v)
json.dump(d, open('build/params.json', 'w'), indent=0)
print(len(d), 'parameters')"
rm -f build/.params.stl

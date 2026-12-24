#!/usr/bin/env bash
# Write build/params.json (top-level dimensions of cad/params.scad and cad/parts.scad) for the renderer.
cd "$(dirname "$0")/../.." && mkdir -p build
names=$(grep -hoE '(^|; +)[A-Z][A-Z0-9_]* += ' cad/params.scad cad/parts.scad | tr -d ' =;' | sort -u)
{ echo 'include <../../cad/parts.scad>'; for n in $names; do echo "echo(str(\"P:$n=\", $n));"; done; echo 'cube(1);'; } > tools/render/.params.scad
openscad -o build/.params.stl tools/render/.params.scad 2>&1 | grep '"P:' | sed 's/.*"P:\(.*\)"/\1/' |
python3 -c '
import sys, json
d = {}
for l in sys.stdin:
    k, v = l.strip().split("=", 1)
    try: d[k] = json.loads(v)
    except ValueError: pass
json.dump(d, open("build/params.json", "w"), indent=0)
print(len(d), "parameters")'
rm -f build/.params.stl tools/render/.params.scad

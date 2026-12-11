#!/bin/bash
# Slices every gear/rack STL with its profile (Kobra 3 Max, PETG) and writes PRINT_TIMES.md. Limit: 3.5 h per part.
cd "$(dirname "$0")"
TG=../test_gearbox/stl; RK=../modular_rack/stl
{
echo "| Part | Profile | Estimated time | Filament |"
echo "|---|---|---|---|"
./slice_times.sh gear_strong.ini $TG/TG-03_sun_15T.stl $TG/TG-04_planet_15T.stl $TG/TG-05_carrier_output_shaft.stl $TG/TG-06_carrier_ring_posts.stl \
  $TG/TG-07_test_pinion_m2_20T_RH.stl $TG/TG-07L_test_pinion_m2_20T_LH.stl $TG/TG-10_pinion_spacer.stl
./slice_times.sh housing_fast.ini $TG/TG-01_housing_ring.stl $TG/TG-02_cover_output_face.stl
./slice_times.sh rack_fast.ini $RK/RK-S43_RH.stl $RK/RK-M43_RH.stl $RK/RK-E44_RH.stl $RK/RK-S43_LH.stl $RK/RK-M43_LH.stl $RK/RK-E44_LH.stl \
  $RK/RK-G8_joint_gauge_RH.stl $RK/RK-G8_joint_gauge_LH.stl $TG/TG-08_rack_m2_300_RH.stl $TG/TG-08L_rack_m2_300_LH.stl $TG/TG-08A_rack_half_A_RH.stl $TG/TG-08B_rack_half_B_RH.stl $TG/TG-09_rack_joint_gauge_RH.stl
} | sed 's/^/| /; s/$/ |/; s/^| | /| /; s/ | |$/ |/' > times.tmp
python3 - <<'PY'
import re
rows=open('times.tmp').read().splitlines()
def hrs(s):
    m=re.findall(r'(\d+)([dhms])',s); return sum(int(v)*{'d':24,'h':1,'m':1/60,'s':1/3600}[u] for v,u in m)
out=[]; worst=0
for r in rows:
    c=[x.strip() for x in r.strip('|').split('|')]
    if len(c)==4 and c[2] and c[2][0].isdigit():
        h=hrs(c[2]); worst=max(worst,h); r=f"| {c[0]} | {c[1]} | {c[2]} | {c[3]} | {'OK' if h<=3.5 else 'OVER 3.5 h'} |"
    elif '---' in r: r='|---|---|---|---|---|'
    else: r=r.rstrip(' |')+' | ≤ 3.5 h |'
    out.append(r)
open('PRINT_TIMES.md','w').write("# Print times on the Anycubic Kobra 3 Max (PrusaSlicer 2.7 estimate, PETG profiles in this folder)\n\n"+"\n".join(out)+f"\n\nLongest part: {worst:.2f} h (limit 3.5 h).\n")
print(open('PRINT_TIMES.md').read())
PY
rm -f times.tmp

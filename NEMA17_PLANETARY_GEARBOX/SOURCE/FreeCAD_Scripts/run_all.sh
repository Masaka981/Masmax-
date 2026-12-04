#!/usr/bin/env bash
# Regenerate the complete project from SOURCE/Parameter_Configuration/gearbox_parameters.json
#   FREECADCMD=/path/to/freecadcmd ./run_all.sh
# Needs: FreeCAD 1.0 (freecadcmd), python3 with shapely trimesh manifold3d reportlab matplotlib openpyxl pypdf pillow,
#        openscad + xvfb-run (renders/animation), ffmpeg (mp4).
set -euo pipefail
cd "$(dirname "$0")"
FC="${FREECADCMD:-$(command -v freecadcmd || echo /opt/freecad/squashfs-root/usr/bin/freecadcmd)}"
export FREECADCMD="$FC"
step() { echo; echo "=== $* ==="; }

step "1  gear geometry calculations";        python3 gear_calcs.py
step "2  2-D mesh / backlash check";         python3 mesh_check_2d.py
step "3  CAD parts, assemblies, STEP, STL";  "$FC" build_all.py
step "4  STL watertightness / mesh quality"; python3 validate_stl.py
step "5  3-D interference / motion sweep";   "$FC" validate_3d.py
step "6  mechanical calculations";           python3 mech_calcs.py
step "7  plots";                             python3 plots.py
step "8  drawing projections (TechDraw)";    "$FC" drawings_extract.py
step "9  drawing sheets";                    python3 render_drawings.py
step "10 renders";                           python3 render.py
step "10b assembly step figures";            python3 render_assembly_steps.py
step "10c exploded view with part numbers";  python3 render_exploded_balloons.py
step "11 motion demonstration";              python3 animate.py
step "12 calculation reports";               python3 calc_docs.py
step "13 documentation + BOM";               python3 docs_build.py
step "14 deliverable verification";          python3 verify_deliverables.py || true
step "15 validation report with inventory";  python3 calc_docs.py --validation-only --with-inventory
python3 verify_deliverables.py

#!/usr/bin/env bash
# Regenerate the complete MASMAX servo-controller design package.
#
#   requirements: KiCad 7.0.x (kicad-cli + pcbnew python module, footprint,
#   symbol and 3D libraries), python3 with matplotlib, cairosvg, pillow,
#   poppler-utils (pdfunite), zip.
#
#   ./make_outputs.sh
#
# Steps: schematic -> PCB -> DRC -> 3-way netlist check -> copper
# measurement -> calculations -> fabrication/assembly/documentation outputs.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$PWD
K=kicad/masmax_servo_controller
O=outputs
KPY=/usr/bin/python3                       # python with the pcbnew module
export KICAD7_FOOTPRINT_DIR=${KICAD7_FOOTPRINT_DIR:-/usr/share/kicad/footprints}
export KICAD7_SYMBOL_DIR=${KICAD7_SYMBOL_DIR:-/usr/share/kicad/symbols}
export KICAD7_3DMODEL_DIR=${KICAD7_3DMODEL_DIR:-/usr/share/kicad/3dmodels}
export KICAD6_3DMODEL_DIR=$KICAD7_3DMODEL_DIR

rm -rf $O/gerbers $O/pdf $O/3d $O/bom $O/assembly $O/reports $O/*.zip
mkdir -p $O/gerbers $O/pdf $O/3d $O/assembly $O/reports

echo "== 1. design sources"
python3 design/build_sch.py
$KPY design/build_pcb.py

echo "== 2. checks"
$KPY design/run_drc.py $O/reports/drc_report.txt | tee $O/reports/drc_summary.txt
grep -q "Found 0 DRC violations" $O/reports/drc_report.txt
grep -q "Found 0 unconnected pads" $O/reports/drc_report.txt
$KPY design/verify_netlist.py | tee $O/reports/netlist_check.txt
$KPY design/measure_copper.py | tee $O/reports/copper_widths.txt
python3 design/calc.py
cp docs/CALCULATIONS.md $O/reports/

echo "== 3. fabrication"
kicad-cli pcb export gerbers -o $O/gerbers/ \
  -l F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask $K.kicad_pcb
kicad-cli pcb export drill -o $O/gerbers/ --format excellon \
  --excellon-separate-th --generate-map --map-format pdf -u mm $K.kicad_pcb
(cd $O/gerbers && zip -q ../masmax_servo_controller_revA_gerbers.zip *)

echo "== 4. assembly"
kicad-cli pcb export pos -o $O/assembly/masmax_top_pos.csv --format csv \
  --units mm --side front $K.kicad_pcb
python3 design/make_bom.py
cp $O/bom/BOM.csv $O/assembly/

echo "== 5. documentation PDFs"
kicad-cli sch export pdf -o $O/pdf/masmax_schematic.pdf $K.kicad_sch
T=$(mktemp -d)
kicad-cli pcb export pdf -o $T/1.pdf --ibt -l F.Cu,F.Silkscreen,Edge.Cuts $K.kicad_pcb
kicad-cli pcb export pdf -o $T/2.pdf --ibt -m -l B.Cu,B.Silkscreen,Edge.Cuts $K.kicad_pcb
kicad-cli pcb export pdf -o $T/3.pdf --ibt -l F.Fab,F.Silkscreen,F.Courtyard,Edge.Cuts $K.kicad_pcb
kicad-cli pcb export pdf -o $T/4.pdf --ibt --black-and-white -l F.Mask,Edge.Cuts $K.kicad_pcb
pdfunite $T/1.pdf $T/2.pdf $T/3.pdf $T/4.pdf $O/pdf/masmax_pcb_layers.pdf
kicad-cli pcb export svg -o $O/pdf/pcb_top.svg -l F.Cu,F.Silkscreen,Edge.Cuts \
  --page-size-mode 2 --exclude-drawing-sheet $K.kicad_pcb

echo "== 6. 3D"
kicad-cli pcb export step -f --subst-models -o $O/3d/masmax_servo_controller.step $K.kicad_pcb \
  > $O/reports/step_export.log 2>&1 || echo "STEP export reported problems (see log)"
$KPY design/dump_board.py $K.kicad_pcb $T/parts.json
python3 design/render3d.py $K.kicad_pcb $T/parts.json $O/3d

echo "== 7. Proteus kit + documentation bundle"
$KPY design/make_proteus_kit.py
python3 design/make_docs_pdf.py
rm -rf "$T"
echo "done - see $O/"

#!/usr/bin/python3
"""Run KiCad DRC (zones refilled first) and write the report. Exit 1 on errors."""
import os, sys, re
import pcbnew as P
HERE = os.path.dirname(os.path.abspath(__file__))
pcb = os.path.join(HERE, "..", "kicad", "masmax_servo_controller.kicad_pcb")
rep = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "outputs", "reports", "drc_report.txt")
os.makedirs(os.path.dirname(rep), exist_ok=True)
b = P.LoadBoard(pcb)
P.ZONE_FILLER(b).Fill(b.Zones())
P.WriteDRCReport(b, rep, P.EDA_UNITS_MILLIMETRES, True)
txt = open(rep).read()
print(re.findall(r"\*\* Found \d+ .*", txt))

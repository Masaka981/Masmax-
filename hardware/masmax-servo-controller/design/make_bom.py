#!/usr/bin/env python3
"""Write the bill of materials (CSV + Markdown) from design.py."""
import csv
import os
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

OUT = os.path.join(HERE, "..", "outputs", "bom")
os.makedirs(OUT, exist_ok=True)

groups = OrderedDict()
for p in D.PARTS:
    if p.get("bom") is False:
        continue
    key = (p["value"], p["footprint"], p.get("mpn", ""))
    groups.setdefault(key, []).append(p)

VER = {"lib": "KiCad library part", "custom": "CUSTOM SYMBOL - verify pinout",
       "check": "VERIFY rating on datasheet"}
rows = []
for (value, fp, mpn), ps in groups.items():
    p = ps[0]
    tht = "THT" if any(k in fp for k in ("THT", "PinHeader", "PinSocket",
                                         "AMASS", "Fuse", "Module")) else "SMD"
    rows.append(OrderedDict([
        ("Item", len(rows) + 1),
        ("Qty", len(ps)),
        ("References", " ".join(x["ref"] for x in ps)),
        ("Value", value),
        ("Description", p.get("desc", "")),
        ("Manufacturer", p.get("mfr", "")),
        ("MPN / ordering", mpn),
        ("Footprint", fp),
        ("Mount", tht),
        ("Rating / note", p.get("rating", "")),
        ("Verification", VER.get(p.get("verify"), "")),
    ]))
# items that are not on the PCB but are needed to build the board
extra = [
    ("2", "-", "Female header 1x15, 2.54 mm (Nano socket)",
     "any", "1x15 2.54mm female header", "THT"),
    ("1", "-", "ATO/ATC blade fuse 20 A, 32 V (plugs into F1 holder)",
     "Littelfuse", "ATO 257/287 series 20 A (verify)", "-"),
    ("1", "-", "XT60 female cable connector + 14 AWG lead to 6 V supply",
     "Amass", "XT60H-F (verify)", "-"),
    ("4", "-", "M3 standoffs + screws (isolated mounting)", "any", "M3",
     "-"),
]
for qty, refs, desc, mfr, mpn, mount in extra:
    rows.append(OrderedDict([
        ("Item", len(rows) + 1), ("Qty", qty), ("References", refs),
        ("Value", ""), ("Description", desc), ("Manufacturer", mfr),
        ("MPN / ordering", mpn), ("Footprint", "-"), ("Mount", mount),
        ("Rating / note", ""), ("Verification", "VERIFY")]))

with open(os.path.join(OUT, "BOM.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

with open(os.path.join(OUT, "BOM.md"), "w") as f:
    f.write("# Bill of materials - %s rev %s\n\n" % (D.TITLE, D.REV))
    f.write("Generated from `design/design.py`. Parts marked *VERIFY* need "
            "their rating or pinout checked against the manufacturer "
            "datasheet before ordering. Equivalent parts are acceptable if "
            "they meet the same ratings and footprint.\n\n")
    cols = ["Item", "Qty", "References", "Value", "Description",
            "Manufacturer", "MPN / ordering", "Footprint", "Verification"]
    f.write("| " + " | ".join(cols) + " |\n")
    f.write("|" + "---|" * len(cols) + "\n")
    for r in rows:
        f.write("| " + " | ".join(str(r[c]).replace("|", "/") for c in cols)
                + " |\n")
    f.write("\nNot fitted / not in BOM: TP1-TP3 (bare test pads), H1-H4 "
            "(mounting holes).\n")
print("BOM: %d lines" % len(rows))

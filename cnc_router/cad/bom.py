"""Single source for the bill of materials, item (balloon) numbers, BOM.csv and cut_list.csv."""
import csv, os, math
import params as P, registry as REG
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

ORDER = [  # sub-assembly, part numbers in build order
 ("SA-1 Frame", ["FR-01", "FR-14", "FR-02", "FR-03", "FR-04", "FR-05", "FR-06", "FR-07", "FR-08", "FR-09", "FB-04", "SM-13", "BP-18",
                 "BP-09", "AL-04", "PP-04", "PP-08", "BP-19", "PP-05"]),
 ("SA-2 Y gantry", ["SM-01", "FR-10", "SM-04", "SM-08", "SM-12", "SM-14", "SM-17", "AN-01", "AN-04", "AN-05", "SM-23", "SM-18", "BP-24", "HW-12", "FB-07",
                    "SM-02", "SM-03", "BP-25", "BP-06", "BP-08", "PP-07", "PP-02",
                    "FB-06", "BP-10", "BP-13", "BP-14", "BP-15", "SM-07", "HW-19", "SM-15", "AL-05", "PP-06"]),
 ("SA-3 X carriage", ["SM-05", "SM-19", "SM-20", "AN-02", "SM-06", "FB-08", "AN-06", "BP-12"]),
 ("SA-4 Z assembly", ["FR-13", "FB-03", "BP-11", "SM-10", "BP-07", "PP-03", "SM-09", "SM-21", "SM-24", "AN-03", "FB-05", "SM-11", "BP-16", "BP-17", "PP-01"]),
 ("SA-5 Spoilboard & vacuum table", ["MD-01", "MD-02", "AL-01", "AL-02"]),
]
# items that are not in the CAD model (electrical, hardware, consumables)
EXTRA = [
 ("SA-5 Spoilboard & vacuum table", "VC-01", "Vacuum source: 2x 1200 W wet/dry shop vacuum or 1.5 kW side-channel blower", "-", "≥ 15 kPa sealed, ≥ 150 m³/h", 1, "Buy", "Local hardware / import (blower)"),
 ("SA-5 Spoilboard & vacuum table", "VC-02", "Vacuum manifold: PVC pipe 50 mm + 4 ball valves + 4 tank adaptors", "PVC", "DN50, PN6", 1, "Buy", "Local plumbing supplier"),
 ("SA-5 Spoilboard & vacuum table", "VC-03", "Closed-cell foam gasket 6x6 mm for zone grooves", "EPDM foam", "≈ 20 m", 1, "Buy", "Local hardware"),
 ("SA-5 Spoilboard & vacuum table", "HW-01", "M8 threaded insert for MDF (tee-nut grid, 150 mm pitch, mechanical hold-down mode)", "Zinc steel", "M8 x 15", 170, "Buy", "Local hardware"),
 ("SA-6 Electrical", "EL-01", "Stepper driver, 24-80 V DC, 7.2 A peak, microstepping (DM860H class)", "-", "48-60 V, ≥ 6 A", 4, "Buy", "Import"),
 ("SA-6 Electrical", "EL-02", "Power supply 48 V 16.7 A (800 W), for drivers", "-", "S-800-48", 1, "Buy", "Import / local electronics"),
 ("SA-6 Electrical", "EL-03", "Power supply 24 V 2.5 A, sensors / relays / controller I/O", "-", "60 W DIN", 1, "Buy", "Local electronics"),
 ("SA-6 Electrical", "EL-04", "Controller: PC + LinuxCNC + Mesa 7i96S Ethernet card (alt: Mach4 + ESS)", "-", "5 step/dir, 11 in, 6 out", 1, "Buy", "Import (Mesa); PC local"),
 ("SA-6 Electrical", "EL-05", "VFD 2.2 kW, 230 V 1-phase in, 0-10 V speed input (matches BP-16)", "-", "2.2 kW 400 Hz", 1, "Buy", "Import (often kit with spindle)"),
 ("SA-6 Electrical", "EL-06", "Emergency-stop mushroom button, 2 NC contacts, twist release", "-", "Ø40, IEC 60947-5-5", 2, "Buy", "Local electrical"),
 ("SA-6 Electrical", "EL-07", "Contactor 3-pole 9 A, 230 V AC coil (cuts motor PSU + VFD input)", "-", "LC1-D09 class", 1, "Buy", "Local electrical"),
 ("SA-6 Electrical", "EL-08", "Start (NO, green) push button + Reset", "-", "Ø22", 1, "Buy", "Local electrical"),
 ("SA-6 Electrical", "EL-09", "MCB 16 A C-curve (main), 10 A (VFD), 6 A (PSUs), RCD 30 mA", "-", "DIN", 1, "Buy", "Local electrical"),
 ("SA-6 Electrical", "EL-10", "Steel control enclosure 600x400x200 with DIN rail, fan + filter", "Steel", "IP54", 1, "Buy", "Local electrical"),
 ("SA-6 Electrical", "EL-11", "Drag chain 25x38 mm (Y 1.8 m, X 1.2 m) + end brackets", "Nylon", "R75", 1, "Buy", "Import"),
 ("SA-6 Electrical", "EL-12", "Cable: 4-core 18 AWG shielded (motors), 3-core 0.5 mm² (sensors), 4x1.5 mm² shielded (spindle)", "Cu", "high-flex", 1, "Buy", "Local electrical"),
 ("SA-6 Electrical", "PP-09", "Electronics standoff 10 mm (see detail sheet)", "PETG", "D10 x 10", 24, "Print", "3D print"),
 ("SA-6 Electrical", "DC-01", "Dust extraction: 50 mm hose 3 m + 1.2 kW vacuum or cyclone + shop vac (MDF dust: use HEPA/fine filter)", "-", "50 mm", 1, "Buy", "Local hardware"),
 ("SA-7 Fasteners", "HW-02", "Hex bolt 8.8 + nyloc + washer, roller-unit clevis bases (2 per unit): M8x35 through doubled ACP + FB-07 pad (72), M8x20 on steel (24)", "Steel 8.8", "M8x35 / M8x20", 2 * P.RU_N + 8, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-14", "Steel compression sleeve in EVERY hole through ACP (cut from tube, ends square, length = panel thickness - 0.1): Ø8x1 for M5, Ø10x1.5 for M6, Ø12x1.5 for M8, Ø14x1.5 for M10", "Steel tube (ERW / hydraulic)", "L 7.9 (doubled) / 3.9 (single)", 260, "Fabricate", "Local steel stockist / machine shop (cut-off on lathe)"),
 ("SA-7 Fasteners", "HW-15", "Clip angle 20x20x3 L20 steel, 1 hole each leg (SM-12 end plates, SM-14 web), with M5x16 + nyloc + 2 washers 5x15", "S235", "L20x20x3 L20", 16, "Fabricate", "Local steel stockist"),
 ("SA-7 Fasteners", "HW-16", "Hex bolt M6x25 8.8 + nyloc + 2 washers 6x18 (all AN-01/02/03/04 corner angles through ACP)", "Steel 8.8", "M6x25", 80, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-17", "Hex bolt M8 8.8 + nyloc: beam clips AN-05 (8x M8x120 through the tube, 16x M8x30 through clip + SM-01 + backing bar SM-23)", "Steel 8.8", "M8x120 / M8x30", 24, "Buy", "Local fastener shop"),
 ("SA-7 Consumables", "CS-03", "Structural adhesive for laminating the doubled ACP panels (2-part PU or MS-polymer, e.g. Sikaflex-252 / 3M 7240 class) + primer for Al", "-", "≈ 3 cartridges", 1, "Buy", "Local sign / glazing supplier"),
 ("SA-7 Fasteners", "HW-03", "Socket cap screw M10x25 8.8 (Z spine, tapped) / hex bolt M10x30-35 + nyloc (Y drive legs, flange bearings)", "Steel 8.8", "M10", 4 + 4 + 8, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-04", "Socket cap screw M5x16 8.8 (motor flanges, ball-nut flanges, SM-15)", "Steel 8.8", "M5x16", 50, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-05", "Socket cap screw M6x16 8.8 (BK12/BF12 into risers, racks into FB-04)", "Steel 8.8", "M6x16", 40, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-06", "Rivet nut M5 / M6 steel (posts, chain adapters, covers)", "Steel", "M5, M6", 30, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-07", "Hex bolt M8x16-25 8.8 + nyloc (X carriage box SM-20/SM-06, Z nut bracket SM-11, spindle clamp)", "Steel 8.8", "M8", 24, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-08", "Wood screws 4x40 (AL-01/02), M4x10 (guards, covers), cable ties", "Steel", "various", 1, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-11", "Keys 5x5x20 (pinion, pulleys), shim washers 0.1/0.2/0.5 for pinion mesh", "Steel", "5x5", 8, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-13", "Steel shim stock 0.05 / 0.1 / 0.2 / 0.5 mm (rail-tube levelling at cross members, roller preload)", "Spring steel", "150 x 500 each", 1, "Buy", "Local / import"),
 ("SA-7 Consumables", "CS-01", "Thread locker medium (blue), grease NLGI 2 for ball screws, light oil for racks and the tube running faces", "-", "-", 1, "Buy", "Local hardware"),
 ("SA-7 Consumables", "CS-02", "Primer + enamel paint, 4 L total; welding wire/rods (steel base frame only)", "-", "-", 1, "Buy", "Local hardware"),
]
SUPPLIER = {"FR": "Local steel stockist (SHS 40x40x2, RHS 100x50x3 - pick the straightest lengths, 6 m)", "FB": "Local steel stockist (flat bar, 6 m)", "SM": "ACP parts: own / sign-shop CNC router (DXF supplied); steel parts: local laser / plasma + press brake", "AN": "Local steel stockist (equal angle, 6 m)",
            "AL": "Local aluminium / window-fabrication supplier", "BP": "Import (CNC parts supplier, e.g. AliExpress/Alibaba)", "PP": "3D print (own printer or local print service)",
            "MD": "Local timber / board merchant (1220x2440 MDF)", "MC": "Local machine shop (lathe + keyway)", "HW": "Local fastener shop / steel stockist"}

def supplier_of(pn, m):
    if pn == "BP-19": return "Import / local electronics"
    if pn.startswith("SM-"):
        if m.get("kind") == "bar":
            st = m.get("stock", "")
            return f"Local steel stockist ({st or 'angle / flat bar'}, 6 m) - saw, drill" + (", weld" if "weld" in m["material"] else "")
        return "Alucobond 4 mm: sign-shop CNC router (send MASMAX_ACP_order)"
    return SUPPLIER[pn[:2]]

def items():
    out = []; n = 0
    for sa, pns in ORDER:
        for pn in pns:
            n += 1; m = REG.part(pn).PART
            out.append(dict(item=n, pn=pn, desc=m["name"], material=m["material"], size=m["size"], qty=m["qty"], source=m["source"], sa=sa,
                            supplier=supplier_of(pn, m), in_cad=m.get("in_model", True),
                            flag="Print" if pn.startswith("PP") else ("Fabricate" if pn[:2] in ("FR", "FB", "SM", "AL", "MD", "MC", "AN") else "Buy"),
                            structural=("non-structural" if pn.startswith("PP") else "")))
    for (sa, pn, desc, mat, size, qty, src, sup) in EXTRA:
        if pn == "PP-09":
            m = REG.part(pn).PART; desc, mat, size, qty = m["name"], m["material"], m["size"], m["qty"]
        n += 1
        out.append(dict(item=n, pn=pn, desc=desc, material=mat, size=size, qty=qty, source=src, sa=sa, supplier=sup, in_cad=False,
                        flag="Print" if pn.startswith("PP") else "Buy", structural="non-structural" if pn.startswith("PP") else ""))
    pns = [i["pn"] for i in out]
    missing = sorted(set(REG.modules()) - set(pns))
    assert not missing, f"parts not in BOM: {missing}"
    assert len(pns) == len(set(pns)), "duplicate PN in BOM"
    return out

def item_of(pn):
    return {i["pn"]: i["item"] for i in items()}[pn]

def write_csv():
    its = items()
    with open(os.path.join(ROOT, "BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "part_number", "description", "material", "size", "quantity", "unit_cost_TZS", "supplier_type", "print_or_fabricate", "sub_assembly", "notes"])
        for i in its:
            w.writerow([i["item"], i["pn"], i["desc"], i["material"], i["size"], i["qty"], "", i["supplier"], i["flag"], i["sa"],
                        i["structural"] + ("" if i["in_cad"] else (" not modelled in CAD" if i["pn"][:2] not in ("EL", "HW", "VC", "DC", "CS") else "")).strip()])
    # cut list: every tube, flat bar and angle cut to length
    rows = []
    for i in its:
        m = REG.part(i["pn"]) if i["in_cad"] else None
        if i["pn"][:2] in ("FR", "FB", "AL", "AN"):
            L = m.PART["length"]
            rows.append((i["pn"], i["desc"], m.PART["material"], round(L, 1), i["qty"], "square 90°" if "Diagonal" not in i["desc"] else "mitre to fit (see FR note)"))
        elif m is not None and m.PART.get("kind") == "bar":          # Rev C3: ex-sheet parts sawn from angle / flat bar
            for L, n in m.PART["cuts"]:
                rows.append((i["pn"], i["desc"] + ("" if len(m.PART["cuts"]) == 1 else f" ({'base' if n == 1 else 'legs'})"), m.PART["stock"], float(L),
                             int(math.ceil(i["qty"] * n)), "square 90° (then drill / trim per drawing)"))
    stock = {r[2]: 6000.0 for r in rows}
    with open(os.path.join(ROOT, "cut_list.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part_number", "description", "stock", "cut_length_mm", "quantity", "end_cut", "total_length_mm"])
        for r in rows: w.writerow(list(r[:5]) + [r[5], round(r[3] * r[4], 0)])
        w.writerow([]); w.writerow(["# stock bars needed (6 m lengths, 3 mm saw kerf, first-fit decreasing)"])
        for mat, Ls in stock.items():
            cuts = sorted([r[3] + 3 for r in rows if r[2] == mat for _ in range(r[4])], reverse=True)
            bars = []
            for c in cuts:
                for b in bars:
                    if sum(b) + c <= Ls: b.append(c); break
                else: bars.append([c])
            w.writerow([mat, f"{len(bars)} bars of {Ls:.0f} mm", "", f"total cut {sum(cuts):.0f} mm", "", f"waste {len(bars)*Ls - sum(cuts):.0f} mm", ""])
    return its

if __name__ == "__main__":
    its = write_csv(); print(len(its), "BOM lines")

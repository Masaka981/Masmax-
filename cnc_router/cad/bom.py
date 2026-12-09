"""Single source for the bill of materials, item (balloon) numbers, BOM.csv and cut_list.csv."""
import csv, os, math
import params as P, registry as REG
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

ORDER = [  # sub-assembly, part numbers in build order
 ("SA-1 Frame", ["FR-01", "FR-02", "FR-03", "FR-04", "FR-05", "FR-06", "FR-07", "FR-08", "FR-09", "FB-01", "FB-04", "SM-13", "BP-18",
                 "BP-01", "BP-09", "AL-03", "AL-04", "PP-04", "PP-08", "BP-19", "PP-05"]),
 ("SA-2 Y gantry", ["FR-10", "FR-11", "FR-12", "FB-02", "SM-14", "SM-12", "SM-04", "SM-07", "SM-08", "SM-01", "SM-02", "SM-03", "SM-15",
                    "SM-16", "MC-01", "HW-10", "BP-02", "BP-03", "BP-06", "BP-20", "BP-21", "BP-22", "BP-23", "BP-08", "BP-10", "BP-13", "BP-14", "BP-15", "PP-02", "PP-07", "PP-06", "AL-05"]),
 ("SA-3 X carriage", ["SM-05", "SM-06", "FR-13", "FB-03", "FB-05", "BP-04", "BP-12"]),
 ("SA-4 Z assembly", ["SM-09", "SM-10", "SM-11", "BP-05", "BP-07", "BP-11", "BP-16", "BP-17", "PP-01", "PP-03"]),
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
 ("SA-7 Fasteners", "HW-02", "Socket cap screw M10x25 8.8 + spring washer (blocks HGW35CC)", "Steel 8.8", "M10x25", 32, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-03", "Socket cap screw M8x25 12.9 (rails HGR35 into tapped flat bar)", "Steel 12.9", "M8x25", 2 * math.ceil(P.YRAIL_L / 80) + 2 * math.ceil(P.XRAIL_L / 80) + 4, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-04", "Socket cap screw M5x16 8.8 (HGR20 rails, motor flanges, nut flanges, BK/BF)", "Steel 8.8", "M5x16", 60, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-05", "Socket cap screw M6x12/16 8.8 + nyloc (HGW20CC, brackets, clamp)", "Steel 8.8", "M6x16", 40, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-06", "Rivet nut M5 / M6 steel, for 3 mm sheet and tube walls", "Steel", "M5, M6", 30, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-07", "Hex bolt M8x30 8.8 + nut + 2 washers (SM-02 to SM-01) + shim washers 0.1/0.2/0.5", "Steel", "M8x30", 4, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-08", "M6 countersunk screw (racks into FB-04), M4 x 10 (AL covers), wood screws 4x40 (AL-01/02)", "Steel", "various", 1, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-11", "M10x30 bolt + nyloc (bearing 1) / M10x25 button head + nyloc (bearing 2), key 5x5x20 (x4)", "Steel 8.8", "M10", 8, "Buy", "Local fastener shop"),
 ("SA-7 Fasteners", "HW-09", "M5 hex standoff 55 mm (X motor)", "Steel", "M5x55", 4, "Buy", "Local / import"),
 ("SA-7 Consumables", "CS-01", "Thread locker medium (blue), grease NLGI 2 lithium for blocks/screws, light oil for racks", "-", "-", 1, "Buy", "Local hardware"),
 ("SA-7 Consumables", "CS-02", "Primer + enamel paint, 4 L total; welding wire/rods", "-", "-", 1, "Buy", "Local hardware"),
]
SUPPLIER = {"FR": "Local steel stockist (SHS 40x40x2, 6 m lengths)", "FB": "Local steel stockist (flat bar, 6 m)", "SM": "Local laser / plasma cutting + press-brake shop (DXF supplied)",
            "AL": "Local aluminium / window-fabrication supplier", "BP": "Import (CNC parts supplier, e.g. AliExpress/Alibaba)", "PP": "3D print (own printer or local print service)",
            "MD": "Local timber / board merchant (1220x2440 MDF)", "MC": "Local machine shop (lathe + keyway)", "HW": "Local fastener shop / steel stockist"}

def items():
    out = []; n = 0
    for sa, pns in ORDER:
        for pn in pns:
            n += 1; m = REG.part(pn).PART
            out.append(dict(item=n, pn=pn, desc=m["name"], material=m["material"], size=m["size"], qty=m["qty"], source=m["source"], sa=sa,
                            supplier=SUPPLIER[pn[:2]] if pn != "BP-19" else "Import / local electronics", in_cad=m.get("in_model", True),
                            flag="Print" if pn.startswith("PP") else ("Fabricate" if pn[:2] in ("FR", "FB", "SM", "AL", "MD", "MC") else "Buy"),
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
        if i["pn"][:2] in ("FR", "FB", "AL"):
            m = REG.part(i["pn"]); L = m.PART["length"]
            rows.append((i["pn"], i["desc"], m.PART["material"], round(L, 1), i["qty"], "square 90°" if "Diagonal" not in i["desc"] else "mitre to fit (see FR note)"))
    stock = {"S235 steel square tube 40x40x2": 6000.0, "S235 flat bar 40x8": 6000.0, "S235 flat bar 30x8": 6000.0, "Al 6063 angle 38.1x38.1x2.5": 6000.0}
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

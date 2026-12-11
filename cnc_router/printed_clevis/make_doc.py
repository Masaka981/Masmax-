"""PRINTED_CLEVIS.md + PC_printed_clevis.pdf for PC-18."""
import os, json, textwrap
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
HERE = os.path.dirname(os.path.abspath(__file__))
I = json.load(open(os.path.join(HERE, "pc_info.json")))
chk = open(os.path.join(HERE, "PC_check.txt")).read()
n_ov = [l for l in chk.splitlines() if l.startswith("overlaps")][0].split(":")[-1].strip()
T1, G1, T3 = "1 h 06 min", "36.6 g", "3 h 18 min"     # PrusaSlicer 2.7.2, print_profiles/clevis_strong.ini, Kobra 3 Max, PETG
MD = f"""# PC-18 3D-printed roller clevis (TEST / stage-1 option for SM-18)

A printable replacement for the roller clevis SM-18, the bracket that holds the 2 bearings of each of the 48 roller units.
It bolts to the **same 2 holes**, takes the **same axle HW-12 (M10x40)**, the **same 2x 6200-2RS** and puts the rollers in the
**same place**. Whole-machine interference check with all 48 units printed: **{n_ov} overlaps** (`PC_check.txt`).

⚠ **Use it for testing / to get the machine running, then change to steel (SM-18, welded flat bar 30x4).**
Plastic creeps: check the preload after 2 h, 10 h, 50 h, then weekly. PETG or ASA only, **never PLA** (softens at about 55 °C).

## What is different from the steel clevis
| | SM-18 steel | PC-18 printed |
|---|---|---|
| Shape | open U, 4 mm legs | closed box: 2 legs of {I['LT']:.0f} mm + 2 end walls + 5.5 mm base, {I['W']:.1f} x {I['L']:.0f} mm |
| Axle hole | slot ±2 mm (preload by sliding the axle) | **round hole** (a clamped slot slips in plastic) |
| Preload | slide the axle, tighten | **steel shims under the base**: the part is printed {I['SHORT']} mm short, shims 0 ... 3.5 mm = -1.5 ... +2 mm |
| Clamping | steel on steel | **through steel sleeves only**: 2 axle sleeves (tube 14x2, L {I['sleeve_axle']['L']:.1f}) and 2 base sleeves (tube 12x1.5, L {I['sleeve_base']['L']:.1f}); the plastic only locates them |
| Axle | M10x40 button head | same; head and nut washer sit in 2.6 mm counterbores |

## Per roller unit
| Item | Qty | Note |
|---|---|---|
| PC-18 printed clevis | 1 | STL `stl/PC-18_printed_clevis.stl` (or `PC-18_plate_x3.stl`) |
| Axle sleeve, steel tube 14x2 (ID 10), L {I['sleeve_axle']['L']:.1f} | 2 | press into the legs from inside, flush with the counterbore floor; ream ID to 10.1 if tight |
| Base sleeve, steel tube 12x1.5, L {I['sleeve_base']['L']:.1f} | 2 | press in; sticks out 0.1 on the bolt-head side |
| 6200-2RS + HW-12 axle + 2 spacer washers 10x16x1.5 | as SM-18 | |
| Shim plate 35 x 76 with 2 holes Ø9 at ±27 | as needed | cut from **mabati / galvanised roofing sheet** (0.3-0.5 mm), drink-can aluminium (0.1 mm) for fine steps; full base size so the base is supported everywhere |
| Base bolts M8 | 2 | 5 mm longer than for SM-18: M8x25 (steel plate) / M8x40 (doubled ACP + pad) |

## Printing (Kobra 3 Max, PETG)
- Profile `print_profiles/clevis_strong.ini`: 0.20 mm, 5 walls, **100 % infill** (solid = least creep).
- Orientation: **base face down**, no supports (the STL is already oriented).
- One part **{T1}, {G1}**. A plate of 3 is **{T3}** (under the 3.5 h limit).
- 48 units + 4 spares = 18 plates ≈ 57 h, about 1.9 kg PETG.
- After printing: check the axle-hole height is 21.5 mm from the base face (= 23 - 1.5), and the inside width is 21.2 mm.

## Setting the preload
1. Fit the unit with **no shims**, bolts finger tight. It sits 1.5 mm back from the steel-clevis position.
2. Add shim plates under the base until the bearings just touch the tube (no play; you can still turn them by hand with a little drag).
3. Add **0.1-0.2 mm more** for the preload, then tighten the M8 bolts (18 Nm through ACP, 22 Nm on steel).
4. Re-check after 2 h, 10 h and 50 h of running, then weekly. Add 0.1 mm of shim if play appears.

## Estimated loads (calculations.md §2)
Preload 120 N per unit (constant), worst peak 495-562 N. In PETG this gives about 1 MPa constant and 5 MPa peak bearing stress
on the axle sleeves. The compression in the legs and walls is under 1 MPa, about 0.01 mm. Strength is not the problem; **creep and the
loss of preload are**. That is why every clamp goes through steel and the preload is set with shims. ⚠ Not tested: print one unit,
load it with about 150 N for a week (a 15 kg weight) and measure.

## Files
`stl/` print files · `step/` part + complete roller unit · `png/` pictures · `make_printed_clevis.py`, `check_printed_clevis.py`,
`render_printed_clevis.py`, `make_doc.py` (regenerate) · `PC_check.txt` fit and machine interference.
"""
open(os.path.join(HERE, "PRINTED_CLEVIS.md"), "w").write(MD)
with PdfPages(os.path.join(HERE, "PC_printed_clevis.pdf")) as pdf:
    for title, img, txt in [
        ("PC-18 3D-printed roller clevis - test option for SM-18", "PC_01_unit_on_tube.png",
         f"Same mounting, same axle M10x40, same bearings, same roller position. Whole machine with 48 printed units: {n_ov} overlaps. "
         f"Print: {T1} / {G1} each, plate of 3 = {T3} (clevis_strong.ini, 100 % PETG, base down). Use for testing, then steel SM-18. NEVER PLA."),
        ("Parts of one unit", "PC_02_exploded.png",
         f"Printed clevis + 2 axle sleeves (steel tube 14x2, L {I['sleeve_axle']['L']:.1f}) + 2 base sleeves (tube 12x1.5, L {I['sleeve_base']['L']:.1f}) + "
         "2x 6200-2RS + HW-12 axle + shim plates (mabati 0.3-0.5 mm / can 0.1 mm, 35 x 76, 2 holes Ø9 at ±27)."),
        ("Section: every clamp goes through steel", "PC_03_section.png",
         "Axle head and nut washer bear on the steel sleeves (counterbored legs); base bolts bear on the steel base sleeves. "
         "The part is printed 1.5 mm short: shims under the base set the position and the preload (no slot to slip)."),
        ("Print orientation", "PC_04_print_pose.png",
         "Base face down on the bed, no supports. 0.20 mm, 5 walls, 100 % infill. Check after printing: axle hole 21.5 mm from the base face, inside width 21.2 mm.")]:
        f = plt.figure(figsize=(11.69, 8.27))
        f.text(0.04, 0.94, title, fontsize=15, weight="bold")
        f.text(0.04, 0.905, textwrap.fill(txt, 150), fontsize=9, va="top")
        a = f.add_axes([0.05, 0.03, 0.9, 0.8]); a.imshow(plt.imread(os.path.join(HERE, "png", img))); a.axis("off")
        pdf.savefig(f); plt.close(f)
    f = plt.figure(figsize=(11.69, 8.27))
    body = [l for l in MD.split("\n## ")[1:]]
    f.text(0.04, 0.96, "Build notes", fontsize=15, weight="bold")
    y = 0.92
    for sec in body:
        for line in sec.splitlines():
            if not line.strip() or line.startswith("|---"): continue
            line = line.replace("**", "").replace("`", "")
            for w in textwrap.wrap(line, 175) or [""]:
                f.text(0.04, y, w, fontsize=6.6, family="monospace" if line.startswith("|") else None, weight="bold" if w == sec.splitlines()[0] else "normal"); y -= 0.0165
        y -= 0.008
    pdf.savefig(f); plt.close(f)
print("doc written")

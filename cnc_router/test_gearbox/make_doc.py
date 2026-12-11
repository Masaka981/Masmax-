"""Strength checks + TEST_GEARBOX.md + TG_test_gearbox.pdf for the printed test gearbox. Run after the other scripts."""
import os, sys, math, json, textwrap
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import make_test_gearbox as T
import params as P
info = json.load(open(os.path.join(HERE, "tg_info.json")))
chk = open(os.path.join(HERE, "TG_check.txt")).read()

# ------------------------------------------------------------------ strength (Lewis bending, simple and conservative for plastics)
T_hold = P.NEMA34["T_hold"]
need = 273.0                      # Y demand per side at cutting, calc section 7.2 (N)
eta_g, eta_p = 0.90, 0.95         # printed planetary (grease), pinion/rack
r_s, r_pin = T.m * T.ZS / 2 / 1000, T.RP / 1000
K = 1.3                           # load sharing between the 3 planets (printed tolerances)
Y15, Y_pin = 0.290, 0.337         # Lewis form factor: 15 T spur; helical 20 T -> virtual 20/cos^3(20) = 24 T
def sig_sun(T_in): return T_in / r_s / T.NP * K / (T.FACE * T.m * Y15)
T_in_cut = need * r_pin / eta_p / T.RATIO / eta_g
T_out_stall = T_hold * T.RATIO * eta_g
rows_s = []
for lab, Tin in (("30 % motor current (printed-pinion tests)", T_hold * 0.3), ("cutting demand (273 N per side)", T_in_cut), ("50 % motor current", T_hold * 0.5), ("motor stall, full current", T_hold)):
    rows_s.append((lab, Tin, Tin * T.RATIO * eta_g, sig_sun(Tin), Tin * T.RATIO * eta_g * eta_p / r_pin))
def sig_pin(F): return F / (T.PFACE * T.MN * Y_pin)
d, di = T.SHAFT_D, 8.4
tau = lambda Tq: 16 * Tq * 1000 * d / (math.pi * (d ** 4 - di ** 4)) * 2.0     # keyway Kt 2
F_pl = T_hold / r_s / T.NP * K * 2                                            # planet pin load at stall (sun + ring mesh)
key_p = T_hold / (P.NEMA34["shaft"] / 2000 + 0.0012) / (2.3 * 25)             # sun keyway bearing pressure (N/mm2)
lost_gb = (2 * T.BL * 2) / (2 * T.A_C) * T.RP                                 # gearbox play at the pinion (mm)
lost_pr = 2 * T.BL
ALLOW = dict(PETG=10.0, PA_CF=20.0)                                           # long-run bending stress limit (MPa), assumed
steps_mm = 1600 / (math.pi * P.PINION_PD / T.RATIO)

def table(head, rows):
    s = "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
    return s + "".join("| " + " | ".join(str(c) for c in r) + " |\n" for r in rows)

strength = table(["Load case", "Motor torque", "Output torque", "Sun/planet tooth stress", "Rack force", "Test pinion tooth stress", "Verdict (PETG ≤ 10 / PA-CF ≤ 20 MPa)"],
                 [(lab, f"{tin:.2f} Nm", f"{tout:.1f} Nm", f"{ss:.1f} MPa", f"{F:.0f} N", f"{sig_pin(F):.1f} MPa",
                   ("OK in PETG" if max(ss, sig_pin(F)) <= ALLOW["PETG"] else "OK in PA-CF only" if max(ss, sig_pin(F)) <= ALLOW["PA_CF"] else "short tests only / may break the printed pinion"))
                  for lab, tin, tout, ss, F in rows_s])
other = table(["Item", "Value", "Note"], [
    ("Ratio", f"{T.RATIO:.0f}:1", f"sun {T.ZS}T, 3 planets {T.ZP}T, ring {T.ZR}T, module {T.m:.0f}, 20°, face {T.FACE:.0f} mm: same ratio as the bought BP-25"),
    ("Steps/mm on the machine (1.8°, 8 microsteps)", f"{steps_mm:.3f}", "unchanged, no controller change needed"),
    ("Output shaft D20 (printed, M8 through-bolt), torsion at stall", f"{tau(T_out_stall):.0f} MPa", "incl. keyway Kt 2: PA-CF OK, PETG marginal: test at ≤ 50 % current"),
    ("Planet pin / bearing load at stall", f"{F_pl:.0f} N per planet, {F_pl/2:.0f} N per 625ZZ", "625ZZ C0 ≈ 380 N: OK"),
    ("Sun keyway (5 mm key in plastic), bearing pressure at stall", f"{key_p:.0f} MPa", "OK short-term; check for creep / play after the test"),
    ("Lost motion at the rack (printed backlash)", f"≈ {lost_gb:.2f} mm gearbox + {lost_pr:.2f} mm printed pinion/rack", f"bought gearbox ≈ 0.05 mm. Tune with BL = {T.BL} mm in make_test_gearbox.py"),
    ("Length face → motor flange", f"{-T.Z_FLOOR[0]:.0f} mm", "bought BP-25: 105 mm. Motor sits 45 mm higher on the machine (checked: no clash)"),
    ("Printed mass (PETG)", f"≈ {sum(v['mass_g_PETG'] * max(v['qty'], 0) for v in info['parts'].values()):.0f} g", "parts with qty > 0"),
])
parts = table(["Part", "Qty", "Material", "Print", "Size (mm)", "≈ g (PETG)"],
              [(n, v["qty"] if v["qty"] else "option", v["material"], v["print"], " x ".join(f"{s:g}" for s in v["size_mm"]), f"{v['mass_g_PETG']:.0f}") for n, v in info["parts"].items()])
hw = table(["Qty", "Hardware", "Where"], [
    (1, "Ball bearing 6004-2RS (20x42x12)", "cover TG-02, pressed up against the lip (drop of CA glue on the outer race)"),
    (6, "Ball bearing 625ZZ (5x16x5)", "2 per planet, pressed in from both ends"),
    (3, "Dowel pin Ø5 x 30 h6 (or cut from 5 mm silver steel / drill blank)", "planet pins, pressed into TG-06, top end in TG-05"),
    (1, "M8 x 55 socket head + M8 nut", "through the output shaft: head in the carrier counterbore, nut in the shaft top. Tighten firmly (preloads the layers)"),
    (3, "M3 x 10 socket head + 3 heat-set inserts M3 x 5.7", "carrier plate TG-05 to the posts of TG-06"),
    (6, "M4 x 16 socket head + 6 heat-set inserts M4 x 8", "cover to housing"),
    (4, "Heat-set inserts M6 x 12.7 (OD ≈ 8) + M6 x 16 bolts", "output face, PCD 70 at 45°: same holes as BP-25, bolts down from SM-02 / test board"),
    (4, "M5 x 20 socket head + 4 M5 nuts", "motor to housing: bolt from the motor flange side, nut in the slot of TG-01"),
    (1, "Key 5 x 5 x 20 (motor key, normally supplied)", "sun on the motor shaft"),
    (1, "Key 6 x 6 x 20", "test pinion / steel pinion on the output shaft"),
    (1, "M4 x 6 grub screw", "test pinion (tap M4 in the plastic, or use a heat-set insert)"),
    (4, "Heat-set inserts M5 x 10 (OD 6.4) + M5 bolts", "rack back face, every 75.2 mm"),
    ("-", "Grease: lithium or PTFE (NOT petroleum grease on PA/ABS)", "gears and bearings"),
])
md = f"""# 3D-printed TEST gearbox 4:1 + 300 mm test rack (Y drive)

> **Purpose: a test unit, not the production gearbox.** It lets you test the Y drive on the bench or on the machine
> (motor, mounting on SM-02, mesh with the rack, steps/mm, noise, missed steps) before you buy the PLE80-class gearbox
> BP-25. It has the **same output interface as BP-25** (face, 4x M6 on PCD 70 at 45°, spigot Ø52, output Ø20 key 6),
> so it bolts into SM-02 in place of BP-25. Printed gears have more backlash and much lower strength:
> **test with light loads and reduced motor current (≤ 30 % with the printed pinion); do not cut with it.**

![assembled](png/TG_01_assembled_on_rack.png)

## Design
- **Planetary 4:1:** sun {T.ZS}T on the motor shaft (5 mm key), 3 planets {T.ZP}T on 2x 625ZZ each and Ø5 steel pins, ring {T.ZR}T printed into the housing. Module {T.m:.0f}, 20°, face {T.FACE:.0f} mm. Teeth are true involutes generated by a simulated rack cutter (with the natural undercut), backlash {T.BL} mm per gear for printing tolerance.
- **Carrier in two parts** so every part prints without supports: TG-05 (top plate + Ø20 output shaft) and TG-06 (bottom ring + 3 posts), joined by 3x M3. An M8 bolt runs through the printed shaft and clamps the layers.
- **Housing TG-01** = motor adapter (86 mm square, pilot recess Ø73.6, M5 nut slots) + ring gear + cover screw inserts. **Cover TG-02** = output face, 6004-2RS bearing, spigot Ø52 x 3, 4 M6 inserts on PCD 70.
- **Test pinion TG-07:** helical m2 20T β 20° (same as BP-08), bore 20 + key 6. **Rack TG-08:** helical m2, 24 x 24, pitch line 22 from the back (same as BP-09), 45 teeth = **{T.RACK_L:.1f} mm**, M5 heat-set inserts in the back face every 75.2 mm. One piece needs a ≥ 310 mm bed diagonal; for smaller printers use **TG-08A + TG-08B** and line up the joint with the **joint gauge TG-09** (an inverted rack piece that meshes across the joint).
- **Hand:** right hand (RH) files are the default; the RH test pinion meshes with the RH test rack (checked: no interference while rolling; the LH pinion on the RH rack clashes). **If your bought steel pinion or rack is LH, print TG-07L / TG-08L instead.** Look at it: RH teeth lean like a normal (right-hand) screw thread.

![section](png/TG_02_section.png)

## Checks
{table(["Check", "Result"], [(l.split(':')[0], ':'.join(l.split(':')[1:]).strip()) for l in chk.strip().splitlines() if not l.startswith('  ')])}

### Strength (Lewis bending, load share 1.3, allowable stresses assumed: PETG 10 MPa, PA-CF 20 MPa long-run)
{strength}
{other}
**Conclusion:** the gearbox itself carries the cutting demand in PETG, but the printed **test pinion/rack** carries it only in PA-CF.
The motor current caps the torque in a stall or crash: at full current the printed pinion would break. Set the driver to **≤ 30 % current (≈ 1.3 A)**
for tests with a PA-CF printed pinion/rack (≤ 20 % ≈ 0.85 A if you print the pinion in PETG), and to ≤ 50 % (≈ 2.1 A) with the bought steel pinion on the printed gearbox (full current only with PA-CF parts).

## Printed parts
{parts}
Print settings (Anycubic Kobra 3 Max, PETG, profiles in `../print_profiles/`): gears/carrier `gear_strong.ini` (0.16 mm, 4 walls, 100 %), housing/cover `housing_fast.ini` (0.28 mm, 3 walls, 20 % gyroid). **Every part prints in under 3.5 h; the longest is the housing at 3 h 00 min** (`../print_profiles/PRINT_TIMES.md`). Print the 3 planets as 2 + 1 plates.
No supports needed in the stated orientations. Measure one Ø16 planet bearing pocket and the Ø14 sun bore after the first print,
and adjust `FIT` / `BL` at the top of `make_test_gearbox.py` if your printer runs tight or loose (re-run to regenerate the STL).

## Hardware
{hw}
## Assembly
1. Insert the heat-set inserts: 6x M4 in the housing rim, 4x M6 in the cover neck, 3x M3 in the post tops of TG-06, 4x M5 in the rack back.
2. Press 2x 625ZZ into each planet. Press the 3 pins into TG-06 (from below, flush). Press the 6004-2RS into the cover from inside, up against the lip.
3. Bolt the housing TG-01 to the motor: M5 nuts into the 4 slots, M5 x 20 from the motor flange side. The motor pilot centres in the recess.
4. Key in the motor shaft, slide the sun TG-03 on (hub down). It is held axially between the housing floor and the carrier.
5. Grease. Put the planets on the pins, fit TG-05 onto the pins and posts, 3x M3. Fit the M8 bolt (head in the counterbore) and the nut in the shaft top.
6. Lower the carrier into the housing, turning the motor shaft slowly until the planets mesh with the sun and the ring.
7. Cover TG-02 over the shaft, 6x M4. Turn by hand: it must run smoothly through several output turns with no tight spot.
8. Spacer TG-10 on the shaft (sits on the bearing inner race), key 6, pinion, grub screw. The pinion bottom is then 10 mm above the face, as on the machine.

![exploded](png/TG_03_exploded.png)

## Test
**On the machine:** remove BP-25 if fitted; bolt the test gearbox up under SM-02 with 4x M6 x 16 (spigot in the Ø52.5 bore), set the mesh as for the real drive (assembly.md §5.4).
The motor sits 45 mm higher than with BP-25 (checked: no clash). **On the bench:** bolt the gearbox face to a 6-10 mm plate (same holes as SM-02: Ø52.5 + 4x Ø6.6 on PCD 70 at 45°)
and the rack to a board with its **back face 43.3 mm from the pinion axis** (22 + 21.28), shim for mesh. Let the rack slide in a simple guide, or put the motor plate on a slide.
1. Driver at 30 % current (printed pinion) or 50 % (steel pinion), 8 microsteps, **steps/mm {steps_mm:.3f}**. Jog 250 mm and measure: error should be < 0.5 mm.
2. Lost motion: dial gauge on the rack, reverse 1 mm moves; expect ≈ {lost_gb + lost_pr:.1f} mm with printed pinion/rack (≈ {lost_gb:.2f} mm with a steel pinion on a steel rack).
3. Speed: raise the feed in steps up to 10 m/min. Note where it stalls or gets noisy; compare with calc §7.2.
4. Run 30 min back and forth at 5 m/min; check housing temperature (< 45 °C for PETG), wear dust, grub screw, and tooth wear.
5. Record the results. If everything works, order BP-25 with the same interface; the printed unit stays as a spare / demo.

![rack](png/TG_04_rack_pinion.png)

## Files
| File | Content |
|---|---|
| `stl/*.stl` | print files (TG-01 ... TG-10; L = left-hand versions, A/B = 2-piece rack) |
| `step/*.step` | each part + `TG-00_test_gearbox_assembly.step` (open in FreeCAD) |
| `png/` | renders |
| `TG_test_gearbox.pdf` | this document as a PDF |
| `make_test_gearbox.py`, `gears2d.py` | parametric source (change `BL`, `FIT`, module, face width, then re-run) |
| `check_test_gearbox.py`, `TG_check.txt` | interference, gear-train, pinion/rack and machine-fit checks |

⚠ Not verified: printed tolerances on your printer (adjust FIT/BL), the allowable stresses of your filament (assumed), and the exact motor flange
details (86HS78 pilot Ø73 x 2, 4x Ø5.5 holes on 69.6 mm): check them on your motor before printing the housing.
"""
open(os.path.join(HERE, "TEST_GEARBOX.md"), "w").write(md)

# ------------------------------------------------------------------ PDF (A4 landscape pages with images + key tables)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.image as mpimg
def page(pdf, title, img=None, text=None, fs=7.5):
    fig = plt.figure(figsize=(11.69, 8.27)); fig.text(0.04, 0.95, title, fontsize=15, weight="bold")
    fig.text(0.04, 0.925, "DIY 4x8 CNC router - Y drive test kit (3D printed)   |   all dimensions mm", fontsize=8, color="0.4")
    if img:
        ax = fig.add_axes([0.03, 0.05, 0.55 if text else 0.94, 0.85]); ax.imshow(mpimg.imread(os.path.join(HERE, "png", img))); ax.axis("off")
    if text:
        fig.text(0.60 if img else 0.04, 0.89, text, fontsize=fs, va="top", family="DejaVu Sans Mono" if not img else "DejaVu Sans", wrap=True)
    pdf.savefig(fig); plt.close(fig)
def wrap(s, w=70): return "\n".join("\n".join(textwrap.wrap(l, w)) if l else "" for l in s.splitlines())
with PdfPages(os.path.join(HERE, "TG_test_gearbox.pdf")) as pdf:
    page(pdf, "Printed test gearbox 4:1 + 300 mm rack m2", "TG_01_assembled_on_rack.png", wrap(
        f"TEST UNIT - same output interface as the bought gearbox BP-25 (4x M6 on PCD 70, spigot Ø52, shaft Ø20 key 6): bolts into SM-02.\n\n"
        f"Planetary {T.RATIO:.0f}:1 - sun {T.ZS}T, 3 planets {T.ZP}T, ring {T.ZR}T, m{T.m:.0f}, face {T.FACE:.0f}\n"
        f"Steps/mm on the machine unchanged: {steps_mm:.3f}\nLength face to motor flange {-T.Z_FLOOR[0]:.0f} (BP-25: 105)\n\n"
        f"Test pinion m2 20T helical 20° (= BP-08), rack 24x24 m2 helical, 45 teeth = {T.RACK_L:.1f} mm, RH (LH files included)\n\n"
        "Checks (TG_check.txt):\n" + "\n".join(l for l in chk.splitlines() if not l.startswith("  ")) +
        "\n\nTest with the driver at <= 30 % current (printed pinion) / <= 50 % (steel pinion). Do not cut with printed gears.", 62))
    page(pdf, "Section", "TG_02_section.png", wrap(
        "Stack from the output face (z 0) down:\n spigot Ø52 x 3 / cover with 6004-2RS (z -12..0)\n carrier top plate + Ø20 shaft, M8 through-bolt (z -23..-15)\n"
        " planets on 2x 625ZZ + Ø5 pins (z -44..-24)\n ring gear 45T in the housing (z -44.5..-23.5)\n carrier bottom ring + posts (z -50..-45)\n"
        " housing floor = motor adapter (z -60..-51), motor flange at z -60\n sun on the motor shaft, trapped between floor and carrier\n\n"
        "Strength (Lewis, K 1.3):\n" + "\n".join(f" {lab}: in {tin:.2f} Nm, out {tout:.1f} Nm, sun {ss:.1f} MPa, pinion {sig_pin(F):.1f} MPa"
                                             for lab, tin, tout, ss, F in rows_s) +
        f"\n\nAllowable (assumed): PETG 10 MPa, PA-CF 20 MPa.\nOutput shaft torsion at stall {tau(T_out_stall):.0f} MPa (Kt 2).\n"
        f"Lost motion: ≈ {lost_gb:.2f} mm gearbox + {lost_pr:.2f} mm printed pinion/rack.", 62))
    page(pdf, "Exploded view and assembly order", "TG_03_exploded.png", wrap(md.split("## Assembly")[1].split("![exploded]")[0].strip(), 66), fs=7.5)
    page(pdf, "Test rack and pinion", "TG_04_rack_pinion.png", wrap(
        f"Rack TG-08: helical m2, β 20°, 24 x 24, pitch line 22 from the back face, 45 teeth = {T.RACK_L:.1f} mm.\nPrint back face down along the bed diagonal (needs >= 310 mm).\n"
        "M5 heat-set inserts in the back face every 75.2 mm.\n\nSmall printer: TG-08A + TG-08B (cut at mid-length). Bolt both to a straight board, push the joint gauge TG-09 "
        "into the teeth across the joint, then tighten.\n\nBench layout: rack back face 43.3 mm from the pinion axis (22 + 21.28), shim for mesh.\n\n"
        "Hand: RH files by default. Use TG-07L / TG-08L if your bought pinion/rack is LH.", 62))
    page(pdf, "Printed parts and hardware", None, wrap(parts.replace("|", " ").replace("---", ""), 190) + "\n\n" + wrap(hw.replace("|", " ").replace("---", ""), 190), fs=6.3)
print("doc written")

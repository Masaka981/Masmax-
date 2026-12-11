"""ALU_CLEVIS.md + AC_alu_clevis.pdf for AC-18 (roller clevis from aluminium angle)."""
import os, json, textwrap
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon
HERE = os.path.dirname(os.path.abspath(__file__))
I = json.load(open(os.path.join(HERE, "ac_info.json")))
import sys; sys.path.insert(0, HERE); import make_alu_clevis as M
chk = open(os.path.join(HERE, "AC_check.txt")).read()
n_ov = [l for l in chk.splitlines() if l.startswith("overlaps")][0].split(":")[-1].strip()
T, W, L, H = M.T, M.W, M.L, M.H
NU = 48 + 4                                   # 48 units + 4 spares
stock_m = NU * 2 * (L + 3) / 1000             # 3 mm saw kerf + facing per piece
n_len = int(-(-stock_m // 5.8))               # 6 m lengths, ~5.8 usable
SL = M.SLOT[0] + M.SLOT[2] - M.SLOT[1]
CA = H - M.AX - (M.SLOT[1] + M.SLOT[2]) / 2   # slot centre from A base outer face
CB = CA - T
MD = f"""# AC-18 roller clevis from aluminium angle (option for SM-18)

The roller clevis SM-18 holds the 2 bearings of each of the 48 roller units. AC-18 makes it from **2 short pieces of
aluminium angle**: no welding, no sheet, no printing. Saw, file and drill only.
It bolts to the **same 2 holes**, takes the **same axle HW-12 (M10x40)** and the **same 2x 6200-2RS**, and puts the rollers in the
**same place**. Whole-machine interference check with AC-18 on all 48 units: **{n_ov} overlaps** (`AC_check.txt`).

## How it is made
- **Piece A**: angle cut {L:.0f} long. One leg is the **-x clevis leg**, the other leg is the **whole base** (trimmed to {W:.0f} wide).
- **Piece B**: angle cut {L:.0f} long. One leg is the **+x clevis leg**; its other leg lies **inside, flat on A's base**.
- The 2 base bolts clamp A + B to the carrier plate. The axle clamps the 2 clevis legs. Nothing else holds it together.
- Clevis legs are notched to {2 * M.YL:.0f} mm long (as SM-18) so you can reach the base-bolt heads from the ends.

## Stock
Aluminium 6063-T5/T6 equal angle **1.5" x 1.5" x 1/8" (38.1 x 38.1 x 3.18)**, the same family as the spoilboard frame AL-01.
Metric **40x40x3** also works (set `T = 3.0` in `make_alu_clevis.py` and regenerate).
{NU} units ({48} + 4 spare) x 2 pieces x ({L:.0f} + 3 saw) = **{stock_m:.1f} m → {n_len} lengths of 6 m**. Mass per clevis {I['mass_g']:.0f} g.

## Cut sheet (all sizes on the finished piece)
| Step | Piece A | Piece B |
|---|---|---|
| 1 Saw | {L:.0f} long, square ends | {L:.0f} long, square ends |
| 2 Trim base leg (width from heel outer face) | {W:.1f} | {W - T - M.GAP:.2f} |
| 3 Trim up-leg (height from heel outer face) | {H - M.Z0:.2f} | {H - T - M.Z0:.2f} |
| 4 Notch up-leg | remove {L / 2 - M.YL:.0f} mm at each end, keep middle {2 * M.YL:.0f} | same |
| 5 Slot in up-leg | {M.SLOT[0]} wide x {SL:.1f} long (along the leg), centre **{CA:.1f}** from heel outer face, mid-length | same size, centre **{CB:.2f}** from heel outer face |
| 6 Holes in base leg | 2x Ø9, on its centre line ({W / 2:.0f} from heel), {L / 2 - M.P.RU['bolt_dy']:.0f} from each end | drill **together with A** (clamp B inside A) |
| 7 Finish | deburr all edges | deburr; **chamfer 1.5x45° the free edge of the base leg** so it clears A's root radius |

Slot = drill 2x Ø10.5 at the slot ends ({CA - SL / 2 + M.SLOT[0] / 2:.1f} and {CA + SL / 2 - M.SLOT[0] / 2:.1f} from the heel on A), then file out the web between.
Make a **drilling jig** from a scrap of angle with the 2 base holes and the slot ends: 104 pieces must be the same.

⚠ The slot is **not symmetric** about the axle line: travel is **-2.0 mm** (toward the tube) to **+1.2 mm** (toward the base).
SM-18 has ±2; the doubled base of AC-18 leaves 0.8 mm less room above the bearings. 1.2 mm is still more than the preload needs.

## Per roller unit
| Item | Qty | Note |
|---|---|---|
| Piece A + piece B | 1 + 1 | from the cut sheet |
| 6200-2RS bearings, HW-12 axle M10x40 + nut | as SM-18 | unchanged |
| Spacer washer M10, **{M.SPACER:.2f} mm** thick (e.g. 2 + 0.3 shim, or 10.5x20x2.5 ground) | 2 | one between each leg and its bearing (SM-18: 1.5) |
| Hardened washer M10, Ø20 or more | 2 | under the axle head and nut, so the aluminium is not dented |
| Base bolts M8 | 2 | the base is {2 * T:.2f} thick (SM-18: 4): **M8x25** on the steel plate / **M8x40** on doubled ACP + pad; washer Ø16+ under the head |

## Assembly
1. Put B inside A (B's base flat on A's base, B's leg on the opposite side). Check the outer width is {W:.0f} mm and the slots line up.
2. Fit bearings + spacers on the axle, slide into the slots, nut on, **finger tight**.
3. Bolt the base to the carrier (M8, 18 Nm through ACP, 22 Nm on steel).
4. Set the preload as SM-18: slide the axle in the slot until the bearings just touch the tube, then 0.1-0.2 mm more.
5. Tighten the axle nut to **25 Nm** (not the steel value): the aluminium legs are softer. Mark the nut with paint.
6. Re-check preload after 2 h, 10 h and 50 h of running, then monthly.

## Loads (calculations.md §2)
Preload 120 N per unit, worst peak 495-562 N. Bearing stress on the {T:.2f} mm legs around the M10 axle at 562 N ≈ {562 / (10 * T * 2):.0f} MPa
(6063-T5 yield ≈ 110-145 MPa). The base clamp and axle friction carry the load, not the slot edges. Strength is fine.
⚠ Not verified: wear / fretting of the axle in the aluminium slot over long running, and slip of the clamped slot under vibration.
Check the paint marks at each preload check. If an axle has moved, change that unit to steel SM-18.

## Files
`step/` pieces A, B and the full roller unit · `png/` pictures · `make_alu_clevis.py`, `check_alu_clevis.py`,
`render_alu_clevis.py`, `make_doc.py` (regenerate) · `AC_check.txt` fit and machine interference · `AC_alu_clevis.pdf` this sheet + pictures.
"""
open(os.path.join(HERE, "ALU_CLEVIS.md"), "w").write(MD)

def dim(a, p, q, txt, off=(0, 0), rot=0):
    a.annotate("", p, q, arrowprops=dict(arrowstyle="<->", lw=0.7))
    a.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], txt, fontsize=7, ha="center", va="center", rotation=rot,
           bbox=dict(fc="white", ec="none", pad=0.5))

def piece(f, y0, name, base_w, up_h, slot_c, ox, b_chamfer):
    """3 views of one piece: end view (profile), up-leg face, base-leg face. Units: mm, coordinates from the heel outer corner."""
    a = f.add_axes([0.03, y0, 0.94, 0.40]); a.set_aspect("equal"); a.axis("off")
    a.set_xlim(-20, 330); a.set_ylim(-28, 60)
    a.text(-18, 55, name, fontsize=12, weight="bold")
    # end view: heel at (0,0); base leg to +x, up-leg to +y
    a.add_patch(Polygon([(0, 0), (base_w, 0), (base_w, T), (T, T), (T, up_h), (0, up_h)], closed=True, fc="#c8ccd4", ec="k", lw=0.8))
    if b_chamfer: a.text(base_w, T + 2.5, "chamfer 1.5x45°", fontsize=6, ha="right")
    dim(a, (0, -5), (base_w, -5), f"{base_w:.2f}", (0, -3)); dim(a, (-5, 0), (-5, up_h), f"{up_h:.2f}", (-4, 0), 90)
    dim(a, (T + 3, 0), (T + 3, T), f"t {T}", (7, 0))
    a.text(base_w / 2, up_h + 3, "END VIEW", fontsize=7, ha="center")
    # up-leg face: x along length, y up from heel
    x0 = 60
    a.add_patch(Rectangle((x0, 0), L, T, fc="#dfe2e8", ec="k", lw=0.6))
    a.add_patch(Rectangle((x0 + L / 2 - M.YL, 0), 2 * M.YL, up_h, fc="#c8ccd4", ec="k", lw=0.8))
    a.add_patch(FancyBboxPatch((x0 + L / 2 - M.SLOT[0] / 2, slot_c - SL / 2 + M.SLOT[0] / 2), M.SLOT[0], SL - M.SLOT[0],
                               boxstyle=f"round,pad={M.SLOT[0] / 2}", fc="white", ec="k", lw=0.8))
    a.plot([x0 + L / 2] * 2, [slot_c - SL / 2 - 2, slot_c + SL / 2 + 2], "k-.", lw=0.4)
    dim(a, (x0, -5), (x0 + L, -5), f"{L:.0f}", (0, -3)); dim(a, (x0, up_h + 3), (x0 + L / 2 - M.YL, up_h + 3), f"{L / 2 - M.YL:.0f}", (0, 3))
    dim(a, (x0 + L / 2 - M.YL, up_h + 3), (x0 + L / 2 + M.YL, up_h + 3), f"{2 * M.YL:.0f}", (0, 3))
    dim(a, (x0 + L + 4, 0), (x0 + L + 4, slot_c), f"{slot_c:.2f}", (5, 0), 90)
    a.text(x0 + L / 2 + 19, slot_c, f"slot {M.SLOT[0]} x {SL:.1f}", fontsize=6.5, va="center")
    a.text(x0 + L / 2, -15, "UP-LEG FACE (heel at bottom)", fontsize=7, ha="center")
    # base-leg face
    x1 = 175
    a.add_patch(Rectangle((x1, 0), L, base_w, fc="#c8ccd4", ec="k", lw=0.8))
    a.add_patch(Rectangle((x1, 0), L, T, fc="#dfe2e8", ec="k", lw=0.4))
    for dy in (L / 2 - M.P.RU['bolt_dy'], L / 2 + M.P.RU['bolt_dy']): a.add_patch(Circle((x1 + dy, W / 2 - ox), 4.5, fc="white", ec="k", lw=0.8))
    dim(a, (x1, -5), (x1 + L / 2 - 27, -5), f"{L / 2 - 27:.0f}", (0, -3)); dim(a, (x1 + L / 2 - 27, -5), (x1 + L / 2 + 27, -5), "54", (0, -3))
    dim(a, (x1 + L + 4, 0), (x1 + L + 4, W / 2 - ox), f"{W / 2 - ox:.0f}", (5, 0), 90)
    a.text(x1 + L / 2, base_w + 3, "2x Ø9", fontsize=7, ha="center")
    a.text(x1 + L / 2, -15, "BASE-LEG FACE (heel at bottom)", fontsize=7, ha="center")

with PdfPages(os.path.join(HERE, "AC_alu_clevis.pdf")) as pdf:
    f = plt.figure(figsize=(11.69, 8.27))
    f.text(0.03, 0.955, f"AC-18 cut sheet - 2 pieces per roller unit, {NU} units = {2 * NU} pieces, stock Al angle 1.5\"x1.5\"x1/8\" ({stock_m:.1f} m = {n_len} x 6 m)",
           fontsize=12, weight="bold")
    f.text(0.03, 0.925, "Sizes in mm on the finished piece, measured from the HEEL OUTER face. Drill A and B together for the base holes. "
                        "Slot: drill 2x Ø10.5 at the ends, file out the middle. Deburr everything.", fontsize=8.5)
    piece(f, 0.50, "PIECE A  (-x leg + full base)", W, H - M.Z0, CA, 0, False)
    piece(f, 0.06, "PIECE B  (+x leg, base lies inside on A)", W - T - M.GAP, H - T - M.Z0, CB, 0, True)
    f.text(0.03, 0.03, "B's holes are 15 from B's heel (same line as A's). Slot travel -2.0 (toward tube) / +1.2 (toward base): the slot is NOT centred on the axle line.", fontsize=8)
    pdf.savefig(f); plt.close(f)
    for title, img, txt in [
        ("AC-18 aluminium-angle roller clevis - option for SM-18", "AC_01_unit_on_tube.png",
         f"Same mounting, same axle M10x40, same bearings, same roller position. Whole machine with 48 AC-18 units: {n_ov} overlaps. "
         f"2 pieces of 1.5\"x1/8\" aluminium angle, {I['mass_g']:.0f} g. Sawn, filed and drilled: no welding, no printing."),
        ("Parts of one unit", "AC_02_exploded.png",
         f"Piece A (base) + piece B (base inside A) + 2x 6200-2RS + 2 spacer washers {M.SPACER:.2f} mm + HW-12 axle with hardened Ø20 washers + 2x M8 base bolts."),
        ("Section", "AC_03_section.png",
         f"Base = A + B = {2 * T:.2f} mm aluminium. Bearings clear the base by {H - 2 * T - 30 - M.SLOT[2]:.1f} mm at the top of the slot. Axle nut 25 Nm."),
        ("The 2 pieces", "AC_04_pieces.png", "Seen from below. A: full base 30 wide. B: base 26.3 wide with chamfered free edge, sits inside A.")]:
        f = plt.figure(figsize=(11.69, 8.27))
        f.text(0.04, 0.94, title, fontsize=15, weight="bold")
        f.text(0.04, 0.905, textwrap.fill(txt, 150), fontsize=9, va="top")
        a = f.add_axes([0.05, 0.03, 0.9, 0.8]); a.imshow(plt.imread(os.path.join(HERE, "png", img))); a.axis("off")
        pdf.savefig(f); plt.close(f)
    f = plt.figure(figsize=(11.69, 8.27))
    f.text(0.04, 0.96, "Build notes", fontsize=15, weight="bold")
    y = 0.92
    for sec in MD.split("\n## ")[2:]:
        for line in sec.splitlines():
            if not line.strip() or line.startswith("|---"): continue
            line = line.replace("**", "").replace("`", "")
            for w in textwrap.wrap(line, 175) or [""]:
                f.text(0.04, y, w, fontsize=6.4, family="monospace" if line.startswith("|") else None, weight="bold" if w == sec.splitlines()[0] else "normal"); y -= 0.0158
        y -= 0.006
    pdf.savefig(f); plt.close(f)
print("doc written")

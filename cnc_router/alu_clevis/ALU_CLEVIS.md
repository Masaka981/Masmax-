# AC-18 roller clevis from aluminium angle (option for SM-18)

The roller clevis SM-18 holds the 2 bearings of each of the 48 roller units. AC-18 makes it from **2 short pieces of
aluminium angle**: no welding, no sheet, no printing. Saw, file and drill only.
It bolts to the **same 2 holes**, takes the **same axle HW-12 (M10x40)** and the **same 2x 6200-2RS**, and puts the rollers in the
**same place**. Whole-machine interference check with AC-18 on all 48 units: **0 overlaps** (`AC_check.txt`).

## How it is made
- **Piece A**: angle cut 76 long. One leg is the **-x clevis leg**, the other leg is the **whole base** (trimmed to 30 wide).
- **Piece B**: angle cut 76 long. One leg is the **+x clevis leg**; its other leg lies **inside, flat on A's base**.
- The 2 base bolts clamp A + B to the carrier plate. The axle clamps the 2 clevis legs. Nothing else holds it together.
- Clevis legs are notched to 36 mm long (as SM-18) so you can reach the base-bolt heads from the ends.

## Stock
Aluminium 6063-T5/T6 equal angle **1.5" x 1.5" x 1/8" (38.1 x 38.1 x 3.18)**, the same family as the spoilboard frame AL-01.
Metric **40x40x3** also works (set `T = 3.0` in `make_alu_clevis.py` and regenerate).
52 units (48 + 4 spare) x 2 pieces x (76 + 3 saw) = **8.2 m → 2 lengths of 6 m**. Mass per clevis 51 g.

## Cut sheet (all sizes on the finished piece)
| Step | Piece A | Piece B |
|---|---|---|
| 1 Saw | 76 long, square ends | 76 long, square ends |
| 2 Trim base leg (width from heel outer face) | 30.0 | 26.32 |
| 3 Trim up-leg (height from heel outer face) | 34.00 | 30.82 |
| 4 Notch up-leg | remove 20 mm at each end, keep middle 36 | same |
| 5 Slot in up-leg | 10.5 wide x 13.7 long (along the leg), centre **23.4** from heel outer face, mid-length | same size, centre **20.22** from heel outer face |
| 6 Holes in base leg | 2x Ø9, on its centre line (15 from heel), 11 from each end | drill **together with A** (clamp B inside A) |
| 7 Finish | deburr all edges | deburr; **chamfer 1.5x45° the free edge of the base leg** so it clears A's root radius |

Slot = drill 2x Ø10.5 at the slot ends (21.8 and 25.0 from the heel on A), then file out the web between.
Make a **drilling jig** from a scrap of angle with the 2 base holes and the slot ends: 104 pieces must be the same.

⚠ The slot is **not symmetric** about the axle line: travel is **-2.0 mm** (toward the tube) to **+1.2 mm** (toward the base).
SM-18 has ±2; the doubled base of AC-18 leaves 0.8 mm less room above the bearings. 1.2 mm is still more than the preload needs.

## Per roller unit
| Item | Qty | Note |
|---|---|---|
| Piece A + piece B | 1 + 1 | from the cut sheet |
| 6200-2RS bearings, HW-12 axle M10x40 + nut | as SM-18 | unchanged |
| Spacer washer M10, **2.32 mm** thick (e.g. 2 + 0.3 shim, or 10.5x20x2.5 ground) | 2 | one between each leg and its bearing (SM-18: 1.5) |
| Hardened washer M10, Ø20 or more | 2 | under the axle head and nut, so the aluminium is not dented |
| Base bolts M8 | 2 | the base is 6.36 thick (SM-18: 4): **M8x25** on the steel plate / **M8x40** on doubled ACP + pad; washer Ø16+ under the head |

## Assembly
1. Put B inside A (B's base flat on A's base, B's leg on the opposite side). Check the outer width is 30 mm and the slots line up.
2. Fit bearings + spacers on the axle, slide into the slots, nut on, **finger tight**.
3. Bolt the base to the carrier (M8, 18 Nm through ACP, 22 Nm on steel).
4. Set the preload as SM-18: slide the axle in the slot until the bearings just touch the tube, then 0.1-0.2 mm more.
5. Tighten the axle nut to **25 Nm** (not the steel value): the aluminium legs are softer. Mark the nut with paint.
6. Re-check preload after 2 h, 10 h and 50 h of running, then monthly.

## Loads (calculations.md §2)
Preload 120 N per unit, worst peak 495-562 N. Bearing stress on the 3.18 mm legs around the M10 axle at 562 N ≈ 9 MPa
(6063-T5 yield ≈ 110-145 MPa). The base clamp and axle friction carry the load, not the slot edges. Strength is fine.
⚠ Not verified: wear / fretting of the axle in the aluminium slot over long running, and slip of the clamped slot under vibration.
Check the paint marks at each preload check. If an axle has moved, change that unit to steel SM-18.

## Files
`step/` pieces A, B and the full roller unit · `png/` pictures · `make_alu_clevis.py`, `check_alu_clevis.py`,
`render_alu_clevis.py`, `make_doc.py` (regenerate) · `AC_check.txt` fit and machine interference · `AC_alu_clevis.pdf` this sheet + pictures.

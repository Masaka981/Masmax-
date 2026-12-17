# DragonDog stage 9: MASMAX lettering, mass budget and servo check, 10 × 4 mm wire passages

Request: raise the word MASMAX on the body, "MAS" on the left abduction station and "MAX" on the right one, on the
front and rear stations. Calculate the total robot weight and check whether the servos can carry it. Widen the wiring
holes to rectangular openings of up to 10 × 4 mm.

No GIVEN dimension or component changed. New values are tagged PROV.

## 1. Raised lettering (MAS left, MAX right, front and rear)

| Item | Value |
|---|---|
| Where | Outer flank of each station HALF (DD-110-12/13 front, DD-110-22/23 rear), not on the end plate |
| Left flank (+y) | Front **MAS** (DD-110-12), rear **MAX** (DD-110-22): the left side view reads **MAS MAX** |
| Right flank (−y) | Rear **MAS** (DD-110-23), front **MAX** (DD-110-13): the right side view reads **MAS MAX** |
| Layout | One row of upright letters per flank, baseline z = 50.0, top z = 56.5, on the upper flank above the shoulder pods, so a side view shows them |
| Position | Front: x 77.9 … 99.7 on the full-width flank (y ≈ ±52.3). Rear: \|x\| 89.6 … 111.4 on the narrowed flank (y ≈ ±47.3). The flank leans inward by about 8° there, as the barrel turns towards the top, so each letter is tilted by the same angle and stands 1 mm proud along its whole height |
| Font | DejaVu Sans Bold (free font, `TXT_FONT` in `legs.py`) |
| Size | Cap height 6.5 mm (**PROV**), 0.6 mm between letters (**PROV**); "MAX" is 21.8 mm long. Stroke about 1.2 mm, which is 3 perimeters at 0.4 mm |
| Relief | 1.0 mm proud of the flank (**PROV**); each glyph is rooted 2 mm into the wall, so no edge floats |
| Code | `legs.station_text(rear)`, fused into `abd_station()` before the pocket / screw / nut cuts, so no hole is filled |
| Renders | `out/renders/lettering_left_MAS_MAX.png`, `lettering_right_MAS_MAX.png`, close-ups `lettering_*_closeup.png` (`lettering_render.py`; the letters are drawn dark there only for visibility) |

**Why this place and size.** The letters must stay clear of the shoulder pods over the whole abduction range
(θ1 −40 … +30):

- **Front.** The flat, vertical flank of the station half runs from x = 77 (the plate seam) to x = 100 (where the flank
  narrows). The front pods start at x = 113. The 21.8 mm word fits between the seam and the narrowing, which is what
  limits the letter size.
- **Rear.** The rear pods reach inboard over the narrowed flank (world |x| 86 … 163). A sweep map of the rear pod
  about the abduction axis shows where the flank stays free:
  - a band at z 12 … 28, \|x\| 89 … 112, at least 7 mm from the pod, but in a side view it is hidden behind the pod;
  - z 30 … 46 comes within 0.6 mm of the pod's inboard beam;
  - z 48 … 58 is free (4 … 9 mm) and sits above the pod, where it can be seen: the letters sit there (z 50 … 56.5).

  All four words use the same height, so the flanks match.

**Reading direction.** Each word reads correctly from outside the robot: on the left flank it reads towards −x, on the
right flank towards +x. The rear station is modelled in the front-left frame and placed with a YZ mirror, so its
letters are built in world orientation and mirrored back into the modelling frame. Without that step the words would
come out reversed.

**Clearance**, in world coordinates. Rear legs are placed by a shift of −264 mm in x, not by a mirror. Sweep:
θ1 −40 … +30, θ2 −30 … 130, θ3 −135 … −20.

| Station | Nearest moving part | Distance |
|---|---|---|
| Front | knee servo (θ1 +30, θ2 130, θ3 −20) | 7.6 mm |
| Rear | pod bracket (θ1 +30) | 5.9 mm |

The full build's joint sweeps and the static check at HOME are in section 4.

*Correction during this stage.* My first layout stacked the letters vertically (M / A / S). I placed the rear column
using the pod position in the leg frame, without the −264 mm shift. In the real robot the rear pod passes beside that
column, and the build's θ1 sweep showed the bracket touching it at +35°. The 5° margin rule would then have cut the
rear abduction limit from +30° to +25°. I replaced the column by the row above, placed from the world-frame sweep map,
and re-ran the build.

*Change on request: each side reads MAS MAX.* At first both words on a side were the same (MAS MAS on the left,
MAX MAX on the right). The user asked that a side view read "MAS MAX". The rear station's words were swapped: from the
left the front station is on the viewer's left, from the right the rear one is, so both side views now read MAS MAX.
"MAS" is shorter than "MAX" and sits in the same footprint, so the clearances below still hold. The full build
re-checks them.

*Second correction (visibility).* The first committed row (z 15.5 … 22) cleared everything, but the rear words were
hidden behind the rear pods in side views, and the PDF renders drew the letters in the body colour, so the words could
not be seen in the PDF. The row moved to the free band above the pods (z 50 … 56.5). The PDF renders now draw the
letters dark (`with_lettering()` in `drawings_pdf.py`; the printed part is one colour), and DD-110-11 carries two
lettering views. The clearances above are for the new row.

**Printing.** The halves print bottom down, so the letters are on a vertical wall. They need no support.

## 2. Wire passages: every lead opening ≥ 10 × 4 mm, rectangular

A 3-pin servo plug (DuPont/JR, about 7.6 × 2.6 mm) must pass every opening that a lead is threaded through. Each
opening was measured. Those smaller than 10 × 4 mm, or round-ended, were changed:

| Opening | Part | Before | Stage 9 | Notes |
|---|---|---|---|---|
| Abduction lead groove under the divider (pocket → central well) | station plate + halves | 5.0 × 3.4 | **10.0 × 4.0** | `ABD_GROOVE_L`, `ABD_GROOVE_Z`. Floor under the groove still 1.6 mm. Clears the plate→half nut slot at y = 41 (groove ends at y = 34) |
| Hip-lead drop notch (boot channel → under the pod) | 4 shoulder pods | 4.65 × 8.2 | **4.65 × 10.2** | `DROP_Y`. The hip lead key is unchanged: it fills the channel above the notch, not the notch |
| Rear-leg harness side ports, tray flanks | tray rear piece | 10 × 6, round-ended (passes 10 × 4 only with its corners cut) | **10 × 6 rectangular** | `HARN_PORT`, `rear_harness_ports()` |
| Shelf cable pass to the PCB (battery / BMS leads) | electronics shelf | 8 × 36 | **10 × 36** | 1.25 mm left to the buck standoffs |
| Yaw-servo cable hole | neck mount | 7 × 8 | **10 × 8** | extended rearward |
| Eye-LED cable hole, left cheek | head half L | ⌀4 | **10 × 4 slot**, z 10.2 … 14.2 | Raised 1.7 mm so it stays outside the ⌀20 horn disc (r > 10 everywhere), 2.45 mm from the horn screw |

Already ≥ 10 × 4 and unchanged:

- station leg-lead port: 18 × 14;
- station → tray port: 18 × 27;
- tray end-wall openings: 30 × 18;
- head cable pass in the neck mount: 22 × 12;
- yoke cable hole: 8 × 10;
- HC-05 cable pass in the shelf: 12 × 8;
- hip boot channel: open to the pod's rear face.

The cable-tie slots (3.2 × 1.6) are for ties, not for leads. They are unchanged.

## 3. Total mass and servo check (`mass_budget.py` → `out/mass_budget.md`, PDF sheet DD-900-03)

### 3.1 Mass

| Group | g |
|---|---|
| Printed parts (slicer weights for `slicer/kobra3max_pla.ini`: 4 perimeters, 35 % infill; × quantity) | 1349 (80 parts) |
| MG996R × 12 | 660 |
| 608ZZ × 16 | 192 |
| Screws (M3, M2), nuts, M6 bolts + nuts, sleeves, pins | ~365 |
| Battery 2S 18650 + BMS | 110 |
| PCB + 2 × XL4015 + HC-05, PCA9685, UBEC | ~124 |
| SG90 × 2, MG90S × 2, horns, feet, wiring, jack, switch, tail cord + core | ~183 |
| **Robot total** | **2983 g = 2.98 kg** |

Bought-part masses are catalogue values (**PROV**: weigh them and re-run `python3 mass_budget.py`). Earlier
estimates were 2.05 kg (doc 02), 2.25 kg (doc 09) and 2.4 kg (build.py). The real robot is heavier. The printed parts
(about 45 %) and the 12 MG996R (24 %) are most of it.

### 3.2 Can the MG996R carry it?

Joint torques come from the foot force through the leg Jacobian, τ = Jᵀ·F (`kinematics.jacobian_leg`). The knee servo
rides on the thigh and drives the shank through a parallelogram, so its torque is the θ3 torque. Stall torque: 0.94 N·m
at 4.8 V, 1.08 N·m at 6 V. Guideline: ≤ 50 % of stall for continuous load, < 100 % for short peaks.

Torque in N·m / % of stall at 4.8 V. Foot force per supporting foot: stand W/4, creep walk W/3, trot (2 feet) W/2 × peak factor 1.5 or 2.

| Case | Pose | Abduction (N m / % stall 4.8 V) | Hip pitch | Knee |
|---|---|---|---|---|
| stand, 4 feet | HOME (0, 40, -80) | 0.63 / 67 % | 0.02 / 3 % | 0.38 / 40 % |
| stand, 4 feet | STAND (-15, 40, -80) | 0.39 / 41 % | 0.02 / 2 % | 0.36 / 39 % |
| stand, 4 feet | LOW-LOAD (-14.7, 32.5, -62.7) | 0.37 / 39 % | 0.00 / 0 % | 0.28 / 30 % |
| creep walk, 3 feet | HOME (0, 40, -80) | 0.84 / 90 % | 0.03 / 3 % | 0.50 / 53 % |
| creep walk, 3 feet | STAND (-15, 40, -80) | 0.51 / 55 % | 0.03 / 3 % | 0.48 / 52 % |
| creep walk, 3 feet | LOW-LOAD (-14.7, 32.5, -62.7) | 0.49 / 52 % | 0.00 / 0 % | 0.38 / 40 % |
| trot, 2 feet x 1.5 | HOME (0, 40, -80) | 1.90 / 202 % | 0.07 / 8 % | 1.13 / 120 % |
| trot, 2 feet x 1.5 | STAND (-15, 40, -80) | 1.16 / 123 % | 0.07 / 7 % | 1.09 / 116 % |
| trot, 2 feet x 1.5 | LOW-LOAD (-14.7, 32.5, -62.7) | 1.10 / 117 % | 0.00 / 0 % | 0.85 / 91 % |
| trot, 2 feet x 2 | HOME (0, 40, -80) | 2.53 / 269 % | 0.09 / 10 % | 1.50 / 160 % |
| trot, 2 feet x 2 | STAND (-15, 40, -80) | 1.54 / 164 % | 0.09 / 10 % | 1.45 / 155 % |
| trot, 2 feet x 2 | LOW-LOAD (-14.7, 32.5, -62.7) | 1.46 / 156 % | 0.00 / 0 % | 1.14 / 121 % |

> **Correction (programming manual, doc 11).** The creep rows above assume W/3 per foot. With one leg up, the two diagonal feet really carry close to W/2 each (`gait.py`). With that load share, creeping in the STAND pose peaks at 75-85 % of stall at 6 V. The new **WALK stance** (feet ±132, ±53, -135) peaks at 48-57 % (55-65 % at 4.8 V). Walk in WALK, not in STAND. See `docs/dragondog/11_KINEMATICS_GAITS_PROGRAMMING.md` and `out/mass_budget.md` section 3b.

**Verdict.** At 2.98 kg the MG996R legs can **stand** (STAND / LOW-LOAD: 36 / 34 % of stall at 6 V) and **walk in a slow creep gait** (3 feet on the ground: 48 / 45 % at 6 V; at 4.8 V 55 / 52 %, just over the 50 % guideline) **if the servos run at 6 V and the robot stands in the STAND or LOW-LOAD pose**. HOME (theta1 = 0, 86 mm abduction lever) is not a standing pose at this mass (59 % standing, 78 % walking). **Trotting is beyond the MG996R**: even a slow trot in the LOW-LOAD pose peaks at 102 % of stall at 6 V (135 % for a brisk trot). The abduction joint is the limit, then the knee. Side forces load the abduction servo through the hip height: walk on flat ground. Margin without changing the design: lighter printing (3 perimeters, 20 % infill saves ~150-200 g), 6 V servo supply. A stronger leg servo in the MG996R envelope (20 kg cm class) would allow a trot; not done, the brief fixes the MG996R.

**New recommended standing pose.** `mass_budget.py` searches for the stance with the least servo load:

- the foot under the hip;
- a ±30 mm stride must stay reachable inside the joint limits;
- the foot track must be at least the body width.

It returns **θ = (-14.7, 32.5, -62.7)**: foot 150 mm below the hip axis and 50 mm outboard of the abduction axis. That is, a taller stance than HOME. The STAND pose (−15, 40, −80) is a close second. HOME (θ1 = 0) puts
the foot 86 mm outboard of the abduction axis and is not a standing pose at this mass. The PDF poses table (DD-900-02)
now lists LOW-LOAD.

Head pitch SG90 (9 % of stall) and tail MG90S (15 %) carry only the head and tail: unchanged and OK.

`build.py` and `shoulder_review.py` now take the robot mass from `mass_budget.robot_mass()` instead of the 2.4 / 2.25 kg
guesses. The 608 loads in `out/shoulder_review.md` were recomputed with it.

## 4. Verification

Full `build.py` run (6.3 h) on the final geometry: **FAIL = 0** (27 PASS). The results are in `out/validation.md`.

- **Static interference, whole robot at HOME.** 221 bodies, 24 153 pairs (letters, enlarged holes and harness
  included): 0 intersections.
- **Joint sweeps.** θ1 −40 … 30, θ2 −30 … 130, θ3 −135 … −20, unchanged from stage 8. The rear θ1 sweep reaches
  35° collision-free again: first contact at 40°, as in stage 8.
- **Servo insertion with the lead boot, front and rear leg; hip lead key; service loops.** PASS. The enlarged drop
  notch and lead groove change nothing in the insertion paths.
- **Shoulder review** (`shoulder_review.py`) at the computed 2.98 kg: all PASS. Coaxial 0.000 mm, no clash over
  θ1 −40 … +30, 0.80 mm running gap, 608 load 120 N (9 % of C0), seat pressure 0.78 MPa.
- **Lettering vs legs** (final row z 50 … 56.5, MAS MAX on each side), separate world-frame sweep: ≥ 7.6 mm (front),
  ≥ 5.9 mm (rear). Full re-build after the move: FAIL = 0, 27 PASS, joint limits unchanged.
- **Print times** (`print_times.py`, Kobra 3 Max profile): every part < 3 h. The longest is the front left station
  half at 2 h 47 m 33 s (was 2 h 43 m 38 s before any lettering; the letters add about 2 … 4 min to a half).
- **Changed print files** (STEP / STL / 3MF re-exported):
  - DD-110-11/12/13 and DD-110-21/22/23 (station plates and halves);
  - DD-210-01…04 (pods: drop notch);
  - DD-120-11 (tray rear: ports);
  - DD-124-01 (shelf);
  - DD-310-01 (neck mount);
  - DD-320-01 (head L).
- **PDF rev K.** New sheet DD-900-03 (mass budget and servo check). DD-110-11 note 5 covers the lettering and groove.
  The poses table on DD-900-02 lists the LOW-LOAD pose.

## 5. Flags

1. Lettering size, gap and relief are **PROV** (6.5 / 0.6 / 1.0 mm), limited by the free flank area
   beside the pods over the full abduction range (section 1).
2. Hole changes are only enlargements or reshaping; no GIVEN dimension changed. The eye-LED slot moved up 1.7 mm.
3. Mass: catalogue masses for bought parts, slicer estimate for printed parts: **weigh and re-run**.
4. **Servo margin is the main risk.** At about 3 kg the MG996R legs can stand and creep-walk at 6 V in the STAND /
   LOW-LOAD pose, but cannot trot. The brief fixes the MG996R, so I did not change it. A 20 kg·cm servo in the same
   envelope would be the next step if a trot is wanted.
5. Backlash: the MG996R gear trains remain the backlash floor (never zero).

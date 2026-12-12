# DragonDog stage 8: shoulder-joint review, close-up video, split parts (every print under 3 h)

**Status:** development model.

**Results:**
- Shoulder review: `cad/dragondog/out/shoulder_review.md`, made by `shoulder_review.py`.
- Full-robot checks: `cad/dragondog/out/validation.md`.

**Video:** `cad/dragondog/out/video/DragonDog_shoulder_joint_closeup.mp4`, made by `shoulder_video.py`. It is 64 s at
1280 × 720.

**Drawing set:** revision J. New sheets:
- **DD-215-01** Shoulder joint review
- **DD-110-11** Station split
- **DD-120-11** Tray piece and cover half

## 1. What was asked and what changed

| Request | Stage 8 |
|---|---|
| Review the shoulder joint and prove it works mechanically; correct how parts are oriented and joined if it is wrong | Reviewed with numbers (section 2). The joint is **correct as designed**. The axis, load path, clearances and loads all pass. No reorientation was needed. The one rule to follow is the assembly order (section 2.4) |
| A special MP4 that shows the joint motion close up, with a transparent view | `DragonDog_shoulder_joint_closeup.mp4` (section 3) |
| Avoid needless cantilevers and floating parts; make parts like the tray and abduction station from several pieces joined with **M3** bolts | Station, tray and cover are now split (section 4). The cover's lip ring turned out to be a **loose ring**: it did not touch the dome. It is now joined to the dome (section 4.4). The rump now prints standing up, which cuts its support by about two thirds |
| **No part over 3 h** of printing (PLA) on the Anycubic Kobra 3 Max | The longest part is now 2 h 44 min (section 5). Before: station 6 h 24, tray 5 h 59, cover 2 h 57 |

## 2. Shoulder (abduction) joint review

### 2.1 Stack, from the body outward

1. MG996R standing in the station. The case is located by the pocket walls and the two ear bars; the output points along +x.
2. 25T horn, then the **coupler** (4 × M2 into the horn) with a **captive M6 nut**.
3. **M6 × 30 bolt**, its head hex-locked in the pod hub.
4. **8 mm steel sleeve** through both 608 inner races, with the **spacer** between the inner races (shoulder 4 − preload 0.1).
5. **608 inner + 608 outer** in the station end wall, against a 4 mm shoulder (back-to-back).
6. Hub (0.8 mm gap to the station), then the pod.

The bolt clamps hub, sleeve, inner races, spacer and coupler into **one rotating stack**.

### 2.2 Checks (`shoulder_review.py`)

| Check | Result |
|---|---|
| Coaxiality: every cylinder of the stack (station seats and shoulder, servo spline, coupler, sleeve, bolt, spacer, 608s, hub bores) on the abduction axis | **0.000 mm offset, 0.000° tilt** in the CAD. Coaxial by construction; the real error is the print tolerance of one piece |
| Which printed piece locates the servo and the bearings, after the station split | Both 608 seats and the servo side walls are in **one** half. The end plate only closes the pocket end. **The split adds no misalignment** |
| θ1 sweep −40 … +30° (2.5° steps, HOME θ2/θ3): every turning part against station, cap, tray, cover, servo, ear bars, joint screws | **0 interference** at all 29 angles |
| Running clearance over the sweep | Hub to station **0.80 mm** (the designed gap), coupler to station 1.17, hip servo to station 3.88, pod lead to station 7.6 mm |
| 608 radial load, trot (2 feet, factor 2, robot 2.25 kg PROV, μ 0.5) | inner 91 N, outer 87 N = **7 % of the 608 static rating** (1370 N) |
| Thrust | 11 N, on the 4 mm station shoulder, both directions |
| PLA seat pressure | **0.59 MPa** (PLA creep limit about 10 MPa) |
| Servo torque | Unchanged from doc 04 section 8: a trot at θ1 = 0 needs **108 % of stall**; at θ1 = −15° it needs **66 %**. Keep **STAND θ1 = −15°** |

### 2.3 Why it works

- **Torque** goes through the spline and horn into the coupler. The coupler is clamped to the stack, and the bolt head is hex-locked in the hub. Clamp friction backs up the hex lock.
- **Radial loads and moments** go hub → sleeve → 2 × 608 → end wall. The bearings are 11 mm apart, and the foot is roughly in line with the pair (x 132 against bearing centres 134 and 145), so tilting moments stay small.
- **The servo spline carries torque only.** The bearing pair fixes the axis. The servo is aligned to that axis, so it does not have to support the leg.
- **Backlash:** the bearings remove radial and tilt play. The gear backlash of the MG996R remains; **it is never zero**.

### 2.4 Residual risks and the rules that handle them

| Risk | Rule |
|---|---|
| Over-constraint: the servo and the bearing pair both locate the coupler (pocket clearance 0.2 mm against about 0.1–0.15 mm print error) | **Assembly order:** fit the servo loosely, fit the stack, tighten the M6, and only then tighten the 4 ear screws. The servo then centres itself on the bearing axis |
| The PLA spacer creeps under bolt preload | Tighten the M6 **gently**: snug plus about 1/8 turn (about 1 N·m). A steel or brass spacer of the same size is a drop-in option |
| Abduction servo near stall in a trot at θ1 = 0 | Walk and trot at θ1 ≈ −15° (doc 04). Running the servos at 6 V adds margin |

## 3. Close-up video

`out/video/DragonDog_shoulder_joint_closeup.mp4` uses the same CAD and the same posing code as the assembly:

| Time | Content |
|---|---|
| 0–6 s | Front-left shoulder, solid, at the HOME pose |
| 6–10 s | Station, cap and pod fade to glass; the red dashed line is the abduction axis |
| 10–22 s | Exploded along the axis, each part labelled: servo, M6 nut, coupler, 608, spacer, 608, sleeve, pod, bolt |
| 22–26 s | Re-assembled |
| 26–44 s | θ1 sweep −40 → +30 → −15°: pod, hub, sleeve, inner races and coupler turn; station, servo case and outer races stay |
| 44–56 s | Section at hip height, showing the stack inside the end wall, while the joint moves |
| 56–64 s | Verdict |

Stills are on sheet DD-215-01.

## 4. Split parts (M3 screws + nuts)

The rule for every cut: a split never separates two features that set one axis.

### 4.1 Abduction stations (front DD-110-01, rear DD-110-02): 3 pieces each

| Piece | Front | Rear | Print |
|---|---|---|---|
| End plate, x < 77 (tray screws, rear cap screws) | DD-110-11 | DD-110-21 | Lying on its tray face, 1 h 20 |
| Left half, x > 77, y > 0 (servo pocket, ear-bar slots, **both 608 seats**) | DD-110-12 | DD-110-22 | Bottom down, 2 h 44 / 2 h 41 |
| Right half, y < 0 | DD-110-13 | DD-110-23 | Bottom down, 2 h 43 / 2 h 41 |

**Joints:**
- **Plate to each half:** 3 × M3 × 12 along x, at (|y|, z) = (47.5, 46), (47.5, 22) and (41, 5). The heads sit in Ø6.2 counterbores in the tray-side face. The nuts go in slots that open into the servo well or up into the well floor. Fit the nuts **before** the servo; the servo then covers the slots.
- **Half to half:** 1 × M3 × 10 along y through a new boss on the inside of the end wall (x 129–135, z 22–32), clear of the head lead, the lead port, the tail liners and the tail-mount screws. The nut slides in from the boss's inner face.
- The 4 cap screws also tie the halves.

### 4.2 Belly tray (DD-120-01): 3 pieces

| Piece | Part number | Print |
|---|---|---|
| Rear, x < −30 | DD-120-11 | 2 h 27 |
| Middle (PCB ledges) | DD-120-12 | 2 h 30 |
| Front, x > 30 (charging port) | DD-120-13 | 2 h 22 |

Each seam has 4 M3 × 12 joints along x:
- **2 low bosses** beside the PCB (|y| 39.5, z 12.5). Nut slot open upward.
- **2 flank bosses** under the shelf rails (|y| 46.5, z 20). Nut slot open inward, because the rail sits above.

The heads sit in 4 mm counterbores in the middle piece's bosses.

### 4.3 Top cover (DD-121-01): 2 halves

| Piece | Part number | Print |
|---|---|---|
| Rear half, x < 0 | DD-121-11 | Standing on the seam face, 1 h 25 |
| Front half, x > 0 | DD-121-12 | Standing on the seam face, 1 h 15 |

The halves join with 2 × M3 × 12 along x through bosses under the dome (|y| 22). The nut slot opens downward. The dorsal-ridge tab at x = 0 also bridges the seam.

Printing on the seam face removes the dome support: the one-piece cover spent 57 % of its 2 h 57 on support.

### 4.4 Floating and cantilever fixes found on the way

- **Cover lip:** the lip ring sat 0.3 mm inside the dome shell and did not touch it, so the print file held a loose ring. A 2 mm band now joins the lip to the dome.
- **Rump fairing:** it now prints standing on its closed tail end (19 g filament instead of 28 g; 41 min instead of 1 h 06).
- **Tail drums and spade segment:** 1–2 g of support each, inside the cord grooves or under the fin. I have left them as they are; this is not a floating feature.

### 4.5 Hardware

DD-B16 grows from 96 to **120** M3 socket screws, and DD-B17 from 96 to **120** M3 nuts. The extra 24 are 22 × M3 × 12 and 2 × M3 × 10:
- stations: 2 × (6 × M3 × 12 + 1 × M3 × 10);
- tray: 8 × M3 × 12;
- cover: 2 × M3 × 12.

The joint screws are in the assembly model and were included in the static interference check.

## 5. Print times (PrusaSlicer, Kobra 3 Max profile)

The profile is an assumption for the Kobra 3 Max at normal speed:
- 0.4 mm nozzle, 0.2 mm layers;
- 4 perimeters, 35 % gyroid infill;
- supports where needed;
- perimeters 200 mm/s, infill 250 mm/s, max volumetric flow 20 mm³/s.

Real times depend on your slicer and settings. Slower settings will lengthen every part; the longest piece has about 15 min of margin.

All **53 release STL files** were sliced (`python3 print_times.py` → `out/print_times.md`): **0 parts over 3 h**.
Re-run it with your own profile (`--ini`) to confirm on your printer.

| Part | Before | Stage 8 |
|---|---|---|
| Station front / rear | 6 h 24 / 6 h 18 (one piece) | plate 1 h 20 + halves 2 h 44 / 2 h 43 (front), 2 h 41 / 2 h 41 (rear) |
| Tray | 5 h 59 | 2 h 27 / 2 h 30 / 2 h 22 |
| Top cover | 2 h 57 (57 % support) | 1 h 25 / 1 h 15 |
| Rump fairing | 1 h 06 | 41 min |
| Every other part | ≤ 2 h 27 (the coupon is 2 h 27) | unchanged |

## 6. Full build (`build.py`)

- **27 PASS, 0 FAIL** (`out/validation.md`).
- Static interference: 221 bodies, 24 153 pairs (the new M3 joint screws included), **0 intersections**.
- Joint limits are unchanged: θ1 −40..+30, θ2 −30..130, θ3 −135..−20.
- The head and tail ranges are unchanged.
- **Tail-cord check, now worded precisely:**
  - the pulling cords, and every cord against the body parts, are clear;
  - the slack cord on the outside of a full curl, drawn as straight chords, clips the segment hole edges at the joint gaps (12 cases, at most 0.054 mm³);
  - these slack-cord cases are listed as **INFO (model limit)**. They were already reported in doc 08 section 8.1.
- **SVG line views:** the hidden-line solver failed numerically on the exact side view of the whole robot. `build.py` now retries with the view turned by about 0.05°.

## 7. Flags

- **New part numbers:**
  - DD-110-11/12/13 and DD-110-21/22/23 (station pieces);
  - DD-120-11/12/13 (tray pieces);
  - DD-121-11/12 (cover halves).

  DD-110-01/-02, DD-120-01 and DD-121-01 now name the assemblies.
- **Dimension changes:**
  - one new boss inside each station end wall;
  - bosses added to the tray and cover;
  - the cover lip band.

  No GIVEN dimension or component was changed.
- The printer profile is my assumption (section 5).
- θ1 = −15° stance recommendation: unchanged.

## 8. Stage 8.1: nut and bolt-head pockets that could not be reached (fixed)

Two hex pockets were closed: the only way in was through the 7 mm horn-screw recess, which is smaller than the nut or
bolt head. The part could only have been printed by pausing the print to drop the nut in.

| Part | Pocket | Fix |
|---|---|---|
| Abduction coupler **DD-211-01** | M6 nut (10 AF) | the hex now runs out to the **horn face** |
| Thighs **DD-220-01 / -02** (hip hub) | M6 × 25 bolt head (10 AF) | the hex now runs out to the **horn face** |

**Why one part and not two:** tightening the bolt pulls the nut (or head) away from the horn, onto the solid floor
of the pocket. The open side carries no load, and the horn covers it once it is fitted. The torque path stays in
one piece, with no extra joint.

**The horn-screw recess** is now inside the hex, so the horn's centre screw still clears.

**Wall left:**
- The wall between the hex and the 4 M2 horn-screw holes is about 1.1 mm. The nut zone of the old design had the same wall.
- The hex is only 2.9 mm deeper, in the clamped horn-face zone.

**Check (CAD):** I slid the nut and the bolt head straight out of their pockets past the horn face.
- **Old design:** both were blocked (139 mm³ of material in the way).
- **Now:** both slide out clear (0 mm³).

Both parts are still single valid solids.

**Print:**
- Coupler: horn face down, as before. The pocket opens onto the bed; its roof is a short 10 mm bridge. 12 min.
- Thighs: as before, 55 min.

**Assembly:**
- **Coupler:** drop the M6 nut into the coupler from the horn face, then screw the coupler onto the horn (4 × M2). Next, fit the stack, the M6 × 30 from the hub side, and tighten.
- **Thigh:** put the M6 × 25 through the thigh from the horn face *before* the hip servo horn is screwed on.

**Other nut pockets:** every other nut pocket and slot in the printed parts opens to a face (checked).

**Leg parts that have no STL are bought parts:**
- servo horns (the 25T disc horns that come with each MG996R, DD-B05; an aluminium 25T disc horn is a better choice for the hip and knee);
- 608 bearings;
- steel sleeves;
- brass bushes;
- M3/M6 screws, nuts and washers;
- rubber feet.

The BOM lists them under DD-B01 to DD-B31.

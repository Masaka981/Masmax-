# DragonDog: Phases 1–3 Design Review

**Status:** Phases 1–3 are done. **Owner decisions:** Q1 = **Option A**, Q2 = **75 mm is the thigh (hip axis → knee pivot)**, Q3 = **280 mm is the body only**. Phase 4: stage 1 (hip joints + body) was superseded by **stage 2, the 3-DOF legs** (brief §13); see `02_3DOF_LEG_DESIGN.md`. The remaining questions and measurements are still open.
**Basis:** 17 photographs of the existing robot, the bearing photographs, the parameter table in the brief, and the firmware in this repository (`firmware/BooleanRobotDog`).

Legend used throughout:
- **[GIVEN]**: supplied in the brief. Fixed.
- **[OBS]**: observed in the photographs. Not measured.
- **[STD]**: manufacturer or catalogue nominal. Still needs checking on the real part.
- **[PROV]**: provisional value chosen by me. It must be confirmed or replaced before CAD.

---

## PHASE 1: ANALYSIS OF THE EXISTING ROBOT

### 1.1 Architecture as built [OBS]

| Item | What the photos show |
|---|---|
| Configuration | Quadruped, **2 DOF per leg** (hip pitch + knee pitch), 8 × MG996R. Matches the firmware: joint order FL/FR/BL/BR × hip/knee, 2-link planar IK (`solveIK`). No hip ab/adduction. |
| Body | A single flat PLA plate with a "dog-bone" waist (narrow in the middle). There is a servo station at each end with a round lightening/cable hole between the two servos. |
| Hip servos | 4 × MG996R lie flat on the plate in pairs (front and rear). Each is held by one printed **strap clamp** with 2 screws. The output shafts point **outward, sideways**, so the hip axis is lateral, collinear left/right. |
| Hip joint | The leg bracket (marked "FL", etc.) is screwed to a **plastic cross-horn** on the hip servo spline. **The spline is the only support.** There is no bearing and no second support. |
| Knee drive | The knee MG996R is mounted on the moving leg bracket, near the hip. Its horn drives the shin through a **parallel-link (4-bar) linkage**: a thigh plus a parallel coupler, pivots on M3 screws in printed holes, and an aluminium-coloured flat link visible in photos 6, 7 and 12. |
| Feet | Printed shin with a rubber cap foot. |
| Electronics | A home-etched PCB (yellow) is mounted **off the side** of the body, beyond the body outline (photos 3, 4, 9). An Arduino-type board and HC-05 sit on the PCB. The buck converters are **taped/glued on top** of the body. Photo 15 shows **three** XL4015-type buck modules, but the brief says **two**. Please clarify. |
| Extra | The firmware includes a **water nozzle servo (pin 10) and pump relay (pin 12)**: this was a firefighting robot. |

### 1.2 Mechanical weaknesses found

| # | Weakness | Evidence | Consequence |
|---|---|---|---|
| W1 | **Hip leg cantilevered on the servo spline and plastic horn only** | Photos 1, 8, 13 | Radial and tilt wobble, horn-screw loosening, spline wear. This is the main source of the "unwanted movement" you describe. |
| W2 | **Servo held by a single strap clamp** with no locating pocket | Photos 1, 3, 8 | The servo can shift or rotate under load. The left/right hip axes are not held collinear, so concentricity depends on how tight the clamp is. |
| W3 | **Flat single-plate body with a narrow waist** | Photos 3, 4, 9 | Low torsional stiffness. Diagonal trot loads twist the body. A **crack** is visible near the front edge (photo 1). |
| W4 | **Stress concentration in the shin bend** | Photos 5, 12: cracked and chipped at the elbow | Sharp internal corner plus layers oriented across the load path. |
| W5 | **Plain M3 screw pivots in printed holes** (knee linkage) | Photos 6, 7, 13 | The holes ovalise, so slop accumulates in the knee linkage. |
| W6 | **Electronics outside the body and taped** | Photos 3, 4, 15 | Exposed to the legs and impacts. Wires cross moving joints. Hot-glue and tape repairs are visible. |
| W7 | **Unrouted servo cables** | All photos | Wires loop across hip and knee swing paths and can snag. |
| W8 | **Power margin** | 8 × MG996R (stall ≈ 2.5 A each) on 2 × XL4015 (5 A max each, less in practice without a heatsink) | Brown-outs under simultaneous high-load moves. This is electrical, but it affects heat and the mounting/ventilation design. |

### 1.3 Things the bearing will NOT fix (stated honestly)

- **MG996R gear-train backlash** is roughly 0.5–1° at the output. At a 75 mm link that is **about 0.7–1.3 mm at the link end**. Bearings remove radial and tilt play. They do not remove rotational backlash inside the servo, and **zero backlash is not achievable with MG996R servos**.
- Play in the knee linkage pivots (W5) is separate from the hip joint, and is addressed in §2.3.

---

## PHASE 2: PROPOSED MECHANICAL ARCHITECTURE

The current concept is kept: 2-DOF legs, lateral hip axes, body-mounted hip servos, a knee servo on the leg with a parallel-link knee. The joints, body and packaging are rebuilt around it.

### 2.1 Main body: a modular "box-spine" (280 × 105 mm) [GIVEN]

```
 TOP VIEW (provisional layout, not to scale)
 ┌──────────────────────────────────────────── 280 ───────────────────────────────────────────┐
 │ FRONT HIP STATION │            ELECTRONICS BAY (≈140 × 99 inner)            │ REAR HIP STATION │
 │ [FL servo][FR svo]│  PCB 105 (along length) × 70 (across)  │ bucks / HC-05 │ [BL svo][BR svo] │
 │  bearing cartridges│         on standoffs, lower deck         │  upper deck   │ bearing cartridges│
 └───────────────────┴──────────────────────────────────────────────────────────┴──────────────────┘
   ↑ neck mount (head)                                                           tail mount ↑
```

Modules, all bolted with M3 screws into heat-set inserts or captive nuts, with no glue:
1. **Front hip station** (1 print): a closed box section with two servo pockets and two bearing-cartridge seats. It is **one part on purpose**, so the left and right servo pockets and both bearing bores share one datum. This gives concentricity and collinearity.
2. **Rear hip station** (1 print): the same as the front, mirrored.
3. **Spine tray** (1 print, or 2 if the printer bed is under 220 mm): a U-channel floor plus side walls, with ribs. It joins the stations and carries the electronics.
4. **Top cover**: removable, held by 4 screws. Dragon dorsal-ridge styling with **ventilation slots** over the buck converters.
5. **Neck mount** (front bulkhead) and **tail mount** (rear bulkhead): bolt-on.

Each hip station is a closed box rather than a plate, which fixes W3. The closed section is many times stiffer in torsion than the present flat plate for similar mass.

**Width conflict, flagged:** the PCB is **105 × 70** and the body is **105 wide**. The PCB **cannot lie across the body** (no room for walls). It is laid **lengthwise**: 70 mm across a ≈99 mm inner width, 105 mm along the length. Please confirm that is acceptable.

### 2.2 Shoulder/hip joint: the critical joint

#### Bearing identification [OBS + STD]
The marking reads **"608Z", "SW", "CHINA"**. This is a **608 deep-groove ball bearing**:

| Parameter | Value |
|---|---|
| Bore d | **8 mm** [STD] |
| Outside diameter D | **22 mm** [STD] |
| Width B | **7 mm** [STD] |
| Shields | "608Z" = **one** metal shield. 608ZZ = two shields. Your photo shows a shield on the visible face. |
| Dynamic load rating C | ≈ 3.3–3.45 kN [STD] |
| Static load rating C₀ | ≈ 1.37 kN [STD] |
| Mass | ≈ 12 g |

**Suitability: yes.** The estimated peak joint load is about 20–50 N (§2.6), roughly **1/30 of C₀**, so the bearing is very lightly loaded. It is larger and heavier than the load needs, but its 8 mm bore suits a **steel M8 bolt shank as the shaft**, which is far stiffer than a printed pin. **No change of bearing is proposed.**

**Condition: the bearing in your photo shows rust/corrosion** on the shield and races. Use **new 608ZZ (or 608-2RS)** bearings in the final build. A rusty bearing adds friction and roughness, which shows up as servo jitter.

#### Recommended concept: "two-bearing cartridge, torque-only servo coupling"

```
 SECTION THROUGH ONE HIP AXIS (lateral axis →, provisional)

  BODY (inside)                                   │ body side wall │          OUTSIDE
                                                  │                │
  ┌──────────────┐  horn  ┌────────┐   ┌─608─┐ spacer ┌─608─┐   ┌──────────────┐
  │  MG996R      ├─spline─┤COUPLER ├───┤  ●  ├════════┤  ●  ├───┤ LEG HUB      │
  │  (fixed in   │  +horn │(captive│ M8 shank (steel) through both inner races   │(captive M8   │
  │   pocket)    │  screw │ M8 nut)│   └─────┘        └─────┘   │ hex head)    │──► leg / thigh
  └──────────────┘        └────────┘   bearing cartridge (outer races seated     └──────────────┘
                                        on a central shoulder in the housing)
```

How it works:
1. **Shaft:** an **M8 hex-head bolt, partially threaded** (plain shank ≥ the bearing stack). The bolt head sits in a **13 mm A/F hex pocket in the leg hub**, so the head itself is the torque key into the leg.
2. **Two 608 bearings** sit in a **cartridge bore in the hip station wall**, spaced by a central shoulder (≈ 6–10 mm [PROV]). The bearing span resists tilt, so the leg can no longer wobble on the spline (fixes W1).
3. **Inner-race spacer tube** between the bearings, printed or a steel/brass tube with 8.2 mm ID. The **M8 nyloc nut**, captive in the coupler, clamps hub, inner race, spacer, inner race and coupler into one rigid rotating stack, so **axial play is removed**. The spacer is made **0.1 mm shorter** than the outer-race shoulder (parametric), which applies a light axial preload through the bearings' internal clearance.
4. **Coupler:** a printed flange bolted to the servo horn through the horn's own holes (2–4 × M2/M2.5 [PROV, depends on your horn]). Its job is **torque only**. Radial and moment loads go from the leg hub through the M8 shank and the 608 pair into the hip station, not into the servo spline.
5. **Bearing retention:** the outer races butt against the housing's central shoulder from the inside and the outside. A **bolt-on retaining ring** (printed, 3 × M3) on the outer face stops them migrating.
6. **Concentricity:** the servo pocket and the bearing bore are in the **same printed part** and printed in the **same orientation** (bore axis vertical on the bed, so the bore is a true circle and not a layer-stepped one). The servo is located by its case and mounting flanges in a **close-fit pocket**, not a strap. The spline axis position comes from the measured servo geometry (§3).
7. **Over-constraint (honest note):** the shaft is now located by two bearings **and** by the servo spline, so a small residual misalignment is unavoidable with FDM. The plastic or aluminium horn's slight radial compliance absorbs this. Keep the **coupler-to-horn joint rigid in rotation but not radially stiff**, and **do not** add a third bearing. This is the standard compromise. I will check it in Phase 5 with a misalignment budget (target ≤ 0.2 mm).

#### Packaging consequence: decision needed
The width stack per side (provisional, using standard MG996R figures, to be confirmed):

| Element (lateral, per side) | mm |
|---|---|
| Half of centre gap between the L and R servo backs | 1 |
| MG996R height incl. spline [STD 42.9, to measure] | 42.9 |
| Horn + coupler | ≈ 8 |
| Two-bearing cartridge (7 + shoulder 6 + 7) + retaining ring | ≈ 23 |
| **Total from centreline** | **≈ 75** |
| Half of the given body width | 52.5 |

So with collinear left/right hips, the bearing cartridge **protrudes ≈ 22 mm beyond the 105 mm body face on each side** as a "shoulder boss", and the leg moves out by about that much. Options:

| Option | Shoulder | Effect | My view |
|---|---|---|---|
| **A (recommended)** | Two 608 per hip (8 total), shoulder boss outside the 105 envelope | Best stiffness. Track ≈ 44 mm wider. Body proper stays 105. | Best mechanically. Firmware `bodyWid` is updated. |
| B | One 608 per hip (4 total), the second support is the servo's own output bushing | Boss ≈ 12 mm. Narrower. | Much better than today, but the spline still carries part of the moment. |
| C | Two 608 per hip with **left/right hip servos staggered fore-aft** (≈ 22 mm) so they overlap inside the 105 width | No protrusion. | The left and right hip axes are no longer collinear, which complicates the gait geometry. Not recommended. |

**I will not choose between A and B silently. Please confirm.** (§3, Q1)

### 2.3 Legs and knee (MG996R)

- **Leg hub/thigh root:** a thick boss around the M8 hex pocket, ribbed out to the thigh. **Fillets ≥ 3 mm** at every internal corner (fixes W4).
- **Knee servo mount:** a **close-fit pocket with flange seats** on the thigh, 4 × M3 through the servo ears into heat-set inserts. No strap.
- **Knee and linkage pivots:** replace screw-in-PLA pivots with **M3 shoulder screws or M3 bolts through brass tube bushings (4 mm OD / 3.1 mm ID)** pressed into the printed links, with washers and nyloc nuts set to "no play, no bind". A **3×8×4 (MR83) or 623 bearing** is an option at the main knee pivot if you want it. Optional: it would be a new part.
- **Shin:** printed **on its side**, so the layers run along the shin and its bend is not a layer line. The bend is radiused. The rubber foot cap is kept.
- **Linkage geometry:** the 75 mm hip link is kept [GIVEN]. The rest of the 4-bar (horn radius, crank radius, coupler length, shin length) will be **reproduced from your measurements**, not invented (§3).
- **Left/right:** each leg is printed as a mirrored pair (L/R parts). The front and rear legs are identical unless your measurements show otherwise.
- **Horn retention:** horn screw plus thread-locker. Strongly recommended: **25T aluminium servo horns** in place of plastic (new part, low cost) for the hip and knee servos. They remove the horn's own torsional flex, which is a large share of the "felt" backlash.

### 2.4 Dragon head: 2 DOF (2 × SG90)

```
  SIDE VIEW (provisional)
            horns ╱╲
   ┌─────── head shell (hollow, ~1.2 mm walls) ───────┐
   │ eye  snout ►                                      │
   └──────────────┬─────────── PITCH axis (lateral) ──┘   ← SG90 #2 on the yaw yoke, driving one cheek;
                  │  yaw yoke (U-frame)                      opposite cheek on an M3 shoulder-screw pivot
                  │  ↕ YAW axis (vertical)                    (dual support)
           ┌──────┴──────┐
           │ SG90 #1 in   │  ← neck mount bolted to the front bulkhead
           │ neck mount   │
           └──────────────┘
```

- **Yaw (SG90 #1):** fixed in the neck mount, output vertical. Drives a **U-yoke** whose lower arm runs on a **printed thrust ring plus an M3 pivot** coaxial underneath, so the SG90 spline is not the only vertical support. Range **±45°** [PROV].
- **Pitch (SG90 #2):** mounted in the yoke, output lateral. Drives the head on one side, with an **M3 shoulder-screw pivot** on the opposite side, coaxial. Range **−30° / +25°** [PROV].
- **Head:** a hollow two-part shell (left/right halves, joined with M2 screws) with snout, brow ridges, eye sockets (optional printed eyes or LED holes; LEDs would be new parts), and swept-back horns as separate printed parts.
- **Mass budget:** head shell plus horns **≤ 60 g**, with its CG **≤ 35 mm** from the pitch axis. Holding torque ≈ 0.06 kg × 9.81 × 0.035 ≈ **0.02 N·m**, about 12% of SG90 stall (≈ 0.17 N·m at 4.8 V). That is OK.
- **Firefighting nozzle (question):** your firmware drives a nozzle servo and a water pump. The nozzle **could exit through the dragon's mouth** ("water-breathing dragon"). I have **not** assumed this. See Q9.

### 2.5 Tail: passive articulated (default)

- **6–8 tapered segments** plus a spade-shaped dragon tip, with dorsal spikes for styling.
- Joints: **interlocking knuckle hinges**. Alternate segments use yaw and pitch axes so it bends in both directions. Pins are **M3 bolts + nyloc** or **1.75 mm filament pins**. Each joint has printed **±15° stops**, so the tail can't fold into the legs.
- **Centring:** an **elastic cord** (≈ 2 mm hat elastic; new, low-cost) runs through a central channel, tensioned at the base, so the tail returns to straight and sways with the gait.
- **How it moves:** passively, from body motion and gravity. It needs **no new actuator or electronics.** Mass budget **≤ 50 g**.
- **Active option (not default, needs approval):** 1 × extra SG90 at the tail base driving the first segment's yaw joint, or two antagonistic tendons (braided fishing line) for a whole-tail curl. It needs one more PWM pin (A2–A5 are free in your firmware) and about 0.3–0.7 A peak from the 5–6 V rail. **Not included unless you request it.**

### 2.6 Load estimate used for sizing [PROV, to be refined with your weighed mass]

| Item | Estimate |
|---|---|
| Robot mass (8 × MG996R ≈ 440 g, prints ≈ 500 g, electronics ≈ 150 g, 8 × 608 ≈ 96 g, head ≈ 80 g, tail ≈ 50 g) | **≈ 1.3–1.5 kg** |
| Static load per foot, trot (2 feet) | ≈ 7.4 N |
| Dynamic peak per foot (×3) | ≈ 22 N |
| Hip bearing radial load (lever ratio included) | **≈ 20–50 N**, far below 608 C₀ = 1370 N |
| Knee holding torque (≈ 40 mm foot offset, 2 feet on ground) | ≈ 0.3 N·m, about 30% of MG996R stall at 6 V |

The **head plus tail add ≈ 130 g and move the CG**. Phase 5 will check the CG against the support polygon, and the head and tail masses are capped as above.

### 2.7 Electronics packaging (provisional)

- **Lower deck:** PCB (105 along × 70 across) on **4 × M3 standoffs**, 6 mm clearance under the board for solder joints. Hole positions come from your measurements, using slotted provisional mounts until then.
- **Upper deck (removable):** 2 × buck converters on standoffs **under the vented top cover**, with the adjustment potentiometers reachable through an access hole. HC-05 in a **clip-in cradle** near the top cover, with its LED visible through a small window and its antenna end clear of the servo cables.
- **Cable routing:** a 10 × 8 mm channel down each side wall. Each hip station has a **grommeted exit slot positioned on the hip axis**, so the knee servo lead leaves the body where the leg's relative motion is smallest. Each leg gets a strain-relief clip.
- **Guarding:** no electronics within the swept volume of any hip or leg. Phase 5 checks this with a clearance envelope.

---

## PHASE 3: DIMENSIONAL VERIFICATION. MEASUREMENTS I NEED

Please measure with calipers where possible. Anything not supplied stays **[PROV]** and is clearly marked in the CAD.

### 3.1 Decisions (answer these first)

| Q | Question | Default if you don't answer |
|---|---|---|
| **Q1** | Hip bearing layout: **A** (2 × 608 per hip, shoulder boss outside 105) or **B** (1 × 608 per hip)? | A |
| **Q2** | What exactly is the **75 mm "hip link"**? (a) the thigh, hip axis → knee pivot, (b) the parallel coupler link, or (c) another part? | none, this must be answered |
| **Q3** | Is **280 mm** the body alone (head and tail added to it), or the overall length including head and tail? | body alone |
| **Q4** | The photos show **three** buck converters. The brief says **two**. Which is correct, and what does each one power (servos / logic / other)? | two |
| **Q5** | Are the bucks **XL4015 modules (≈ 51 × 26 mm)**? ("4015" suggests so.) | XL4015 |
| **Q6** | Is the Arduino a separate board plugged into the PCB? Which one (Uno / Nano / Mega)? Its height sets the deck clearance. | Nano on PCB |
| **Q7** | Is lengthwise PCB placement (§2.1) acceptable? | yes |
| **Q8** | Is the passive tail acceptable, or do you want the active-tail option (+1 SG90)? | passive |
| **Q9** | Keep the firefighting **nozzle + pump**? If yes, should the nozzle go through the dragon's mouth? I also need the pump's dimensions and the tank location. | removed from the mechanical design (firmware unaffected) |
| **Q10** | Which **printer bed size** do you have? This sets the part split. | 220 × 220 mm |
| **Q11** | Your **CAD software**? I will deliver parametric **CadQuery (Python)** source plus **STEP** (opens in Fusion 360, SolidWorks, FreeCAD, Onshape) plus **STL**. I cannot produce native Fusion/SolidWorks files. | CadQuery + STEP |

### 3.2 Measurements

**MG996R (measure one of yours; clones vary)**
| # | Dimension | Catalogue nominal [STD] |
|---|---|---|
| M1 | Case length × width (without ears) | 40.7 × 19.7 |
| M2 | Height: case bottom → top of case | ≈ 37 |
| M3 | Height: case bottom → top of output spline | 42.9 |
| M4 | Ear (flange) total length, ear thickness, and height of the ear underside from the case bottom | 54.5 / 2.5 / ≈ 27 |
| M5 | Mounting hole spacing (both directions) and hole diameter | 49.5 × 10 / ⌀4.5 |
| M6 | **Spline centre distance from the nearest case end** | ≈ 10 |
| M7 | Spline tooth count / OD (25T?) | 25T, ⌀5.9 |
| M8 | Your horn: type, hole radii, hole size, hub height | none |
| M9 | Cable exit position and side | none |

**Bearing:** confirm **d / D / B = 8 / 22 / 7** with calipers (M10).

**SG90:** case L × W × H, ear length and hole spacing, spline offset, horn type (M11). Nominal 22.5 × 11.8 × 22.7, ears 32.2.

**Existing leg (needed to reproduce the knee 4-bar)**
| # | Dimension |
|---|---|
| M12 | Hip axis → knee pivot (thigh length) |
| M13 | Knee pivot → foot contact (shin length) |
| M14 | Knee servo axis position relative to the hip axis (x, y) |
| M15 | Knee servo horn radius used by the linkage |
| M16 | Coupler (pushrod) length between pin centres |
| M17 | Shin crank radius (knee pivot → coupler pin) |
| M18 | Pivot pin diameter currently used (M3?) |
| M19 | Current standing height (body underside → floor) and stride range you use |
| M20 | Current lateral distance between left/right foot centres |

**Body/existing hip positions**
| # | Dimension |
|---|---|
| M21 | Front hip axis → rear hip axis distance (firmware `bodyLen`) |
| M22 | Hip axis height above the body plate underside |
| M23 | Body plate thickness |

**Electronics**
| # | Dimension |
|---|---|
| M24 | PCB thickness, mounting-hole positions and diameter (or "none"), tallest component height on top, max solder-joint height underneath |
| M25 | Connector locations on the PCB edge (servo headers, power input, switch) |
| M26 | Buck converter L × W × H, hole positions (XL4015 nominal ≈ 51 × 26 × 14, 4 × ⌀3 holes) |
| M27 | HC-05 module L × W × H incl. header pins, and pin direction (straight/right-angle) |
| M28 | Battery: type, dimensions, mass, and where it lives now (I couldn't see one in the photos) |
| M29 | Power switch / charging connector type and size |

**Mass**
| # | Item |
|---|---|
| M30 | Current total robot mass (kitchen scale) |

**Fasteners you have on hand:** M2 / M2.5 / M3 / M8 lengths, heat-set inserts (yes/no), nyloc nuts (yes/no) (M31). This lets me design for hardware you can actually get.

---

## WHAT HAPPENS NEXT

1. You answer **Q1–Q11** and send **M1–M31**. Photos of a caliper on the part are fine.
2. **Phase 4:** parametric CadQuery model, all dimensions in one `params.py` with each value tagged GIVEN, MEASURED or PROV.
3. **Before any full print:** I will supply a **tolerance coupon** (608 bore at 22.00 / 22.10 / 22.20 / 22.30 mm, an MG996R pocket slice, an M8 hex pocket, and a heat-set insert hole). You print it on your printer and tell me which fits. Press fits in PLA depend on the printer, so this fixes the real numbers before 300 g of plastic is committed.
4. **Phase 5:** interference and sweep checks (hip ±60°, knee full range, head yaw/pitch, tail stops), the concentricity budget, the CG check, and printability.
5. **Phase 6:** STL, STEP, CadQuery source, drawings (PDF/SVG), report and BOM.

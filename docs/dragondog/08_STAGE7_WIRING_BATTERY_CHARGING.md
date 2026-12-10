# DragonDog stage 7: wiring plan from every servo to the battery, charging port, boot-safe servo mounts

**Status:** development model. Result of the full build: `cad/dragondog/out/validation.md`, section 6b (summary in
section 7 below).

**Drawing set:** `cad/dragondog/out/DragonDog_CAD_Documentation.pdf`, revision H. New sheet:
- **DD-170-01** Wiring: servo leads, battery, charging port.

**Code:** `cad/dragondog/wiring.py` (routes, service loops, length budget, battery / jack models) plus the lead
provisions in `legs.py`, `parts.py` and `tail.py`.

## 1. What was asked and what changed

| Request | Stage 7 |
|---|---|
| Plan the **wire path from every servo** to where the battery sits | All 16 servo leads are routed and modelled, from the boot to the PCB header zone next to the battery. The routes use tie lugs, floor grooves, ports and **service loops** sized for every joint range. See sections 3 and 4 |
| The **point where the wire leaves a servo** must not stop the servo going into its mount | The MG996R lead boot is now part of the servo model. Each of the 5 servo mounts was checked by sliding the servo in **with its boot**, and each mount got the relief it needs. The hip-pitch mount needed a new part, the **hip lead key**. See section 2 |
| **8 mm hole** for the battery charging port | Ø8 hole in the left flank of the tray, with flat spot faces inside and outside (2.4 mm panel), for a DC-022B 5.5 × 2.1 jack. It sits next to the battery bay. See section 5 |
| "Make them very smart" | Every joint is crossed in one short loop between two tie points placed as near the joint axis as the parts allow. The build computes each loop length from the real joint limits and checks it. The battery charges in place through its BMS, without opening the cover. See sections 4 and 5 |

## 2. Where each lead leaves its servo, and how the servo still goes in

**MG996R lead boot**, from the two supplied photos: it sits on the short end face nearest the output spline, low on
the case.

| Boot dimension | Photo 1 | Photo 2 | Model |
|---|---|---|---|
| Height above the case bottom | 1.1 to 4.4 | 0 to 4.6 | centre 3.0, height **4.6** |
| Protrusion from the end face | about 1.1 (flange) | 1.5 flange + 4.7 tapered nozzle | **6.2** |
| Width (across the case) | not visible | not visible | **7.0 (PROV: please measure)** |
| Lead (3 wires, flat) | | | 4.0 × 1.4 (PROV) |

Photo 2 labels the spline **24 tooth**. The model and the BOM assume 25T (the usual MG996R spline). Please check
your servos and horns.

| Servo (insertion) | Where the boot ends up | Problem | Solution in the CAD |
|---|---|---|---|
| **Abduction** (×4), standing, dropped in from the top | The spline end is the lower end, so the boot points **down** at the station floor | The boot hits the floor | A floor recess under the boot (boot + 0.4, plus 2.2 mm of bend space below the nozzle). From there the ribbon runs in a 5 × 3.4 mm floor groove, under the 3 mm divider, into the central well. The floor under the groove is 1.6 mm (8 layers at 0.2 mm) |
| **Hip pitch** (×4), lying, pushed in from outside (−y) | The boot is at the **rear** end of the pod, low (towards the inner wall); it leads the insertion | It sweeps through the pod rear wall, and that sweep crosses the two rear ear-screw nut slots | A **boot channel** (boot + 0.4) runs through the rear wall, open to the outer face, plus a **drop notch** behind the nozzle. The ribbon turns down through the notch and leaves at the pod's rear-bottom corner. After the servo is in, the **hip lead key DD-213-01** (printed, ×4, one part for all legs) slides into the channel above the boot. It restores the rear wall and the nut-slot walls and holds the boot with 0.3 mm play (strain relief, no crushing). The rear ear-screw nuts and the servo ear lock it in place |
| **Knee** (×4), pushed in from the inner side (+y) | The boot is at the **top** end, on the part of the servo that hangs inboard of the thigh | None at insertion. But when the thigh swings back (θ2 about 30 to 130) the boot passes the pod's rear-bottom corner and would hit it | The pod (and the key) are relieved by the boot's swept envelope (+0.5) over θ2 0 to 135. The build checks the thigh group against the pod and key from −30 to 130 |
| **Head yaw SG90** (neck), dropped in from the top | Far end, low (PROV, as in stage 3) | The pocket wall is closed above the lead | Thread the lead down through the existing neck-plate slot **before** lowering the servo. The cap cable window was lengthened to x 134.5 so that this slot lands on it (in stage 6 it landed on solid cap) |
| **Tail MG90S** (×2), dropped into the cassette towers | Far end, low (PROV) | The tower end walls enclosed the lead | A 4.4 × 6.6 **lead window** low in **both** end walls of each tower (so either lead position works), under the 8 mm deep M2 ear-screw pilot holes. Thread the lead out, then lower the servo |

The build checks each insertion as a sweep **with** the boot: the abduction servo is dropped in from 45 mm above, the
hip servo is pushed in from 40 mm outside, the knee servo is pushed in from 40 mm inboard, and the tail servos are
lowered from 30 mm above. Each sweep must stay below 0.05 mm³ of contact. The key must also clear the pod, the
servo and the screws (section 7).

## 3. Routes

Leads are yellow in the renders. Polylines are in `wiring.body_routes()` (body) and `legs.pod_routes()` (pod).

**Front legs** (route in the leg frame, same on both sides; both leads end at the front header zone):
1. Hip lead: boot → drop notch → under the pod (y 58–74: inboard of the knee servo and thigh, outboard of the body)
   → tie lug **L1** (under the hip axis).
2. Knee lead: knee boot → **knee service loop** → L1.
3. Hip and knee leads together → **L2** (under the pod front) → under the hub → **L3**, a tie lug hanging under the
   abduction hub about 16 mm from the abduction axis.
4. **Abduction service loop** → leg-lead port in the front end wall (3 tie slots in its floor, left and right
   bundles separated) → recess → central well floor → port to the tray → over the PCB clamp bar → front header zone.

**Rear legs:** the rear well is full (tail drive cassette), so the end-wall route is not usable.
1. Hip lead: boot → drop notch (it also passes 2 mm into the rear beam).
2. Hip and knee leads → under the pod, forward to **L4** at the pod's inboard end.
3. **Abduction service loop** → a 10 × 6 **side port** low in each tray flank (x −60, z 10) → over the PCB pillar →
   rear header zone. This port is about 18 mm from the abduction axis, so the loop chord changes only 40.9 to
   47.1 mm over the whole θ1 range.

**Abduction servos:** floor groove → well → tray port.
- Front well: free.
- Rear well: the cassette plate is notched at its end (x 74.9–78.5), so the lead rises between tower A and the inner
  end wall.

**Head:**
- Yaw SG90: neck-plate slot → lengthened cap window → recess → well → tray.
- Pitch SG90: through the yaw yoke (service loop across the yaw axis, inside the neck) → neck-plate cable pass →
  cap window → well → tray.

**Tail MG90S:** tower lead windows → both leads along the −y side of the towers (the eyelet post closes the +y side)
→ tray port. The LR lead goes round the far end of tower B.

**Power:**
- Battery leads leave the rear face of the pack → shelf cable pass → PCB power input.
- DC jack → BMS charge input at the +y end of the pack.

Header positions on the PCB are **PROV**: open item M25, the PCB layout is yours. The routes end 5 mm above the PCB
in a "header zone" at the front edge (front legs, head, front abduction) and the rear edge (rear legs, tail, rear
abduction).

## 4. Service loops (length budget, computed by the build)

Each loop joins two tie points on the two sides of one joint. The build moves that joint over its full limit range
(other joints at HOME) and records the straight distance (chord) between the two ties. Loop length =
max(1.2 × longest chord, longest chord + 15 mm), rounded up to 5 mm. The loops are modelled at HOME with this length. The knee loop bows forward and down (away from its own servo); the abduction loops hang down below the station.

| Loop | Joint range | Chord (mm) | Loop (mm) |
|---|---|---|---|
| Knee lead: knee servo → L1, across the hip-pitch axis | θ2 −30..130 | 10.2..32.9 | 50 |
| Front hip + knee bundle: L3 under the hub → end-wall port | θ1 −40..30 | 18.7..42.1 | 60 |
| Rear hip + knee bundle: L4 → tray side port | θ1 −40..30 | 40.9..47.1 | 65 |
| Head pitch lead: yoke hole → neck-plate pass | yaw −45..45 | 49.2..55.0 | 75 |

Route lengths from boot to header, with the loops and a 30 mm reserve for the connector:
- All 12 MG996R fit their stock 300 mm lead. The longest is the front knee lead, 266 mm.
- The tail and yaw servos fit their stock 250 mm lead.
- The **head pitch SG90** comes out at 256 mm, against a 250 mm stock lead. Plan one **150 mm extension**
  (DD-B29). This value includes a PROV 70 mm inside the yoke and neck.

The loops are modelled only at HOME. At other poses the lead is flexible, so the CAD cannot predict its exact shape;
the check is the length budget above. **On the first assembled leg:** move each joint by hand through its full range
and check that the loop neither goes taut nor touches the knee servo or the station. Shorten or lengthen the loop
between its ties if needed.

## 5. Battery bay and charging port

**Battery** (PROV, open item M28):
- A 2S1P 18650 Li-ion pack with a 2S BMS, about 70 × 38 × 20, lies across the front half of the shelf (x 4–42).
- Two end stops and two slots hold it with a 20 mm hook-and-loop strap (DD-B30).
- Its leads drop through the existing shelf cable pass to the PCB.
- Choose cells rated for at least 15 A peak in total: 12 MG996R can draw that much. Doc 02 recommends a 15–20 A
  servo supply.

**HC-05 moved (flag):** it is now turned across the body in front of the battery (x 44–60), in a new cradle. The old
place (x 8–45.5) is now the battery bay.

**Charging port:**
- Ø **8.0** hole (as asked) in the **left** tray flank, at x 55, z 45.
- It sits between the battery bay and the front leg, above the shelf, and away from every leg's swing: the legs are
  more than 50 mm away along x.
- The wall is curved there, so it has flat spot faces Ø14 outside (|y| 52.0) and inside (|y| 49.6). That leaves a
  2.4 mm flat panel for the DC-022B 5.5 × 2.1 jack (M8 × 0.75 thread, nut inside, DD-B26).
- The jack body points inward, above the HC-05 and in front of the battery.
- If your jack's thread is tight in a printed 8.0 hole, ream to 8.2.

**Charging:**
- The jack is wired to the **BMS charge input**, so the pack charges in place with an 8.4 V CC/CV charger, 1–2 A,
  centre positive (DD-B27).
- Charge with the main switch OFF. A ≥ 15 A main switch (DD-B31) between the pack and the PCB is recommended; its
  position is open with M25.
- A 2S **LiPo** has no BMS and needs a balance charger, so with a LiPo the DC jack must not be used for charging.

## 6. Changes and flags (please confirm)

1. **MG996R boot width 7.0 mm: PROV.** It is not visible in either photo; please measure. The boot height (4.6) and
   protrusion (6.2) come from photo 2.
2. **Spline 24T vs 25T:** photo 2 says 24 tooth; the model and the BOM assume 25T.
3. **SG90 / MG90S lead end: PROV** (far end). The tail towers have windows at both ends. For the head yaw servo, the
   neck slot is at the far end only.
4. **Battery chemistry and size: PROV.** A 2S Li-ion pack with BMS is recommended so that the DC jack can charge it.
5. **HC-05 moved** and turned across the body (section 5). The shelf part is the same number, DD-124-01.
6. **New holes and ports:**
   - tray: rear harness side ports and the charging hole;
   - station floor: boot recesses, grooves and port tie slots;
   - pod: boot channel and drop notch;
   - cap: cable window lengthened;
   - tail cassette: tower lead windows and plate notches.
7. **New printed part:** hip lead key DD-213-01, ×4.
8. **New bought parts:** DD-B25..B31 (battery, jack, charger, ties, one extension, strap, main switch).
9. **PCB header positions: PROV** (open item M25). The routes end in front and rear "header zones".
10. The UBEC / servo supply (DD-B23) is not modelled; it goes between the battery and the servo rail on the PCB.
11. The dimensions of the 280 × 105 body, the 75 mm thigh, the MG996R, the PCB, the XL4015s and the HC-05 are
    unchanged.

## 7. Validation

Full build: **FAIL = 0**. Every check is in `cad/dragondog/out/validation.md`.

- **Static interference, assembly at HOME:**
  - 217 bodies and 23 279 pairs checked;
  - 0 contacts above 0.05 mm³;
  - all 16 leads, the 4 leg loop sets, the battery, the HC-05 and the DC jack are included.
- **Servo insertion with the lead boot:** 0.00 mm³ for every mount.
  - Front and rear legs: abduction servo dropped in from 45 mm above, hip servo pushed in from 40 mm outside, knee
    servo pushed in from 40 mm inboard.
  - Hip lead key against the pod, the servo and the ear screws: 0.00 mm³.
  - Tail MG90S lowered into the towers: 0.00 mm³.
- **Joint sweeps with the pod harness, tie lugs and key in place:**
  - limits unchanged: θ1 −40..30, θ2 −30..130, θ3 −135..−20;
  - head grid: 0 hits;
  - tail: all 8 directions pass.
- **Service loops:** each one is at least 1.2 × its longest chord. Slack at the longest chord is 17–20 mm (table in
  section 4).

| Lead (boot → PCB header zone, loops included) | Length (mm) | Stock lead | Extension |
|---|---|---|---|
| Front hip pitch MG996R | 249 | 300 | no |
| Front knee MG996R | 266 | 300 | no |
| Front abduction MG996R | 64 | 300 | no |
| Rear hip pitch MG996R | 169 | 300 | no |
| Rear knee MG996R | 186 | 300 | no |
| Rear abduction MG996R | 63 | 300 | no |
| Head yaw SG90 | 162 | 250 | no |
| Head pitch SG90 (70 mm inside the yoke and neck, PROV) | 256 | 250 | **150 mm (DD-B29)** |
| Tail UD MG90S | 75 | 250 | no |
| Tail LR MG90S | 148 | 250 | no |

- **Charging port:**
  - the 8 mm hole is cut;
  - the panel between the spot faces is 2.4 mm flat;
  - the DC-022B jack clears the tray, the shelf, the battery and the cover.

**Limits of these checks:**
- The service loops are modelled only at HOME. At other poses the lead is flexible, so the CAD checks the length
  budget, not the loop's shape. Do the hand check on the first leg (section 4).
- The boot width (7.0 mm) is PROV. If your boot is wider, the recesses and channel need the same extra width.

## 8. Change after stage 7: tail cable holes up to 3 mm (requested)

The request was to make the 4 cable holes in the tail segments 3 mm so that thicker cord can be used.

The tail tapers from 26 mm at the root to 11.3 mm at the tip. A 3 mm hole at the cable radius (0.36 D) would leave
only 0.2 mm of skin at the tip. So each segment gets **the largest hole up to 3.0 mm that keeps at least 0.8 mm of
skin** (2 perimeters at 0.4 mm), and never less than 2.2 mm (`tail.cable_hole_d`; the minimum was 1.8 mm before the
1.5 mm cord change in section 8.1):

| Segment | 1–6 | 7 | 8 | 9 | 10 (spade) |
|---|---|---|---|---|---|
| Cable hole Ø (mm) | **3.0** | 2.6 | 2.3 | 2.2 | 2.2 |
| Thinnest skin (mm) | 0.81–1.96 | 0.84 | 0.82 | 0.6–0.7 | 0.6–0.7 |

- The cable exits in the spade now use the same diameter as the segment-10 hole (it was Ø1.6).
- Check: with the 0.8 mm model cords, the cables clear every segment when straight, fully curled up (16° per
  joint), and curled at 70 % towards 45°. The bigger holes only remove material, so the segment-to-segment and
  tail-to-body sweeps of the stage 7 build still hold.
- Side effect: near each joint the bigger holes cut a shallow notch into the rim of the ball knob (up to about 0.5 mm
  deep) and of the socket (up to about 0.8 mm), where the cord crosses the wedge gap. The old 1.8 mm holes already did
  this at the tip (about 0.5 mm). This does not change the wedge stop. Check that
  the cord slides freely there on the first printed pair.

### 8.1 Cord path resized for the 1.5 mm cord (given)

| Item | Was (0.8 mm cord) | Now (1.5 mm cord) |
|---|---|---|
| Cord (DD-B19) | Dyneema/PE 0.8 mm | 1.5 mm, low stretch (braided Dyneema/PE) |
| PTFE liners and eyelet (DD-B20) | 2.5 OD × 1.0 ID | **3 OD × 2 ID** (standard size) |
| Liner holes: rear station end wall (DD-110-02), tail-mount stops (DD-410-01), eyelet bore in the cassette (DD-430-01) | Ø2.6 | **Ø3.2**, stop depth 6.2 |
| Cord holes through the tail mount | Ø1.8 | **Ø2.2** |
| Drum grooves (DD-430-02 / -03) | 1.6 wide, floor R 11.2 | **2.2 wide, floor R 10.4** (1.6 deep: the cord sits fully in the groove) |
| Drum anchors | radial Ø1.2, vertical Ø1.6, knot seat Ø2.7, at R 8.5 | **radial Ø2.0, vertical Ø2.2, knot seat Ø4.4, at R 7.8** |
| Segment holes, minimum (segments 9–10) | 1.8 | **2.2** (cord + 0.7). Skin there is 0.6–0.7 mm (segments 1–8 keep ≥ 0.8) |
| Knot seats in the spade | Ø2.6 | **Ø4.0** |

- Cord centre radius on the drum is now 11.15 mm (was 11.6), so each servo degree moves the cord about 4 % less.
  The tail still reaches the same curl, using slightly more servo rotation.
- The drum flanges beside the grooves are now 0.9 mm thick (outer) and 1.8 mm (between the grooves). Print the drums
  with 100 % infill.
- **Fixed older error:** the BOM used to list two copies of drum A. Drum B (LR servo) needs its anchors at different
  angles, so it is now its own part, **DD-430-03**. Print one of each.
- **Check (all 9 tail poses, the 1.5 mm cord modelled):**
  - the cord clears the drums, eyelet, liners, tail mount, rear station, cap and rump;
  - liners sit in their holes.
- **Model limit:** when the tail curls fully, the slack cord on the outside of the bend clips the hole edge in
  segments 8–10 by at most 0.04 mm³. That is because the model draws the cord as straight lines between the
  segments; the real slack cord just bows. The pulling cord, on the inside of the bend, is clear.
- Use a cord that does not stretch much (braided Dyneema/PE). Nylon stretches, and the tail would then feel soft.

Updated files: DD-110-02, DD-410-01, DD-420-01 … 10, DD-430-01, DD-430-02, DD-430-03 (STL / STEP / 3MF), and the BOM.

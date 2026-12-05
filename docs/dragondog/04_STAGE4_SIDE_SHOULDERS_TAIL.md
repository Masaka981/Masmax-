# DragonDog stage 4: side-mounted shoulders, all knees backward, streamlined body, actuated continuum tail

**Status:** development model. Every automated check passes (`cad/dragondog/out/validation.md`, see §8).
As before, print the tolerance coupon and measure the PROV values in `out/params.md` before printing structural parts.

![hero](../../cad/dragondog/out/renders/hero.png)

**Drawing set:** `cad/dragondog/out/DragonDog_CAD_Documentation.pdf` (13 A3 sheets, revision D).

## 1. What changed (and what did not)

| Request | Stage 3 | Stage 4 |
|---|---|---|
| Shoulders at the side (Go2-style), not in front of the body | Hip-pitch servo stood in a bracket **ahead of** the body; hip axes at x = ±183.3 (outside the 280 mm body) | Hip-pitch MG996R lies **flat in a side pod** beside the body (long axis along X, output sideways). Hip axes at x = **±132**, inside the body length |
| Streamlined, dog-like body | Box tray, flat cover, box stations | Rounded tray belly (R5), station plan rounded at the nose (R12) and narrowed beside the pods, **domed cover** lofted from elliptic sections, dorsal ridge following the dome crest, new **rump fairing** over the rear cap, rounded pod edges |
| All knees bend backward | Front and rear knees pointed in opposite directions (rear legs mirrored) | Rear legs are the front mechanism **translated**, not mirrored. Every knee points backward, as on a dog's hind leg / a Go2 |
| Tail that bends up/down and left/right (octopus arm) | Passive, lateral-only friction hinges | **Cable-driven continuum tail**: 10 ball-jointed segments in a logarithmic-spiral taper (SpiRob-style), 4 cables, 2 servos |

**Unchanged (given values kept):** body 280 × 105 mm, thigh L2 = 75 mm, shank L3 = 80 mm (PROV), MG996R in all 12 leg
joints, two 608 bearings per abduction joint (Option A), PCB 105 × 70, 2 × XL4015, HC-05, head and neck (stage 3).

## 2. Flags: values that changed because of the new layout

These are consequences of putting the hip-pitch servo beside the body. Please review them.

1. **L1 (abduction axis → leg plane) grows from 56.4 to 86.4 mm.** The lying hip servo (≈ 20 mm thick + its pod
   wall) now sits between the body and the thigh. Leg planes move from y = ±89.4 to **±119.4 mm**; overall width at
   HOME grows accordingly. The longer lever raises the abduction servo's holding torque when the leg is splayed
   (see the INFO lines in `validation.md` §4). **Recommendation: stand at STAND = (θ1, θ2, θ3) = (−15°, 40°, −80°)**,
   which puts the foot under the abduction axis rather than outboard of it.
2. **Station width beside the pods narrowed from 52.5 to 47.5 mm (half-width), `W_STN` (PROV)**, to make room for
   the pod and the abduction cartridge. The 105 mm body width remains between the stations (tray, cover).
3. **X_H = 132 mm (PROV).** Hip axes moved inside the 280 mm body. Wheelbase becomes 264 mm (was 366.5).
4. **Hip-pitch range** changed from −45…+105° to the swept limits in §5. With all knees back, the thigh needs to swing
   backward (θ2 +) more than forward; the pod ends 23 mm behind the hip axis so the knee servo clears it.
5. **PWM channels: 12 legs + 2 head + 2 tail = 16, plus the nozzle = 17.** One PCA9685 (16 ch) is full. Use a second
   PCA9685 (same I²C bus, address 0x41) or drive the nozzle from an MCU pin.
6. **Tail mass moves load to the rear legs** (see §8 for the computed tail mass); re-check the COM once weighed (M30).
7. The tail-drive servos are **SG90-size; MG90S (metal gear) is recommended** because they hold the tail against
   gravity continuously. Tail-servo load is checked in `validation.md` §5.

## 3. Leg architecture (side shoulders, knees back)

![side](../../cad/dragondog/out/views/side_left_HOME_knees_back.png)

- **Abduction (θ1, axis X):** unchanged MG996R standing in the body station, 2 × 608 cartridge. The cartridge output
  now carries the **shoulder pod** (`shoulder_pod_*`), which wraps the hip-pitch servo lying along X.
- **Hip pitch (θ2, axis Y):** MG996R lying in the pod, output facing outward. The horn drives the thigh; the opposite
  side runs in a 608 in the bolt-on **hip cheek** (two-sided support, as in stage 3).
- **Knee (θ3, axis Y):** MG996R in the thigh, 1:1 parallelogram to the shank (stage-2 mechanism, mirrored about the
  hip axis so the knee points backward).
- **Rear pods:** the hub plate sits behind the pod and is joined by an inboard beam under the knee servo, so the rear
  legs are exact translations of the front legs (one set of thigh/shank/crank prints per side).

Kinematics (all four legs, body frame X forward, Y left, Z up; s_y = +1 left, −1 right; H = hip-pitch axis point):

```
u = L2 sin θ2 + L3 sin(θ2+θ3)          θ2 + = thigh swings backward
v = L2 cos θ2 + L3 cos(θ2+θ3)          θ3 < 0 = knee bent (knee points backward)
foot = H + ( −u,  s_y (L1 cos θ1 + v sin θ1),  L1 sin θ1 − v cos θ1 )
H = (±X_H, s_y Y_A, Z_A) = (±132, ±33, 20)
```

HOME = (0°, 40°, −80°): FL foot at (135.2, 119.4, −98.7) mm, i.e. almost directly under the hip.
Python: `kinematics.fk/ik`; MATLAB: `dragondog_fk.m / dragondog_ik.m` (round-trip test in `test_dragondog_kinematics.m`).

## 4. Body

![top](../../cad/dragondog/out/renders/top_view_posed.png)

| Part | Shape |
|---|---|
| Stations (front/rear) | Plan rounded at the nose (R12), narrowed to ±47.5 beside the pods; leg-lead port moved down to z 4–18 |
| Tray | Belly edges R5 |
| `top_cover_dome` | 3 mm shell lofted from elliptic sections (back crest ≈ 20 mm above the stations); vents, buck-converter ribs, ridge slots |
| `dorsal_ridge` | Spine following the dome crest, with spikes; tabs into the cover slots |
| `rump_fairing` | Rounded rear fairing over the rear cap, screw bosses on the cap screws; the tail mount passes under it |
| Cap screws | Moved to (87.5, ±48) and (137.5, ±13) to clear the pods (`CAP_SCREWS`) |

## 5. Joint limits (CAD sweep)

{{LIMITS}}

## 6. Tail (octopus-arm / SpiRob inspired)

![tail](../../cad/dragondog/out/renders/tail_left_curl.png)

- **Structure:** 10 rigid segments. Length 24 · 0.92^(j−1) mm, diameter 26 · 0.92^k mm: a constant ratio, so the
  fully curled tail approximates a logarithmic spiral (the SpiRob principle). Each segment carries a dragon fin; the
  last one carries the spade.
- **Joints:** ball joints (knob radius 0.30·D in a socket with 0.25 mm clearance), so every joint bends in **any
  direction**. The faces around the knob are cones whose apex is on the joint centre; they close at exactly **16°**
  in every direction: a hard stop per joint, 160° total.
- **Actuation:** 4 Dyneema cables (up, left, down, right) at radius 0.36·D through every segment, knotted in the last
  one. Each opposite pair is wound in opposite directions on one 12 mm drum, so one servo pulls one cable in while the
  other pays out. Servo **UD** = up/down, servo **LR** = left/right; combining both bends the tail in any direction.
  Cables run in PTFE Bowden sheaths from the cassette through the rear end wall.
- **Return and shape:** a tapered TPU core (Ø6 · 0.92^k) through all segments holds the stack together and pulls the
  tail straight when the cables relax. Since stiffness ∝ d⁴, the tip is softer and curls first, like an octopus arm.
- **Model** (`kinematics.tail_joint_angles / tail_fk`, MATLAB `dragondog_tail.m`): joint k bends ∝ q^(−3k) until it
  reaches its stop; Σ r_k θ_k = cable displacement. Full curl = 18.5 mm of cable = 88° of servo travel.
- **Drive:** 2 × SG90-size servos (MG90S recommended) in the `tail_cassette` in the rear station's central well,
  `tail_drum_x2` on their splines.
- **Collision limits** per bend direction (fraction of full cable travel), from the CAD sweep against the body, the
  rear legs at HOME and at all 27 limit corners, and the tail itself:

{{TAIL_LIMITS}}

  These limits go into `out/joint_limits.md` and must be enforced in the firmware.

## 7. Bill of materials changes (stage 4)

### Printed (PLA unless noted)

| File (`out/stl/`) | Qty | Notes |
|---|---|---|
| abd_station_front, abd_station_rear | 1 + 1 | New streamlined stations (rear has the tail-mount and sheath holes) |
| abd_cap_front, abd_cap_rear | 1 + 1 | |
| shoulder_pod_FL, _FR, _RL, _RR | 1 each | Replace the stage-3 shoulder brackets and bracket caps; supports in the servo window |
| hip_cheek_L_x2, hip_cheek_R_x2 | 2 + 2 | |
| thigh, shank, knee_crank (L and R) | 2 + 2 each | Same part front and rear (legs are translated, not mirrored) |
| knee_link_x4 | 4 | |
| tray, top_cover_dome, dorsal_ridge, rump_fairing | 1 each | Cover prints crest-up with supports, or split if your bed is short |
| neck_mount, yaw_yoke, head_L, head_R | 1 each | Stage 3 (neck-mount plate re-shaped to the new station plan) |
| tail_mount | 1 | Replaces `tail_root` |
| tail_seg01 … tail_seg10 | 1 each | As exported (axis vertical) |
| tail_cassette, tail_drum_x2 | 1 + 2 | |

### Bought (additions)

| Item | Qty | Use |
|---|---|---|
| MG90S (or SG90) micro servo | 2 | Tail UD and LR drive |
| Dyneema / braided PE line 0.5 mm, ~1.5 m | 1 | 4 tail cables |
| PTFE tube 2 OD × 1 ID, ~0.4 m | 1 | Bowden sheaths cassette → end wall |
| TPU 95A filament or printed tapered core, Ø6 → Ø2.8, ~200 mm | 1 | Tail core / return spring |
| M3×10 socket head + M3 heat-set inserts | 4 + 4 | Tail mount to rear end wall (screws from inside the well) |
| M2×6 self-tapping | 4 | Tail servos into the cassette |
| M2×12 pin (or 2 mm steel rod) | 1 | TPU core anchor in the tail mount |
| Second PCA9685 board (or MCU pin for the nozzle) | 1 | PWM channel 17 (see flag 5) |

Removed: tail_root, tail_seg1…8 (stage 3), bracket caps, the 8 tail-joint screws and nylocs.

## 8. Validation summary

{{VALIDATION}}

## 9. Assembly notes

1. **Stations.** Press the cartridges in as in stage 2. For the rear station, melt 4 M3 inserts into the tail mount
   (not the wall); the wall has clearance holes.
2. **Shoulder pods.** Lay the hip MG996R in the pod, cable toward the body, and screw its ears into the inserts. Fit
   the pod onto the abduction cartridge output. Centre all servos (`kinematics.joint_to_servo` at HOME) before fitting horns.
3. **Thigh/shank.** Fit the thigh on the hip horn with the knee **behind** the hip, then bolt the hip cheek on
   (608 on the other side of the thigh). The rear legs are assembled exactly like the front ones.
4. **Tail.** Thread the TPU core through the mount and segments 1–10 and anchor it in segment 10 under slight tension; at the root it is pinned in the tail mount with an M2 cross pin.
   Thread the 4 cables, knot them in segment 10, and run them through the end-wall sheath holes and PTFE sheaths to the
   drums. Wind each opposite pair in opposite directions with the servo at 90° and the tail straight, then tension
   both evenly. Screw the mount to the end wall from inside the well (4 × M3×10).
5. **Cover and fairings.** Fit the dorsal ridge into the dome, the dome onto the tray lip, then the rump fairing.

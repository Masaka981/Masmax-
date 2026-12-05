# DragonDog stage 3: 2-DOF dragon head and articulated tail

**Status:** the head and neck described here are current. **The passive tail (§4) is replaced in stage 4** by the actuated continuum tail of `04_STAGE4_SIDE_SHOULDERS_TAIL.md`. Development model. The head, neck and tail are modelled, kinematically described and collision-checked
against the 3-DOF legs (`cad/dragondog/out/validation.md`, section 5). As with stage 2, print the coupon and
measure the PROV values (SG90: **M11**) before printing the head parts.

![render](../../cad/dragondog/out/renders/hero_head_left_tail_curled.png)

**Drawing set:** `cad/dragondog/out/DragonDog_CAD_Documentation.pdf`: 12 A3 sheets covering the general arrangement, head/neck, tail and leg assemblies, part drawings, BOM, kinematics and validation.

## 1. What was added

| Item | Design | New actuators |
|---|---|---|
| **Neck** | One printed `neck_mount` on the front station cap: base plate on the 4 cap screws, yaw-servo housing, and a Ø49 mm "lazy-susan" tube | – |
| **Head yaw** | SG90 standing in the neck (output up). The `yaw_yoke` is screwed to its horn. The yoke skirt and underside run on the neck tube, so the head's tipping moment goes into the tube rim, not the servo spline | SG90 #1 |
| **Head pitch** | SG90 in the yoke's left arm (output inwards, along the pitch axis). Its horn is screwed to the head's left cheek. The right cheek turns on an M3 pivot screw in a brass bushing: the head is supported on **both sides** | SG90 #2 |
| **Head** | Hollow 1.8 mm shell: snout, open mouth with fangs, lower jaw, brow ridges, eye sockets with 5 mm LED holes, nostrils, two swept-back tapered horns, cheek spikes, a four-blade crest. Printed as left/right halves joined by 3 × M3 | – |
| **Tail** | Passive. Rigid `tail_root` on the rear station cap, rising 15°. 8 hinged segments (22 mm pitch, 30→18 mm wide, 24→12 mm high), each with a dorsal blade; spade tip on segment 8 | none |

No dimension of the body, legs or electronics was changed. The cap screws of the two station caps become
longer (they now also clamp the neck mount / tail root).

## 2. Head kinematics

Frames (body frame as in doc 02: X forward, Y left, Z up):

- **Yaw axis:** vertical line x = NECK_X = 150, y = 0. **yaw + = nose to the left.**
- **Pitch axis:** line parallel to Y through (PITCH_X, PITCH_Z) = (164, 136), carried by the yoke. **pitch + = nose up.**
- **Head frame:** a forward, b left, c up, origin on the pitch axis. Nose tip at about (95, 0, −2.5).

Forward kinematics of a head point q = (a, b, c):

```
x' = PITCH_X + a cos(pitch) − c sin(pitch)
z  = PITCH_Z + a sin(pitch) + c cos(pitch)
x  = NECK_X + (x' − NECK_X) cos(yaw) − b sin(yaw)
y  =          (x' − NECK_X) sin(yaw) + b cos(yaw)
```

- Python: `kinematics.head_fk(yaw, pitch, a, b, c)`, `head_look_at(x, y, z)` (inverse: aim the head at a target),
  `head_to_servo(yaw, pitch)` (SG90 commands, 90 = straight ahead and level).
- MATLAB: `matlab/dragondog_head_fk.m`; `P.head_lim`, `P.neck_x`, `P.pitch_x`, `P.pitch_z` in `dragondog_params.m`.
- The build checks the CAD head pose against `head_fk` (error 0.0000 mm).

**Limits (CAD sweep, `out/joint_limits.md`):** yaw **−45…+45°**, pitch **−30…+25°**. The whole requested range is collision-free: every pose on the yaw/pitch grid was checked against the body, neck, yoke and all four legs at HOME, and the 9 range corners against both front legs at all 27 leg-limit corners.

The pitch axis sits 8 mm higher than first planned (z = 136). At z = 128 the jaw hinge hit the yoke plate below −10° pitch, so I raised the axis and moved the jaw hinge forward. The sweep found this; it is not a guess.

## 3. Loads

| Item | Value | Check |
|---|---|---|
| Head mass (two printed halves + ~4 g LEDs, wires, screws) | 52 g | |
| Head centre of mass from the pitch axis | 31 mm | |
| Pitch SG90: worst gravity torque | 16 mN·m | **9 % of stall** (SG90 ≈ 0.18 N·m at 4.8 V) |
| Head + yoke + pitch servo | 87 g, 31 mm ahead of the yaw axis | |
| Tipping moment on the neck | 26 mN·m | Carried by the yoke skirt on the neck tube, not by the yaw-servo spline |
| Yaw SG90 | No gravity load (vertical axis) | Only the head's inertia |
| Tail: 8 segments with spade / root | 70 g / 78 g (solid) | Passive; hangs on its root, held by joint friction |

Effect on the legs: the head assembly (about 87 g at x ≈ +180) and the tail (about 150 g at x ≈ −200) add roughly 0.24 kg. Their moments about the body centre roughly cancel. The leg torque table in doc 02 already allowed 150 g for head and tail. Add about 90 g to the 2.05 kg total, which raises the knee load at STAND from about 37 % to about 39 % of stall.

## 4. Tail

- **Joints:** each segment hangs on an M3 screw whose axis is **perpendicular to the tail plane**. The tail can swing
  left/right only, so it cannot droop onto the rear legs or the body.
- **Hard stops:** ±12° per joint, made by the shape of the clevis slot around the next segment's tongue.
  Full curl over 8 joints is 96°.
- **Holding a pose:** each M3 screw has a nyloc. Its tightness sets the joint friction, so the tail keeps the curl
  you give it. I chose friction joints over elastic centring cords because at the tail tip (18 × 12 mm) there is no
  room for a cord channel off the pin axis without weakening the clevis.
- **Printing:** each segment has a flat belly and prints in the exported orientation (pin axis vertical, blade up)
  without supports.
- **Clearance:** checked straight, fully curled each way, S-curve and alternating, against the body, the rear legs at
  all 27 joint-limit corners, and between segments.

## 5. Bill of materials: additions for stage 3

### Printed (PLA)

| File (`out/stl/`) | Qty | Orientation |
|---|---|---|
| neck_mount | 1 | Plate down |
| yaw_yoke | 1 | Plate down; supports under the servo window top |
| head_L, head_R | 1 + 1 | Split face down; supports under the horns and jaw |
| tail_root | 1 | Plate down; supports under the clevis |
| tail_seg1 … tail_seg7, tail_seg8_spade | 1 each | As exported (belly down) |

Solid mass of the new printed parts: about 262 g (neck mount 50, yoke 25, head 48, tail root 78, segments 62). The full robot is now about 1.37 kg solid, or about 820 g at 35 % infill.

### Bought parts (all new)

| Item | Qty | Where |
|---|---|---|
| SG90 micro servo (with horns and screws) | 2 | Head yaw, head pitch (already listed in doc 02 BOM) |
| Brass tube 4 mm OD × 3 mm ID, 4.3 mm long | 1 | Right yoke arm (pitch pivot bushing) |
| M3×10 button head | 1 | Pitch pivot, into an M3 heat-set insert in the right head boss |
| M3×4 heat-set inserts | 4 | Head right boss (1), head left half split bosses (3) |
| M3×12 socket head | 3 | Head halves |
| M2×6 self-tapping | 8 | SG90 ears (4 + 4) and yoke to yaw horn (2), pitch horn to cheek (2) |
| M3×14 socket head (replaces M3×10) | 8 | Front and rear cap screws through neck mount / tail root |
| M3 socket head + nyloc: 30, 25, 25, 20, 20, 20, 16, 16 mm (joint 0 → 7) | 8 + 8 | Tail joints (joint height 24 → 12 mm + nyloc) |
| 5 mm LED (red/orange) + 2 × resistor | 2 | Eyes (optional) |
| 4-core thin cable, ~40 cm | 1 | Pitch servo + eye LEDs through the yoke |

## 6. Assembly

![exploded head](../../cad/dragondog/out/views/exploded_head_neck.png)

1. **Neck.** Push the yaw SG90 into the neck-mount pocket from the top, cable first through the rear slot. Screw the
   ears down (2 × M2). Lay the neck mount on the front station cap and fit the 4 long M3×14 cap screws.
2. **Centre the yaw servo** at 90° (`head_to_servo(0, 0)`). Fit its horn along X.
3. **Yoke.** Put the yoke over the tube (the skirt slides over it) and screw it to the horn: 2 × M2 through the plate,
   then the horn screw through the centre hole. Check that it turns freely over ±45° with a little grease on the tube rim.
4. **Pitch servo.** Insert it into the left arm from outside, output pointing inwards; screw the ears (2 × M2).
   Centre it at 90°. Press the brass bushing into the right arm.
5. **Head halves.** Melt the inserts into the left half (3 split bosses) and the right boss. Fit the eye LEDs and run
   their wires out through the hole in the left cheek. Screw the SG90 horn (vertical) onto the left cheek (2 × M2).
6. **Mount the head.** Press the left half's horn onto the pitch spline, head level, and drive the horn screw through
   the cheek access hole. Bring the right half in from the front, then fit the M3 pivot screw through the right arm
   bushing into the boss insert. Join the halves with 3 × M3×12 from the right side.
7. **Cable.** Route the pitch-servo and LED cable through the yoke's rear cable hole, leaving a loop for ±45° yaw,
   down the neck mount's cable pass into the front station.
8. **Tail.** Screw the tail root onto the rear station cap (4 × M3×14). Hang the segments one by one, tongue into the
   previous clevis, with the M3 screw from the top and the nyloc below. Tighten each nyloc until the joint holds its
   angle but still moves by hand.

## 7. Electronics

- PWM channels: 12 leg + 2 head = 14 (plus the nozzle = 15). This confirms the PCA9685 recommendation in doc 02 §9.
- The SG90s run from 5 V (4.8–6 V). Take them from the servo rail through their own feed; each draws about 0.25 A
  moving and up to 0.7 A stalled.

## 8. Limitations and open points

1. SG90 dimensions are nominal (M11). Measure your two servos before printing the neck mount and yoke. The horn
   screw holes in the head's left cheek (±7 mm) are PROV: match them to your horn.
2. The SG90 has plastic gears and about 1–2° backlash. The head will have some visible play, mainly in yaw.
3. The tail adds about 150 g at the rear and the head assembly about 90 g at the front. They nearly balance,
   but re-check the COM once the robot is weighed (M30).
4. Overall length grows to about 617 (214 wide, 278 tall) mm with the head and tail straight.

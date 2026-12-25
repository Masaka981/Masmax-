# 1. Hardware: the 1:18 ambulance

![Assembly](../hardware/drawings/assembly.png)

The model is 300 × 120 mm, about 1:18. It is **pushed by hand or pulled on a string** in Phase 1.
A drive motor and steering would add work without helping to show leveling or signal priority.

| What | Where |
|---|---|
| Parametric CAD source | [`hardware/cad/ambulance_chassis.scad`](../hardware/cad/ambulance_chassis.scad) (OpenSCAD) |
| Print files | [`hardware/stl/`](../hardware/stl): base, bracket (×2), deck, tray, body, clip (×2) |
| Shopping list | [`hardware/bom.csv`](../hardware/bom.csv), about $125 in total (rough guide prices; check locally) |
| Rebuild STL files and pictures | `hardware/build.sh` (also checks for clashes at ±12°) |

The parts have been checked in CAD but **not yet printed or assembled**. Print one bracket first and test
the servo fit; change `servo_l`, `servo_w` and `clear` if needed.

## How the leveling works

1. The **patient deck** (yellow) stands on one universal joint in the middle. It can roll and pitch, but not
   turn, slide or drop.
2. **Two servos** hold those two movements through one pushrod each: one rod is 35 mm to the left of the pivot
   (roll), the other 45 mm in front of it (pitch).
3. Two IMUs measure tilt. The **chassis IMU** sees the road tilt first and the servos move the deck the opposite
   way. The **deck IMU** corrects whatever is left.
4. The **stretcher tray** (white) rides on four rubber standoffs. They take the fast shaking.

Why not a servo on each wheel? Four actuators on a rigid plate fight each other. One pivot and two rods hold the
deck exactly, with nothing to synchronise.

### Which part handles what

| Disturbance | Handled by |
|---|---|
| Slopes, ramps, cornering lean (below about 2 Hz) | Servos |
| Potholes, buzz, rough surface (above about 5 Hz) | Rubber standoffs and soft tyres |

Hobby servos update 50 times a second and need roughly 0.05–0.1 s to respond, so **they cannot cancel
vibration**. Tilt left on the deck, from the PC simulation of the real control code (5° road tilt, assumed servo delay):

| Road tilt frequency | One IMU (deck only) | Two IMUs |
|---|---|---|
| 0.1 Hz | 20% | 2% |
| 0.5 Hz | 71% | 6% |
| 1 Hz | 89% | 9% |
| 2 Hz | 97% | 25% |
| 3 Hz | 103% | 54% |

The second IMU costs about $3 and makes the largest difference. Real results will be worse because of
play in the joints. Measure yours with the dashboard.

## Assembly

Print the brackets on their backs (tall plate on the bed), deck and tray as exported, and the base with supports under the axle carriers.

1. **Base.** Glue the 4 mm rod into the post with about 8 mm showing. Push the axles through the carriers; they must
   turn freely. Fit the encoder disc on the rear axle, in the slot, then the wheels.
2. **Wheel sensor.** Fix the slotted sensor under the base with its fork around the disc edge. The disc must not touch.
3. **Servos.** Power each servo from the running firmware first so that it centres, *then* fit the horn
   horizontally. Screw the servo to the bracket from the front, body upright, shaft in the upper half.
   - Roll servo: bracket to the left of the post, horn pointing left.
   - Pitch servo: bracket in front, horn pointing forward.
4. **Horns.** Use the hole 14 mm from the shaft, or drill one. Measure it: this distance sets the gain.
5. **Pivot.** Clamp the universal joint on the rod. Its centre must be **54 mm above the base plate**. Fix the deck to its
   top with the M4 screw, using thread lock.
6. **Pushrods.** Set both to **29 mm between ball centres**. The deck should now be level with both horns horizontal.
7. **Tray.** Fit it on the four rubber standoffs. Strap a weight or figure of up to 100 g to it.
8. **IMUs.** Both must lie chip up with **X pointing forward and Y pointing left**. The deck IMU goes on the tray at the
   head end, so it measures what the patient feels. The chassis IMU goes on the base beside the post. Screw them down: foam tape would spoil the readings.
9. **Boards.** Arduino at the back on 8 mm spacers (it clears the encoder disc), battery at the front.
10. Move the deck by hand to all corners before switching on. Nothing may bind.

Load check: 0.2 kg on the deck, 25 mm above the pivot and 20 mm off centre at 12° needs about 0.2 kg·cm from the roll
servo. An MG90S is rated around 1.8 kg·cm at 4.8 V.

## Wiring: vehicle

| Arduino | Goes to |
|---|---|
| A4 (SDA), A5 (SCL) | SDA and SCL of **both** IMUs, wires under 20 cm |
| 5V, GND | VCC and GND of both IMUs, the wheel sensor and the HC-05 |
| 3.3V | **AD0 of the chassis IMU only** (address 0x69) |
| GND | AD0 of the deck IMU (address 0x68) |
| D2 | Wheel sensor D0 |
| D6 | 330 Ω, then LED to GND (lit when the next light is green) |
| D7 | Push button to GND (hold 1 s: "this is level") |
| D9, D10 | Signal wires of the roll servo and the pitch servo |
| GND | **Battery minus**: the two supplies must share ground |

**Servo power comes from the battery pack, never from the Arduino 5V pin.** Two stalling servos can draw over 1 A and
reset the board. Put the 1000 µF capacitor across the pack, observing polarity. The Arduino itself runs from USB, or a USB power bank when wireless.

HC-05 (optional): HC-05 TX → D0, and D1 → HC-05 RX through a divider (1 kΩ in series, 2 kΩ to GND) because its input is
3.3 V. Unplug both wires while uploading, and do not use USB serial at the same time.

## Phone as the vehicle's GPS and telemetry unit

If you have no GNSS or V2X hardware, a phone is enough for early trials. Print two `clip` parts for the roof.

| | Phone | Dedicated hardware (later) |
|---|---|---|
| Position | 3–10 m outdoors | RTK GNSS, centimetres |
| Link | Wi-Fi or mobile data through the server | Direct C-V2X / DSRC radio |
| Tilt and vibration | Built-in sensors, 4 readings a second sent | Fixed IMU |

- **Indoors on the table, phone GPS is useless**: its error is larger than the table. Use the wheel sensor there.
- **Outdoors**, carry the phone along a street with the demo city placed over it. Triggers then work at street
  scale (400 mm on the board = 200 m on the map).
- Setup is in [Setup and tests](05-setup-and-tests.md#phone-as-gps).

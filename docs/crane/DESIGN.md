# PORT-CRANE — desktop remote-control container crane

A tabletop **ship-to-shore (STS) quay crane** that loads and unloads 1:87 (HO-scale) containers between a model
ship and the quay. You drive it from a **desktop console** (keyboard, gamepad or mouse) over a USB cable or
Bluetooth, or let it run **automatic pick-and-place** moves.

![Desktop console](console.png)

**3D views and simulation:** [PDF](PORT-CRANE_3D_and_simulation.pdf) · [video (MP4, 84 s)](PORT-CRANE_simulation.mp4)
**Mechanical design (print, buy, build):** [`mechanical/`](../../mechanical/README.md) · [illustrated build PDF](PORT-CRANE_mechanical_design.pdf) · [mechanism animation (MP4, 60 s)](PORT-CRANE_mechanisms.mp4)

**Rev B** (TT DC motors + encoders, 19.5 × 21.6 mm aluminium tube frame, 608 bearings, thread capstan drives, MG996R twistlock spreader, Arduino Mega + 2 × TB6612FNG): [`mechanical/revB/`](../../mechanical/revB/README.md) · [Rev B build PDF](PORT-CRANE_RevB_mechanical_design.pdf) · [Rev B animation](PORT-CRANE_RevB_mechanisms.mp4). This document describes Rev A; Rev B keeps the same serial protocol, so the console works with both (`L1`/`L0` drive the twistlocks and need the spreader landed).

| Part | Where |
|---|---|
| Firmware (Arduino Uno + CNC Shield V3) | `firmware/PortCrane/` |
| Host test: real firmware against a simulated crane | `firmware/test/crane_test.cpp` |
| Desktop console with built-in simulator | `desktop/crane-console.html` |
| Command reference | `docs/crane/PROTOCOL.md` |

---

## 1. What the crane does

| Motion | Real STS crane | This model |
|---|---|---|
| **Gantry travel**: the whole crane runs along the quay on rails | 8–16 wheel bogies | 2 × NEMA17 (one per leg pair), GT2 belt "omega" drive, same STEP signal |
| **Trolley travel**: across the quay, along the boom, out over the ship | rope-towed trolley | 1 × NEMA17, GT2 belt loop along the boom |
| **Hoist**: lifts and lowers the spreader | 2 drums, 8 ropes | 1 × NEMA17 + **self-locking worm 1:20** + Ø20 drum, 2 ropes × 2 falls |
| **Spreader** grips the container | 4 twistlocks | 12 V electromagnet + steel washer in each container roof, 4 guide clips |
| **Landed** detection (twistlocks may only open when landed) | landed pins | roller-lever micro-switch reaching through the spreader plate |

**Typical cycle (unloading):** raise to travel height → trolley out over the ship row → lower → land → lock →
raise → trolley back over a truck lane → lower → land → unlock → raise. The `P` command does all eleven steps by itself.

## 2. Size and coordinates

Scale: containers are HO (1:87): a 40 ft box is **139 × 28 × 30 mm**. The crane itself is compressed
(a true-scale crane would be 1.2 m tall), so it fits a desk: base board **1030 × 1020 mm**, crane 570 mm tall.
The full manufacturing design (printed parts, brackets, bill of materials, assembly) is in
[`mechanical/`](../../mechanical/README.md).

```
 side view across the quay (trolley axis t, hoist axis h)                     h (mm above desk)
                                                                                  ▲
 machinery ┌──┐          apex                                                     │ 570
 house     │  │    ______/\______                                                 │
 ══════════╧══╧══════════════════════════════════════════════════  boom          │ 500
 t=0 home   ▲ trolley ▣                                     t=700 (outreach end)  │
            │         ║ 2 ropes x 2 falls                                         │
            │       ▬▬▬▬ spreader (h = spreader bottom)                           │ 385 top switch
            ║          ║                              ║                           │
            ║          ║  truck lanes                 ║                           │ 300 hSafe
            ║  portal beam (h=160) ════════════════════╣     ▦▦                    │
            ║          ║  ▦ ▦                         ║     ▦▦▦▦  ship (4 rows)   │
 ═══quay deck (h=40)═══╩═════════════════════════════=╩=  ~~~~\________/~~~~     │ 40
             t=179 land-side legs              t=479 sea-side legs              desk = 0
```

| Axis | Coordinate | Range (default) | Home switch |
|---|---|---|---|
| Gantry `g` | along the quay | 5 … 500 mm | `g = 0` (X- endstop, on the land-side bogie) |
| Trolley `t` | across, 0 = backreach end of the boom | 5 … 700 mm | `t = 0` (Y- endstop, on the trolley) |
| Hoist `h` | spreader **bottom** above the desk | 20 … 380 mm | `h = hTop = 385` (Z+ endstop, on the trolley yoke) |

Slots used by the console: backreach 30, 70 · truck lanes 250, 300, 350 · ship rows 550, 590, 630, 670.
Bays (gantry) 100, 250, 400. Quay deck and ship deck are both 40 mm high, so a stack of *n* boxes has its top at
`40 + 30·n`.

## 3. Mechanical design

### 3.1 Frame — 2020/2040 aluminium V-slot

Cut list (all 2020 unless noted; see [`mechanical/README.md`](../../mechanical/README.md) for every bracket and screw):

| Qty | Length | Use |
|---|---|---|
| 2 | 880 mm | quay rails (lie flat on the deck, 300 mm apart) |
| 2 | 290 mm | sills: join the two bogies of one rail |
| 4 | 463 mm | legs |
| 2 | 290 mm | top cross beams (the boom hangs under them) |
| 2 | 280 mm | low portal beams at h = 160 (stacks pass under) |
| 1 | 890 mm **2040** | boom: the trolley's V-wheels run on it |

The boom hangs from the cross beams by two printed hangers on its −Y face, so the trolley (which wraps the
+Y face, top and bottom) can pass the legs.

### 3.2 Gantry travel
* Each leg pair rides on its quay rail on two printed bogies with 4 mini V-wheels each. A GT2 belt is clamped at
  both rail ends and wraps the motor pulley through two idlers (omega drive): no slip, ±0.1 mm repeatable.
* Two motors are needed so the crane does not skew. The CNC shield's **A slot cloned to X** (two jumpers) sends
  the same STEP/DIR to both drivers.
* `gSpm` = 200 steps × 8 microsteps / (20 teeth × 2 mm) = **40.00 steps/mm** → `4000`.

### 3.3 Trolley travel
* A printed trolley plate (90 × 80 mm) on 4 mini V-wheels on the +Y face of the 2040 boom. GT2 belt loop: motor +
  pulley at the boom root (t = 0 end), tensioning idler at the boom tip. Same 40.00 steps/mm (`tSpm 4000`).
* A printed yoke under the boom carries **4 rope sheaves** (Ø20 mm, 623 bearings), two per rope, 42 mm apart.

### 3.4 Hoist — full-rope trolley reeving
The hoist motor stays in the machinery house, so the trolley stays light. Each of the two ropes runs:

```
drum ──► along boom ──► trolley sheave A ──► down to spreader sheave ──► up to trolley sheave B ──► along boom ──► dead-end at boom tip
```

When the trolley moves, one rope span gets longer by exactly what the other loses, so **trolley travel does not
change the hoist height**. With 2 falls the spreader moves half the rope speed.

* Rope: 0.3 mm braided Dyneema fishing line (≈ 8 kg breaking strength).
* Drum: Ø20 mm printed, two compartments (one per rope), on an 8 mm shaft in two 608 bearings.
* Spreader sheaves Ø25.6 mm (pitch) = trolley sheave spacing − trolley sheave diameter, so all four falls hang vertical.
* Worm gear set module 1, **1:20** (steel worm on the motor shaft, brass wheel on the drum shaft). It is
  **self-locking**: with motor power cut the load stays put.
* `hSpm` = 200 × 2 microsteps × 20 (worm) × 2 (falls) / (π × 20) = **254.65 steps/mm** → `25465`.

**Load and torque check** (worst case: 30 g box + 70 g spreader + 25 g magnet, rounded up to 0.15 kg):

| Quantity | Value |
|---|---|
| Weight | 0.15 kg × 9.81 = 1.47 N |
| 4 rope parts carry it → tension per part | 0.37 N |
| Torque at the drum (2 ropes × 0.37 N × 10 mm) | 7.4 mN·m |
| At the motor (÷ 20, worm efficiency 35 %) | **1.1 mN·m** |
| NEMA17 (42 × 40) holding torque | ≈ 400 mN·m → >100× margin |
| Max step rate at `hV = 40 mm/s` | 10 200 steps/s (firmware limit 19 000) |

### 3.5 Spreader and containers
* Spreader: printed frame 145 × 30 mm with 4 corner guide clips that centre it on the box, a **P20/15
  electromagnet** (12 V, 0.2 A, ≈ 2.5 kg holding) in the middle, and a KW12 roller-lever micro-switch whose lever
  reaches through the plate and closes when the spreader rests on something = **landed**. A post on top
  (the striker) trips the hoist-top switch on the trolley yoke.
* Containers: printed 139 × 28 × 30 mm hollow boxes with a 15 mm steel fender washer glued under the roof
  centre (DIN 433 M8, Ø15 × 1.6). ≈ 15 g each. Print them in several colours.
* Cable to the spreader (4 × 28 AWG silicone: magnet ±, switch ±): festoon rings along the boom, then a hanging
  loop from the trolley with a light rubber-band take-up, or a spring "badge reel" mounted on the trolley.

> **Why the magnet is acceptable here:** an electromagnet lets go if its power fails. The firmware never turns it
> off on an E-stop, and the magnet is on the 12 V logic branch that the E-stop does not cut (§4.3). For a heavier
> model, use an *electro-permanent* magnet or a servo twistlock spreader (§9).

## 4. Electronics

### 4.1 Block diagram

```
12 V 5 A PSU ──┬── E-stop pole 2 (NC) ──► VMOT of the CNC shield ──► 4 × A4988/TMC2208 ──► 4 × NEMA17
               │                                                      (X, A=X clone, Y, Z)
               ├── 7–12 V ──► Arduino Uno barrel jack
               └── IRLZ44N MOSFET (gate ◄ D12) ──► electromagnet (with 1N5819 flyback diode)

Arduino Uno + CNC Shield V3
  D2/D5 X step/dir  · D3/D6 Y  · D4/D7 Z  · D8 enable
  D9 X- gantry home · D10 Y- trolley home · D11 Z+ hoist top          (micro-switch to GND, NO)
  A0 Abort ◄ E-stop pole 1 (NC to GND)    · A1 Hold ◄ spreader landed switch
  A2 Resume ◄ local reset push-button     · A3 Coolant ► buzzer       · D13 ► amber beacon LED
  D0/D1 ◄► USB  or  HC-05 (TX→RX direct; Arduino TX → 1 k/2 k divider → HC-05 RX)
```

### 4.2 Bill of materials (indicative prices, 2026, hobby suppliers)

| Item | Qty | ≈ USD |
|---|---|---|
| Arduino Uno R3 (or clone) | 1 | 12 |
| CNC Shield V3 | 1 | 5 |
| Stepper driver A4988 (or TMC2208 for silent running) | 4 | 8 (20) |
| NEMA17 42×40 stepper, 1.5 A | 4 | 40 |
| GT2 6 mm belt 5 m + 20T pulleys (bore 5) ×3 + smooth 20T idlers (bore 3) ×5 | 1 set | 12 |
| 2020 V-slot ≈ 5.4 m + 2040 0.9 m, 24 corner brackets, mini V-wheels ×20 | 1 set | 60 |
| Worm gear set module 1, 1:20 (steel worm bore 5, brass wheel bore 8) | 1 | 8 |
| 12 V electromagnet P20/15 | 1 | 4 |
| IRLZ44N MOSFET module, 1N5819 diode | 1 | 2 |
| KW12 roller-lever micro-switches (3 endstops + landed switch) | 4 | 4 |
| 22 mm mushroom E-stop, **2 NC contacts** | 1 | 6 |
| Push-button, amber LED, active buzzer | 1 each | 2 |
| HC-05 Bluetooth module | 1 | 5 |
| 12 V 5 A power supply | 1 | 12 |
| Dyneema 0.3 mm line, 623 bearings ×6, 608 bearings ×2, 8 mm shaft, M5/M3/M2 screws, T-nuts | — | 15 |
| PETG for the printed parts in `mechanical/stl` (12 containers included) | ≈ 650 g | 15 |
| **Total** | | **≈ 210** (≈ 225 with TMC2208) |

### 4.3 Wiring rules that matter
* **Set the driver current** before connecting motors (A4988: Vref = I × 8 × Rsense; ≈ 0.6 V for 0.75 A).
  The hoist needs very little torque; 0.6 A keeps it cool.
* **Microstepping jumpers:** X/A/Y = 1/8 (MS1+MS2), Z = 1/2 (MS1 only). If you change them, change `gSpm/tSpm/hSpm`.
* **E-stop:** a two-pole NC mushroom. Pole 1 tells the Arduino (fast, controlled stop); pole 2 cuts stepper VMOT.
  The hoist worm holds the load, and the magnet stays powered so nothing falls.
  The sense input is wired NC to GND, so **a broken wire also reads as "stop"** (fail-safe).
* Endstops are NO to GND with the internal pull-ups. Fit them so the switch trips **before** a hard stop:
  gantry and trolley at their `0` end, hoist when the spreader is 5 mm under the trolley.
* HC-05 sits on D0/D1, so **unplug its TX/RX while uploading** firmware.

### 4.4 Power budget
4 motors × 0.75 A (chopper drivers draw less from 12 V than the coil current) ≈ 2 A at peak, magnet 0.2 A,
Uno + HC-05 0.1 A. A 12 V 5 A supply leaves a wide margin.

## 5. Firmware design (`firmware/PortCrane`)

```
Timer1 ISR @ 20 kHz ── phase-accumulator step generator, 3 axes, direct PORTD writes (Uno)
loop()
  ├─ serial line parser ('!' is an immediate E-stop even mid-line)
  ├─ E-stop input, reset button
  └─ every 10 ms:
       landed switch → jog dead-man watchdog → homing state machine → pick&place sequencer
       → per axis: limit switch stop → desired speed (jog / position) → soft limits → interlocks
                   → acceleration ramp → ZV input shaper (gantry, trolley) → step-rate follower
       → beacon, buzzer, periodic @ST status
```

* **Motion:** each axis has a reference trajectory (trapezoidal speed with accel limit and a √(2·a·d) braking
  curve), so position moves stop exactly on target without overshoot.
* **Homing (`$H`)**: hoist first (clears everything), then trolley, then gantry. Each axis is two-pass: fast
  approach, back off, slow approach at `homeV/5`, set the coordinate, back off into the envelope. Repeatability ≈ 0.05 mm.
* **Parameters:** 34 values in EEPROM, editable live with `$SET` (see PROTOCOL.md). RAM use is 45 % of the Uno.

### 5.1 Anti-sway: ZV input shaper
A hanging spreader is a pendulum with period `T = 2π·√(L/g)`. If the trolley's speed command is split into two
half-size copies, the second delayed by **T/2**, the swing started by the first copy is cancelled by the second:

```
v_out(t) = ½·v_ref(t) + ½·v_ref(t − T/2),   L = ropeL0 + (hTop − h)
```

The firmware recomputes `T/2` from the hoist height before each move (up to 0.8 s, i.e. ropes up to 0.63 m).
Moves take `T/2` longer, and the residual swing almost disappears. Measured in the host test (400 mm trolley
move, L = 0.32 m): **7.96 mm swing without the shaper → 0.11 mm with it.** Turn it off with `$SET shaper 0`, or with the
console's *Anti-sway* button, to see the difference.

## 6. Safety design

| Hazard | Protection |
|---|---|
| Runaway / any emergency | E-stop button (hardware, NC, fail-safe) + `!` / `X` from the console. Motion stops at once, latched until released **and** `$RESET` or the local reset button |
| Dropping a container | E-stop keeps holding torque and the magnet; hoist worm is self-locking; **unlock is refused unless the spreader is landed** |
| Dragging a hanging load through the ship's stacks | **Gantry may only travel with the spreader above `hSafe` (300 mm)**; `M` moves that would break this are refused |
| Swinging load hitting the legs | trolley limited to `slowPct` (30 %) below `hSafe`; anti-sway shaper |
| Slack rope / crushing the spreader | lowering stops the instant the landed switch closes |
| Lost link while jogging | jog dead-man: motion ramps to a stop if the console stops repeating `J` for `jogWd` (500 ms) |
| Running into the frame | soft limits with braking curve + hardware limit switches (stop dead) |
| Auto move into something unexpected | `LANDED EARLY` abort if the spreader touches anything above the approach height; `NO LANDING` abort if nothing is found within `overTr` below the expected height |
| Moving before the machine knows where it is | before homing: jog only, at `unhPct` (25 %); `M` and `P` refused |
| Magnet on at power-up | D12 is driven low as the very first line of `setup()` |
| People not noticing motion | amber beacon flashes whenever an axis moves; buzzer on lock/unlock and E-stop |

## 7. Desktop console (`desktop/crane-console.html`)

One HTML file, no install. Open it in **Chrome or Edge** on Windows, macOS or Linux.

* **Simulator** (default): runs the same protocol, including interlocks, landing, auto mode and the anti-sway shaper,
  and draws a swinging spreader. Try everything before the hardware exists.
* **Connect crane**: Web Serial. Pick the Arduino's USB port, or the outgoing COM port of the paired HC-05
  (Windows: Bluetooth settings → More Bluetooth options → COM Ports). The baud rate must match `SERIAL_BAUD` (9600).
* **Driving:** `A`/`D` gantry, `←`/`→` trolley, `↑`/`↓` hoist, `L` lock, `U` unlock, `H` home, `Space` stop,
  `Esc` E-stop. Gamepad: left stick X = gantry, right stick X = trolley, right stick Y = hoist, A = lock, B = unlock,
  Start = stop, Back/Select = E-stop. While a key is held, the console repeats `J g t h` every 120 ms (the dead-man).
* **Automatic moves:** choose a bay, click a stack (pick), click a slot (place), then *Run pick & place*. The console
  works out the landing heights from its container map and sends `P g1 t1 h1 g2 t2 h2`.
* **Parameters** panel reads `$LIST` and writes `$SET`; *Save to crane* stores them in EEPROM.

## 8. Build, calibrate, commission

1. **Frame:** assemble the legs, beams and boom; check the boom is level and the legs are square (diagonals equal).
2. **Drives:** fit belts, tension them until they twang. Fit the worm, drum and ropes; reeve as in §3.4.
3. **Electronics:** set the microstep jumpers and Vref *before* plugging in motors. Wire the E-stop and switches.
4. **Upload:** `arduino-cli compile -b arduino:avr:uno firmware/PortCrane` and upload (HC-05 unplugged).
5. **First power-up**, motors disconnected: open the console, *Connect crane*, check `@INFO PORT-CRANE 1.0`.
   Press each switch and watch the `lim=` and `ld=` fields in `$ST`; press the E-stop → `ESTOP`.
6. **Directions:** jog each axis slowly (it is limited to 25 % before homing). If one moves the wrong way:
   `$SET gInv 1` (or `tInv`, `hInv`), then `$SAVE`.
7. **Home:** `$H`. The hoist goes up first. Keep a hand on the E-stop the first time.
8. **Steps per mm:** `M * 105 *` then `M * 605 *`; measure the real trolley travel *d*.
   New `tSpm = tSpm × 500 / d`. Do the same for the gantry and the hoist (the hoist gets a ruler taped to a leg).
9. **Heights:** lower the empty spreader onto the deck. `$ST` should show `h≈40`. If not, adjust `hTop`
   (the height reported at the top switch), then `$SAVE`.
10. **Pendulum length:** with the spreader at the top, measure trolley sheave → spreader centre of mass and set `ropeL0`.
    Jog the trolley and stop sharply; with the shaper on, the swing should be barely visible.
11. **Auto test:** put one container on a quay slot, plan *quay → ship row* in the console and run it.

## 9. Verified so far, and next steps

`firmware/test/crane_test.cpp` compiles the real firmware for a PC and runs it against a simulated crane with
switches, containers and a pendulum. All 44 checks pass: homing accuracy, soft limits, dead-man, interlocks, slowed
trolley, slack-rope stop, unlock rules, a full ship-to-quay transfer, `NO LANDING` / `LANDED EARLY` aborts, shaper
effectiveness, E-stop latch, `!` and parameters. CI compiles the firmware for Uno and Mega and runs these tests.
The console was exercised in headless Chromium (homing and a full auto transfer in simulator mode).
**Not yet tested on physical hardware.** Expect to tune speeds, accelerations and `ropeL0` on the real build.

Possible upgrades:
* **Twistlock spreader:** 4 printed twistlocks turned by one SG90 servo through a linkage, with a "locked" switch.
  This holds mechanically, like the real thing, and allows heavier containers.
* **Load cell** (HX711) in the rope dead-end: overload cut-out and "container really picked up" check.
* **Boom hoist:** the real STS boom lifts for ships to berth; a fourth stepper on the shield's A slot (needs a Mega or
  freeing the A clone) and a winch.
* **Handheld wireless remote:** a second Arduino with two joysticks and an nRF24L01, sending the same `J` lines.
* **Container IDs:** RFID tags in the boxes and a reader on the spreader for a real "yard inventory".
* **Phone control:** the `J`/`L`/`P` protocol is plain text, so it can be added to the existing Android app as a new robot profile.

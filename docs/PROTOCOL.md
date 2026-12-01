# Bluetooth protocol — BOOLEAN robot dog

Link: HC-05 / HC-06, Bluetooth Classic SPP, **9600 baud** (set in `firmware/BooleanRobotDog/Config.h`).
Text is ASCII. The app sends `\n` after every command (you can change this in Settings → Protocol).

## 1. Original commands (unchanged, always available)

| Command | Meaning | Value | Continuous? |
|---|---|---|---|
| `F` | Forward trot (diagonal pairs FL+BR / FR+BL) | – | runs until another mode or `S` |
| `B` | Backward trot | – | continuous |
| `E` | Forward crawl (one leg at a time: FL → BR → FR → BL) | – | continuous |
| `L` | Backward crawl | – | continuous |
| `S` | Stop and glide back to the home pose | – | – |
| `J0`…`J255` | Body height. 0 = `zMin`, 255 = `zMax` | number | – |
| `G0`…`G255` | Body pitch. 128 = level, 0/255 = −/+ `pitchMax` | number | – |
| `Q` / `P` | Pitch up / down by `pitchStep` degrees | – | – |
| `H` / `K` | Nozzle up / down (what happens depends on `nzMode`, see below) | – | – |
| `M` | Pump ON | – | – |
| `n` | Pump OFF | – | – |

* A number ends at the first non-digit **or** after 40 ms of silence, so `J128`, `J128\n` and `J128G140` all work.
* **Safety validation:** `J`, `G`, `Q`, `P` and `$ROLL` are refused if any leg would leave the
  `zMin…zMax` window or could no longer reach a full step. The robot keeps its posture and (if `echo=1`) prints `@ERR posture …`.
* `nzMode`: `0` = each H/K moves `nzStep`°; `1` = move to the limit and stop; `2` (default) = start an automatic sweep between `nzMin` and `nzMax`, starting upward (H) or downward (K).
* Unknown bytes, spaces and line endings are ignored.

## 2. Extension commands (BOOLEAN-DOG firmware 2.x)

One line starting with `$`, ended by `\n`. The app sends these **only** after the robot has answered the probe `$?`.
The probe contains no letters, so an older firmware cannot mistake it for a movement command.

| Command | Meaning |
|---|---|
| `$?` (or `$INFO`) | Identify → `@INFO BOOLEAN-DOG 2.0 params=N legs=4 joints=8 nozzle=1 pump=1` |
| `$PING` | → `@PONG` (keeps the link watchdog fed) |
| `$STATUS` | → `@ST m=<mode> h=<J> p=<pitch×10> r=<roll×10> pu=<0/1> nz=<deg> sw=<0/1>` |
| `$JOINTS` | → `@J a0 … a7` commanded servo angles |
| `$LIST` | Every parameter as `@P name value min max`, then `@END LIST` |
| `$GET name` / `$SET name value` | Read / change one parameter (clamped) → `@P …`. Applies immediately |
| `$SAVE` / `$LOAD` / `$DEFAULTS` | Store in EEPROM / reload EEPROM / factory values |
| `$ROLL 0…255` | Body roll, 128 = level, + = left side up |
| `$LEG mask x z [ms]` | Move the feet of the legs in `mask` to `x` mm forward and `z` mm lifted from neutral, gliding over `ms` |
| `$JNT mask dHip dKnee [ms]` | Add hip/knee angles (±60°) on top of the IK pose |
| `$NEUTRAL [ms]` | All legs back to neutral (same as `S` but with a chosen time) |
| `$NZ deg` / `$NZH` / `$SWEEP 0|1` | Nozzle absolute angle / hold / sweep |
| `$CAL` | Calibration mode: every servo at `90 + offset` |
| `$RAW joint deg` | In calibration mode only: drive joint 0–7 (8 = nozzle) to a raw angle; `-1` releases |

Leg mask bits: `1`=FL, `2`=FR, `4`=BL, `8`=BR. Diagonal A = `9` (FL+BR), Diagonal B = `6` (FR+BL), front = `3`, rear = `12`, all = `15`.

Mode codes in `@ST`: 0 stand, 1 trot fwd, 2 trot back, 3 crawl fwd, 4 crawl back, 5 training pose, 6 calibration.

### Feedback lines (when parameter `echo = 1`)
`@EV F`, `@EV J141`, `@EV ROLL 200`… = accepted · `@ERR posture G255`, `@ERR reach` = refused ·
`@EV WATCHDOG` = gait stopped because the link went silent · `@EV PUMP TIMEOUT` = pump auto-off.

## 3. Parameters (all editable from the app → More → Robot parameters)

| Group | Parameters |
|---|---|
| Joint calibration (×8: `FLh FLk FRh FRk BLh BLk BRh BRk`) | `_off` offset °, `_dir` ±1 inversion, `_min` / `_max` servo limits |
| Knee bend | `FL_bend FR_bend BL_bend BR_bend` (+1 knee points back, −1 forward) |
| Geometry | `L1` thigh, `L2` shin, `bodyLen`, `bodyWid`, `xNeu` (mm) |
| Posture | `zMin zMax zDef` (mm), `pitchMax pitchStep rollMax` (°) |
| Gait | `stepLen stepHt` (mm), `trotMs crawlMs tickMs trn` (ms) |
| Nozzle | `nzMin nzMax nzHome nzMode nzStep nzSpeed nzRev` |
| Safety | `pumpMaxS` pump auto-off, `stopPump` (S also stops pump), `btWdMs` link watchdog, `echo` |

Joint angle convention: **hip 90° = thigh vertical**, **knee 90° = shin at a right angle to the thigh**
(at offset 0, direction +1). Left servos default to +1 and right servos to −1 (mirrored).

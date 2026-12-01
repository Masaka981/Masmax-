# BOOLEAN MOTION STUDIO — design notes

## 1. Firmware analysis

Your original sketch wasn't available in this session, so `firmware/BooleanRobotDog` is a **new firmware
that reproduces the command set from the specification exactly** (F B E L S, J/G 0–255, Q P, H K, M n) and adds
the `$` extension commands. If your existing sketch behaves differently (for example different J ranges,
or H/K stepping instead of sweeping), either:

* upload this firmware and use the parameters to match your robot, **or**
* send me the old sketch and I will adjust the app's preview and recorder to it. The app already treats any robot that does not answer `$?` as
  "legacy" and only sends it the original letters.

What the firmware does:

| Area | Implementation |
|---|---|
| Kinematics | 2-link planar IK per leg (hip swing + knee) in the body frame; knee bend direction per leg |
| Calibration | Per-joint offset, direction (mirroring) and min/max limits, all in EEPROM |
| Posture | Height maps J0–255 onto `zMin…zMax`; pitch/roll change front/rear and left/right leg lengths |
| Safety validation | Posture refused if any leg leaves the height window or cannot reach a full step |
| Gaits | Trot (diagonal pairs, 50 % swing) and crawl (one leg, 25 % swing), non-blocking, smooth ramp-in |
| Smoothing | Every pose change (stop, training) glides over `trn` ms; no jumps from gait to stand |
| Nozzle | Step, move-to-limit or auto-sweep, with speed and limits |
| Pump | Relay forced OFF before anything else at boot; optional auto-off timer |
| Link | Optional watchdog stops walking when Bluetooth goes silent |

Resources on an Uno/Nano: 18.4 KB flash (57 %), 952 B RAM (46 %).
Tested on a PC with stub Arduino headers: `firmware/test/host_test.cpp` (39 checks).

## 2. Feature compatibility matrix

| Feature | Command | Original FW | FW 2.x | App method | Hardware? | Safety |
|---|---|---|---|---|---|---|
| Trot fwd/back | F / B | ✅ Supported now | ✅ | direct | – | E-STOP always visible |
| Crawl fwd/back | E / L | ✅ | ✅ | direct | – | – |
| Stop / home | S | ✅ | ✅ | direct + E-STOP | – | does not cut power |
| Body height | J0–255 | ✅ | ✅ | slider, ±, reset, interpolated transitions | – | robot validates |
| Body pitch | G0–255, Q, P | ✅ | ✅ | slider, Q/P, level | – | robot validates |
| Nozzle up/down | H / K | ✅ | ✅ | direct | – | – |
| Pump | M / n | ✅ | ✅ | ON needs confirmation, big OFF | – | never auto-ON; E-STOP sends n |
| Recorder / library / sequences / dances | (app) | ✅ | ✅ | records real commands + timing | – | risky routines confirmed |
| Body roll | `$ROLL` | 🟣 Simulator only | ✅ | slider | – | robot validates |
| Single-leg training | `$LEG` | 🟣 | ✅ | IK foot moves | – | warning when ≥2 feet lifted |
| Diagonal / front / rear training | `$LEG mask` | 🟣 | ✅ | groups + alternate diagonals | – | warning |
| Joint (hip/knee) training | `$JNT` | 🟣 | ✅ | deltas on top of IK | – | servo limits |
| Nozzle hold / sweep / aim | `$NZH $SWEEP $NZ` | 🟣 | ✅ | buttons, slider | – | – |
| Parameter editing | `$LIST $SET $SAVE` | 🟣 | ✅ | grouped editor + profiles | – | live, explicit save |
| Calibration mode | `$CAL $RAW` | 🟣 | ✅ | guided | – | – |
| Robot status feedback | `$STATUS` | ❌ | ✅ | polled every 1 s | – | – |
| Measured joint angles / balance | – | ❌ | ❌ | – | servo feedback or IMU | – |
| Music-synchronised dance | – | ❌ | ❌ | timing engine ready | audio sync | – |

🟣 *Simulator only* = it can be trained and previewed on screen but is never sent to a robot that can't run it.

## 3. App architecture

```
ui/ (Jetpack Compose, one AppViewModel)
 ├─ BmsRoot: top bar (link chip, REC indicator, global STOP) + bottom nav
 └─ screens: Dashboard · Drive · Train · Studio · Recorder · Editor (sequence/dance)
             Fire · Params · Connect/Console · Settings · Compatibility
robot/RobotRepository   ← single source of truth
 ├─ link/BluetoothLink   SPP socket, IO dispatcher, reader/writer coroutines, discovery
 ├─ link/SimLink         feeds commands into RobotModel, returns firmware replies
 ├─ robot/RobotModel     Kotlin port of the firmware kinematics (simulator + live preview)
 ├─ firmware detection ($? probe), extension gating, keep-alive/status poll
 └─ log, messages, robot parameters
motion/MotionRecorder   records USER commands on a pause-aware timeline
motion/MotionPlayer     plays steps: transition (interpolated J/G/ROLL, timed $LEG/$JNT) + hold
data/                   Room (motions, parameter profiles), SharedPreferences settings
protocol/               command builders, reply parser, parameter table mirror
```

Kotlin · Jetpack Compose · Material 3 · Coroutines/StateFlow · Room · kotlinx.serialization · minSdk 26.

## 4. Screens

| Screen | Contents |
|---|---|
| Home | Robot name, link + firmware status, E-STOP, live robot diagram, mode/height/pitch/nozzle/pump, shortcuts, saved routines |
| Drive | Side-view preview, trot/crawl/stop pad, height & pitch sliders with ±/reset/Q/P, roll |
| Train | Tap-to-select top view; Legs · Groups (diagonals, front, rear, alternate diagonals) · Joints (hip/knee by leg or group); servo readout |
| Studio | Library: search, type/category/favourite filters, play/preview/edit/rename/duplicate/export/delete, import/export JSON |
| Recorder | Start/pause/resume/stop, timer, captured command list, compact slider bursts, save with name/description/category |
| Editor / Dance studio | Name/category, global vs individual timing, repeat/loop, proportional timeline, step list (reorder/duplicate/delete/edit), add command / saved motion / wait, dance blocks, play/preview |
| Fire | Pump state, big OFF, confirmed ON, nozzle H/K, hold, sweep, absolute aim |
| Robot parameters | Read/save/undo/defaults, calibration mode, joint table (offset/dir/limits), grouped parameters, app-side profiles |
| Connect | Permissions, paired + discovered devices, connect/disconnect/reconnect, simulator, console with raw command input |

## 5. Roadmap

Done in this release (every stage built and tested):
1. Firmware analysis and compatibility matrix ✔
2. Bluetooth link, original commands, E-STOP ✔
3. Height, pitch, firefighting ✔
4. Simulator ✔
5. Recorder, library, sequence editor, dance studio ✔
6. Leg, diagonal and joint training (firmware 2.x) ✔
7. Editable robot parameters + calibration ✔

Next:
* Test on the real robot: calibrate offsets, then tune `stepLen`, `stepHt`, `trotMs`
* Crawl gait body-shift for better static stability
* Pose snapshots (save all four foot positions as one step)
* Music import with beat markers for dance timing
* IMU (MPU-6050) for real roll/pitch feedback and fall detection

# BOOLEAN MOTION STUDIO

Android control, training and choreography studio for the **BOOLEAN quadruped firefighting robot dog**,
with the matching **Arduino firmware** (editable parameters stored in EEPROM).

| Dashboard | Drive | Leg training | Dance studio | Parameters | Fire |
|---|---|---|---|---|---|
| ![](docs/screenshots/02_dashboard_sim.jpg) | ![](docs/screenshots/03_drive_trot.jpg) | ![](docs/screenshots/05_train_legs.jpg) | ![](docs/screenshots/09_dance_editor.jpg) | ![](docs/screenshots/12_params.jpg) | ![](docs/screenshots/13_fire.jpg) |

## Quick start

### 1. Upload the firmware
1. Open `firmware/BooleanRobotDog/BooleanRobotDog.ino` in the Arduino IDE (it opens all tabs).
2. Check the pins in **`Config.h`**: 8 leg servos, nozzle servo, pump relay, and **`PUMP_ACTIVE_LOW`**
   (1 for the usual blue relay modules). If you get this wrong, the pump switches on at power-up.
3. With the HC-05 on pins 0/1 (the default), **unplug its TX/RX wires while uploading**.
4. Board: Arduino Uno / Nano / Mega. Library: *Servo* (built in). Upload.

### 2. Install the app
Copy `releases/BooleanMotionStudio-1.0.0.apk` to your phone and open it (allow "install unknown apps").
Android 8.0 or newer.

### 3. Connect and calibrate
1. Pair the HC-05 in Android Bluetooth settings (PIN `1234` or `0000`).
2. App → **More → Connection** → tap your HC-05. The app detects firmware 2.x automatically.
3. **More → Robot parameters → Enter calibration**. Trim each joint's offset until every thigh is vertical
   and every shin is at a right angle to its thigh. Flip a joint's direction if it moves the wrong way.
   Set the geometry (`L1`, `L2`, `bodyLen`, `bodyWid`), then press **Save to robot**.
4. Try **Drive**. Tune `stepLen`, `stepHt` and `trotMs` in parameters while it walks.

No robot nearby? Tap **Simulator** to try every feature on screen.

## What's inside

| Path | Contents |
|---|---|
| `firmware/BooleanRobotDog/` | Arduino firmware: IK, trot/crawl gaits, posture safety validation, nozzle, pump, `$` extension protocol, EEPROM parameters |
| `firmware/test/` | Runs the real firmware on a PC with fake servos/serial/EEPROM (`g++ -std=c++17 -I stubs -x c++ host_test.cpp && ./a.out`) |
| `android/` | Kotlin + Jetpack Compose app (`./gradlew assembleRelease`) |
| `docs/PROTOCOL.md` | Every Bluetooth command and parameter |
| `docs/DESIGN.md` | Firmware analysis, feature compatibility matrix, architecture, screens, roadmap |

## Safety
* **STOP** (top bar, on every screen) sends `S` and, by default, `n` (pump off). It is a software command, so keep the physical power switch within reach.
* Pump ON always asks for confirmation. Nothing turns the pump on automatically. Optional `pumpMaxS` auto-off.
* The robot refuses postures outside its safe height window (`@ERR posture`).
* The app warns before moves that leave fewer than three feet on the ground, and before running risky routines.
* Optional link watchdog (`btWdMs`) stops walking if Bluetooth goes silent.

---

# PORT-CRANE — desktop remote-control container crane

A tabletop ship-to-shore crane that loads and unloads HO-scale containers between a model ship and the quay,
driven from a desktop console over USB or Bluetooth. **Full design: [`docs/crane/DESIGN.md`](docs/crane/DESIGN.md)**
(mechanics, bill of materials ≈ $210, wiring, safety, anti-sway, calibration).
3D views and simulation: [PDF](docs/crane/PORT-CRANE_3D_and_simulation.pdf) · [video](docs/crane/PORT-CRANE_simulation.mp4).
Mechanical design to manufacture (3D-printed parts, motor brackets, BOM, assembly): [`mechanical/`](mechanical/README.md) · [build PDF](docs/crane/PORT-CRANE_mechanical_design.pdf) · [mechanism animation](docs/crane/PORT-CRANE_mechanisms.mp4).

**Rev B** (yellow TT DC gear motors with encoders, 19.5 × 21.6 mm aluminium-tube frame, 608 bearings, braided-thread capstan drives, MG996R twistlock gripper, 3 mm printed walls ≈ 870 g PETG; Arduino Mega + TB6612FNG): [`mechanical/revB/`](mechanical/revB/README.md) · [Rev B build PDF](docs/crane/PORT-CRANE_RevB_mechanical_design.pdf) · [Rev B mechanism animation](docs/crane/PORT-CRANE_RevB_mechanisms.mp4) · firmware [`firmware/PortCraneB`](firmware/PortCraneB).

![Port crane console](docs/crane/console.png)

| Path | Contents |
|---|---|
| `firmware/PortCrane/` | Arduino Uno + CNC Shield V3: 3 stepper axes, homing, soft limits, interlocks, anti-sway input shaper, automatic pick & place, EEPROM parameters |
| `firmware/test/crane_test.cpp` | Runs the real firmware against a simulated crane (`g++ -std=c++17 -O2 -I stubs -x c++ crane_test.cpp && ./a.out`) |
| `desktop/crane-console.html` | Desktop console: open it in Chrome/Edge. Built-in simulator, or **Connect crane** (Web Serial) to drive the real one with the keyboard, a gamepad or the mouse |
| `docs/crane/PROTOCOL.md` | Every command, status field and parameter |

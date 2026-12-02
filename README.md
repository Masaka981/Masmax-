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
| `hardware/masmax-servo-controller/` | **MASMAX six-axis servo controller PCB** for a robotic arm (Nano + 6 x MG996R + HC-05, 2-layer 2 oz): KiCad project, Gerbers, BOM, PDFs, 3D, calculations, verification report, Proteus guide - see its [README](hardware/masmax-servo-controller/README.md) |
| `firmware/MasmaxArmController/` | Firmware for that arm controller (serial/Bluetooth commands, staggered servo start, slew limiting); host tests in `firmware/test_arm/` |

## Safety
* **STOP** (top bar, on every screen) sends `S` and, by default, `n` (pump off). It is a software command, so keep the physical power switch within reach.
* Pump ON always asks for confirmation. Nothing turns the pump on automatically. Optional `pumpMaxS` auto-off.
* The robot refuses postures outside its safe height window (`@ERR posture`).
* The app warns before moves that leave fewer than three feet on the ground, and before running risky routines.
* Optional link watchdog (`btWdMs`) stops walking if Bluetooth goes silent.

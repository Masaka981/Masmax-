# 5. Setup and tests

## Try it with no hardware

Open `dist/smart-ambulance-demo.html` in any browser, phones included. It holds the whole app and a simulated ambulance.

With the edge server ([Node.js](https://nodejs.org) 20 or newer):

```bash
cd smart-ambulance
npm install
npm start            # then open http://localhost:8080
```

## With the Arduinos

1. In the Arduino IDE, open `firmware/AmbulanceChassis/AmbulanceChassis.ino`. Check `Config.h`. Upload to the vehicle.
2. Open `firmware/CityTrafficLights/CityTrafficLights.ino`. Upload to the second Uno.
3. Find the ports and start:

```bash
npm start -- --list
npm start -- --vehicle /dev/ttyUSB0 --lights /dev/ttyACM0     # Windows: COM3, COM4
```

Close the Serial Monitor first: only one program can use a port. In Chrome or Edge you can also choose **Arduino on USB** in the app,
without the server; the physical traffic lights then stay flashing red.

## First power-up

Do this in order, with the pushrods **disconnected** until step 4.

| Step | Do | Expect |
|---|---|---|
| 1 | Serial Monitor at 115200, Newline | `I,READY`. If `I,NO_DECK_IMU`: check SDA, SCL, AD0 |
| 2 | Lift the left side of the chassis | Fields 2 and 4 of `T` go up. Else turn the IMU |
| 3 | Lower the nose | Fields 3 and 5 go up |
| 4 | Send `STAB,0`, fit horns level, connect the pushrods, model on a level table, send `CAL` | `I,CAL_OK` |
| 5 | Send `STAB,1` and tilt the chassis slowly | The deck stays level. If it tilts **further**, switch off and flip `ROLL_DIR` or `PITCH_DIR` |
| 6 | Roll the model 500 mm along a ruler after `RESET` | Field 10 reads 490–510. Else correct `WHEEL_DIAMETER_MM` |
| 7 | Send `STAT` after a minute | Below 10000 µs |

**Tuning.** Deck shakes: lower `LEAD_S`, then `LEVEL_KI`. Deck lags: raise `LEAD_S` in steps of 0.01. Servos buzz: raise
`DEADBAND_DEG`.

## Phone as GPS

Browsers share GPS only on `https` or `localhost`. Choose one:

- **Android with a USB cable (simplest):** enable USB debugging, run `adb reverse tcp:8080 tcp:8080`, open
  `http://localhost:8080/phone.html` on the phone.
- **Wi-Fi or iPhone:** make a certificate the phone trusts, for example with [mkcert](https://github.com/FiloSottile/mkcert), then
  `npm start -- --host 0.0.0.0 --cert certs/cert.pem --key certs/key.pem`.

`--host 0.0.0.0` opens the server to everyone on the network **without a password**. Use a network you trust.

Add `--no-sim` when the phone is the only vehicle. With the Arduino connected, choose **Phone GPS** under *Position from*. Place the
city over your street at the bottom of the app first. Have someone else walk or drive; never handle the phone while driving.

## Tests

```bash
npm test                   # city, protocol, signals, whole trips, and firmware/build in an emulated Uno
firmware/test/run.sh       # control math, then recompiles all three sketches and tests them the same way
hardware/build.sh          # STL export and clash check at full tilt
npm run build              # rebuild dist/ after changing app/ or core/
```

Checked so far: software, compiled firmware in emulation, and CAD. **Not checked: real servos, sensors, LEDs, printed parts, Bluetooth or a
phone outdoors.** The table above is the plan for that.

## Safety

This is a tabletop model. Do not carry people or medical equipment on it or connect it to real traffic signals. Keep fingers
clear of the linkage, and disconnect the battery before touching it.

# 3. Telemetry protocol

Plain text lines over USB serial (or an HC-05, same wires), 115200 baud, 8N1. Every line the Arduinos send ends in
`*hh`: the XOR of all characters before the `*`, as two hex digits. You can read it in the Arduino Serial Monitor.

## Vehicle → server

**`T`, telemetry, 20 times a second**

`T,3485,0.12,-0.05,4.10,1.02,0.21,0.64,-4.0,-1.1,250,80,1,170,7*hh`

| # | Field | Unit |
|---|---|---|
| 1 | Time since start | ms |
| 2, 3 | Deck roll, pitch | degrees |
| 4, 5 | Chassis roll, pitch | degrees |
| 6, 7 | Deck, chassis vibration | m/s² RMS |
| 8, 9 | Commanded deck roll, pitch relative to the chassis | degrees |
| 10 | Distance along the route | mm |
| 11 | Speed | mm/s |
| 12, 13 | Next crossing (0 = none), distance to its stop line | id, mm |
| 14 | Flags, added up: 1 leveling on, 2 deck IMU found, 4 chassis IMU found, 8 virtual drive, 16 external position | |

Signs: +roll = left side up, +pitch = nose down. Vibration is the unweighted RMS above about 1 Hz. The sensor
filter cuts it off near 44 Hz. Use it to compare runs, not as an ISO 2631 comfort value.

**`V`, simulated V2X message**: `V,<ms>,<crossing>,REQ|CLR,<distance mm>,<arrival ms or -1>*hh`

`REQ` is sent once when the stop line is 400 mm away (`TRIG` changes this), `CLR` once the ambulance has left the crossing.

**`I`, information**: `READY`, `NO_DECK_IMU`, `NOT_CALIBRATED`, `MOVED_AT_START`, `CAL_OK`, `CAL_FAILED`, `OK_…`, `ERR_…`.

## Server → vehicle

The checksum is optional here, so you can type commands by hand.

| Command | Meaning |
|---|---|
| `STAB,0` / `STAB,1` | Deck leveling off / on |
| `CAL` | Store the present position as level. Stand still for 2 s |
| `RESET` | Back to the start of the route |
| `SRC,ENC` / `SRC,SIM` / `SRC,EXT` | Position from the wheel sensor / a virtual 80 mm/s drive / the phone |
| `TRIG,400` | Trigger distance in mm, 50 to 2000 |
| `RUN,0` / `RUN,1` | Stop / start the virtual drive |
| `STAT` | Slowest control loop so far, in µs |
| `PING` | Answers `I,AMBULANCE_1` |
| `POS,<mm>,<mm/s>` | Phone position (sent by the server in `EXT` mode) |
| `SIG,<crossing>,<R, Y or G>` | Colour the ambulance faces (sent by the server) |

The wheel sensor counts pulses only and cannot see direction. Rolling backwards also counts forward, so send `RESET` after moving the model back.

## Server → traffic lights

`L,<crossing>,<east-west>,<north-south>*hh`, for example `L,1,G,R*hh`. The checksum is required. Sent on every change and at
least once a second. After 3 s without one, that crossing flashes red.

## App ↔ server

WebSocket at `/ws`, JSON. The server sends `{"type":"state", …}` 20 times a second. The app and phone send:

```json
{ "cmd": "line", "line": "STAB,1" }
{ "cmd": "priority", "on": true }
{ "cmd": "origin", "lat": 52.4712, "lng": 13.3935 }
{ "cmd": "phone", "fix": { "lat": 52.4712, "lng": 13.3935, "accuracy": 5, "speed": 8.3, "roll": 1.2, "pitch": 0.4, "vib": 0.3 } }
```

## Using an HC-05 at 9600 baud

Factory HC-05 modules use 9600 baud, which cannot carry 20 lines a second. Either set the module to 115200 with
`AT+UART=115200,0,0`, or set `SERIAL_BAUD = 9600` and `TELEMETRY_HZ = 5` and start the server with `--baud 9600`.
Pair it with the computer and pass its serial port as `--vehicle`.

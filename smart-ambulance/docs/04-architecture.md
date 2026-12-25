# 4. Architecture and data flow

```mermaid
flowchart LR
  subgraph Vehicle
    IMU[2 x MPU-6050] --> UNO[Arduino Uno<br/>filter, leveling, trigger]
    WHEEL[Wheel sensor] --> UNO
    UNO --> SERVO[2 servos<br/>patient deck]
    PHONE[Phone<br/>GPS, tilt]
  end
  subgraph Edge[Edge server, a laptop]
    ENGINE[Engine<br/>position, signal control]
  end
  subgraph Road[Traffic signals]
    CITY[Arduino Uno<br/>18 LEDs]
  end
  UNO -- "1. T telemetry, V request" --> ENGINE
  PHONE -- "position over Wi-Fi" --> ENGINE
  ENGINE -- "2. L colours" --> CITY
  ENGINE -- "3. SIG colour ahead" --> UNO
  ENGINE <-- "WebSocket" --> APP[App<br/>map, charts, data flow]
```

## One priority request

```mermaid
sequenceDiagram
  participant V as Ambulance
  participant E as Edge server
  participant S as Traffic signal
  V->>E: T telemetry, 20 a second
  Note over V: stop line 400 mm away
  V->>E: V,REQ crossing 1
  Note over E: other road: min. green 2 s, yellow 2 s, all red 1 s
  E->>S: L colours at each step
  E->>V: SIG,1,G
  Note over V: LED on, drive through
  V->>E: V,CLR crossing 1
  E->>S: back to the normal cycle
```

## Decisions

| Decision | Reason |
|---|---|
| Leveling and the trigger run on the Arduino | They keep working if the server or link fails |
| Signals are decided on the server | One place holds the safety rules |
| Priority never skips yellow, all-red or the minimum green | Cross traffic must be able to stop. Tested with random requests |
| Worst case from request to green is 5 s in normal running, so the trigger is 400 mm | At 80 mm/s that is 5 s. Push faster and you may see red: raise `TRIG` |
| Priority ends after 40 s without `CLR` | A lost vehicle must not block a road |
| The same `core/` code runs in Node and the browser | The app can run the full demo without a server |
| Telemetry and requests only, no patient data | Phase 1 is transport only |

## Swapping the map

`app/map-providers.js` has two classes with the same methods. Leaflet with OpenStreetMap is the default and needs no key.
For Google Maps, set this in `app/config.js`:

```js
mapProvider: 'google', googleMapsKey: 'your key'
```

The Google adapter has been run only against a stand-in for Google's API, **not with a real key**. Restrict the key to your site,
and replace `DEMO_MAP_ID` with your own map ID for anything beyond testing. OpenStreetMap's public tile server is for light use; choose a tile provider before a wide release.

## Not real V2X

`REQ`, `CLR` and `SIG` imitate the roles of the standard SRM, SSM and SPaT messages. There is no radio, no
encryption, no vehicle authentication and no password on the server. Real signals need the road authority, certified equipment and
signed messages.

## Later phases

1. **1b:** drive motor and steering, ESP32 for Wi-Fi, two vehicles.
2. **2:** full-size sensor logging with GNSS on a private site, without touching signals.
3. **3:** signal priority trial with a road authority. Medical systems are a separate, regulated project.

# Smart ambulance prototype, Phase 1

A 1:18 tabletop ambulance with a self-leveling patient deck, a mock city whose traffic lights turn green for it, and a live
app. Phase 1 covers patient **transport** only, with no medical systems.

![Model with body](hardware/drawings/with-body.png)

**Try it now:** open [`dist/smart-ambulance-demo.html`](dist/smart-ambulance-demo.html) in a browser. No hardware needed.

| Read | For |
|---|---|
| [1. Hardware](docs/01-hardware.md) | Chassis, leveling linkage, wiring, phone as GPS |
| [2. Demo city](docs/02-demo-city.md) | Board plan, traffic lights, how to present it |
| [3. Telemetry protocol](docs/03-telemetry-protocol.md) | Every message and command |
| [4. Architecture](docs/04-architecture.md) | Data flow, design decisions, Google Maps, limits |
| [5. Setup and tests](docs/05-setup-and-tests.md) | Upload, first power-up, tuning, tests |
| [6. Steady bed](docs/06-steady-bed.md) | Separate 1:6 model of a stretcher held steady by two MPU-6050s and three servos: build, wire, measure |

| Folder | Contents |
|---|---|
| `hardware/` | CAD source, STL files, parts list, drawings |
| `firmware/AmbulanceChassis/` | Vehicle: IMUs, leveling, telemetry, V2X trigger. Settings in `Config.h` |
| `firmware/CityTrafficLights/` | LED traffic lights |
| `firmware/BedStabilizer/` | Steady bed: leveling, leaning against braking, built-in measuring test |
| `tools/bed-monitor.html` | Steady bed: live view, arm setup and measured results over USB |
| `firmware/build/` | Compiled sketches for the Uno, rebuilt by `firmware/test/run.sh` |
| `core/` | City, protocol, signal control, simulator: shared by server and app |
| `server/` | Edge server and single-file build |
| `app/` | Web app and phone page |

**Status:** the software, the compiled firmware (in an emulator) and the CAD are tested. Nothing has been built or run on real
hardware yet.

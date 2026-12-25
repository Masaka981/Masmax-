# Hair braiding machine

A handheld, 3D-printed machine that makes a three-strand plait. Two rotors take turns swapping three hair tubes.

![Assembled machine](docs/assembled.png)

> **Untested first design.** The geometry was checked in CAD and the firmware in a simulation. Nobody has printed
> or used one yet. Have someone qualified check it, and prove it on a wig before it goes near anyone's head.

| Folder | What's in it |
|---|---|
| [`docs/Hair_Braider_Manual.pdf`](docs/Hair_Braider_Manual.pdf) | Exploded view, parts lists, technical data, assembly, wiring, setup, use and safety |
| [`docs/assembly_video.mp4`](docs/assembly_video.mp4) | Animated assembly, 99 seconds, no sound |
| [`docs/gear_motion.mp4`](docs/gear_motion.mp4) | How motion passes from motor to hair tubes, 51 seconds, no sound |
| `stl/` | One STL per printed part, already the right way up, no supports |
| `cad/` | STEP model of the whole machine, and two ready-to-slice 3MF plates |
| `firmware/HairBraider/` | Arduino Nano sketch |

## Print list

| STL | Copies | Walls / infill |
|---|---|---|
| `housing`, `base` | 1 each | 4 / 25% |
| `cover` | 1 | 3 / 20% |
| `rotor` | 2 | 4 / 40% |
| `carrier` | 3 | 4 / 40% |
| `hair_tube` | 3 | 3 / 100%, 0.16 mm layers, brim |
| `pinion` | 2 | 4 / 100%, 0.12 mm layers |
| `threading_hook` | 1 | 4 / 100% (not in the 3MF plates) |

PETG, 0.4 mm nozzle, about 225 g. Print one rotor and one carrier first to check the fit.

![Exploded view](docs/exploded_view.png)

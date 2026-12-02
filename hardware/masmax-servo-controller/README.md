# MASMAX six-axis servo controller (rev A)

One two-layer, 2 oz copper PCB that carries an Arduino Nano (classic, 5 V),
six MG996R servo outputs, an HC-05 Bluetooth socket, a fused 6 V servo
rail and an LT1763-5 logic supply.

![3D view](outputs/3d/masmax_3d_front_left.png)

| | |
|---|---|
| Board | 110 x 81 mm, 2 layers, **1.2 mm** FR4, **2 oz** copper, HAL lead-free, 4 x M3 |
| Input | regulated 6.0 V DC, XT60PW-M (keyed), 20 A ATO fuse, SMBJ6.5A TVS, 2 x 1000 uF + 2 x 470 uF bulk |
| Servos | J2-J7 = D2 base, D3 shoulder, D4 elbow, D5 wrist pitch, D6 wrist rotation, D7 gripper (330 R series) |
| Logic | LT1763-5 behind an SS34 isolation diode and a 1000 uF hold-up capacitor; feeds the Nano 5V pin and HC-05 VCC. Servo power never passes through the Nano. |
| Bluetooth | HC-05 TXD -> D10 (RX); D11 (TX) -> 1k/2k divider (3.33 V) -> HC-05 RXD |
| Design basis | 6 x 2.5 A = 15 A worst case. The MG996R stall figure is a **reference value only**: actual motor current must be measured. |

## Status: read before ordering

* **Verified automatically on every build:** KiCad DRC (0 violations),
  schematic = PCB = design source pin by pin (113 pins, 23 nets, 0 unrouted),
  power-architecture rules, high-current copper widths measured on the
  filled pours, firmware host tests and AVR build.
* **Needs a person with the datasheets:** the LT1763-5 SO-8 pinout (the only
  symbol not taken from the reviewed KiCad library), and the current ratings
  of the XT60, fuse holder, TVS, capacitors and headers. The design
  environment could not reach the manufacturer sites. All of these are
  listed in
  [`docs/ELECTRICAL_VERIFICATION_REPORT.md`](docs/ELECTRICAL_VERIFICATION_REPORT.md), section 5.
* **Needs hardware:** servo current measurement and the bring-up tests in
  section 6 of the same report.
* **Proteus:** native `.pdsprj` files cannot be generated outside Proteus
  and are not included. Instead, [`proteus/`](proteus/PROTEUS_GUIDE.md)
  contains a rebuild kit generated from the same design source, the
  simulation HEX, and step-by-step ISIS/ARES instructions.

## Contents

| Path | What |
|---|---|
| `kicad/` | KiCad 7 project: schematic, routed PCB, project rules, custom symbol library |
| `outputs/masmax_servo_controller_revA_gerbers.zip` | **Upload this to the PCB fab** (RS-274X Gerbers + Excellon drill, PTH/NPTH separate) |
| `outputs/gerbers/` | the same files unzipped, plus drill maps and the Gerber job file |
| `outputs/bom/BOM.csv`, `BOM.md` | bill of materials (with a verification column) |
| `outputs/assembly/masmax_top_pos.csv` | pick-and-place file (top side) |
| `outputs/pdf/MASMAX_documentation.pdf` | everything in one PDF: summary, verification report, calculations, BOM, Proteus guide, 3D views, schematic, PCB layer plots, drill map |
| `outputs/pdf/masmax_schematic.pdf`, `masmax_pcb_layers.pdf` | schematic (A3) and PCB plots (top, bottom mirrored, assembly, solder mask) |
| `outputs/3d/` | STEP model for MCAD, 3D renders, top/bottom board renders |
| `outputs/reports/` | DRC report, netlist check, copper measurements, calculations |
| `docs/CALCULATIONS.md` | load, fuse, IPC-2221 copper, IR drop, LDO, hold-up, divider, LED, TVS calculations |
| `docs/ELECTRICAL_VERIFICATION_REPORT.md` | traceability, results, open items, bring-up procedure |
| `proteus/` | Proteus guide, rebuild kit, simulation firmware HEX/ELF |
| `design/` | the generators. `design.py` is the single source of parts and nets. |
| `../../firmware/MasmaxArmController/` | arm firmware (serial/Bluetooth command set, staggered start, slew limiting) |

## Open and inspect

1. Install **KiCad 7.0 or newer**. Open `kicad/masmax_servo_controller.kicad_pro`.
   * Schematic editor: six blocks (power input, 5 V supply, Nano, servos,
     Bluetooth, notes). Every part carries Manufacturer, MPN, Rating and
     Verify fields.
   * PCB editor: press **B** to refill zones, then *Inspect > Design Rules
     Checker*: 0 errors expected. *View > 3D Viewer* shows the library 3D
     models; the Nano, XT60PW-M and fuse holder have no KiCad model.
2. No KiCad? Open `outputs/pdf/MASMAX_documentation.pdf`, or load the Gerbers
   in any Gerber viewer (e.g. the fab's online viewer).

## Simulate (logic only)

Follow [`proteus/PROTEUS_GUIDE.md`](proteus/PROTEUS_GUIDE.md), section 3. The
simulation uses an ATmega328P model running `MasmaxArmController.ino.hex`,
six `MOTOR-PWMSERVO` models and a virtual terminal in place of the HC-05.
It checks PWM timing and the command protocol. **It does not prove current
capacity, thermal behaviour, regulator behaviour or mechanical
performance.** There are no models for the LT1763, the TVS or real servo
loads.

## Manufacture

1. Close every item in section 5 of the verification report.
2. Order the PCB with `outputs/masmax_servo_controller_revA_gerbers.zip`:
   2 layers, 110 x 81 mm, **1.2 mm** thickness (the FLR fuse holder
   accepts PCBs up to 1.5 mm), **2 oz outer copper**, HASL lead-free, any
   mask colour. The fab must support 0.2 mm / 0.2 mm trace / space at
   2 oz and 0.3 mm drills.
3. Parts: `outputs/bom/BOM.csv`. SMD parts are 0805 / 1206 / SO-8 / SMA /
   SMB and can be hand-soldered. For machine assembly, use
   `outputs/assembly/masmax_top_pos.csv`.
4. Solder SMD parts first, then the low through-hole parts (headers,
   sockets, test points), then the capacitors, fuse holder and XT60. Pads
   on the 2 oz pours have solid connections, so use a large tip and
   preheat if possible.
5. Bring up the board step by step as described in section 6 of the
   verification report: first without the Nano, servos or HC-05, with a
   current-limited supply.

## Regenerate

```
sudo apt install kicad kicad-footprints kicad-symbols kicad-packages3d poppler-utils zip
pip install matplotlib cairosvg pillow reportlab
./make_outputs.sh
```

`make_outputs.sh` rebuilds the schematic and PCB from `design/`, runs DRC,
the netlist check and the copper measurement (it stops if any fails),
then regenerates every output. Edit `design/design.py` (parts and nets)
and `design/build_pcb.py` (placement and routing), never the generated
KiCad files, and re-run.

# PORT-CRANE protocol

Link: USB serial, or HC-05/HC-06 Bluetooth SPP, **9600 baud** (`SERIAL_BAUD` in `firmware/PortCrane/Config.h`).
Plain ASCII lines ending in `\n` (or `\r`), so the Arduino Serial Monitor or any Bluetooth terminal app works too.
Lengths are in mm; decimals are allowed in commands (`M 250.5 600 330`).

## Commands

| Command | Meaning |
|---|---|
| `?` or `$INFO` | Identify → `@INFO PORT-CRANE 1.0 axes=3 params=34` |
| `$PING` | → `@PONG` |
| `$ST` | One status line (also sent automatically every `stMs` ms) |
| `$H` | Home all axes: hoist, then trolley, then gantry. `$H T`, `$HHT`… home only the named axes (G, T, H). The gantry can only be homed alone if the hoist is homed and above `hSafe` |
| `J g t h` | **Jog** at the given speeds in % of max (−100…100), e.g. `J 0 50 -20`. Must be **repeated at least every `jogWd` ms** (dead-man); `J 0 0 0` stops. Before homing, speeds are limited to `unhPct` |
| `M g t h` | **Move** to absolute positions; `*` keeps an axis, e.g. `M * 600 *`. Needs homing. Refused if the gantry would travel with the hoist below `hSafe` (now or at the end of the move) |
| `L1` / `L0` | Spreader **lock** (magnet on) / **unlock**. Unlock is refused unless the spreader is landed (or, with `landSw 0`, the hoist is stopped) |
| `P g1 t1 h1 g2 t2 h2` | **Automatic pick & place.** Pick at (g1, t1) where the spreader lands at h1 (top of the box being picked), place at (g2, t2) where it lands at h2 (top of the box once placed). Needs homing and an unlocked spreader |
| `S` | Controlled stop of everything (cancels jog, moves, homing and auto mode) |
| `X` or `!` | **Software E-stop.** `!` works immediately, even in the middle of a line |
| `$RESET` | Clear the E-stop latch (refused while the E-stop button is still pressed). The local reset button does the same |
| `$LIST` | All parameters as `@P name value min max`, then `@END LIST` |
| `$GET name` / `$SET name value` | Read / change one parameter (clamped to its range). `$SET` is refused while moving. Changing calibration or envelope parameters clears "homed" |
| `$SAVE` / `$LOAD` / `$DEFAULTS` | Store in EEPROM / reload / factory values |
| `$OFF` / `$ON` | Disable / enable the stepper drivers (`$OFF` also clears "homed") |

### Automatic sequence (`P`)
`tk` in the status line is the step number:

| tk | Step |
|---|---|
| 0 | raise to `hTravel` (at least `hSafe`) |
| 1 | gantry + trolley to the pick position (anti-sway shaped) |
| 2 | lower to `h1 + approach`. Landing here → `@ERR LANDED EARLY obstacle` |
| 3 | lower at `landV` until the landed switch closes (at most `overTr` below `h1`, otherwise `@ERR NO LANDING`) |
| 4 | lock, wait `dwell` |
| 5 | raise to `hTravel` |
| 6–8 | travel and land at the place position, as in 1–3 |
| 9 | unlock, wait `dwell` |
| 10 | raise to `hTravel` → `@EV TASK DONE` |

## Replies

```
@ST st=IDLE hm=1 g=250.0 t=320.0 h=321.0 lk=0 ld=0 lim=--- es=0 tk=-1
```

| Field | Meaning |
|---|---|
| `st` | `IDLE`, `JOG`, `MOVE`, `HOME`, `AUTO`, `ESTOP` |
| `hm` | 1 = homed (coordinates are valid) |
| `g t h` | gantry, trolley, hoist position (mm) |
| `lk` / `ld` | spreader locked / landed switch closed |
| `lim` | limit switches pressed, e.g. `-T-` |
| `es` | E-stop latched |
| `tk` | auto-mode step, −1 = none |

Events (sent when `echo = 1`): `@EV HOME START`, `@EV HOME DONE`, `@EV MOVE`, `@EV STOP`, `@EV LOCK`, `@EV UNLOCK`,
`@EV LANDED`, `@EV TASK START`, `@EV TASK DONE`, `@EV WATCHDOG`, `@EV RESET`, `@EV SAVED`, `@EV LOADED`, `@EV DEFAULTS`, `@EV MOTORS ON/OFF`.

Errors (always sent): `@ERR ESTOP button`, `@ERR ESTOP software`, `@ERR ESTOP` (command refused), `@ERR NOT HOMED`,
`@ERR BUSY`, `@ERR INTERLOCK hoist below hSafe`, `@ERR INTERLOCK home hoist first`, `@ERR UNLOCK refused: spreader not landed`,
`@ERR LIMIT G|T|H`, `@ERR HOME TIMEOUT G|T|H`, `@ERR NO LANDING`, `@ERR LANDED EARLY obstacle`,
`@ERR AUTO refused: spreader already locked`, `@ERR AUTO target outside envelope`, `@ERR SYNTAX …`, `@ERR UNKNOWN PARAM`, `@ERR UNKNOWN`.

## Parameters

| Group | Name (default) |
|---|---|
| Calibration (steps/mm × 100) | `gSpm` (4000) `tSpm` (4000) `hSpm` (25465), direction flips `gInv` `tInv` `hInv` (0) |
| Envelope | `gMin` (5) `gMax` (500) `tMin` (5) `tMax` (700) `hMin` (20) `hTop` (450, height at the top switch) |
| Speed (mm/s) | `gV` (80) `tV` (120) `hV` (40) `homeV` (20) |
| Acceleration (mm/s²) | `gA` (150) `tA` (250) `hA` (150) |
| Homing | `homeOff` (5, back-off) `unhPct` (25, % speed before homing) |
| Interlocks | `hSafe` (300) `hTravel` (320) `slowPct` (30) `landSw` (1) `jogWd` (500 ms) |
| Anti-sway | `shaper` (1) `ropeL0` (70, pendulum length with the spreader at the top) |
| Auto mode | `approach` (25) `landV` (8) `overTr` (6) `dwell` (400 ms) |
| Protocol | `stMs` (200 ms, 0 = status only on `$ST`) `echo` (1) |

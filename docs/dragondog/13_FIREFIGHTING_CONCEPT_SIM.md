# 13. Fire-fighting concept simulation (video)

Deliverable: **`cad/dragondog/out/video/DragonDog_firefighting_concept.mp4`** (70 s, 1280×720, 30 fps), made by
`cad/dragondog/firefight.py`.

> **CONCEPT ONLY.** DragonDog has no fire-fighting hardware. The water payload below is drawn in the video and
> labelled there as a concept. It is **not** in the CAD model. Since main board rev 2, the pump driver is on the PCB, in the BOM and in the firmware (doc 12 §8); tanks, tube, nozzle and flame sensor are still concept only. The fires are demo-scale
> (gel fuel in steel pans). This is a demonstration concept, not a real fire-fighting machine.

## Concept payload (all PROV)

| Item | Value | Note |
|---|---|---|
| Water tanks | 2 × 125 ml saddle tanks, Ø36 × 120 mm, either side of the dorsal ridge, on 4 mm rails | Twin tanks keep the centre of mass on the body axis. They partly cover the buck vents in the top cover, so the vents must be re-checked |
| Pump | 6 V mini diaphragm pump, 0.4 L/min, on the front station cap | Runs from buck A (6 V). **Driver now on main board rev 2:** Q1 low-side MOSFET on J7, gate A1, firmware keys `p` / `n` / `m` (doc 12 §8) |
| Tube / nozzle | silicone tube 4 mm OD up the neck (service loop for head yaw / pitch), 2 mm nozzle in the mouth | Jet speed 0.4 L/min ÷ 3.14 mm² = **2.1 m/s** |
| Flame sensor | IR flame sensor 760–1100 nm on the snout | The flame sensor is concept only (no input on the board). The eyes now blink at 5 Hz in the firmware while the pump runs |
| Mass | +0.35 kg → about 3.33 kg (+12 %) | The creep gait was checked at 2.98 kg (48–57 % of MG996R stall). Re-check the servo torque with the payload |

## What the simulation computes

- **Motion:** the same machinery as `animate.py`. The creep gait comes from `gait.py`, the leg IK and joint
  limits from `kinematics.py`, and the CAD posing code is reused.
  - Speeds stay within the checked ones: 30 mm/s straight, and 20 mm/s + 4 deg/s on arcs.
  - The body drops 8 mm while spraying, which is within the −16 mm already shown.
  - No IK clamping occurs in the whole run.
- **Aiming:** for every frame, head yaw and pitch are solved so that a ballistic jet (g = 9.81 m/s²) from the
  posed nozzle lands on the pan. Both stay within the SG90 joint limits: yaw −38…+38°, pitch −18…+14°.
  Fire 2 adds a ±6° yaw fan; fire 3 adds a yaw and pitch sweep.
- **Fires:** a fire loses intensity only while the computed jet lands inside its pan, at 4.0, 4.5 and 6.5 s of
  hits for fires 1–3. Steam rises while water hits a burning fire, and smoke while it burns or smoulders.
- **Water used:** about 46 + 52 + 58 ml; 91 ml is left of the 250 ml.
- **Stand-off:** the nozzle is never closer than 0.46 m to a burning fire. The PLA / PETG body softens at
  about 60–80 °C, so the robot must stay well away from any real flame.
- **Video time:** the walking parts are shown as a 4× time-lapse (marked in the video). Spraying is real time.

## Run

```
cd cad/dragondog
python3 firefight.py --plan          # path, fire positions, distances; out/video/_fire_plan.png
python3 firefight.py --preview 16 33 # stills at video times
python3 firefight.py --workers 4     # full video (about 12 min)
```

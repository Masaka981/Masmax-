# Build report: MG996R (Tower Pro type, 4-stage, 2 idler pins)

Generated 2026-12-19 from `params_mg996r.json`, process **resin** (backlash 0.04 mm, bore clearance 0.05 mm).

> **The tooth counts, modules and layout in this build are ESTIMATES from photographs.** The checks below prove the set is self-consistent (it meshes, does not collide and fits the estimated housing). They cannot prove it matches your servo. Measure the original gears (MEASURING.md), put the numbers in the parameter file and rebuild before printing.

**Result: PASS** - 0 failures, 0 warnings. Total reduction **224.1 : 1**.


## Shaft layout (mm, output shaft = origin)

| axis | X | Y |
|---|---|---|
| output | 0.000 | 0.000 |
| pin_B | -10.400 | 0.000 |
| pin_A | -18.800 | 0.000 |
| motor | -15.974 | -5.018 |

## Meshes

| mesh | m | teeth | ratio | centre dist | contact ratio | tooth overlap (sweep) | min flank gap | tip-root clearance | face engaged |
|---|---|---|---|---|---|---|---|---|---|
| G0.wheel -> G1.wheel | 0.25 | 10:50 | 5.000 | 7.500 | 1.42 | 0.000000 mm² | 0.009 | 0.062 | 1.40 |
| G1.pinion -> G2.wheel | 0.3 | 12:44 | 3.667 | 8.400 | 1.50 | 0.000000 mm² | 0.011 | 0.075 | 1.40 |
| G2.pinion -> G3.wheel | 0.3 | 12:44 | 3.667 | 8.400 | 1.50 | 0.000000 mm² | 0.013 | 0.075 | 1.40 |
| G3.pinion -> G4.wheel | 0.4 | 12:40 | 3.333 | 10.400 | 1.50 | 0.000000 mm² | 0.011 | 0.100 | 2.60 |

Tooth overlap is measured by rotating each pair through one full tooth pitch in 48 steps. Zero means no interference anywhere in the mesh cycle.

## Gear data and printability

| section | z | m | x | pitch d | tip da | root df | tooth s | tip land | span W (k) | resin | FDM 0.2 | FDM 0.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G0.wheel (EST) | 10 | 0.25 | +0.45 | 2.500 | 3.225 | 2.100 | 0.455 | 0.035 | 1.219 (2) | **no** | **no** | **no** |
| G1.wheel (EST) | 50 | 0.25 | -0.45 | 12.500 | 12.775 | 11.650 | 0.291 | 0.187 | 4.157 (6) | yes | **no** | **no** |
| G1.pinion (EST) | 12 | 0.3 | +0.30 | 3.600 | 4.380 | 3.030 | 0.517 | 0.106 | 1.440 (2) | yes | **no** | **no** |
| G2.wheel (EST) | 44 | 0.3 | -0.30 | 13.200 | 13.620 | 12.270 | 0.386 | 0.223 | 4.109 (5) | yes | **no** | **no** |
| G2.pinion (EST) | 12 | 0.3 | +0.30 | 3.600 | 4.380 | 3.030 | 0.517 | 0.106 | 1.440 (2) | yes | **no** | **no** |
| G3.wheel (EST) | 44 | 0.3 | -0.30 | 13.200 | 13.620 | 12.270 | 0.386 | 0.223 | 4.109 (5) | yes | **no** | **no** |
| G3.pinion (EST) | 12 | 0.4 | +0.30 | 4.800 | 5.840 | 4.040 | 0.696 | 0.150 | 1.921 (2) | yes | **no** | **no** |
| G4.wheel (EST) | 40 | 0.4 | -0.30 | 16.000 | 16.560 | 14.760 | 0.521 | 0.303 | 5.456 (5) | yes | yes | **no** |

Printable means the tooth is at least as thick as the process can form (tooth at pitch circle >= min, tip land >= min/2).

## Strength (Lewis bending)

Design load 0.54 N·m at the output (50 % of stall), peak 1.08 N·m (stall at 6 V). Stage efficiency 0.9. Required safety factor 1.5 at the design load. The Lewis model puts the whole load on one tooth tip, so absolute values are conservative (real capacity is roughly 1.5-2x higher with a contact ratio near 1.5). The comparison between materials is what matters: with identical geometry the capacity scales directly with the allowable stress, so a printed nylon gear carries about 1/3 of a zinc gear and 1/4 of a brass gear.

| tooth set | tangential force @ design | stress @ design | stress @ stall | lightest adequate material | printable? | survives stall? |
|---|---|---|---|---|---|---|
| G0.wheel | 2.6 N | 30.8 MPa | 61.7 MPa | Zinc alloy (typical clone 'metal' gear) | **no** | **no** |
| G1.wheel | 2.6 N | 18.5 MPa | 36.9 MPa | Zinc alloy (typical clone 'metal' gear) | **no** | **no** |
| G1.pinion | 8.3 N | 80.3 MPa | 160.6 MPa | Hardened steel | **no** | **no** |
| G2.wheel | 8.3 N | 49.4 MPa | 98.7 MPa | Brass CuZn39Pb3 (machined) | **no** | **no** |
| G2.pinion | 27.3 N | 265.0 MPa | 530.1 MPa | none - redesign (wider face / larger module) | **no** | **no** |
| G3.wheel | 27.3 N | 162.9 MPa | 325.7 MPa | Hardened steel | **no** | **no** |
| G3.pinion | 67.5 N | 264.9 MPa | 529.8 MPa | none - redesign (wider face / larger module) | **no** | **no** |
| G4.wheel | 67.5 N | 166.8 MPa | 333.5 MPa | none - redesign (wider face / larger module) | **no** | **no** |

Allowable bending stress used (MPa): Tough resin (ABS-like / engineering resin), MSLA 15, PA12 nylon, SLS/MJF (order online) 20, PA6-CF / PA12-CF nylon, FDM 0.2-0.4 mm nozzle (hardened) 22, PA6 / PA12 nylon, FDM 16, PETG, FDM 12, ABS / ASA, FDM 11, POM acetal (what plastic servo gears are made of) 25, Zinc alloy (typical clone 'metal' gear) 60, Brass CuZn39Pb3 (machined) 90, Hardened steel 250.

## Torque capacity and hybrid plan

Highest continuous output torque each gear can carry (safety factor 1.5) if made from each material. 1 N·m = 10.2 kg·cm. Compare with what your crane needs: load (kg) x drum or arm radius (cm) = kg·cm at the servo output.

| gear | Tough resin (ABS-like / engineering resin), MSLA | PA12 nylon, SLS/MJF (order online) | PA6-CF / PA12-CF nylon, FDM 0.2-0.4 mm nozzle (hardened) | PA6 / PA12 nylon, FDM | Zinc alloy (typical clone 'metal' gear) | Brass CuZn39Pb3 (machined) | plan for 0.54 N·m (5.5 kg·cm) |
|---|---|---|---|---|---|---|---|
| G0 | 0.175 N·m (1.8 kg·cm) | 0.233 N·m (2.4 kg·cm) | 0.257 N·m (2.6 kg·cm) | 0.187 N·m (1.9 kg·cm) | 0.700 N·m (7.1 kg·cm) | 1.051 N·m (10.7 kg·cm) | keep original |
| G1 | 0.067 N·m (0.7 kg·cm) | 0.090 N·m (0.9 kg·cm) | 0.099 N·m (1.0 kg·cm) | 0.072 N·m (0.7 kg·cm) | 0.269 N·m (2.7 kg·cm) | 0.403 N·m (4.1 kg·cm) | keep original metal / buy spare |
| G2 | 0.020 N·m (0.2 kg·cm) | 0.027 N·m (0.3 kg·cm) | 0.030 N·m (0.3 kg·cm) | 0.022 N·m (0.2 kg·cm) | 0.081 N·m (0.8 kg·cm) | 0.122 N·m (1.2 kg·cm) | keep original metal / buy spare |
| G3 | 0.020 N·m (0.2 kg·cm) | 0.027 N·m (0.3 kg·cm) | 0.030 N·m (0.3 kg·cm) | 0.022 N·m (0.2 kg·cm) | 0.082 N·m (0.8 kg·cm) | 0.122 N·m (1.2 kg·cm) | keep original metal / buy spare |
| G4 | 0.032 N·m (0.3 kg·cm) | 0.043 N·m (0.4 kg·cm) | 0.047 N·m (0.5 kg·cm) | 0.035 N·m (0.4 kg·cm) | 0.130 N·m (1.3 kg·cm) | 0.194 N·m (2.0 kg·cm) | keep original metal / buy spare |

- Fully printed set, best printable material in every position: limited to **0.030 N·m (0.3 kg·cm)** continuous at the output.
- Gears that can be printed for the required 0.54 N·m: **none**. Every other position needs the original metal gear or a bought spare.

## 3D interference (every pair of parts, assembled and meshed)

| parts | intersection volume |
|---|---|
| G0 / G1 | 0.000000 mm³ |
| G0 / G2 | 0.000000 mm³ |
| G0 / G3 | 0.000000 mm³ |
| G0 / G4 | 0.000000 mm³ |
| G1 / G2 | 0.000000 mm³ |
| G1 / G3 | 0.000000 mm³ |
| G1 / G4 | 0.000000 mm³ |
| G2 / G3 | 0.000000 mm³ |
| G2 / G4 | 0.000000 mm³ |
| G3 / G4 | 0.000000 mm³ |

## Housing fit (estimated cavity)

| section | wall margin |
|---|---|
| G0.wheel | 2.27 mm |
| G1.wheel | 2.51 mm |
| G1.pinion | 6.71 mm |
| G2.wheel | 2.09 mm |
| G2.pinion | 6.71 mm |
| G3.wheel | 2.09 mm |
| G3.pinion | 5.98 mm |
| G4.wheel | 0.62 mm |

## Files

- G0 Motor pinion: `step/G0_motor_pinion.step` (reference only: keep the original part)
- G1 1st compound gear (bottom, pin B): `step/G1_1st_compound_gear.step`, `stl/G1_1st_compound_gear.stl`
- G2 2nd compound gear (left, pin A): `step/G2_2nd_compound_gear.step`, `stl/G2_2nd_compound_gear.stl`
- G3 3rd compound gear (top, pin B): `step/G3_3rd_compound_gear.step`, `stl/G3_3rd_compound_gear.stl`
- G4 Output gear: `step/G4_output_gear.step`, `stl/G4_output_gear.stl`
- `step/assembly.step`: the whole train, positioned and meshed
- `drawings.pdf`: assembly sheet + one dimensioned sheet per gear

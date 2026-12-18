# KP MOTORS INDUSTRY – 3D Factory Simulation

A documentary-style 3D animation (about 2 min 50 s, 1920×1080, 30 fps) of the KP Motors vehicle being
built in a Tanzanian factory: CNC manufacturing, robotic welding and skilled African engineers and technicians.

> **Current status: revision 6 (hands and palms, hand–object contact, robotic welding on real joints, raw-steel chassis).** The sections below Contents
> are the original Phase 1–2 planning notes, kept for reference.

## Production status (rendered and verified)

- **Final film:** `renders/KP_MOTORS_documentary_1080p.mp4`: 3:22 (6,060 frames), 1920×1080, 30 fps,
  H.264 + AAC stereo. GitHub refuses files over 100 MB, so it is delivered separately, not committed.
- **Preview:** `renders/KP_MOTORS_preview.mp4` (38 s).
- Rendered with Cycles on the CPU (no GPU needed) at 1280×720, 8 samples, denoised, then upscaled with Lanczos.
- Captions, the title, the end card and the generated soundtrack are added by `scripts/post.py`.
  The audio is loudness-normalised to −14 LUFS (measured mean −15.3 dB, peak −0.4 dB).
- Revision 2 (client feedback):
  - The laser cuts a car-door blank (outer outline, window opening and slot), with a glowing kerf and sparks.
  - Workers' hands are driven by two-bone arm IK, so they hold tools and parts instead of swinging in the air:
    MIG torch on the weld seam, spray gun, torque wrenches, hoist pendant, tablets, feeler gauge, forklift wheel,
    and parts at the press brake, the cab and the box.
  - The finale shows the finished vehicle rotating on a display turntable with the team around it,
    instead of driving out of the factory.

- Revision 3 (final master): see the corrections report below.
- Revision 4 (animation and character realism): see the corrections report below.
- Revision 5 (more processes): see below.
- Revision 6 (palms, contact, welding, chassis steel): see below. The whole film was re-rendered.

### Revision 6 corrections report
| Issue | Root cause and correction |
|---|---|
| Palms facing the wrong way, thumbs on the wrong side, fingers curling backwards | The body fit (`make_humans.py`) aligned each arm with the knuckle line reversed, so every arm mesh was spun 180° about its own axis: palms faced outwards, thumbs backwards, and "closing" the fingers bent them toward the back of the hand. The sign is fixed and the bodies were regenerated. Every character now has anatomical hands: palm to the thigh at rest, thumb forward, fingers and thumb flexing into the palm. The arm IK, wrist limits and all poses were already written for this convention, so every scene picks it up. Checked with close-up renders from palm, back and side. |
| Hands sinking into the steering wheel and other objects | A closed hand now holds its object in the fist cavity, in front of the palm and under the curled fingers (`people.grip_bar`), not through the palm centre. Tools (MIG torch, spray gun, ratchet, feeler gauge, scanner) are mounted there, and closed holds aim that point at the object. On the QC cab and forklift steering wheels the rim runs through each fist along the knuckle line, thumb toward the top of the wheel, palm toward the dash. The fists turn with the rim. The forklift wheel is now a real rim on spokes, not a solid disc. Open-hand contacts keep the palm skin on the surface. |
| QC inspector's fist hovering beside the door | The feeler gauge is pocketed, then the open palm presses the PASS sticker onto the door. The sticker appears under the hand. |
| Robots welding empty space, sparks away from the chassis | The old seam targets were 4.5 cm above the rail top, some between the rails. The frames now carry outrigger brackets on the rail outer faces. Each robot traces the real bracket-to-rail fillet joint of whichever frame the turntable has brought to its station. That joint is computed from the frame's live transform, so it is right after every index. The contact tip touches the joint before the arc starts, and sparks, arc light and a growing bead come from the joint. The robots were moved 30 cm closer, so every joint is in reach (IK residual 0). The torch close-up camera follows the real joint. |
| Manual welding off the joint | The welder at the chassis jig welds the same bracket-to-rail joints, with the bead in the corner and the nozzle 10 mm back along the torch. |
| Yellow/orange chassis | Unpainted structural steel (chassis frames, cab cage, tube and stock racks) is a neutral silver-grey mill-finish metal: metallic 0.92, roughness 0.30–0.52, subtle noise and bump, no yellow or orange tint. Painted rolling chassis stay black. |
| Also fixed | A smooth crew neckline (the jagged skin/shirt edge and the collar ring cutting through the shoulders, visible in the cab close-up). Lip colour moved off the nose. Coat skirts clear the hips (trousers showed through on the QC engineer). The painter's stroke is kept in front of the body. |
| Kept unchanged | Scenes, cameras, timing, captions, soundtrack, revision 5 inserts and all earlier corrections. |

Backups: v5 film, frames and .blend in `renders/backup_v5/` (not committed).

### Revision 5: added processes
| Addition | What is shown |
|---|---|
| Automatic tube cutting (Stage 2, after machining, 12 s) | A CNC bundle band saw next to the chassis jig. A shuttle vise feeds a bundle of six 60×60 mm square tubes; the vises clamp, the blade cuts all six in one pass (kerf, chips, milky coolant), and the cut cross-member blanks roll out and drop into the basket. The operator starts each cycle at the pendant. Wide shot, then a close-up of the open tube ends and the cut. |
| QC interior check (Stage 8, 6 s) | Detailed right-hand-drive cab: dashboard, instrument cluster, touchscreen, console with drive selector, seats with headrests and belts, door trims. A QC inspector in the driver's seat turns the wheel lock-to-lock while the screen steps through the system check to "ALL SYSTEMS OK – PASS" (with chimes). |
| Internal design, X-ray view (Stage 8, 8 s) | The body panels fade to glass with a cyan edge glow, revealing the ladder chassis, battery pack, motor, inverter, HV and LV wiring, brake lines, suspension and the cab interior, with labelled callouts. |

The new shots are rendered separately with a camera override (`render.py --camera`) into `renders/ins_saw` and
`renders/ins_qc`. Their content exists only inside frames 3121–3540, where the main timeline looks at the far end of
the hall, so all 5,280 main frames stayed valid and were not re-rendered. `post.py` splices them into the edit
(`EDIT` list) and maps captions and sound cues onto the new 6,060-frame timeline.

### Revision 4 corrections report
| Issue | Correction |
|---|---|
| Forklift forks passed through the cargo | There is a real slatted pallet with stringers and a strapped load. The forks drive in under the deck at floor height and stop with braking. The carriage lifts 23 cm. The truck reverses, then drives forward and turns with the pallet on the forks; the pallet is keyed to the carriage every frame. The forklift now has an operator compartment. The driver sits on the seat with boots on the footwell plate, both hands on the steering wheel, and looks back while reversing. |
| Characters merging with the chassis and vehicles | Every hand contact on a vehicle, chassis, machine or panel is a palm-contact hold: an open hand with the palm skin on the surface, fingers laid along it, and a lift-off before the arm drops. Workers who stood inside equipment were moved clear (guard, laser operator, second painter, mechanics, cab and box fitters). The `scripts/check_collisions.py` QC tests every visible worker against every nearby mesh across the whole timeline. Remaining contacts are 3 cm or less: gloved fingers resting on panels. |
| Tyre installer at about 2:17 slid into place | A procedural walk cycle: planted footsteps, heel strike and toe-off, knee and hip articulation, pelvis bob and sway, and arm swing. The installer stops, squats with feet planted, offers the wheel up on the studs and pushes it home with the left palm on the sidewall. Then the installer takes the wrench to the wheel nut. Foot slide while planted is under 3 mm. |
| Square, bulging shoulders | The clavicle takes part of the arm raise. Shoulder skinning uses rotation-blended weights with smoothing, and shoulder width is set per gender (bideltoid about 0.48 m for men, 0.41 m for women). |
| Reversed palms, twisted wrists | The forearm takes pronation and supination. The wrist bend is held within anatomical limits (twist 95°, swing 62°). The roll stays continuous from key to key, so fingers never flip through a part. |
| Welding equipment incomplete | A complete MIG set: power source on a trolley, wire feeder, gas cylinder with regulator and chain, and an earth lead with a clamp on the jig. The MIG torch has a handle, trigger, swan neck, nozzle and contact tip. The torch cable runs from the torch to the euro socket and follows the torch (hooked curve). The nozzle is on the seam, where the sparks come from. Each robot has a wire feeder and a dressed cable package. |
| Spray gun incomplete | A pressure-feed gun: pistol grip, trigger, needle knob, air cap with horns, and fluid and air fittings. Fluid and air hoses run from the gun through the painter's other hand to a pressure pot, which is fed from a compressed-air drop with a regulator. The gun points at the cab and the spray mist leaves the air cap. The booth grate is raised under the painter. The hood, respirator and goggles were reshaped. |
| Kept unchanged | Factory, vehicle, layout, camera sequence, scenes, captions, soundtrack, portraits and all revision 2 and 3 improvements. |

Backup of the approved v3: git tag `backup-v3-approved` and `renders/backup_v3/` (MP4 and .blend; not committed).

### Revision 3 corrections report
| Issue | Correction |
|---|---|
| Supervisor at about 1:47 pointed with an empty hand | The white-coat supervisor holds a tablet in both hands. It shows a "KP MOTORS LINE STATUS" assembly-progress screen. His head turns between the line and the hoist operator. The empty-handed pointing pose at the electrical bay (a7) was replaced the same way. |
| Stylised procedural workers | Every worker is now a full human body built from the CC0 MakeHuman base mesh. Bodies use the *african-male-young* / *african-female-young* proportion and face targets. Each has eyes, lips and short hair, and real hands with 15 finger bones per hand. Men and women both appear (reception, QC, painting and the finale team). |
| Hands floating or empty | The finger bones curl around every handle: fist grip on wrenches, the torch and the spray gun, a hold grip on parts, a tablet grip. The bodies follow the existing arm IK, so hands stay on the tools. |
| PPE realism | Hard hats with brims and bands, hi-viz vests with reflective stripes, collars, belts, safety glasses and boots. The welder wears a dark-green flame-resistant jacket and a welding mask. The painter wears a hood. Coats have skirts. |
| Placeholder portraits | The photographs supplied of Mwalimu Julius K. Nyerere and President Samia Suluhu Hassan are framed on the identity wall (`blender/textures/source/`). |
| Kept unchanged | The design, environment, camera, timing, captions, the soundtrack and its loudness. |

Backup of the approved v2: git tag `backup-v2-approved` (local) and `renders/backup_v2/` (MP4, .blend, textures, frames).
None of this is committed.

### Rebuild / re-render
```
cd scripts
python3 make_humans.py               # fits the CC0 MakeHuman bodies to the film rig (needs numpy)
python build_film.py                 # Blender 5.3 Python or the bpy module: builds blender/kp_motors_film.blend
python render.py --frames 1-5280 --budget 6900   # resumable chunks; existing frames are skipped
python render.py --frames 3121-3300 --camera CAM_SAW_wide  --out ../renders/ins_saw   # inserted shots
python render.py --frames 3301-3480 --camera CAM_SAW_close --out ../renders/ins_saw   # (render each shot
python render.py --frames 3121-3300 --camera CAM_QC_cab    --out ../renders/ins_qc    #  in one go, in order,
python render.py --frames 3301-3540 --camera CAM_QC_xray   --out ../renders/ins_qc    #  so the chips simulate)
python3 post.py                      # captions, soundtrack, splices the inserts, final 1080p MP4
python check_collisions.py --every 10   # QC: body penetration and grounding over the whole timeline
```
Portrait sources are `blender/textures/source/portrait_*_src.webp`. `make_textures.py` frames them.
To swap a portrait, replace the source, run `make_textures.py`, rebuild, re-render frames 1020-1420 and run `post.py`.

### Known limitations
- The workers are realistic, game-quality bodies, not photoreal digital humans. They have no strand hair,
  cloth simulation or facial animation.
- The supplied portrait photos are small (about 190×180 px). They look soft at close range, and
  higher-resolution originals would sharpen them.
- No exterior photos were supplied, so the exterior and site are assumed.
- Fast-GI lighting and 8 samples were used to fit a CPU-only budget.

## Contents

| Path | Contents |
|---|---|
| `docs/01_reference_analysis.md` | Each attachment analysed: vehicle, architecture, equipment, workforce, gaps and inconsistencies |
| `docs/02_storyboard.md` | 14-shot storyboard with timings, lenses, action and captions |
| `docs/factory_layout.svg` / `.png` | Proposed production layout, material flow and camera path |
| `references/vehicle/` | V1–V7 vehicle references, renamed |
| `references/factory_interior/` | F1–F4 factory frames (the duplicate F3 is kept only once) |
| `blender/assets/makehuman/` | CC0 MakeHuman base mesh, rig, weights and ethnic targets (MPFB2, CC0 1.0) |
| `blender/assets/human_*.npz` | Fitted male and female bodies, generated by `scripts/make_humans.py` |
| `references/branding/` | B1 emblem: the **official KP MOTORS logo** (confirmed) |
| `blender/` | (Phase 3+) master assets and shot scenes, which link the master assets |
| `scripts/` | (Phase 3+) Python (`bpy`) generators and batch-render scripts |
| `renders/` | (Phase 7+) previews and final frames. Large files are kept out of git. |

## Production plan

| Phase | Output | Approval gate |
|---|---|---|
| 1–2 | Reference analysis, storyboard, layout | **Now** |
| 3 | Factory hall plus annexes, as a reusable `.blend` (walls, windows, trusses and floor built from F1–F4) | Still frames of the hall compared side by side with F3 and F4 |
| 4 | KP van model at real dimensions (V1 values plus estimates), chassis-cab and box-body variants | Turntable images compared with V2, V3 and V6 |
| 5 | Machines (laser, press brake, VMC, robots, turntable, jigs, lifts, booth), workforce, set dressing | Clay renders |
| 6 | Per-stage process animation (assembly states of the vehicle) | Stage previews |
| 7 | Camera animation for S01–S14 and a low-resolution animatic of the whole film | Approval of the animatic |
| 8 | Final render, colour grade, captions, music and an MP4 master (H.264, 1080p30, about 20 Mbit/s) | Final review |

Every scene is built and tested on its own, then joined in the edit.

## Technical approach and limitations

1. **Blender.** It is not installed in this cloud session, and blender.org is blocked by the network policy,
   but **Blender is available as the `bpy` Python module (v5.3) from PyPI**. The scenes can therefore be
   built and rendered headless in Cycles here, entirely from Python scripts that are kept in `scripts/`.
2. **Render time.** This session has 4 CPU cores and **no GPU**. A photorealistic Cycles frame of a populated factory
   takes several minutes on this hardware, so 5 160 frames would take **many days**, longer than a cloud session lasts.
   - Here: build every asset and the full Blender project, and render **stills plus a low-sample animatic** (960×540, Eevee or a low-sample Cycles setting) to check
     timing and camera moves.
   - Final 1080p render: on a workstation with an **NVIDIA RTX GPU** (about 15–40 s per frame, roughly 1–2 days), or on a cloud GPU render farm.
     The project ships with a one-command batch-render script for this.
3. **Free asset libraries** (Poly Haven, ambientCG) are blocked by the network policy, so materials will be **procedural** (concrete,
   painted block, steel, galvanised sheet, rubber, glass). Photographic textures can be added later if they are supplied.
4. **Realistic people** are the hardest element to make procedurally. The plan is to use MakeHuman / MPFB (open licence) for
   Black African body and skin types, shown at medium and wide distances, with close-ups framed on hands, tools and PPE.
   For hero close-ups, licensed scanned-people packs with African models (for example Renderpeople or Reallusion) give
   clearly better realism. The client can buy these if needed.
5. **The portraits of Mwalimu Nyerere and President Samia** are **not generated**. Their frames take the official photographs as
   flat image textures, so the likeness is exact. The client must supply the files (see the reference analysis, §5).
6. **There is no exterior reference.** The aerial and entrance shots use stated assumptions until photos or a location are supplied.
7. Robots and machines are **generic and unbranded**, modelled on typical industry proportions (for example a 6-axis arm with about 1.4 m reach).

## Decisions needed from the client before Phase 3

1. **Hero vehicle:** the sand box van with the V2–V6 front (recommended), the green pickup (V1), or the white facelift (V7)?
2. **Building sign text:** "KP MOTORS INDUSTRY", "KAYPEE MOTORS", or both?
3. **Missing material:** exterior photos or the location, the original video clips, a vector file of the logo if one exists (otherwise it is traced from B1), rear and interior photos of the vehicle,
   and the two official portraits (≥1500 px). Please also confirm you have the right to use the KP / Kaypee brand and the footage.
4. **Final render hardware:** is there access to an NVIDIA GPU machine or a render-farm budget?
5. **Audio and language:** music style, an optional voice-over, and English or Swahili captions (or both)?

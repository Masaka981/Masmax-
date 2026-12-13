# KP MOTORS INDUSTRY – 3D Factory Simulation

A documentary-style 3D animation (about 2 min 50 s, 1920×1080, 30 fps) of the KP Motors vehicle being
built in a Tanzanian factory: CNC manufacturing, robotic welding and skilled African engineers and technicians.

> **Current status: revision 3 (final master) has been rendered and verified.** The sections below Contents
> are the original Phase 1–2 planning notes, kept for reference.

## Production status (rendered and verified)

- **Final film:** `renders/KP_MOTORS_documentary_1080p.mp4`: 2:56 (5,280 frames), 1920×1080, 30 fps,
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
python render.py --frames 1-5280     # resumable; existing frames are skipped
python3 post.py                      # captions, soundtrack, final 1080p MP4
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

# KP MOTORS – Animation Storyboard (proposal v1)

**Format:** 1920 × 1080, 30 fps, 16:9 · **Running time:** 2 min 52 s (5 160 frames)
**Style:** industrial documentary. Daylight-led, natural colour, handheld-steady gimbal and drone
moves, no sci-fi effects.
**Hero vehicle:** KP box van in sand / grey-beige, V2–V6 front end. Built as a chassis cab, with the box body fitted at stage 7.
**Floor plan and camera path:** [`factory_layout.svg`](factory_layout.svg)

Shots S01–S05 form **one continuous camera move** (drone into FPV), with no cut, as the brief requires.
From S06 the film cuts between shots with **motion-matched transitions** (the camera keeps
moving in the same direction across the cut) so it feels like one guided walk through the factory.

| # | Time | Stage | Camera | Action on screen | Text / sound |
|---|---|---|---|---|---|
| S01 | 0:00–0:14 | Aerial | Drone, 120 m, 24 mm, slow push-in and gentle descent. Morning sun about 25° high, warm haze. | Tanzanian light-industrial landscape: red-earth roads, mango and coconut trees, a main road with trucks and bajaji. The KP compound is centred in frame. | Title fades in: **KP MOTORS INDUSTRY · Tanzania**. Ambient sound plus low orchestral or Afro-ambient score. |
| S02 | 0:14–0:24 | Exterior | Drone descends to 25 m and orbits 30° round the façade, 35 mm. | Hall exterior (white block walls, clerestory windows, grey metal roof). A flatbed delivering **steel sheet and RHS bundles** enters the gate. Sign: the KP emblem plus KP MOTORS INDUSTRY. | Gate and truck sound |
| S03 | 0:24–0:34 | Entrance | Transition to FPV at 1.6 m and walking pace, 24 mm. | Glides along the access road, past the guard, through the opening glass entrance doors into reception. | Footsteps, doors |
| S04 | 0:34–0:46 | Identity wall | Slow lateral dolly, 50 mm, shallow depth of field. **No fast moves.** | Tanzanian flag, then the official portrait of President Samia Suluhu Hassan, then the portrait of Mwalimu Julius K. Nyerere, then the KP MOTORS logo wall (the chrome emblem, Ø 1.2 m, with the wordmark). A receptionist and a visiting engineer greet each other. | Caption: *"Built in Tanzania, by Tanzanians."* |
| S05 | 0:46–0:56 | Hall reveal | FPV through the glazed door into the hall, then a crane-up to 6 m, 20 mm. | The **full hall as in reference F3**: daylight through the clerestory windows, a jointed concrete floor, all stages visible. A supervisor briefs four technicians at a stand-up table with a tablet and drawings. | Factory ambience rises |
| S06 | 0:56–1:04 | **1 Raw materials** | Medium tracking shot, 35 mm | A forklift places a sheet bundle on the rack. A storeman scans a barcode tag. RHS lengths go to the cantilever rack. | Caption: *Stage 1 · Raw materials* |
| S07 | 1:04–1:20 | **2 CNC** | (a) Close-up of the laser head, 85 mm. (b) Medium shot at the press brake. (c) Close-up of the machining centre. | (a) A fibre laser cuts the **grille panel with its headlamp openings**, the same part marked by hand in F3, which shows the progress. (b) The operator bends a bracket on the CNC press brake, with the back-gauge moving. (c) Coolant flows over a hub flange. | Caption: *Stage 2 · CNC manufacturing* |
| S08 | 1:20–1:30 | **3 Body fabrication** | Over-the-shoulder, then medium, 35 mm | Two technicians (echoing F4) clamp the yellow-primed RHS rails into the chassis jig and tack-weld them. The cab space-frame sits in its own jig. | |
| S09 | 1:30–1:44 | **4 Robotic welding** | Wide behind the fence, then close-up of the torch (100 mm macro), then the supervisor's view | **Two** 6-axis robots weld the chassis frame on station B of the turntable while the operator loads station A behind a light curtain. Sparks, arc glow through the welding curtain. A supervisor checks the weld schedule on the HMI. | Caption: *Stage 4 · Robotic welding: automation where it pays* |
| S10 | 1:44–1:58 | **5 Mechanical assembly** | Low dolly along the trolley line, 28 mm | M1: the suspension corner is fitted with a torque wrench. M3: the drive motor is lowered on a chain hoist. M4: the **battery pack (F1)** is raised on a lift table, orange HV cables are connected, and an HV-safety sign is visible. | |
| S11 | 1:58–2:10 | **6 Paint and finishing** | Through the booth window, then inside, 50 mm | Cab shells in primer on carriers. A painter in a full air-fed suit sprays **sand / beige** (one green cab also hangs in the background, as in the references). The bake oven doors close. | Caption: *Stage 6 · Paint & finishing* |
| S12 | 2:10–2:26 | **7 Final assembly** | Medium, then a top-down crane shot | The painted cab is lowered onto the chassis. The windscreen goes in with suction cups. Seats and dashboard are fitted. Wheels are torqued. The **box body is lowered by the jib crane** and bolted on. | |
| S13 | 2:26–2:38 | **8 Quality control** | Close-ups, 85 mm | Wheel alignment on the 4-post lift, a gap gauge on the door, headlamp aim, EV diagnostics on a laptop, a water-leak test. A QC engineer in a white coat signs the checklist and hangs a green **PASS** tag. | Caption: *Stage 8 · Quality control* |
| S14 | 2:38–2:52 | **9 Final reveal** | The roller door rises into bright daylight. A low front three-quarter view pulls back (35 mm), then the camera cranes up over the team. | The finished van rolls out silently under electric power. The workforce gathers at the door. The last frame shows the van in the yard with the hall behind. | End card: **KP MOTORS – Transforming Local Industry Through Engineering, Manufacturing and Automation.** Then the 3D chrome emblem turns slowly on black, mirroring the logo reference B1. |

## Visual rules for the whole film

- **Vehicle continuity:** one master vehicle asset (`kp_van.blend`), linked into every scene, never copied, so it cannot drift.
- **Architecture continuity:** one master hall asset, linked. Annexes reuse the same wall, window and truss modules.
- **Light:** sun plus sky as the main source in every interior shot (as in the references), with LED high-bay fixtures as fill.
  The interior grade is cool-neutral and the exterior grade is warm.
- **People:** about 30–40 Black African workers in total, 6–10 visible in each wide shot. Correct PPE for each zone:
  helmets and hi-vis in the logistics and crane areas, auto-darkening masks and leather jackets at welding, an air-fed suit in the paint booth,
  white coats for QC and engineering.
- **Automation level:** 2 robots, 4 CNC machines, 1 laser. Everything else is manual or semi-automatic with fixtures,
  hoists, lift tables and push trolleys. This is a realistic first-phase investment.
- **No on-screen claims** about production volume, prices or certifications unless the client supplies them.

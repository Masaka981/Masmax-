# KP MOTORS – 3D Factory Simulation
## Phase 1–2: Reference Analysis Report

Status: **Draft for client review**. Nothing has been modelled or rendered yet.
Every attachment was inspected. Each one is listed below with what it fixes in the design.

Legend for confidence:
- **[R]** read directly from a reference
- **[E]** estimated from a reference (scale taken from people, wheels or doors)
- **[A]** engineering assumption: no reference exists, so the client should confirm it

---

## 0. What was received, and what is missing

| Category in the brief | Received | Notes |
|---|---|---|
| Vehicle photographs | 7 images (V1–V7) | Two body variants: an open pickup and a box van. Three of the studio images are very small (226–645 px). |
| Factory **exterior** photographs | **None** | The aerial and entrance scenes have no reference yet. See §6. |
| Factory **interior** photographs | 5 frames (F1–F4; F3 was sent twice) | These are frames from a "KP Joint" YouTube video, not the video files. |
| Factory **videos** | **None** (screenshots only) | Camera moves cannot be matched to the real footage until the clips are supplied. |
| Machinery photographs | None as separate files | The machines visible in F1–F4 are catalogued in §3. |
| Branding | 1 emblem frame (B1) | **Confirmed by the client as the official KP MOTORS logo.** There is no vector file and no wordmark file. |
| Portraits (Nyerere, President Samia) | None | See §5. |

Overlays to **exclude** from the reconstruction: the "KAYPEE MOTORS" logo burned into the corner,
the "KP Joint" watermark and the round channel badge. They come from the video edit and are not
signage in the building.

---

## 1. Vehicle analysis (hero vehicle)

### 1.1 Variants found in the references

| ID | Variant | Colour | Front-end design | Use in the simulation |
|---|---|---|---|---|
| V1 | Open pickup (rendered dimension diagram) | Green | Early front: round lamps, small grille slot | **Source of dimensions** |
| F1, F2 | Pickup cab shell, unpainted or in primer, during build | Bright green | n/a | Shows the build sequence: body shell on chassis |
| V2, V3, V4–V6 | **Box van** (cab plus enclosed cargo box) | Sand / khaki (≈ RAL 1019 "grey beige") | Black upper grille panel with a central scoop, rectangular lamps with amber side indicators, chamfered body-colour bumper | **Recommended hero vehicle** |
| V7 | Box van, revised front | White | Larger swept headlamps, black honeycomb mesh grille | Newer or alternative facelift. Do not mix it with V2–V6. |

**Recommendation:** build one cab and chassis platform. Produce it in the factory as a **chassis cab**,
then fit the **sand-colour box body** at final assembly, so the film shows both configurations
of the same vehicle. The V2–V6 front end is used throughout. The client confirms in Question 1.

### 1.2 Dimensions (V1 diagram, in centimetres)

| Item | Value | Confidence | Remark |
|---|---|---|---|
| Overall length | 286 | [R] | Very compact: about 0.7 × a Suzuki Carry |
| Overall body width | 124 | [R] | |
| Cab height (ground to roof) | 140 | [R] as labelled | With 34 cm ground clearance, a 140 cm *overall* height is too low for a seated adult. **Interpreted as cab body height above the chassis**, giving an overall height of ≈ 175–180 cm [E], which matches the people in V2. Needs confirmation. |
| Cab roof width | 100 | [R] | |
| Windscreen width | 106 | [R] | |
| Cab width at the A-pillar / bonnet | 112 / 124 | [R] | |
| Bonnet length | 44 | [R] | |
| Door width | 80 | [R] | Door glass ≈ 60 × 60 |
| Door panel height | 70 | [R] | |
| Cargo bed (pickup) L × W × H | 144 × 124 × 30 | [R] | |
| Tyre | "44" | [R] label | 44 cm is too small for the tyre's outside diameter at this scale. It may be the rim plus sidewall, or the arch opening. The model uses an outside diameter of **≈ 55 cm**, taken from the scale in V2 (looks like 155/80 R13 or 165/70 R13) [E]. |
| Ground clearance | 34 | [R] | Matches V3, which shows exposed lower wishbones |
| Front bumper height / depth | 30 / 50 | [R] | |
| Wheelbase | not given | [E] ≈ 185 cm | Estimated from the 286 cm length and the overhangs in V6 |
| Track | not given | [E] ≈ 108 cm | |
| Box body (van) | not given | [E] ≈ 160 L × 124 W × 150 H, top ≈ 210 cm above the ground | From V6 and V2. Its front overhangs the cab roof. |

### 1.3 Exterior details to preserve (box van, V2–V6)

- Upright, flat-sided cab with a single-piece windscreen, two wipers, black door mirrors on stalks and black window seals.
- Bonnet with a raised central bulge running into the grille scoop.
- Black upper fascia: a hexagonal central intake with a horizontal slot, rectangular headlamps with amber outer indicators, and the round chrome **emblem** on the bumper face.
- Body-colour lower bumper: a faceted "plough" shape with chamfered corners, protruding about 25 cm.
- Exposed front suspension: double wishbones visible under the bumper (V3).
- Black side step under the doors, a "KP"-style badge low on the front door (V6), and an orange stripe along the cargo floor edge.
- Box body: flat GRP or aluminium panels, two **louvred black vents** at the top front, an overhang above the cab and a large logo on the box side.
- Wheels: multi-spoke silver alloys (V6) or steel wheels (V2) on all-terrain tyres. **Alloys** are proposed for the reveal.
- Mud splashes appear in the studio images (V4–V6) for marketing. The factory-fresh vehicle in the film will be **clean**, with an optional muddy outdoor shot at the end.

### 1.4 Powertrain

F1 shows a **sealed black battery pack** (≈ 80 × 35 × 30 cm [E], with a warning label and handles) being
placed beside the chassis. The vehicle is therefore treated as **battery-electric** [A, strongly suggested].
The assembly sequence includes battery and motor installation, high-voltage (orange) cabling and a
"HV" safety station. There is no engine bay or exhaust.

### 1.5 Official logo: the emblem (B1), confirmed by the client

The client confirmed that this emblem **is the KP MOTORS logo**, and it is used everywhere the brand appears.

**Description:** a round, polished **chrome bezel ring**, a recessed **gloss-black enamel** disc,
and a raised, mirror-polished **chrome relief** of a stylised organic head-like form with a large circular
"eye" (a black ring with a small chrome highlight). The relief sits slightly left of centre and runs
past the lower right of the disc. The reference is front-on, so it gives no depth information.

**How it will be built in 3D:**
1. Trace the outline of the relief from B1 as Bézier curves, at the exact proportions of the photo.
2. Build the bezel as a lathe profile. Bevel and sculpt the relief smoothly to match the highlights in B1.
   Depth is an assumption **[A]**: bezel ≈ 3 mm proud, relief ≈ 4 mm high on a 70 mm badge.
3. Materials: chrome (metallic 1.0, roughness 0.05), black enamel (dielectric clear coat), with a slight wear on the bezel edge as in B1.
4. Render a front-on test of the 3D badge beside B1 for client sign-off before it is used.

**Where the logo appears** (one linked master asset, scaled to each use):

| Use | Size | Version |
|---|---|---|
| Front bumper badge (as in V2/V3) | Ø 70 mm | 3D chrome |
| Wheel centre caps | Ø 55 mm | 3D chrome |
| Factory façade sign, beside "KP MOTORS INDUSTRY" | Ø 2.5 m | Brushed steel, backlit at dusk |
| Reception identity wall | Ø 1.2 m | 3D chrome on a dark panel |
| Gate monolith, box-body side, workers' uniforms | Various | Flat print or embroidery of the same outline |
| End card of the film (S14) | Full frame | The 3D badge turning slowly, as in the reference frame |

A vector file (SVG, AI or PDF) from the client would still make the outline exact. If none exists, the trace from B1 is used.

---

## 2. Factory interior architecture

Everything below comes from F1–F4, the only building references.

| Element | Observation | Confidence |
|---|---|---|
| Building type | A large single-storey **high-bay industrial hall**, clear-span, with no internal columns in the view | [R] |
| Size of the main hall | ≈ 60 m × 25 m, eaves ≈ 8–9 m | [E] from window spacing and the people in F3 |
| Walls | **White-painted concrete block**, smooth plaster. A continuous horizontal ledge or beam band at ≈ 4.5 m. | [R] |
| Upper glazing | A row of **rectangular clerestory windows** above the band, ≈ 1.6 × 1.2 m, regularly spaced (≈ 4–5 m) | [R] |
| Lower glazing | Large **full-height glazed panels and double doors** with white frames and green-tinted glass, trees visible outside | [R] |
| Roof | Dark, exposed **steel trusses** with sheet roofing; little daylight from the roof | [R] partly visible |
| Floor | Grey **power-floated concrete** with a grid of saw-cut joints, worn and slightly glossy, with dust and scuffs | [R] |
| Side rooms | A smaller room with a split-unit air conditioner, white walls with a grey-green lower dado, a white-framed window and a doorway into the hall (F2) | [R] |
| Raised platform | A low raised concrete plinth or stage with stored boxes at the back of the hall (F1) | [R] |
| Lighting | Mostly **daylight**: soft, cool-white bounce off the white walls with high contrast at the windows. A few wall lights. | [R] |
| Atmosphere | Clean but working: extension leads on the floor, a toolbox, parts on the floor. This is a **workshop scaling into a factory**, not a showroom. | [R] |

**Preservation rule:** the reconstructed main hall keeps the white block walls, the ledge band, the
clerestory window rhythm, the large glazed lower openings, the dark trusses and the jointed concrete floor.
New zones (paint shop, stores) are built as **annexes in the same construction**, so the architecture
stays recognisable.

---

## 3. Equipment visible in the references (current state)

| Equipment | Ref | Role in the film |
|---|---|---|
| Manual **sheet-metal folding brake** (yellow), galvanised sheet with headlamp cut-outs marked in red | F3 | "Before" state. Upgraded to a **CNC press brake** and a CNC cutting table, with the manual brake kept for prototypes. |
| Red **hydraulic shop press** / engine crane frame | F2, F3 | Kept in the mechanical assembly area |
| RHS (rectangular hollow section) steel chassis rails in yellow primer, hand **gas or MIG welding** with goggles | F4 | Chassis frame. Its repeat joints are moved into the robot cell. |
| Tubular **cab space-frame** (roll-cage style) | F4 background | Body-in-white structure. Panels are bonded or riveted onto it. |
| Front suspension sub-assembly with coil spring, wishbones and steering rack | F4 | Mechanical assembly |
| Green and orange finished cab bodies | F4 background | Colour options exist. Green is used for one vehicle in the background WIP. |
| Light-blue moulded panel | F3 foreground | Suggests **GRP (fibreglass)** body panels [E] |
| Lithium battery pack | F1 | EV installation station |
| Ratchet straps and chains, an orange toolbox, cable reels | F1 | Set dressing |
| Small white electric city car in the hall | F3 | Second KP product in the background (non-hero) |

---

## 4. Workforce observed

The references show Black African technicians and engineers in a mix of dark work T-shirts, light-blue shop coats,
office shirts and caps. **Personal protective equipment (PPE) is currently minimal** (gas goggles, some gloves).
The simulation shows the target state:
navy coveralls with high-visibility trim and the KP logo, helmets in the welding and heavy-lift areas, safety boots,
glasses, leather welding jackets and auto-darkening masks, and white coats for QC and engineering. The
look of the people stays the same.

---

## 5. National identity wall: how the portraits will be handled

- The framed **Tanzanian flag**, KP branding and the frames themselves will be modelled in 3D.
- I will **not** generate or sculpt the faces of Mwalimu Julius K. Nyerere or President Samia Suluhu Hassan.
  AI-generated likenesses of real people are inaccurate and would be disrespectful on an official wall.
- Instead, each frame has an **image texture slot**. The client supplies the **official portraits**
  (for example the State House official portrait of the President and an archival photograph of Mwalimu Nyerere),
  at least 1500 px on the long side, with permission to use them. They are mapped flat behind glass, so they appear exactly as photographed.
- Hang them in the order of Tanzanian office custom: the President's portrait in the place of honour, Mwalimu Nyerere beside it,
  and the flag on a staff or framed on the wall. The client should confirm the protocol.
- This session's network cannot reach image sites, so the client has to supply the files.

---

## 6. Exterior and aerial shots: no reference

No exterior photos were attached. Until they arrive, these assumptions apply **[A]**:

- A single large hall with a pitched or shallow-pitched **corrugated metal roof** (mid-grey), white block walls and the same clerestory windows on the outside.
- A fenced compound with a perimeter wall and gate house, a red laterite and murram yard, a paved access road, and mango, neem and coconut trees
  (consistent with the greenery outside the windows in F3, F4 and the coastal V7).
- A new "**KP MOTORS INDUSTRY**" sign on the façade and a monolith sign at the gate.
- Neighbouring light-industrial sheds and a main road with bajaji and trucks for the context fly-over.

**Requested:** exterior photos, a phone video walk round the outside, or the site location (region or
coordinates), so the aerial approach matches reality.

---

## 7. Inconsistencies and open points

1. **Brand name:** the video overlay says "KAYPEE MOTORS", the brief says "KP MOTORS INDUSTRY", and the vehicle badge shows "KP".
   The proposal is "KP MOTORS INDUSTRY" on the building and "KAYPEE MOTORS" as the small subtitle. To be confirmed.
2. **Front-end versions:** V1 (round lamps), V2–V6 (rectangular) and V7 (swept with mesh grille). V2–V6 is proposed as the hero.
3. **Cab height of 140 cm** is ambiguous (see §1.2).
4. **"Tyre 44"** is ambiguous (see §1.2).
5. **F3 was received twice** (identical content). No reference was discarded.
6. The vehicle has **no rear or interior reference**. The rear lamps, tailgate or box door and the dashboard are designed as [A] in a style consistent with the front.

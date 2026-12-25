# Machine design

![Layout](layout.svg)

Makes a plain, open-top kraft bag with side gussets and a pasted block bottom. The top is rolled closed by hand after filling; the 30 mm top allowance is for that.

## How it works

1. **Unwind.** The roll sits on a 40 mm shaft with a band brake. A weighted dancer roller releases the brake as paper is used and stores slack, so the feed motor never has to jerk the roll.
2. **Slit.** A rotary knife pair trims the web to blank width. The rail spans the full 1,200 mm so a second pair and second former can be added for two-up.
3. **Feed and seam glue.** The stepper turns the 60 mm feed roller. Just after it, a wheel running in a tray puts a glue stripe on the underside of the 20 mm flap. A second roller after the former, chained to the first and about 1% faster, pulls the paper through.
4. **Form.** The web wraps around the forming plates, the gusset plates push the sides in, and the pull roller presses the seam.
5. **Cut and bottom glue.** The cam-driven blade cuts the tube. The same stroke lifts a glue pad that stamps the patch for the bottom.
6. **Open.** Jaws with suction cups open the leading (top) end and move the tube forward to the fold plane, 200 mm from the cut line.
7. **Mandrel in.** The mandrel slides into the open tube, leaving a length of G past its face.
8. **Fold.** Side flaps tuck in, the lower flap folds up, then the upper flap folds down onto the glue and is held for 1.5 s.
9. **Eject.** The mandrel pulls out, a stop holds the bag back, and it drops between the support rails. Stack bags under a light weight while the glue dries.

The cutting, gluing and folding stations are detailed in **[STATIONS.md](STATIONS.md)**.

The mandrel is four corner bars that move with the two handwheels through sliding square bars. A bolt-on face plate closes the middle gap.

## Changing size

| Setting | Rule | Small | Medium | Large |
|---|---|---|---|---|
| Slitter, blank width | 2(W+G)+20 | 300 | 440 | 580 |
| Handwheel 1, width DRO | W | 100 | 140 | 200 |
| Handwheel 2, gusset DRO | G / 2 | 20 | 35 | 40 |
| Jaw position from the cut line | H+G+30 | 270 | 370 | 510 |
| Tube advance, slotted link | 200 - G | 160 | 130 | 120 |
| Glue and fold settings | see STATIONS.md | | | |
| Mandrel face plate | (W-2) x (G-2) | 98x38 | 138x68 | 198x78 |
| Feed preset switch | | 1 | 2 | 3 |
| Main shaft | | 12 rpm | 12 rpm | 10 rpm |

All in mm. Turn the power off and lock it before changing settings.

## Drive

1 HP four-pole motor (1,400 rpm at 50 Hz), 60:1 worm gearbox, 17:30 chain (08B). This gives 12 rpm at about 45 Hz and 10 rpm at about 38 Hz. Limit the drive to 50 Hz and set a current limit, so a jam stalls the motor instead of breaking parts.

## Cam timing (one turn = one bag)

| Motion | Shaft angle |
|---|---|
| Paper feed | 0 to 78 |
| Blade down and glue pad up / back | 78 to 98 / 98 to 118 |
| Jaws grip and open the tube | 78 to 108 |
| Tube moves to the fold plane | 108 to 130 |
| Mandrel in | 108 to 152 |
| Side tucks in / out | 144 to 162 / 166 to 184 |
| Lower arm in / out | 152 to 170 / 172 to 190 |
| Upper arm in | 180 to 198 |
| Press and hold (1.5 s at 12 rpm) | 198 to 306 |
| Upper arm out | 306 to 324 |
| Mandrel out, bag stripped | 310 to 354 |
| Jaws return | 324 to 346 |
| Bag drops | 346 to 22 |

## Weakest points, so test these first

1. **Opening the tube with suction cups.** Kraft is porous. Test with a hand-made tube, the pump and two cups before building the jaws. If it fails, run the bottom former as a slower hand-loaded station with its own guarding.
2. **1.5 s glue hold.** Starch may not grip in this time. Test on your paper. PVA grabs faster; a slower shaft gives a longer hold.
3. **Web pull through the former.** It must stay under 50 N, or the feed will slip or stall.
4. **Hoist.** Pre-slit 600 mm diameter rolls weigh about 58, 86 and 113 kg (300, 440 and 580 mm wide). A full 1,200 mm roll is about 234 kg. Do not lift any of them by hand.

## Files

| File | Contents |
|---|---|
| `params.json` | Design dimensions |
| `build.py` | Makes the cut list and drawings, and runs the checks: `python3 -m mechanical.build` |
| `cut_list.csv`, `fasteners_bearings.csv` | Parts to cut and buy |
| `mandrel_large.dxf`, `.svg` | CNC files. Cut from the CUT and DRILL layers only |
| `lead_screws.md` | Screws and nuts |
| `STATIONS.md`, `stations.py`, `stations/` | Cutting, gluing and folding stations: build guide, geometry, CNC files |

Not designed in detail yet: the jaws, mandrel slide and its cam, bag drop, tube former, and guards.

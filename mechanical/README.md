# Machine design

![Layout](layout.svg)

Makes a plain, open-top kraft bag with side gussets and a pasted block bottom. The top is rolled closed by hand after filling; the 30 mm top allowance is for that.

## How it works

1. **Unwind.** The roll sits on a 40 mm shaft with a band brake. A weighted dancer roller releases the brake as paper is used and stores slack, so the feed motor never has to jerk the roll.
2. **Slit.** A rotary knife pair trims the web to blank width. The rail spans the full 1,200 mm so a second pair and second former can be added for two-up.
3. **Feed.** The stepper turns the 60 mm feed roller. Paper cannot be pushed through a former, so a second roller after the former, chained to the first and about 1% faster, pulls it.
4. **Form.** The web wraps around the forming plates. The gusset plates push the sides in. The seam is glued and pressed.
5. **Cut.** The cam-driven blade cuts the tube.
6. **Carry.** Jaws with suction cups open the leading (top) end. The cam-driven carriage pulls the tube onto the mandrel, leaving a length of G past its face.
7. **Fold.** Side flaps tuck in, the first main flap folds, glue goes on, the second folds, and the arm holds.
8. **Eject.** The returning carriage strips the bag off. The table flap drops it into a bin. Stack bags under a light weight while the glue dries.

The mandrel is four corner bars that move with the two handwheels, so it covers every size in the range. A bolt-on face plate closes the middle gap. Cut a new face plate, (W - 2) x (G - 2) mm, for any new regular size.

## Changing size

| Setting | Rule | Small | Medium | Large |
|---|---|---|---|---|
| Slitter, blank width | 2(W+G)+20 | 300 | 440 | 580 |
| Handwheel 1, width DRO | W | 100 | 140 | 200 |
| Handwheel 2, gusset DRO | G / 2 | 20 | 35 | 40 |
| Carriage jaw position from the cutter | H+G+30 | 270 | 370 | 510 |
| Carriage stroke, slotted link | 560 - G | 520 | 490 | 480 |
| Mandrel face plate | (W-2) x (G-2) | 98x38 | 138x68 | 198x78 |
| Feed preset switch | | 1 | 2 | 3 |
| Main shaft | | 12 rpm | 12 rpm | 10 rpm |

All in mm. Turn the power off and lock it before changing settings.

## Drive

1 HP four-pole motor (1,400 rpm at 50 Hz), 60:1 worm gearbox, 17:30 chain (08B). This gives 12 rpm at about 45 Hz and 10 rpm at about 38 Hz. Limit the drive to 50 Hz and set a current limit, so a jam stalls the motor instead of breaking parts.

## Cam timing (one turn = one bag)

| Step | Angle | At 12 rpm | At 10 rpm |
|---|---|---|---|
| Feed | 82 | 1.14 s | 1.37 s |
| Cut | 20 | 0.28 s | 0.33 s |
| Open jaws | 20 | 0.28 s | 0.33 s |
| Carry onto mandrel | 44 | 0.61 s | 0.73 s |
| Fold and glue | 42 | 0.58 s | 0.70 s |
| Press and hold | 108 | 1.50 s | 1.80 s |
| Eject | 44 | 0.61 s | 0.73 s |

The six cams are: blade, jaws, carriage (40 mm lift, 800 mm lever), side tuck, main flaps with glue, and drop flap.

## Weakest points, so test these first

1. **Opening the tube with suction cups.** Kraft is porous. Test with a hand-made tube, the pump and two cups before building the carriage. If it fails, run the bottom former as a slower hand-loaded station with its own guarding.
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

The cam profiles, brackets, guards and weld details are not drawn yet.

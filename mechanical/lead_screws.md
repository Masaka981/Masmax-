# Lead screws and nuts

All screws are Tr16 x 4, right-hand, single start: **4 mm per handwheel turn**. They are self-locking (`build.py` checks this), but fit a clamp lever to each slide.

| Axis | Screws | Screw length | Design travel | Used by the size range | Readout |
|---|---|---|---|---|---|
| Width (handwheel 1) | 2: former, mandrel | 250 mm | 100 mm | W 100 to 200 | DRO reads W |
| Gusset and depth (handwheel 2) | 4: two gusset plates, two mandrel yokes | 200 mm | 40 mm each | 20 to 40 mm | DRO reads plate insertion = **G / 2** |
| Slitter rail | 1 | 450 mm | 300 mm | Blank 300 to 580 mm (280 mm) | Scale on the rail |

- One side of the former and mandrel is a fixed datum. The other side moves the full 100 mm.
- The two screws of a pair must push in opposite directions. Reverse one with a 1:1 gear pair, so no left-hand thread is needed.
- The moving-side gusset screw is driven from a 12 mm square bar, so its sprocket can slide as the width changes.
- 0 to 20 mm insertion is only for threading the web.

## Nut (7 needed, make 8, bronze, lathe-made)

| Feature | Size |
|---|---|
| Body | 28 mm OD x 30 mm long, h9 |
| Flange | 48 mm OD x 10 mm, 4 holes 5.5 mm on 38 mm PCD |
| Bore before threading | 12.0 to 12.1 mm |
| Thread | Tr16 x 4, 30 degree form, major diameter 16.5 mm, pitch diameter 14 mm |
| Entry chamfer | 1.5 mm x 45 degrees, both ends |
| Grease hole | 4 mm, to mid-thread |

1. Turn the flange, body and bore in one setting.
2. Single-point the thread with a 30 degree internal tool. Fit it to the real screw, aiming for 0.1 to 0.2 mm axial play.
3. Always approach a setting from the same direction, so the play does not matter.
4. Turn the screw ends to 12 mm for 6201 bearings, with an M10 locknut.

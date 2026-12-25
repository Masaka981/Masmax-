# Assumptions: paper bag machine

Values given in the brief are not repeated here. "Open" items need the owner's
answer before the design files that depend on them are made.

## Made so far (calculator only)

| # | Assumption | Where | Effect if wrong |
|---|---|---|---|
| A1 | Feed stepper: 200 steps/rev, 8 microsteps, direct 1:1 drive, giving 8.4883 steps/mm | `calc/config.json`, `calc/presets.json` | Feed steps change. Calibrate each preset on real paper |
| A2 | 60 mm is the feed roller diameter over the rubber lagging | `calc/config.json` | Steps/mm and roller core size change |
| A3 | Bags with H above 270 mm run at 10/min (6 s cycle), all others at 12/min (5 s). The brief gives rates only for the three main sizes | `calc/config.json` | Output of in-between sizes |
| A4 | The width and gusset DROs are zeroed to read W and G directly | `calc/presets.json` | Preset readings only |
| A5 | Mandrel is exactly W x G, as in the brief, with no clearance for paper thickness | `calc/presets.json` | Bag fit. Check on a test bag |
| A6 | Sizes outside 100-200 x 40-80 x 200-400 mm are rejected | `calc/config.json` | None within the brief |

## Open

| # | Question | Affects |
|---|---|---|
| Q1 | The brief is cut off in Costing, after "TZS 15,000/day each," | Unit cost and all later deliverables |
| Q2 | How the unused roll width is handled when running one-up | Paper cost, slitter, frame |
| Q3 | Largest roll diameter or weight | Shaft, bearings, brake, frame, feed |
| Q4 | Single-phase or three-phase supply; fixed or variable speed | Motor, speed control, contactor, cost |
| Q5 | Emergency stop and guard interlock level | Safety, wiring, cost |
| Q6 | Quoted prices, or estimates marked as unverified | BOM, budget check |

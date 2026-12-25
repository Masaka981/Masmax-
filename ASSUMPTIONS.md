# Assumptions: paper bag machine

Values given in the brief are not repeated. On 2026-12-25 the owner sent photos of the bags wanted and said to "be free on designing", so the design choices below were made without asking one by one. **Confirm** marks those to check before buying or cutting.

## Bag

| # | Assumption | Effect if wrong |
|---|---|---|
| A1 | Plain open-top bag as in the photos. The machine does not fold the top; the 30 mm allowance is for rolling it by hand | A top-folding station would be needed. **Confirm** |
| A2 | The G in the blank length forms the bottom, so all four bottom flaps are G long | Blank length, fold arms |

## Machine

| # | Assumption | Effect if wrong |
|---|---|---|
| A3 | Feed stepper: 200 steps/rev, 8 microsteps, 1:1, 60 mm over the rubber = 8.4883 steps/mm | Calibrate on real paper |
| A4 | Bags over 270 mm high run at 10/min, all others at 12/min | Output of in-between sizes |
| A5 | Width DRO reads W. Gusset DRO reads plate insertion, G/2, because each plate makes half the pleat. The 40 mm travel is 0 to 40 mm per plate | Settings table |
| A6 | Mandrel is 2 mm smaller than W and G so the tube can slide on. The brief says W x G | Bag fit. **Confirm on a hand-made tube** |
| A7 | Rolls start pre-slit to blank width, one-up. The frame takes 1,200 mm for two-up later | Confirmed by the owner. The slitter stays, as in the brief, for trimming and later two-up |
| A8 | Largest roll: 600 mm diameter, about 234 kg at 1,200 mm wide (paper at 700 kg/m3), loaded with a hoist | 600 mm confirmed by the owner. Pre-slit rolls weigh about 58, 86 and 113 kg |
| A9 | A dancer, a second pull roller after the former, suction-cup jaws and a feed controller were added. The brief did not have them, but the machine would not run without these functions | Cost |
| A10 | Web pull under 50 N; feed at 500 mm/s and 2,000 mm/s2; stepper gives 80% of 3 Nm at speed | Feed motor size. Measure |
| A11 | Other dimensions in `mechanical/params.json` and the parts list are first-design values, not tested on a machine | Fit |

### Cutting, gluing and folding stations

| # | Assumption | Effect if wrong |
|---|---|---|
| S1 | "Folding station" means folding the bag bottom. The tube former is a later step | Order of work |
| S2 | The mandrel slides into the tube. Earlier the tube was pulled over the mandrel, but the jaws would have hit the fold arms | Jaws and mandrel slide |
| S3 | Bottom glue is stamped during the cut, before folding, because there is no time for it during the fold | Glue must stay wet for about 1 s |
| S4 | Tube is up to 5 plies x 0.11 mm; paper shear strength 60 MPa; dull blade needs 4 times the force | Lever and cam load |
| S5 | W is at least G + 40, so the bottom flaps have room for glue. Squarer bags in the range are not covered | Size range. **Confirm** |
| S6 | Arm plates, face plate and glue pad are swapped per size. In-between sizes use the next smaller arm plates | Change-over time |
| S7 | Smallest gap between fold arms is 1.2 mm by calculation, before cable stretch and wear | Collision. Check by hand crank |
| S8 | `costing/` was not updated for these details, as the owner asked to set prices aside | Build cost |

## Electrical and safety

| # | Assumption | Effect if wrong |
|---|---|---|
| A12 | One 1 HP three-phase motor for all sizes, on a VFD with single-phase 230 V input | Single-phase supply confirmed by the owner |
| A13 | Two-channel safety relay, two contactors in series, two emergency stops, four guard switches, manual reset | Do not reduce this to save money |
| A14 | No formal risk assessment has been done | Needed before anyone operates the machine |

## Cost

| # | Assumption | Effect if wrong |
|---|---|---|
| A15 | Every BOM price is an estimate. No Dar es Salaam quotes were found online | Build cost. **Get quotes** |
| A16 | Paper TZS 2,800/kg | The largest cost per bag. **Get a quote** |
| A17 | Electricity TZS 300/kWh (published figures range from 256 to 450); average load 0.6 kW | Small |
| A18 | Glue TZS 1,500/kg, 50 g/m2 wet | Small |
| A19 | Machine life 3 years, 300 days a year, maintenance 5% of build cost a year | Small |
| A20 | One 8-hour shift. Your own build labour, workshop power, hoist and transport are not in the build cost | Build cost |

## Open

The brief ends partway through the costing section, after "TZS 15,000/day each,". Anything after that has not been built.

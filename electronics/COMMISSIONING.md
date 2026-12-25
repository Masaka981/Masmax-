# Commissioning checklist

Do these in order. Stop if a step fails.

## 1. Safety, with no paper
- [ ] Earth continuity from every metal part to the busbar is below 0.1 ohm
- [ ] RCD trips on its test button
- [ ] Each emergency stop drops K1 and K2, and removes VFD and stepper power
- [ ] Each guard, opened alone, does the same
- [ ] With one channel of any switch disconnected, the relay will not reset
- [ ] With K1 blocked closed (power isolated while fitting the block), the relay will not reset. Repeat for K2
- [ ] Reset alone does not start anything. A power cut and return does not start anything
- [ ] Stopping time measured at 12 rpm: ____ s. No hazard can be reached in that time

## 2. Main drive
- [ ] Turn the shaft by hand through one full turn: nothing collides
- [ ] Motor direction correct. VFD limited to 50 Hz, motor current set from the label
- [ ] 12 rpm at about 45 Hz and 10 rpm at about 38 Hz, timed over 10 turns
- [ ] Run 30 minutes empty. Motor, gearbox and bearings stay touchable

## 3. Feed axis
- [ ] Load `grbl_settings.txt`, read back with `$$`
- [ ] Paper moves forward. If not, set `$3=1`
- [ ] Spring balance at the pull roller: web pull under 50 N
- [ ] Feed 1,000 mm three times and measure. New steps/mm = old x 1000 / measured
- [ ] Put the result in `calc/presets.json` and `feed_sync.ino` for each size
- [ ] Shaft sensor is on for 78 degrees, and the blade is clear for all of it
- [ ] 20 cuts per size: length within 1 mm
- [ ] Block the feed: the controller stops the main drive before the blade falls

## 4. Width axis (handwheel 1)
- [ ] Zero the DRO so it reads 100 with a 100 mm gauge block in the former
- [ ] Reads 200 with a 200 mm gauge, within 0.3 mm
- [ ] The mandrel measures 2 mm less than the DRO at 100, 140 and 200

## 5. Gusset axis (handwheel 2)
- [ ] DRO reads 0 with both plate edges level with the former sides
- [ ] At 20, 35 and 40, both plates are inserted equally, within 0.3 mm
- [ ] The mandrel depth measures 38, 68 and 78 mm
- [ ] At W = 100 and gusset DRO 40, the plates do not touch the centre spacers

## 6. Slitter axis
- [ ] Blank width at 300, 440 and 580 mm is within 1 mm
- [ ] Knife guard covers everything except the paper path

## 7. Bottom former
- [ ] Cups open 50 tubes in a row
- [ ] Tube stands G past the mandrel face, within 2 mm
- [ ] Follow the bench tests in `mechanical/STATIONS.md` first
- [ ] Bottom holds after ejection. Fill 10 bags with 1 kg of sand after drying
- [ ] 100 bags in a row at full speed per size, rejects counted: ____

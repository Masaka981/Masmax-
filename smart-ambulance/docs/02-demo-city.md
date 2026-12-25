# 2. The demo city

![Board plan](../hardware/drawings/demo-city.svg)

One 2400 × 1200 mm board. Positions are millimetres from the south-west corner. The drawing is made from
[`core/city.js`](../core/city.js), the same file the server and the app use.

| Item | Position | Notes |
|---|---|---|
| Roads | Main Street y = 700; avenues x = 500, 1200, 1900 | 320 mm wide: a 160 mm middle lane for the ambulance and 80 mm each side |
| Crossings 1, 2, 3 | (500, 700), (1200, 700), (1900, 700) | Stop lines 180 mm before the centre |
| Pickup | (500, 100) | Start of the route: put the ambulance's **front wheels** here |
| Hospital drop-off | (2250, 700) | Mark a 340 × 160 mm bay |
| Route | 2281 mm | North, right turn with 160 mm radius, then east |

## Building it

1. Paint the roads grey, or use tape. Mark the stop lines in white and the route in yellow.
2. Glue on a few strips to disturb the ride: 2 mm card strips across the road for bumps, and a 5° wedge
   about 400 mm long on Main Street between crossings 1 and 2.
3. Make the blocks from cardboard boxes, under 150 mm tall so the audience can see.
4. At each crossing put a pole with two heads, one per road. Each head has a red, a yellow and a green LED.
5. Lead the wires under the board to the second Arduino.

## Wiring: traffic lights (second Arduino Uno)

Each pin → 330 Ω → LED → GND.

| Crossing | East-west red, yellow, green | North-south red, yellow, green |
|---|---|---|
| 1 | D2, D3, D4 | D5, D6, D7 |
| 2 | D8, D9, D10 | D11, D12, D13 |
| 3 | A0, A1, A2 | A3, A4, A5 |

If the server stops, or sends conflicting colours, the heads flash red. They never keep an old green.

## A two-minute demonstration

1. Switch **signal priority off** and drive to the hospital, stopping at red lights. Note the time.
2. Go back to pickup, switch **priority on** and repeat. Each light changes before you arrive.
3. Switch **deck leveling off and on** over the wedge and watch the two lines in the app.

In simulation the trip averages 29 s with priority and 45 s without. This depends on the demo's short signal timing
and is **not a prediction for real streets**.

## Changing the city

Edit `core/city.js`, run `npm test`, and copy the distances it reports into `ROUTE_CROSSINGS` in the firmware's
`Config.h`. The test fails until both agree. Then run `node hardware/city-drawing.js` for a new plan.

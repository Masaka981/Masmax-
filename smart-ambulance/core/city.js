// The mock city: one description used by the server, the app and the tests.
// Positions are millimetres on the 2400 x 1200 mm board, origin at the south-west corner.

export const CITY = {
  name: 'Demo city',
  width: 2400, height: 1200,
  roadWidth: 320,
  // Where the board is pinned on a real map, and how large one board millimetre is there.
  // The default is an open field (Tempelhofer Feld, Berlin), chosen only because it is empty.
  origin: { lat: 52.4712, lng: 13.3935 },
  metresPerMm: 0.5,
  roads: [
    { name: 'Main Street',   axis: 'EW', at: 700 },
    { name: 'First Avenue',  axis: 'NS', at: 500 },
    { name: 'Second Avenue', axis: 'NS', at: 1200 },
    { name: 'Third Avenue',  axis: 'NS', at: 1900 },
  ],
  // axis: the direction the ambulance arrives from. stop/clear: distance along the route.
  crossings: [
    { id: 1, name: 'Main / First',  x: 500,  y: 700, axis: 'NS' },
    { id: 2, name: 'Main / Second', x: 1200, y: 700, axis: 'EW' },
    { id: 3, name: 'Main / Third',  x: 1900, y: 700, axis: 'EW' },
  ],
  stopLineOffset: 180,          // stop line to intersection centre
  pickup:   { name: 'Pickup',   x: 500,  y: 100 },
  hospital: { name: 'Hospital', x: 2250, y: 700 },
  cornerRadius: 160,
  triggerMm: 400,               // same default as firmware Config.h
  blocks: [                     // [x, y, w, h, kind]
    [40, 900, 280, 260, 'house'], [700, 900, 300, 260, 'shop'], [1400, 900, 300, 260, 'park'],
    [2100, 900, 260, 260, 'hospital'], [40, 60, 280, 440, 'house'], [700, 60, 300, 440, 'park'],
    [1400, 60, 300, 440, 'shop'], [2100, 60, 260, 440, 'house'],
  ],
};

// Route: north on First Avenue, right turn, east on Main Street to the hospital.
const { pickup: P, hospital: H, crossings: [C1], cornerRadius: R } = CITY;
const LEG1 = C1.y - R - P.y;
const ARC = Math.PI / 2 * R;
export const ROUTE_LENGTH = LEG1 + ARC + (H.x - C1.x - R);

/** Point and compass heading (0 = north) at distance s along the route. */
export function pointAt(s) {
  s = Math.min(Math.max(s, 0), ROUTE_LENGTH);
  if (s <= LEG1) return { x: P.x, y: P.y + s, heading: 0 };
  if (s <= LEG1 + ARC) {
    const a = (s - LEG1) / R;
    return { x: C1.x + R - R * Math.cos(a), y: C1.y - R + R * Math.sin(a), heading: a * 180 / Math.PI };
  }
  return { x: C1.x + R + (s - LEG1 - ARC), y: C1.y, heading: 90 };
}

export const ROUTE_POINTS = Array.from({ length: 121 }, (_, i) => pointAt(ROUTE_LENGTH * i / 120));

/** Nearest place on the route to a point on the board: distance along it, and how far off it is. */
export function projectToRoute(x, y) {
  let best = { s: 0, off: Infinity };
  const step = 5;
  for (let s = 0; s <= ROUTE_LENGTH; s += step) {
    const p = pointAt(s), off = Math.hypot(p.x - x, p.y - y);
    if (off < best.off) best = { s, off };
  }
  return best;
}

// Stop line and "box is clear" distance for each crossing.
{
  const o = CITY.stopLineOffset;
  const along = (x) => LEG1 + ARC + (x - C1.x - R);
  for (const c of CITY.crossings) {
    c.stop = c === C1 ? c.y - o - P.y : along(c.x - o);
    c.clear = along(c.x + o);
  }
}

// ---- Board millimetres <-> latitude/longitude (flat-earth; fine at city size) ----
const M_PER_DEG = 111320;
export function toLatLng({ x, y }, origin = CITY.origin) {
  const k = CITY.metresPerMm;
  return { lat: origin.lat + y * k / M_PER_DEG,
           lng: origin.lng + x * k / (M_PER_DEG * Math.cos(origin.lat * Math.PI / 180)) };
}
export function fromLatLng({ lat, lng }, origin = CITY.origin) {
  const k = CITY.metresPerMm;
  return { x: (lng - origin.lng) * M_PER_DEG * Math.cos(origin.lat * Math.PI / 180) / k,
           y: (lat - origin.lat) * M_PER_DEG / k };
}

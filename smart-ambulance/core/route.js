// Priority trigger logic. Same behaviour as firmware/AmbulanceChassis/RouteV2X.h.
import { CITY } from './city.js';

export class RouteTracker {
  constructor() { this.reset(); }
  reset() { this.state = CITY.crossings.map(() => 'idle'); }
  /** Returns [{ id, event: 'REQ' | 'CLR', dist }]. */
  update(s, triggerMm) {
    const out = [];
    CITY.crossings.forEach((c, i) => {
      if (this.state[i] === 'idle' && s >= c.stop - triggerMm && s < c.clear) {
        this.state[i] = 'requested';
        out.push({ id: c.id, event: 'REQ', dist: Math.max(0, c.stop - s) });
      } else if (this.state[i] === 'requested' && s >= c.clear) {
        this.state[i] = 'done';
        out.push({ id: c.id, event: 'CLR', dist: 0 });
      }
    });
    return out;
  }
}
export const nextCrossing = (s) => CITY.crossings.find((c) => s <= c.stop) ?? null;

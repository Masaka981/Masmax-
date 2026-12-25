// One intersection's signal controller: normal two-phase cycle plus emergency priority.
// A priority request never skips yellow, all-red or the minimum green of the other road.

export const TIMING = {        // seconds; short values that suit a tabletop demo
  green: 8, minGreen: 2, yellow: 2, allRed: 1,
  maxPriority: 40,             // give up if the vehicle never reports that it has cleared
};
const other = (axis) => (axis === 'EW' ? 'NS' : 'EW');

export class SignalController {
  constructor(id, offset = 0) {
    this.id = id;
    this.axis = 'EW'; this.phase = 'green'; this.t = offset;
    this.priority = null;      // { axis, age }
  }
  request(axis) { this.priority = { axis, age: 0 }; }
  clear() { this.priority = null; }
  get granted() { return !!this.priority && this.phase === 'green' && this.axis === this.priority.axis; }

  /** Advance by dt seconds. Returns true when any lamp changed. */
  tick(dt) {
    this.t += dt;
    let expired = false;
    if (this.priority && (this.priority.age += dt) > TIMING.maxPriority) { this.priority = null; expired = true; }
    const want = this.priority?.axis, before = this.phase + this.axis;
    if (this.phase === 'green') {
      const end = !want ? TIMING.green : want === this.axis ? Infinity : TIMING.minGreen;
      if (this.t >= end) this.#go('yellow');
    } else if (this.phase === 'yellow') {
      if (this.t >= TIMING.yellow) this.#go('allRed');
    } else if (this.t >= TIMING.allRed) {
      this.axis = want ?? other(this.axis);
      this.#go('green');
    }
    this.expired = expired;
    return before !== this.phase + this.axis;
  }
  #go(phase) { this.phase = phase; this.t = 0; }

  lamp(axis) {
    if (axis !== this.axis || this.phase === 'allRed') return 'R';
    return this.phase === 'green' ? 'G' : 'Y';
  }
  toJSON() {
    return { id: this.id, EW: this.lamp('EW'), NS: this.lamp('NS'), phase: this.phase,
      priority: this.priority?.axis ?? null, granted: this.granted };
  }
}

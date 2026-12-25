// A pretend ambulance that speaks the same serial protocol as the Arduino.
// The road, servo and rubber-mount behaviour is a simple model, not measured data.
import { ROUTE_LENGTH } from './city.js';
import { frame, checksum } from './protocol.js';
import { RouteTracker, nextCrossing } from './route.js';

// Matches Config.h
const LEAD = 0.06, MAX_TILT = 12, MAX_SLEW = 120, DEADBAND = 0.2, SPEED = 80, ACCEL = 120;
const SERVO_LAG = 0.06, MOUNT_TRANSMISSION = 0.4;
const clamp = (v, m) => Math.min(Math.max(v, -m), m);

export class VehicleSim {
  constructor(send) {
    this.send = send;
    this.tracker = new RouteTracker();
    this.stab = true; this.run = true; this.road = 2; this.trigger = 400;
    this.t = 0; this.sinceT = 0;
    this.act = [0, 0]; this.cmd = [0, 0]; this.prev = [0, 0]; this.vib = [0, 0];
    this.reset();
  }
  reset() { this.s = 0; this.v = 0; this.sig = {}; this.tracker.reset(); }

  receive(line) {
    const [text, cs] = line.split('*');
    if (cs !== undefined && cs !== checksum(text)) return;
    const [name, a, b] = text.split(',');
    if (name === 'STAB') this.stab = a === '1';
    else if (name === 'RUN') this.run = a === '1';
    else if (name === 'ROAD') this.road = +a;            // 0 smooth ... 3 potholes
    else if (name === 'TRIG') this.trigger = +a;
    else if (name === 'RESET') this.reset();
    else if (name === 'SIG') this.sig[a] = b;
  }

  step(dt) {
    this.t += dt;
    // Drive: brake for the stop line unless our signal is green.
    const next = nextCrossing(this.s);
    const blocked = next && this.sig[next.id] && this.sig[next.id] !== 'G';
    const room = Math.min(blocked ? next.stop - this.s - 4 : Infinity, ROUTE_LENGTH - this.s);
    const target = this.run ? Math.min(SPEED, Math.sqrt(2 * ACCEL * Math.max(0, room))) : 0;
    this.v += clamp(target - this.v, ACCEL * dt * (target < this.v ? 3 : 1));
    if (this.v < 0.5 && target < 0.5) this.v = 0;
    this.s = Math.min(this.s + this.v * dt, ROUTE_LENGTH);

    // Road shape depends on distance, so the same bumps come back on every trip.
    const k = this.s / 80 * 2 * Math.PI, move = this.v / SPEED;
    const amp = [0.4, 1.8, 3.6, 5.5][this.road];
    const tilt = [amp * (0.6 * Math.sin(0.31 * k) + 0.4 * Math.sin(0.83 * k + 1)),
                  amp * (0.5 * Math.sin(0.23 * k + 2) + 0.4 * Math.sin(0.71 * k))];
    const deck = tilt.map((ch, i) => {
      const rate = (ch - this.prev[i]) / dt; this.prev[i] = ch;
      const want = this.stab ? clamp(-(ch + LEAD * rate), MAX_TILT) : 0, d = want - this.cmd[i];
      if (Math.abs(d) > DEADBAND) this.cmd[i] += clamp(d, MAX_SLEW * dt);
      this.act[i] += dt / (SERVO_LAG + dt) * (this.cmd[i] - this.act[i]);
      return ch + this.act[i] + 0.05 * (Math.random() - 0.5);
    });
    const shake = move * [0.15, 0.5, 1.0, 1.7][this.road] * (1 + 0.5 * Math.sin(1.7 * k)) + 0.03;
    this.vib[0] += dt / (0.3 + dt) * (shake * MOUNT_TRANSMISSION * (0.9 + 0.2 * Math.random()) - this.vib[0]);
    this.vib[1] += dt / (0.3 + dt) * (shake * (0.9 + 0.2 * Math.random()) - this.vib[1]);

    for (const e of this.tracker.update(this.s, this.trigger)) {
      const eta = this.v > 1 ? Math.round(e.dist / this.v * 1000) : -1;
      this.send(frame(`V,${Math.round(this.t * 1000)},${e.id},${e.event},${Math.round(e.dist)},${eta}`));
    }
    this.sinceT += dt;
    if (this.sinceT >= 0.049) {
      this.sinceT = 0;
      const n = nextCrossing(this.s), f = (v, d) => v.toFixed(d);
      this.send(frame(['T', Math.round(this.t * 1000), f(deck[0], 2), f(deck[1], 2), f(tilt[0], 2), f(tilt[1], 2),
        f(this.vib[0], 2), f(this.vib[1], 2), f(this.cmd[0], 1), f(this.cmd[1], 1), f(this.s, 0), f(this.v, 0),
        n?.id ?? 0, n ? f(n.stop - this.s, 0) : 0, (this.stab ? 1 : 0) | 2 | 4 | 8].join(',')));
    }
  }
}

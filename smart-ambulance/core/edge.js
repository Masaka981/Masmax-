// The edge engine: receives vehicle and phone data, runs the signals, publishes state.
// It has no I/O of its own, so it runs unchanged in Node (server.js) and in the browser.
import { CITY, ROUTE_LENGTH, fromLatLng, projectToRoute, pointAt } from './city.js';
import { frame, parseLine, isAllowedCommand } from './protocol.js';
import { RouteTracker, nextCrossing } from './route.js';
import { SignalController } from './signals.js';

const OFF_ROUTE_M = 60;         // phone fixes further away than this are ignored
const MAX_ACCURACY_M = 50;
const STALE_S = 2;

export class EdgeEngine {
  /** toVehicle / toLights: functions that take one line of text (without newline). */
  constructor({ toVehicle = () => {}, toLights = () => {} } = {}) {
    this.toVehicle = toVehicle; this.toLights = toLights;
    this.lights = CITY.crossings.map((c, i) => new SignalController(c.id, i * 2));
    this.priorityOn = true;
    this.origin = { ...CITY.origin };
    this.vehicle = null; this.vehicleAge = Infinity;
    this.phone = null; this.phoneAge = Infinity;
    this.phoneTracker = new RouteTracker();
    this.triggerMm = CITY.triggerMm;
    this.log = []; this.seq = 0; this.time = 0; this.sinceResend = 0;
    this.badLines = 0;
    this.#resetTrip();
  }
  #resetTrip() {
    this.trip = { running: false, seconds: 0, waiting: 0, done: false };
    this.phoneTracker.reset();
    for (const l of this.lights) l.clear();
  }
  #event(hop, text, data = {}) {  // hop: which arrow of the data-flow view it belongs to
    this.log.push({ n: ++this.seq, t: this.time, hop, text, ...data });
    if (this.log.length > 60) this.log.shift();
  }

  // ---- Inputs ----
  fromVehicle(raw) {
    const m = parseLine(raw);
    if (!m) { if (raw.trim()) this.badLines++; return null; }
    if (m.type === 'T') {
      if (this.vehicleAge > STALE_S) this.#sendSignals(true);
      this.vehicle = m; this.vehicleAge = 0;
    } else if (m.type === 'V') this.#v2x(m.id, m.event, m.dist);
    else this.#event('info', `Vehicle says ${m.text}`);
    return m;
  }
  /** fix: { lat, lng, accuracy, speed (m/s or null), roll, pitch, vib } */
  fromPhone(fix) {
    const ok = [fix?.lat, fix?.lng, fix?.accuracy].every(Number.isFinite)
      && Math.abs(fix.lat) <= 90 && Math.abs(fix.lng) <= 180;
    if (!ok) return;
    const xy = fromLatLng(fix, this.origin), { s, off } = projectToRoute(xy.x, xy.y);
    const offM = off * CITY.metresPerMm;
    const num = (v) => (Number.isFinite(v) ? v : null);
    const usable = offM <= OFF_ROUTE_M && fix.accuracy <= MAX_ACCURACY_M;
    const last = this.phone;
    this.phone = { lat: fix.lat, lng: fix.lng, accuracy: fix.accuracy, speed: num(fix.speed),
      roll: num(fix.roll), pitch: num(fix.pitch), vib: num(fix.vib),
      s: usable ? s : last?.s ?? null, off: offM, usable };
    this.phoneAge = 0;
    if (!usable) return;
    const mmPerS = Math.max(0, (this.phone.speed ?? 0) / CITY.metresPerMm);
    if (this.#vehicleLive()) {
      // The Arduino owns the trigger; give it the phone's position (used in SRC,EXT mode).
      if (this.vehicle.source === 'EXT') this.toVehicle(frame(`POS,${Math.round(s)},${Math.round(mmPerS)}`));
    } else {
      for (const e of this.phoneTracker.update(s, this.triggerMm)) this.#v2x(e.id, e.event, e.dist);
    }
  }
  setOrigin({ lat, lng }) {
    if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 85 || Math.abs(lng) > 180) return;
    this.origin = { lat, lng };
    this.phone = null; this.phoneTracker.reset();
  }
  command(line) {
    if (!isAllowedCommand(line)) return false;
    if (line === 'RESET' || line.startsWith('SRC')) { this.#resetTrip(); this.#sendSignals(true); }
    if (line.startsWith('TRIG')) this.triggerMm = +line.split(',')[1];
    this.toVehicle(frame(line));
    if (line === 'RESET') this.#sendSignals(true);   // the vehicle forgot them
    return true;
  }
  setPriority(on) {
    this.priorityOn = !!on;
    if (!on) for (const l of this.lights) l.clear();
    this.#event('info', on ? 'Signal priority switched on' : 'Signal priority switched off');
  }

  // ---- Signals ----
  #v2x(id, event, dist) {
    const light = this.lights.find((l) => l.id === id), c = CITY.crossings.find((x) => x.id === id);
    if (!light) return;
    if (event === 'REQ') {
      this.#event('request', `Vehicle asks for green at ${c.name}, ${Math.round(dist)} mm away`, { id });
      if (!this.priorityOn) { this.#event('refused', 'Priority is off: normal signal timing', { id }); return; }
      light.request(c.axis);
      this.#event('command', `Server gives ${c.name} priority for the ${c.axis === 'EW' ? 'east-west' : 'north-south'} road`, { id });
      if (light.granted) this.#event('granted', `${c.name} is already green: holding it`, { id });
    } else {
      this.#event('request', `Vehicle has cleared ${c.name}`, { id });
      if (light.priority) this.#event('command', `Server returns ${c.name} to normal timing`, { id });
      light.clear();
    }
  }
  #sendSignals(all) {
    this.lights.forEach((l) => {
      if (!all && !l.changed) return;
      const c = CITY.crossings.find((x) => x.id === l.id);
      this.toLights(frame(`L,${l.id},${l.lamp('EW')},${l.lamp('NS')}`));
      this.toVehicle(frame(`SIG,${l.id},${l.lamp(c.axis)}`));
    });
  }
  #vehicleLive() { return this.vehicle && this.vehicleAge < STALE_S; }

  /** Call about 20 times a second. */
  tick(dt) {
    this.time += dt; this.vehicleAge += dt; this.phoneAge += dt; this.sinceResend += dt;
    for (const l of this.lights) {
      const was = l.granted;
      l.changed = l.tick(dt);
      if (!was && l.granted) {
        this.#event('granted', `${CITY.crossings.find((c) => c.id === l.id).name} is green for the ambulance`, { id: l.id });
      }
      if (l.expired) this.#event('info', `Priority at crossing ${l.id} timed out`, { id: l.id });
    }
    const resend = this.sinceResend >= 1;       // keep-alive for the light nodes
    if (resend) this.sinceResend = 0;
    this.#sendSignals(resend);

    const s = this.position(), v = this.vehicle;
    if (s !== null && this.#vehicleLive()) {
      const tr = this.trip;
      if (!tr.done && v.speed > 0) tr.running = true;
      if (tr.running && !tr.done) {
        tr.seconds += dt;
        if (v.speed < 5) tr.waiting += dt;
        if (s >= ROUTE_LENGTH - 5) {
          tr.done = true; tr.running = false;
          this.#event('info', `Arrived at the hospital after ${tr.seconds.toFixed(0)} s`);
        }
      }
    }
  }
  /** Distance along the route in mm: the vehicle's own, else the phone's, else null. */
  position() {
    if (this.#vehicleLive()) return this.vehicle.s;
    if (this.phone && this.phoneAge < 10) return this.phone.s;
    return null;
  }
  snapshot() {
    const s = this.position(), next = s === null ? null : nextCrossing(s);
    return {
      type: 'state', time: this.time, priorityOn: this.priorityOn, triggerMm: this.triggerMm, origin: this.origin,
      vehicle: this.#vehicleLive() ? this.vehicle : null,
      phone: this.phone && this.phoneAge < 10 ? this.phone : null,
      s, at: s === null ? null : pointAt(s),
      next: next && { id: next.id, name: next.name, dist: next.stop - s },
      lights: this.lights.map((l) => l.toJSON()),
      trip: { ...this.trip }, log: this.log.slice(-12), badLines: this.badLines,
    };
  }
}

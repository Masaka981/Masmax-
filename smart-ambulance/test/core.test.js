import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CITY, ROUTE_LENGTH, pointAt, projectToRoute, toLatLng, fromLatLng } from '../core/city.js';
import { frame, parseLine, isAllowedCommand } from '../core/protocol.js';
import { SignalController, TIMING } from '../core/signals.js';
import { EdgeEngine } from '../core/edge.js';
import { VehicleSim } from '../core/vehicle-sim.js';

const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8');
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} vs ${b}`);

test('firmware Config.h matches the city', () => {
  const h = read('../firmware/AmbulanceChassis/Config.h');
  const rows = [...h.match(/ROUTE_CROSSINGS (.*)/)[1].matchAll(/\{(\d), ([\d.]+)f, ([\d.]+)f\}/g)];
  assert.equal(rows.length, CITY.crossings.length);
  rows.forEach((r, i) => {
    assert.equal(+r[1], CITY.crossings[i].id);
    near(+r[2], CITY.crossings[i].stop, 0.1, 'stop'); near(+r[3], CITY.crossings[i].clear, 0.1, 'clear');
  });
  const num = (name) => +h.match(new RegExp(`${name}\\s*=\\s*([\\d.]+)`))[1];
  near(num('ROUTE_LENGTH_MM'), ROUTE_LENGTH, 0.1);
  assert.equal(num('TRIGGER_DISTANCE_MM'), CITY.triggerMm);
  const scad = read('../hardware/cad/ambulance_chassis.scad');
  for (const [c, s] of [['HORN_MM', 'horn'], ['ROLL_LEVER_MM', 'roll_lever'], ['PITCH_LEVER_MM', 'pitch_lever'], ['WHEEL_DIAMETER_MM', 'wheel_d']])
    assert.equal(num(c), +scad.match(new RegExp(`^${s}\\s*=\\s*([\\d.]+)`, 'm'))[1], c);
});

test('route geometry', () => {
  near(pointAt(0).y, CITY.pickup.y, 0.01); near(pointAt(ROUTE_LENGTH).x, CITY.hospital.x, 0.01);
  for (let s = 0; s < ROUTE_LENGTH; s += 10) {
    const a = pointAt(s), b = pointAt(s + 1); near(Math.hypot(a.x - b.x, a.y - b.y), 1, 0.01, `at ${s}`);
    const p = projectToRoute(a.x, a.y); near(p.s, s, 5);
    const back = fromLatLng(toLatLng(a)); near(back.x, a.x, 0.01); near(back.y, a.y, 0.01);
  }
});

test('protocol rejects damaged lines and unknown commands', () => {
  const good = frame('T,1000,0.10,-0.20,3.00,1.00,0.20,0.60,-3.0,-1.0,250,80,1,170,7');
  const t = parseLine(good);
  assert.equal(t.s, 250); assert.equal(t.hasChassis, true); assert.equal(t.source, 'ENC');
  assert.equal(parseLine(good.replace('250', '251')), null);
  assert.equal(parseLine('hello'), null);
  assert.equal(parseLine(frame('T,1,2')), null);
  assert.ok(isAllowedCommand('STAB,1'));
  for (const bad of ['STAB,1\nCAL', 'POS,1,2', 'STAB,2', '', null, { a: 1 }]) assert.ok(!isAllowedCommand(bad));
});

test('signals: never two roads open, and never skip yellow or all-red', () => {
  for (let seed = 1; seed <= 30; seed++) {
    let r = seed * 7919; const rnd = () => (r = (r * 48271) % 2147483647) / 2147483647;
    const c = new SignalController(1); let last = { EW: 'G', NS: 'R' }, redFor = 0;
    for (let i = 0; i < 6000; i++) {
      if (rnd() < 0.01) c.request(rnd() < 0.5 ? 'EW' : 'NS');
      if (rnd() < 0.01) c.clear();
      c.tick(0.05);
      const now = { EW: c.lamp('EW'), NS: c.lamp('NS') };
      assert.ok(now.EW === 'R' || now.NS === 'R', 'conflict');
      for (const a of ['EW', 'NS']) {
        assert.ok(!(last[a] === 'G' && now[a] === 'R'), 'green went straight to red');
        if (last[a] !== 'G' && now[a] === 'G') assert.ok(redFor >= TIMING.allRed - 0.06, 'all-red too short');
      }
      redFor = now.EW === 'R' && now.NS === 'R' ? redFor + 0.05 : 0;
      last = now;
    }
  }
});

test('signals: priority arrives within the clearance time and expires', () => {
  const c = new SignalController(1); c.request('NS');
  let t = 0; while (!c.granted && t < 20) { c.tick(0.05); t += 0.05; }
  near(t, TIMING.minGreen + TIMING.yellow + TIMING.allRed, 0.2);
  for (; t < TIMING.maxPriority + 1; t += 0.05) c.tick(0.05);
  assert.equal(c.priority, null);
});

function trip(priority, startAt = 0) {
  let edge; const lines = [];
  const car = new VehicleSim((l) => edge.fromVehicle(l));
  edge = new EdgeEngine({ toVehicle: (l) => car.receive(l), toLights: (l) => lines.push(l) });
  car.run = false;
  for (let i = 0; i < startAt * 20; i++) { car.step(0.05); edge.tick(0.05); }
  car.run = true; edge.setPriority(priority);
  let ranRed = 0, prev = car.s;
  for (let i = 0; i < 20 * 180 && !edge.trip.done; i++) {
    car.step(0.05); edge.tick(0.05);
    for (const c of CITY.crossings) if (prev <= c.stop && car.s > c.stop && edge.lights[c.id - 1].lamp(c.axis) === 'R') ranRed++;
    prev = car.s;
  }
  return { ...edge.trip, ranRed, lines, log: edge.log, bad: edge.badLines };
}

test('whole trip: priority shortens it and no red light is run', () => {
  const sums = { on: 0, off: 0 };
  for (let start = 0; start < 22; start += 2) {
    const on = trip(true, start), off = trip(false, start);
    for (const r of [on, off]) { assert.ok(r.done); assert.equal(r.ranRed, 0); assert.equal(r.bad, 0); }
    assert.ok(on.seconds <= off.seconds + 0.2, `start ${start}: ${on.seconds} vs ${off.seconds}`);
    sums.on += on.seconds / 11; sums.off += off.seconds / 11;
  }
  console.log(`   average trip: ${sums.on.toFixed(1)} s with priority, ${sums.off.toFixed(1)} s without`);
  assert.ok(sums.on < sums.off - 2);
});

test('phone alone can drive the priority triggers', () => {
  const edge = new EdgeEngine(); const got = [];
  for (let s = 0; s <= ROUTE_LENGTH; s += 20) {
    edge.fromPhone({ ...toLatLng(pointAt(s)), accuracy: 5, speed: 10 }); edge.tick(1);
  }
  for (const e of edge.log) if (e.hop === 'request') got.push(e.id);
  assert.deepEqual([...got].sort(), [1, 1, 2, 2, 3, 3]);
  const far = new EdgeEngine();
  far.fromPhone({ lat: 0, lng: 0, accuracy: 5, speed: 0 }); assert.equal(far.position(), null);
  far.fromPhone({ ...toLatLng(pointAt(100)), accuracy: 500, speed: 0 }); assert.equal(far.position(), null);
  far.fromPhone(null); far.fromPhone({ lat: 'x' });
});

test('phone position is passed to a vehicle in EXT mode', () => {
  const sent = []; const edge = new EdgeEngine({ toVehicle: (l) => sent.push(l) });
  edge.fromVehicle(frame('T,1000,0,0,0,0,0,0,0,0,0,0,1,420,19'));
  edge.fromPhone({ ...toLatLng(pointAt(300)), accuracy: 5, speed: 10 });
  assert.ok(sent.includes(frame('POS,300,20')), sent.join(' '));
});

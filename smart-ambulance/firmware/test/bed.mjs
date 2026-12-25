// Runs the compiled BedStabilizer sketch on an emulated Uno, in a closed loop with a simple moving
// bed: servos with delay and dead zone, a sprung bed that swings, and noisy, crooked, drifting sensors.
// Run all of it with `node bed.mjs`, or one part: basic, turned, rough, shake or brake.
// The numbers show that the code works. They are not a forecast for the real model.
import { spawn } from 'node:child_process';
import { availableParallelism } from 'node:os';
import { Uno } from './uno.mjs';
import { frame } from '../../core/protocol.js';

let failed = 0;
const check = (ok, text) => { console.log(`${ok ? 'PASS' : 'FAIL'}  ${text}`); if (!ok) failed++; };
const D = 180 / Math.PI, G = 9.80665, ARM = 20, FX = 93.5, SY = 50;

export class Trolley {
  constructor(seed = 1) {
    this.seed = seed; this.road = () => ({}); this.unplugged = {};
    this.servo = [0, 0, 0]; this.roll = [0, 0]; this.pitch = [0, 0]; this.z = [0, 0];
    this.floor = { roll: 0, pitch: 0, rollRate: 0, pitchRate: 0, ax: 0, az: 0 };
    // Mounting errors (deg) and gyro bias (deg/s) of each sensor
    this.err = { bed: { roll: 1.4, pitch: -0.9, bias: [1.8, -2.3, 0.7] }, floor: { roll: -0.6, pitch: 1.1, bias: [-1.1, 0.9, 2] } };
    this.t = 0; this.bedAx = 0; this.bedAz = 0;
  }
  noise(s) { let u = 0; for (let i = 0; i < 6; i++) { this.seed = (this.seed * 16807) % 2147483647; u += this.seed / 2147483647; } return (u - 3) * 1.41 * s; }
  step(dt, pulses) {
    this.t += dt;
    const f = { roll: 0, pitch: 0, ax: 0, az: 0, ...this.road(this.t) };
    f.rollRate = (f.roll - this.floor.roll) / dt; f.pitchRate = (f.pitch - this.floor.pitch) / dt; this.floor = f;
    [9, 10, 11].forEach((pin, i) => {                          // 500 deg/s, 0.6 deg dead zone
      const e = ((pulses[pin] ?? 1500) - 1500) / 10.3 - this.servo[i];
      if (Math.abs(e) > 0.6) this.servo[i] += Math.max(-500 * dt, Math.min(500 * dt, e));
    });
    const [F, L, R] = this.servo.map((a) => ARM * Math.sin(a / D));
    const relPitch = Math.asin(((L + R) / 2 - F) / (2 * FX)) * D, relRoll = Math.asin((L - R) / (2 * SY)) * D;
    // The bed on its springs: 5 Hz, 30% damping
    const w = 2 * Math.PI * 5, c = 0.6 * w;
    const swing = (s, goal, goalRate) => { s[1] += (w * w * (goal - s[0]) + c * (goalRate - s[1])) * dt; s[0] += s[1] * dt; };
    swing(this.roll, f.roll + relRoll, f.rollRate); swing(this.pitch, f.pitch + relPitch, f.pitchRate);
    // Height of the bed relative to the floor
    const a = -w * w * this.z[0] - c * this.z[1] - f.az; this.z[1] += a * dt; this.z[0] += this.z[1] * dt;
    this.bedAz = a + f.az;
  }
  raw(which) {                                                 // 14 bytes, chip down, Y to the front, X to the left
    if (this.unplugged[which]) return undefined;
    const e = this.err[which], bed = which === 'bed', f = this.floor;
    const roll = (bed ? this.roll[0] : f.roll) + e.roll, pitch = (bed ? this.pitch[0] : f.pitch) + e.pitch;
    const az = 1 + (bed ? this.bedAz : f.az) / G, ax = f.ax / G, r = roll / D, p = pitch / D;
    const X = ax * Math.cos(p) - az * Math.sin(p), up = az * Math.cos(p) + ax * Math.sin(p);
    const Y = up * Math.sin(r), Z = up * Math.cos(r);
    const acc = [Y, X, -Z].map((v) => v + this.noise(0.006)), wx = bed ? this.roll[1] : f.rollRate, wy = bed ? this.pitch[1] : f.pitchRate;
    const gyro = [wy, wx, 0].map((v, i) => v + e.bias[i] + this.noise(0.08)), out = [];
    for (const v of [...acc.map((x) => x * 8192), 0, ...gyro.map((x) => x * 65.5)]) {
      const i = Math.max(-32768, Math.min(32767, Math.round(v))) & 0xffff; out.push(i >> 8, i & 255);
    }
    return out;
  }
}

export function start(hex = new URL('../build/BedStabilizer.ino.hex', import.meta.url), seed) {
  const cart = new Trolley(seed), sensors = {};
  Object.defineProperty(sensors, 0x68, { get: () => (cart.unplugged.bed ? undefined : () => cart.raw('bed')) });
  Object.defineProperty(sensors, 0x69, { get: () => (cart.unplugged.floor ? undefined : () => cart.raw('floor')) });
  const uno = new Uno(hex, sensors);
  const run = (ms) => { for (let i = 0; i < ms; i += 2) { uno.run(2); cart.step(0.002, uno.pulse); } };
  const last = () => { const l = uno.lines.findLast((x) => x.startsWith('B,')); const v = l.split('*')[0].split(',').slice(1).map(Number);
    return { bedRoll: v[1], bedPitch: v[2], floorRoll: v[3], floorPitch: v[4], g: v[7], lean: v[8], horn: v.slice(9, 12), flags: v[12] }; };
  return { uno, cart, run, last, said: (s) => uno.lines.some((l) => l.startsWith(`I,${s}`)) };
}

const sum = (list) => (t) => list.reduce((s, [a, hz, ph]) => s + a * Math.sin(2 * Math.PI * hz * t + ph), 0);
const ramp = (t, t0, d) => { const u = Math.max(0, Math.min(1, (t - t0) / d)); return u * u * (3 - 2 * u); };

if (import.meta.url === `file://${process.argv[1]}`) {
  const part = process.argv[2], is = (p) => part === p;
  if (!part) {                                                 // no part named: run them all, side by side
    const parts = ['rough', 'basic', 'brake', 'shake', 'turned']; let bad = 0;
    const worker = async () => { for (let p; (p = parts.shift());) bad += await new Promise((done) =>
      spawn(process.execPath, [process.argv[1], p], { stdio: 'inherit' }).on('exit', (code) => done(code === 0 ? 0 : 1))); };
    await Promise.all(Array.from({ length: Math.min(4, availableParallelism()) }, worker));
    process.exit(bad ? 1 : 0);
  }
  const ready = () => { const b = start(); b.run(3600); b.uno.send('CAL'); b.run(5500); return b; };
  const result = (b, secs) => { b.uno.lines.length = 0; b.uno.send(frame(`TEST,${secs}`)); b.run(12000 + 2 * secs * 1000 + 500);
    const r = (k) => b.uno.lines.find((l) => l.startsWith(`R,${k}`))?.split('*')[0].split(',').slice(2).map(Number) ?? [];
    check(b.said('TEST_DONE') && Math.abs(r('ON')[9] - secs * 100) <= 5, `TEST finishes (${r('ON')[9]} samples)`);
    return { off: r('OFF'), on: r('ON') }; };

  if (is('basic')) {
    const b = start(); b.run(3600);
    check(b.said('NOT_CALIBRATED') && b.said('READY'), 'starts, and asks for calibration');
    b.uno.send('CAL'); b.run(5500); check(b.said('CAL_OK'), 'calibrates');
    let s = b.last(); check(Math.abs(s.bedRoll) < 0.3 && Math.abs(s.bedPitch) < 0.3, `crooked sensors read level after calibration (${s.bedRoll}, ${s.bedPitch} deg)`);
    let t0 = b.cart.t; b.cart.road = (t) => ({ roll: 5 * ramp(t, t0, 0.6), pitch: -4 * ramp(t, t0, 0.6) }); b.run(6000); s = b.last();
    check(Math.abs(b.cart.roll[0]) < 0.5 && Math.abs(b.cart.pitch[0]) < 0.5, `floor tilted 5 and -4 deg: the bed really is at ${b.cart.roll[0].toFixed(2)}, ${b.cart.pitch[0].toFixed(2)} deg`);
    b.uno.send('STAB,0'); b.run(3000); check(Math.abs(b.cart.roll[0] - 5) < 0.4, `leveling off: the bed follows the floor (${b.cart.roll[0].toFixed(1)} deg)`);
    b.uno.send('STAB,1'); b.run(3000);
    b.cart.unplugged.floor = true; b.run(6000); check(Math.abs(b.cart.roll[0]) < 0.8 && !(b.last().flags & 4), `floor sensor unplugged: still level (${b.cart.roll[0].toFixed(2)} deg)`);
    b.cart.unplugged.bed = true; b.run(3000); check(Math.max(...b.cart.servo.map(Math.abs)) < 1.5, 'both unplugged: arms return to the middle');
    b.cart.unplugged = {}; b.run(8000); check((b.last().flags & 6) === 6 && Math.abs(b.cart.roll[0]) < 0.8, `plugged in again: recovers (${b.cart.roll[0].toFixed(2)} deg)`);
    b.cart.road = () => ({}); b.run(3000);
    b.uno.send('LEG,L,30'); b.run(1000); check(Math.abs(b.cart.servo[1] - 30) < 1.5, `LEG,L,30 moves the left arm to ${b.cart.servo[1].toFixed(0)} deg`); b.run(5000);
    b.uno.send('STAB,0'); b.run(3000);                       // leveling would correct for the trim
    const was = b.uno.pulse[11]; b.uno.send('TRIM,R,30'); b.uno.send('TRIM,R,20'); b.run(500);
    check(b.said('TRIM,R,50') && Math.abs(b.uno.pulse[11] - was - 50) < 8, `TRIM adds up and moves the arm (${(b.uno.pulse[11] - was).toFixed(0)} us)`); b.uno.send('TRIM,R,0'); b.uno.send('STAB,1'); b.run(3000);
    b.uno.send('STAT'); b.run(1000); b.uno.lines.length = 0; b.run(1000); b.uno.send('STAT'); b.run(100);
    const us = +b.uno.lines.find((l) => l.startsWith('I,LOOP_US')).split(',')[2].split('*')[0]; check(us < 10000, `slowest loop takes ${us} us of 10000`);
    b.uno.send('NONSENSE'); b.uno.send('STAB,1*00'); b.uno.send('X'.repeat(60)); b.run(200);
    check(['ERR_COMMAND', 'ERR_CHECKSUM', 'ERR_LENGTH'].every(b.said), 'bad commands are refused');
  }
  if (is('turned')) {
    const b = start(); const raw = b.cart.raw.bind(b.cart);
    b.cart.raw = (w) => { const v = raw(w); if (w === 'bed') { const z = -((v[4] << 24 >> 16) | v[5]) & 0xffff; v[4] = z >> 8; v[5] = z & 255; } return v; };
    b.run(6000); check(b.said('BED_SENSOR,WRONG_WAY_UP') && !(b.last().flags & 1), 'a sensor mounted upside down is reported and leveling stays off');
  }
  if (is('rough')) {
    const b = ready(), r = sum([[2, 0.35, 0], [1.2, 0.8, 1], [0.5, 1.4, 2]]), p = sum([[1, 0.5, 2], [0.7, 1.1, 0]]);
    b.cart.road = (t) => ({ roll: r(t), pitch: p(t) }); const q = result(b, 15);
    console.log(`      rough road: bed tilt ${q.off[2]}% of the floor's with servos off, ${q.on[2]}% on (${q.on[0]} of ${q.on[1]} deg)`);
    check(q.on[2] < 60 && q.off[2] > 90, 'servos remove at least 40% of the tilt');
  }
  if (is('shake')) {
    const b = ready(), z = sum([[2.5, 11, 0], [1.5, 14, 1], [1, 19, 2]]);
    b.cart.road = (t) => ({ az: z(t) }); const q = result(b, 8);
    console.log(`      washboard: shaking ${q.off[5]}% with servos off, ${q.on[5]}% on`);
    check(q.on[5] < 60 && q.on[5] - q.off[5] < 8, 'the springs work, and the servos do not add shaking');
  }
  if (is('brake')) {
    const b = ready();                                          // 0.2 g for 0.8 s every 5 s, slow pull away
    b.cart.road = (t) => { const u = t % 5; return { ax: u < 0.05 ? -1.96 * u / 0.05 : u < 0.75 ? -1.96 : u < 0.8 ? -1.96 * (0.8 - u) / 0.05 : u > 2 && u < 4.9 ? 0.54 : 0 }; };
    b.uno.lines.length = 0; let on = 0, off = 0, n = 0;
    for (const s of ['BRAKE,0', 'BRAKE,1']) { b.uno.send(s); b.run(5000); let a = 0; n = 0;
      for (let i = 0; i < 7500; i++) { b.run(2); if (b.cart.t % 5 < 0.8) { const p = b.cart.pitch[0] / D; a += b.cart.floor.ax / G * Math.cos(p) - Math.sin(p); n++; } }
      if (s.endsWith('0')) off = -a / n; else on = -a / n; }
    console.log(`      braking at 0.2 g: average push along the bed ${off.toFixed(3)} g level, ${on.toFixed(3)} g leaning`);
    check(on < 0.7 * off, `leaning removes ${(100 - 100 * on / off).toFixed(0)}% of the push`);
  }
  console.log(failed ? `\n${failed} FAILED` : `\nBED ${part}: ALL PASSED`); process.exit(failed ? 1 : 0);
}

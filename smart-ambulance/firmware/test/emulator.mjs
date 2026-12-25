// Runs the compiled sketches on an emulated Arduino Uno with fake MPU-6050 sensors, and checks
// them against the same protocol code the server uses. Emulated time, no hardware needed.
// It tests the files in firmware/build. After changing a sketch, run firmware/test/run.sh, which rebuilds them.
import { Uno } from './uno.mjs';
import { frame, parseLine } from '../../core/protocol.js';

let failed = 0;
const check = (ok, text) => { console.log(`${ok ? 'PASS' : 'FAIL'}  ${text}`); if (!ok) failed++; };

const built = (name) => new URL(`../build/${name}.ino.hex`, import.meta.url);
const carHex = built('AmbulanceChassis'), cityHex = built('CityTrafficLights');

{ // ---- Ambulance ----
  let chassis = 0, rate = 0, broken = false;
  let uno; const horn = () => ((uno.pulse[9] ?? 1500) - 1500) / 10.3;
  const deckAngle = () => chassis + Math.asin(14 * Math.sin(horn() * Math.PI / 180) / 35) * 180 / Math.PI;
  const sensors = {}; sensors[0x68] = () => ({ roll: deckAngle() }); sensors[0x69] = () => ({ roll: chassis, rate });
  const live = new Proxy(sensors, { get: (t, k) => (broken && k === '104' ? undefined : t[k]) });
  uno = new Uno(carHex, live);
  uno.run(3500);
  const all = () => uno.lines.map(parseLine), T = () => all().filter((m) => m?.type === 'T');
  check(uno.lines.some((l) => l.startsWith('I,READY')), 'starts and reports READY');
  check(all().every(Boolean), `every line parses (${uno.lines.length} lines, e.g. ${uno.lines.at(-1)})`);
  check(T().at(-1).hasDeck && T().at(-1).hasChassis, 'finds both IMUs');
  let n = T().length; uno.run(1000); n = T().length - n;
  check(n >= 19 && n <= 21, `sends ${n} telemetry lines a second`);

  rate = 12; for (let i = 0; i < 100; i++) { chassis += 0.06; uno.run(5); } rate = 0; uno.run(3000); let t = T().at(-1);
  check(Math.abs(t.chassisRoll - 6) < 0.3 && Math.abs(t.deckRoll) < 0.5, `chassis rolled 6 deg, deck held at ${t.deckRoll} deg (servo pulse ${uno.pulse[9].toFixed(0)} us)`);
  uno.send(frame('STAB,0')); uno.run(1500); t = T().at(-1);
  check(!t.stabilise && Math.abs(t.deckRoll - 6) < 0.5, `leveling off: deck follows the chassis (${t.deckRoll} deg)`);
  uno.send('STAB,1'); uno.run(1500);

  uno.send(frame('STAT')); uno.run(50); uno.lines.length = 0; uno.run(1000); uno.send('STAT'); uno.run(60);
  const us = +uno.lines.find((l) => l.startsWith('I,LOOP_US')).split(',')[2].split('*')[0];
  check(us < 10000, `slowest loop takes ${us} us of the 10000 us available`);

  uno.lines.length = 0; uno.send('SRC,SIM'); uno.run(200);
  uno.send(frame('SIG,1,R')); uno.run(6500); t = T().at(-1);
  check(t.speed === 0 && Math.abs(t.s - 418) < 6, `virtual drive waits at the red stop line (${t.s} mm)`);
  const req = all().find((m) => m?.type === 'V');
  check(req?.event === 'REQ' && req.id === 1 && Math.abs(req.dist - 400) <= 2, `asks for priority at ${req?.dist} mm`);
  uno.send(frame('SIG,1,G')); uno.run(1000);
  check(T().at(-1).speed > 0 , 'drives on when the light turns green');

  uno.send('SRC,ENC'); uno.run(100);
  for (let i = 0; i < 20; i++) { uno.D.setPin(2, false); uno.run(10); uno.D.setPin(2, true); uno.run(10); }
  uno.run(100); t = T().at(-1);
  check(Math.abs(t.s - 126) <= 1, `one wheel turn (20 pulses) moves ${t.s} mm (126 expected)`);

  uno.lines.length = 0; uno.send('NONSENSE'); uno.send('STAB,1*00'); uno.send('X'.repeat(90)); uno.run(200);
  check(['ERR_COMMAND', 'ERR_CHECKSUM', 'ERR_LENGTH'].every((e) => uno.lines.some((l) => l.includes(e))), 'bad commands are refused');
  broken = true; uno.run(1500); t = T().at(-1);
  check(!t.hasDeck && Math.abs(uno.pulse[9] - 1500) < 25, 'deck IMU unplugged: servos return to centre, telemetry continues');
  broken = false; uno.run(2500); check(T().at(-1).hasDeck, 'and it recovers when plugged back in');
}
{ // ---- City lights ----
  const uno = new Uno(cityHex); uno.run(100);
  const lit = () => [[2, 3, 4], [5, 6, 7], [8, 9, 10], [11, 12, 13], [14, 15, 16], [17, 18, 19]].map((pins) =>
    pins.map((p, i) => ((p < 8 ? uno.D.pinState(p) : p < 14 ? uno.B.pinState(p - 8) : uno.C.pinState(p - 14)) === 1 ? 'RYG'[i] : '')).join('')).join(',');
  const states = new Set(); for (let i = 0; i < 12; i++) { uno.run(100); states.add(lit()); }
  check(states.size === 2 && [...states].every((s) => !/[YG]/.test(s)), 'no server: every head flashes red');
  for (const l of ['L,1,G,R', 'L,2,R,Y', 'L,3,R,R']) uno.send(frame(l)); uno.run(100);
  check(lit() === 'G,R,R,Y,R,R', `shows what the server sends (${lit()})`);
  uno.send(frame('L,1,G,G')); uno.send('L,2,G,R*00'); uno.run(100);
  check(!/G/.test(lit()), 'conflicting greens and damaged lines never light a green');
  uno.send(frame('L,1,G,R')); uno.run(200); check(lit().startsWith('G'), 'recovers'); uno.run(3200);
  check(!/G/.test(lit()), 'goes back to flashing red after 3 s of silence');
}
console.log(failed ? `\n${failed} FAILED` : '\nALL PASSED'); process.exit(failed ? 1 : 0);

// Rev B: animated close-ups of every motion mechanism -> JPEG frames -> MP4 (ffmpeg).
// Usage (from a folder that has three@0.149 and playwright): node render_video.js out.mp4 [frameDir] [fromClip]
const fs = require('fs'), path = require('path'), {execFileSync} = require('child_process');
const {openScene} = require('./common.js');
const SH = Object.fromEntries(require('./shots.js').map(s => [s.id, s]));
const FPS = 25, W = 1280, H = 720;
const ease = u => u < 0 ? 0 : u > 1 ? 1 : u * u * (3 - 2 * u);
const lerp = (a, b, u) => a + (b - a) * ease(u);
const seg = (u, a, b) => (u - a) / (b - a);                       // local 0..1 inside [a, b]
const there = (u, a, b) => u < 0.5 ? lerp(a, b, seg(u, 0.05, 0.45)) : lerp(b, a, seg(u, 0.55, 0.95));
const G = 250, T = 300, TX = 34;
const shot = id => ({look: SH[id].look, mode: SH[id].mode, cam: [SH[id].p, SH[id].t, SH[id].fov, 'crane']});
const CLIPS = [
  {s: 6, title: 'PORT-CRANE Rev B: how the mechanisms move', sub: '4 TT gear motors with encoders (2 gantry, trolley, hoist)  +  SG90 twistlock spreader  ·  19.05 mm alu tube frame', f: u => {
    const a = -0.95 + u * 0.95, r = 1650;
    return {set: {g: G, t: T, h: 300, carry: true, lk: 1}, cam: [[330 + r * Math.cos(a), r * Math.sin(a) - 100, 1150], [330, 0, 300], 31, 'crane']};
  }},
  {s: 7, title: '1. Gantry travel: omega drive', sub: 'GT2 belt fixed at both rail ends; the motor pulley climbs along it. Each rail has its own TT motor and encoder.', f: u => {
    const g = there(u, G, G + 100);
    return {set: {g, t: T, h: 300, carry: false, lk: 0}, ...shot('gantry'),
      labels: [{p: [125, 0, 49], text: 'GT2 24T pulley', dx: -220, dy: 90}, {p: [148.8, -30, 49.5], text: '608 idler', dx: -60, dy: 150},
               {f: 'world', p: [162, 60, 49.5], text: 'belt: fixed to the rail ends', dx: 120, dy: 100}],
      note: `gantry g = ${g.toFixed(0)} mm   ·   48 mm per motor turn, 40 encoder counts per turn = 0.83 counts/mm   ·   land/sea motors held in step by the PI loops`};
  }},
  {s: 6, title: '1a. The omega loop from above', sub: 'Plates ghosted. The loop travels with the crane; the long belt runs stay still.', f: u => {
    const g = there(u, G, G + 100);
    return {set: {g, t: T, h: 300, carry: false, lk: 0}, ...shot('omega_top'),
      labels: [{p: [125, 0, 52], text: 'motor pulley', dx: -200, dy: -30}, {p: [148.8, -30, 50], text: 'idler', dx: 120, dy: 60}, {p: [148.8, 30, 50], text: 'idler', dx: 120, dy: -60}]};
  }},
  {s: 7, title: '2. Trolley travel', sub: 'Flanged wheels on 608s roll on the girder tubes; a GT2 loop from the boom-root motor pulls the +Y truck', f: u => {
    const t = lerp(T, 560, seg(u, 0.05, 0.9)), x = t + TX;
    return {set: {g: G, t, h: 380, carry: false, lk: 0}, look: ['ties', 'tee'], mode: 'hide', cam: [[x + 210, 270, 780], [x, 0, 585], 30, 'crane'],
      labels: [{f: 'trolley', p: [25, 94, 582.5], text: 'flanged wheel (608)', dx: 120, dy: 170}, {f: 'trolley', p: [-27, -36, 545], text: 'rope sheave (608)', dx: -200, dy: 110}],
      note: `trolley t = ${t.toFixed(0)} mm`};
  }},
  {s: 6, title: '2a. Trolley drive at the boom root', sub: 'TT motor on the bracket, shaft down; the pulley drives the horizontal loop, the tip idler returns it', f: u => {
    const t = lerp(560, 250, seg(u, 0.05, 0.95));
    return {set: {g: G, t, h: 380, carry: false, lk: 0}, ...shot('trolley_drive'),
      labels: [{p: [-80, 56, 606], text: 'encoder', dx: 100, dy: -140}, {p: [20, 63.6, 575.5], text: 'belt -> trolley', dx: 160, dy: 120}]};
  }},
  {s: 7, title: '3. Hoist: motor -> M8 rod -> drum', sub: 'One drum turn = 63 mm of each rope = 31 mm of lift (2 falls). Stopped, the motor brakes and the gearbox holds the load.', f: u => {
    const h = there(u, 300, 240);
    return {set: {g: G, t: 200, h, carry: false, lk: 0}, ...shot('hoist'),
      labels: [{p: [-45, 20, 575], text: 'drum', dx: -150, dy: -150}, {p: [-45, 156, 560], text: 'encoder', dx: 150, dy: 60}],
      note: `spreader height h = ${h.toFixed(1)} mm   ·   1273 encoder counts per metre of lift`};
  }},
  {s: 8, title: '3a. Screw limit switch', sub: 'The slider nut moves 1.25 mm per drum turn; at h = hTop = 495 it presses the KW12 (homing reference, over-travel stop)', f: u => {
    const h = u < 0.7 ? lerp(420, 495, seg(u, 0.05, 0.65)) : 495;
    return {set: {g: G, t: 200, h, carry: false, lk: 0}, ...shot('limit'),
      labels: [{p: [-45, -139, 588], text: 'slider (M8 nut)', dx: 150, dy: -110}, {p: [-45, -160, 580], text: 'KW12', dx: -200, dy: -110}],
      note: h >= 494.9 ? 'LIMIT: switch pressed -> h = hTop' : `h = ${h.toFixed(1)} mm`};
  }},
  {s: 9, title: '3b. Reeving: 2 ropes x 2 falls', sub: 'Trolley travel only moves rope through the sheaves: the spreader keeps its height. The drum alone sets h.', f: u => {
    const t = u < 0.5 ? lerp(220, 420, seg(u, 0.03, 0.45)) : 420, h = u < 0.5 ? 300 : lerp(300, 180, seg(u, 0.55, 0.95));
    return {set: {g: G, t, h, carry: true, lk: 1}, look: SH.reeving.look, mode: SH.reeving.mode, cam: [[T + TX, -760, 470], [T + TX - 20, 0, 420], 34, 'crane'],
      labels: [{f: 'trolley', p: [-27, -36, 556.5], text: 'sheave A', dx: -160, dy: -70}, {f: 'trolley', p: [27, -36, 556.5], text: 'sheave B', dx: 120, dy: -70},
               {f: 'spreader', p: [0, -36, 25], text: 'spreader sheave', dx: 160, dy: 20}],
      note: u < 0.5 ? `trolley moving: h stays ${h.toFixed(0)} mm` : `hoist lowering: h = ${h.toFixed(0)} mm`};
  }},
  {s: 12, title: '4. Spreader: land, lock, lift', sub: 'The landed switch closes on the roof, the SG90 turns both twistlocks 90 deg under the roof slots, then the hoist lifts (portal beams hidden)', f: u => {
    const h = u < 0.35 ? lerp(190, 70, seg(u, 0.02, 0.33)) : u < 0.6 ? 70 : lerp(70, 190, seg(u, 0.62, 0.98));
    const lk = u < 0.4 ? 0 : u < 0.55 ? ease(seg(u, 0.4, 0.55)) : 1, carry = u >= 0.6;
    const note = u < 0.33 ? 'lowering ...' : u < 0.4 ? 'LANDED: switch closed' : u < 0.55 ? `LOCK: servo ${(45 + 90 * lk).toFixed(0)} deg` : u < 0.6 ? 'LOCKED' : 'lifting the container';
    return {set: {g: G, t: 250, h, carry, lk}, hideYard: carry, look: ['portal'], mode: 'hide', cam: [[250 + TX + 136, -170, 190], [250 + TX, 0, 90], 34, 'crane'],
      labels: [{f: 'spreader', p: [12, -57, 10], text: 'landed switch', dx: -200, dy: -60}, {f: 'spreader', p: [0, 6, 40], text: 'SG90', dx: 150, dy: -60},
               {f: 'spreader', p: [3, 52, 9], text: 'crank + link', dx: 150, dy: 40}], note};
  }},
  {s: 6, title: '4a. Twistlock from below', sub: 'Open: the head lines up with the 6.6 x 12.6 roof slot. Locked: turned 90 deg, it hooks under the roof.', f: u => {
    const lk = there(u, 0, 1);
    return {set: {g: G, t: T, h: 300, carry: false, lk}, ...shot('twistlock'),
      labels: [{f: 'spreader', p: [0, -55, -4], text: 'twistlock head', dx: -150, dy: 140}], note: `servo ${(45 + 90 * lk).toFixed(0)} deg  (ulDeg 45 = open, lkDeg 135 = locked)`};
  }},
  {s: 5, title: '5. Encoder', sub: '20-slot disc on the 2nd TT shaft + LM393 slot sensor: 40 counts per turn. The firmware runs a PI position loop per motor.', f: u => {
    const g = lerp(G, G + 60, u);
    return {set: {g, t: T, h: 300, carry: false, lk: 0}, ...shot('encoder'), note: `counts = ${Math.round((g - G) * 0.833)}`};
  }}
];
(async () => {
  const outFile = path.resolve(process.argv[2] || 'mechanisms_revB.mp4'), dir = path.resolve(process.argv[3] || 'vframes_b');
  const from = +(process.argv[4] || 0);
  if (!from) fs.rmSync(dir, {recursive: true, force: true});
  fs.mkdirSync(dir, {recursive: true});
  const {browser, page} = await openScene(W, H);
  let n = 0;
  for (const [ci, c] of CLIPS.entries()) {
    const N = Math.round(c.s * FPS);
    if (ci < from) { n += N; continue; }
    for (let i = 0; i < N; i++) {
      const st = c.f(i / (N - 1));
      await page.evaluate(([st, title, sub]) => {
        API.set(st.set); API.look(st.look, st.mode);
        if (st.hideYard) API.look([...(st.mode === 'hide' && st.look || []), 'yard_1_2_0'], 'hide');
        API.cam(...st.cam); API.render(); API.labels(st.labels || [], title, sub, st.note);
      }, [st, c.title, c.sub]);
      await page.screenshot({path: path.join(dir, `f${String(n++).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 92});
    }
    console.log('clip done:', c.title, n);
  }
  await browser.close();
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(dir, 'f%05d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '21', '-preset', 'slow', '-movflags', '+faststart', outFile]);
  console.log('wrote', outFile);
})();

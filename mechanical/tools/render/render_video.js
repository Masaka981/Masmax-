// Animated close-ups of every motion mechanism -> PNG frames -> MP4 (ffmpeg).
// Usage (from a folder that has three@0.149 and playwright): node render_video.js out.mp4 [frameDir] [fromClip]
const fs = require('fs'), path = require('path'), {execFileSync} = require('child_process');
const {openScene} = require('./common.js');
const FPS = 25, W = 1280, H = 720;
const ease = u => u < 0 ? 0 : u > 1 ? 1 : u * u * (3 - 2 * u);
const lerp = (a, b, u) => a + (b - a) * ease(u);
const seg = (u, a, b) => (u - a) / (b - a);           // local 0..1 inside [a,b]
const T = 321, G = 227;
// each clip: seconds, title/sub, fn(u) -> {set, cam:[p,t,fov,frame], look, mode, labels, note}
const CLIPS = [
  {s: 5, title: 'PORT-CRANE: how the mechanisms move', sub: '3 steppers: gantry (2 motors in step), trolley, hoist  +  electromagnet spreader', f: u => {
    const a = -0.9 + u * 0.9, r = 1500;
    return {set: {g: G, t: T, h: 300, carry: true, mag: true}, cam: [[300 + r * Math.cos(a), r * Math.sin(a) - 120, 950], [300, 0, 260], 31, 'crane']};
  }},
  {s: 7, title: '1. Gantry travel', sub: 'GT2 belt fixed at both rail ends; the motor pulley "climbs" along it through the omega loop', f: u => {
    const g = u < 0.5 ? lerp(G, G + 110, seg(u, 0.05, 0.45)) : lerp(G + 110, G, seg(u, 0.55, 0.95));
    return {set: {g, t: T, h: 300, carry: false, mag: false}, cam: [[-60, -310, 250], [160, 0, 76], 28, 'crane'],
      labels: [{p: [137, 0, 112], text: 'NEMA17 (shaft down)', dx: -40, dy: -140}, {p: [137, -6, 70], text: 'GT2 20T pulley', dx: -200, dy: 40},
               {p: [159, -25, 70], text: 'idlers', dx: -120, dy: 120}, {f: 'world', p: [166, G - 190, 70], text: 'belt: fixed to the rail', dx: 80, dy: 90}],
      note: 'gantry position g = ' + (g - G + 250).toFixed(0) + ' mm   (40 mm per motor turn, 1/8 step: 40 steps/mm)'};
  }},
  {s: 7, title: '1a. The omega loop from above', sub: 'Motor and plate hidden. The loop travels with the crane; the long belt runs stay still.', f: u => {
    const g = u < 0.5 ? lerp(G, G + 110, seg(u, 0.05, 0.45)) : lerp(G + 110, G, seg(u, 0.55, 0.95));
    return {set: {g, t: T, h: 300, carry: false, mag: false}, look: ['omega_mount', 'gantry_motor', 'legs', 'portal', 'boom', 'boom_hanger', 'hoist_frame', 'trolley_motor_mount', 'hoist_motor', 'trolley_motor', 'trolley_plate', 'trolley_yoke', 'spreader', 'container40', 'yard', 'rope_sheave', 'spreader_sheave', 'spreader_guide', 'hoist_drum', 'boom_tip_bracket', 'hoist_switch', 'trolley_switch', 'landed_switch'], mode: 'hide',
      cam: [[150, -20, 360], [165, 6, 70], 30, 'crane'],
      labels: [{p: [137, 0, 72], text: 'motor pulley', dx: -200, dy: -30}, {p: [159, -25, 72], text: 'idler', dx: 120, dy: 60}, {p: [159, 25, 72], text: 'idler', dx: 120, dy: -60}]};
  }},
  {s: 7, title: '2. Trolley travel', sub: 'Both belt ends are clamped to the trolley; the motor at the boom root pulls the loop', f: u => {
    const t = lerp(T, 560, seg(u, 0.05, 0.9));
    return {set: {g: G, t, h: 360, carry: false, mag: false}, look: ['trolley_plate'], mode: 'ghost', cam: [[t + 190, 340, 670], [t, 0, 492], 30, 'crane'],
      labels: [{f: 'trolley', p: [-25, 0, 29.85], text: 'V-wheels on the boom', dx: -230, dy: -60}, {f: 'trolley', p: [-38, 28, 4], text: 'belt clamped here', dx: -220, dy: 80},
               {f: 'trolley', p: [60, 25.5, 16.7], text: 'return run', dx: 130, dy: -80}],
      note: 'trolley position t = ' + (t - 21).toFixed(0) + ' mm'};
  }},
  {s: 6, title: '2a. Trolley drive at the boom root', sub: 'Motor and mount ghosted: the 20T pulley drives the lower run; the upper run returns over the tip idler', f: u => {
    const t = lerp(560, 300, seg(u, 0.05, 0.95));
    return {set: {g: G, t, h: 360, carry: false, mag: false}, look: ['trolley_motor_mount', 'trolley_motor', 'hoist_motor'], mode: 'ghost', cam: [[-10, 215, 620], [-72, 20, 503], 30, 'crane'],
      labels: [{p: [-85, 25.5, 510], text: 'GT2 20T pulley', dx: -200, dy: 110}, {p: [-30, 25.5, 504], text: 'lower run -> trolley', dx: 120, dy: 120}, {p: [-30, 25.5, 516.7], text: 'upper (return) run', dx: 140, dy: -80}]};
  }},
  {s: 8, title: '3. Hoist: worm 1:20 drives the drum', sub: '20 motor turns = 1 drum turn = 63 mm of rope = 31 mm of lift (2 falls). Self-locking: the load cannot back-drive it.', f: u => {
    const h = u < 0.5 ? lerp(330, 300, seg(u, 0.05, 0.45)) : lerp(300, 330, seg(u, 0.55, 0.95));
    return {set: {g: G, t: 200, h, carry: false, mag: false}, look: ['trolley_motor', 'hoist_motor', 'trolley_motor_mount'], mode: 'ghost', cam: [[45, 175, 350], [-62, 35, 447], 31, 'crane'],
      labels: [{p: [-55, 57, 460], text: 'worm (on the motor shaft)', dx: 200, dy: -60}, {p: [-55, 61, 427], text: 'worm wheel, 20 teeth', dx: 230, dy: 60},
               {p: [-55, 30, 448], text: 'drum', dx: 240, dy: 170}],
      note: 'spreader height h = ' + h.toFixed(1) + ' mm   (1/2 step: 254.65 steps per mm of lift)'};
  }},
  {s: 10, title: '3a. Reeving: 2 ropes x 2 falls', sub: 'Trolley travel only moves rope through the sheaves: the spreader stays at the same height. The drum alone sets h.', f: u => {
    const t = u < 0.5 ? lerp(260, 430, seg(u, 0.03, 0.45)) : 430, h = u < 0.5 ? 300 : lerp(300, 170, seg(u, 0.55, 0.95));
    return {set: {g: G, t, h, carry: true, mag: true}, look: ['trolley_plate', 'trolley_yoke', 'boom_hanger'], mode: 'ghost', cam: [[345, -700, 400], [345, 0, 380], 30, 'crane'],
      labels: [{f: 'trolley', p: [-21, -30, -60.2], text: 'sheave A', dx: -160, dy: -70}, {f: 'trolley', p: [21, -30, -60.2], text: 'sheave B', dx: 120, dy: -70},
               {f: 'spreader', p: [0, -30, 22], text: 'spreader sheave', dx: 160, dy: 20}],
      note: u < 0.5 ? 'trolley moving: h stays ' + h.toFixed(0) + ' mm' : 'hoist lowering: h = ' + h.toFixed(0) + ' mm'};
  }},
  {s: 10, title: '4. Spreader: land, lock, lift', sub: 'The landed switch closes on the box roof, the magnet grips the steel washer, then the hoist lifts', f: u => {
    const h = u < 0.45 ? lerp(190, 70, seg(u, 0.02, 0.42)) : u < 0.6 ? 70 : lerp(70, 190, seg(u, 0.62, 0.98));
    const lock = u >= 0.5, carry = u >= 0.6;
    const note = u < 0.42 ? 'lowering ...' : u < 0.5 ? 'LANDED: switch closed' : u < 0.6 ? 'LOCK: magnet on' : 'lifting the container';
    return {set: {g: G, t: 271, h, carry, mag: lock}, hideYard: carry, cam: [[271 + 165, -100, 215], [271, 0, 128], 40, 'crane'],
      labels: [{f: 'spreader', p: [0, 50, 2], text: 'landed switch', dx: 150, dy: -60}, {f: 'spreader', p: [0, 0, 8], text: 'electromagnet', dx: -210, dy: 60}],
      note};
  }}
];
(async () => {
  const outFile = path.resolve(process.argv[2] || 'mechanisms.mp4'), dir = path.resolve(process.argv[3] || 'vframes');
  const from = +(process.argv[4] || 0);            // re-render from this clip on, keep earlier frames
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
        const y = API.names().filter(k => k.startsWith('yard_1_2_'));   // the box picked in clip 4
        if (st.hideYard) API.look([...(st.look || []), ...y], 'hide');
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

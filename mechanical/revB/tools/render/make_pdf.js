// Build the illustrated Rev B mechanical design PDF from the renders, the STL report and README.md.
// Usage (from a folder with playwright + marked): node make_pdf.js out.pdf
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../..');
const {marked} = require(require.resolve('marked', {paths: [process.cwd(), __dirname]}));
const PARTS = require('./parts_list.js');
const SHOTS = require('./shots.js');
const IMG = path.join(ROOT, 'docs/img');
const img = f => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(IMG, f.replace('.png', '.jpg'))).toString('base64');
const rep = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/stl_report.json')));
const TOTAL = Math.round(PARTS.filter(p => p.name !== 'container40').reduce((a, p) => a + (rep[p.name] ? rep[p.name].petg_g * p.qty : 0), 0));
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

// what to say next to each close-up
const HOW = {
  gantry: ['Each rail has its own TT motor and encoder. The firmware moves both to the same target and stops with SKEW if land and sea differ by more than skew mm (default 12).',
    'A 0.6 mm braided PE thread (fishing line, 20 kg class) is tied in cleats at both rail ends and never moves. It wraps 4 turns round the printed capstan on the motor shaft: the friction of the wraps (capstan effect) pulls the crane along it with no slip and no idlers.',
    'Capstan pitch Ø12.6 mm → 39.6 mm per output turn; 20 slots counted on both edges = 40 counts per turn: gCpm = 40 / 0.0396 = 1011 counts per metre.',
    'The TT motor hangs under the 3 mm gantry_drive plate; its 2nd shaft comes up through the plate and carries the encoder disc.'],
  omega_top: ['As the capstan turns, thread is wound on at one end of the wraps and off at the other. The two runs are fixed to the rail ends, so the capstan, and the crane with it, moves.',
    'The helical groove (1.2 mm pitch) makes the wraps walk along the capstan instead of riding over each other: 24 mm of groove covers 4 wraps plus the walk over the full travel.',
    'Tension: wind the thread 3 turns round the M3 cleat screw at one rail end, pull it hand-tight, tighten the screw.'],
  bogie: ['Two 608 load rollers per bogie roll on top of the rail tube (M8 axles along X).',
    'On the land rail, 608 guide rollers on vertical M8 bolts run against both sides of the rail: they steer the crane. The sea-side bogies have no guide rollers and float sideways, so slightly non-parallel rails cannot jam the crane.',
    'The sill tube passes through the bogie; the leg plugs into the socket on top. Both are pinned with M4 bolts drilled through the tube.',
    'The land −Y bogie carries the gantry home switch; it trips on the post of the rail_end.'],
  frame: ['Every frame member is the same 19.5 × 21.6 mm rectangular aluminium tube, cut square. On horizontal members the 21.6 side is on top and the 19.5 side is the height seen from the side; on the legs the 21.6 side runs along the rails. The printed joints have 22.05 × 19.95 mm pockets and M3 set screws in captured nuts. Cut list and drilling drawings: PORT-CRANE_RevB_aluminium_tube.pdf.',
    'The girders hang beside the legs in open-top saddles (M4 × 60 through girder and leg), so the trolley wheels on top of the girders pass the legs.',
    'Low portal beams (Z 160) and top ties (Z 645) make two rigid portals; end ties under the girder ends hold the boom gauge.'],
  trolley: ['Two trucks, one per girder. Each has 2 flanged printed wheels on 608s, cantilevered on M8 axles; the inner flanges run inside the girders and keep the trolley on.',
    'Two cross tubes (190 mm) join the trucks and carry the 4 sheave hangers with the trolley rope sheaves (608s).',
    'Both ends of the trolley thread are wound round M3 screws in the two cleats on the +Y truck, which also carries the trolley home switch.'],
  trolley_drive: ['The trolley TT motor stands on the trolley_drive bracket at the boom root, shaft down, with the capstan in the horizontal thread plane (z 580), above the hoist drum.',
    'The loop: +Y truck → 4 wraps round the capstan → tip sheave → back to the +Y truck. Same ratio as the gantry: 39.6 mm per turn, tCpm 1011.',
    'Tension: loosen the girder clamp, slide the bracket towards −X, retighten.',
    'The rib on top of the +Y hoist block is the striker for the trolley home switch.'],
  tip: ['The tip sheave is the same printed sheave as on the trolley, lying flat on a 608 on a vertical M8 bolt in the 3 mm fork of the tip_bracket.',
    'Both hoist ropes end here, tied round M3 screws in the two posts (the dead ends of the reeving).',
    'The end tie and cross clamps under the girder ends keep the girders parallel.'],
  hoist: ['The hoist TT motor drives an M8 threaded rod through a printed coupler (D-bore + nut pocket). The rod runs in two 608s in the hoist blocks, which clamp the girders at the boom root.',
    'The Ø20 drum is locked on the rod by two M8 nuts in hex pockets. One drum turn pays out 62.8 mm of each rope = 31.4 mm of lift (2 falls): hCpm = 40 / 0.0314 = 1273.',
    'Stopped, the TB6612 shorts the motor (brake) and the 1:48 gearbox holds the spreader. With power off the load can slowly back-drive it: land the spreader before switching off.'],
  limit: ['A screw limit switch, as on real crane hoists: an M8 nut in the limit_slider rides on the drum rod; the slot in hoist_limit stops it turning, so it travels 1.25 mm per drum turn.',
    'At h = hTop (475) the slider presses the KW12: this is the hoist homing reference and the over-travel stop.',
    'To move the trip point, turn the slider nut on the rod (one turn = 31 mm of hook height).'],
  reeving: ['Each of the 2 ropes runs: drum → over trolley sheave A → down and round the spreader sheave → up over trolley sheave B → tied at the boom tip.',
    'When the trolley moves, the rope from the drum gets longer by exactly what the rope to the tip loses: the spreader does not rise or fall. Only the drum changes h.',
    'With 4 falls each carries 1/4 of the load, and the drum torque is halved.'],
  spreader: ['The MG996R (metal gears, 9–11 kg·cm) hangs upside down in the spreader, its mounting tabs screwed onto two ledges. Its stock double horn drives two parallelogram links to the cranks on top of the two twistlocks at y = ±55.',
    'The sheave axles are at 42 mm, above the servo body\'s centre, so the spreader hangs level. The servo shaft is 10 mm off centre, so the two links have different lengths (lock_link, lock_link_b).',
    'L1 turns the servo to lkDeg (135°): both twistlocks turn 90° and hook under the roof slots. L0 turns them back to ulDeg (45°).',
    'The landed switch closes when the spreader sits on the box. The firmware refuses L1 and L0 unless it is closed, so a container can never be dropped from height.',
    'Four guide clips centre the spreader on the box as it lands.'],
  twistlock: ['The roof slot is 12.6 × 6.6 mm. The twistlock head is 11 × 5.6 mm: open, it drops through; locked, it is across the slot and holds the box.',
    'Allow dwell ms (600) after L1/L0 before the hoist moves, for the servo travel. Power the MG996R from its own 5–6 V, 3 A UBEC (common ground with the Mega): its stall current is about 2.5 A.'],
  encoder: ['TT motors with a double shaft: the gearbox output comes out on both sides. The capstan goes on one side, the 20-slot printed disc on the other.',
    'An LM393 slot sensor (H206 board) reads the disc. Counted on both edges: 40 counts per turn, on interrupt pins D2, D3, D21, D20.',
    'Each motor has its own PI + feed-forward loop at 100 Hz; a jammed or slipping axis is caught by the following-error check (STALL).']
};

const css = `
@page{size:A4 landscape;margin:12mm}
body{font-family:'DejaVu Sans',Arial,sans-serif;color:#1b2630;font-size:10.5pt;margin:0}
h1{font-size:24pt;margin:0 0 4mm}h2{font-size:16pt;margin:0 0 3mm;color:#10334f}h3{font-size:12.5pt;margin:4mm 0 2mm;color:#10334f}
.page{page-break-after:always;position:relative}
.mech{display:flex;gap:6mm}.mech img{width:185mm;border-radius:2mm}.mech .txt{flex:1}
.txt li{margin-bottom:2.2mm;line-height:1.35}
table{border-collapse:collapse;width:100%;font-size:9pt;margin-bottom:3mm}th,td{border:0.3mm solid #c9d3db;padding:1.2mm 2mm;text-align:left;vertical-align:top}
th{background:#e8eef3}code{font-size:8.6pt;background:#eef2f5;padding:0 1mm}
.parts{display:grid;grid-template-columns:repeat(4,1fr);gap:3mm}
.card{border:0.3mm solid #c9d3db;border-radius:2mm;padding:1.6mm;font-size:7.6pt;line-height:1.22;break-inside:avoid}.card img{width:100%;height:40mm;object-fit:cover;border-radius:1.5mm}
.card b{font-size:10.5pt}.k{color:#56656f}
.cover img{max-height:148mm;max-width:100%;border-radius:2mm;display:block;margin:0 auto}
.md{columns:2;column-gap:8mm;font-size:9.4pt}.md h2,.md h3{break-after:avoid}.md table{break-inside:avoid}
.foot{position:absolute;bottom:-6mm;right:0;font-size:8pt;color:#8a99a5}
`;
let html = `<!doctype html><html><head><meta charset="utf-8"><style>${css}</style></head><body>`;
html += `<div class="page cover"><h1>PORT-CRANE Rev B: mechanical design</h1>
<p>Desktop remote-control ship-to-shore container crane, 1:87 containers. Rev B: <b>4 yellow TT DC gear motors with encoders</b>,
frame of <b>19.5 × 21.6 mm rectangular aluminium tube</b>, <b>608 bearings</b> in every rolling part, <b>braided-thread capstan drives</b> instead of belts,
an <b>MG996R servo twistlock gripper</b> and <b>3 mm printed walls</b> designed for low filament use (≈ ${TOTAL} g PETG per crane, without containers). Printed parts: STL in <code>mechanical/revB/stl</code>, parametric source in <code>mechanical/revB/cad</code>.</p>
<img src="${img('overview.png')}"></div>`;

html += `<div class="page"><h2>How the crane moves</h2><table><tr><th>Motion</th><th>Mechanism</th><th>Ratio</th><th>Firmware</th></tr>
<tr><td><b>Gantry</b> along the quay</td><td>4 bogies with 608 load rollers on tube rails, 608 guide rollers on the land rail; braided thread fixed along each rail, 4 wraps round a TT motor capstan per rail, kept in step by the encoders</td><td>39.6 mm/turn, 40 counts/turn</td><td><code>gCpm 1011</code>, <code>skew 12</code></td></tr>
<tr><td><b>Trolley</b> across the quay</td><td>2 trucks with flanged wheels on 608s rolling on the two girder tubes; thread loop from the TT motor capstan at the boom root round the 608 tip sheave</td><td>39.6 mm/turn</td><td><code>tCpm 1011</code></td></tr>
<tr><td><b>Hoist</b></td><td>TT motor → coupler → M8 threaded rod in 2 × 608 → Ø20 drum; 2 ropes × 2 falls; screw limit switch at the top</td><td>31.4 mm lift/drum turn</td><td><code>hCpm 1273</code>, <code>hTop 475</code></td></tr>
<tr><td><b>Spreader</b></td><td>MG996R servo + parallelogram links turn 2 twistlocks 90° under the roof slots; landed switch; 4 guide clips</td><td>45° open / 135° locked</td><td><code>ulDeg 45</code>, <code>lkDeg 135</code></td></tr></table>
<h3>Control</h3>
<p>Arduino Mega 2560 + 2 × TB6612FNG. Each TT motor has a 20-slot encoder disc and an LM393 slot sensor (40 counts per turn). Every 10 ms the firmware runs, per motor,
feed-forward + PI on the position error, with dead-band compensation; at rest it short-brakes the motor. Following error &gt; <code>ferr</code> → STALL stop; land/sea gantry difference &gt; <code>skew</code> → SKEW stop.
Same serial protocol as Rev A, so the desktop console works unchanged.</p>
<h3>Working envelope (firmware coordinates)</h3>
<table><tr><th>Axis</th><th>Range</th><th>Home</th><th>World (CAD) relation</th></tr>
<tr><td>g (gantry)</td><td>5 … 500 mm</td><td>switch on the land −Y bogie, post on the rail end</td><td>crane centre Y = g − 22</td></tr>
<tr><td>t (trolley)</td><td>5 … 690 mm</td><td>switch on the +Y truck, rib on the hoist block</td><td>trolley centre X = t + 34</td></tr>
<tr><td>h (hoist)</td><td>20 … 475 mm</td><td>screw limit switch at h = hTop = 475</td><td>spreader underside above the desk</td></tr></table>
<p>The animation <code>docs/crane/PORT-CRANE_RevB_mechanisms.mp4</code> shows every mechanism below in motion.</p></div>`;

for (const s of SHOTS.filter(s => s.id !== 'overview')) {
  html += `<div class="page"><h2>${esc(s.title)}</h2><div class="mech"><img src="${img(s.id + '.png')}"><div class="txt"><ul>${(HOW[s.id] || []).map(l => `<li>${esc(l)}</li>`).join('')}</ul></div></div></div>`;
}

// printed part cards, 6 per page
for (let i = 0; i < PARTS.length; i += 8) {
  html += `<div class="page"><h2>Printed parts ${i ? '(continued)' : ''}</h2><p class="k">PETG, 0.2 mm layers, 3 perimeters (= the 3 mm walls are solid), 15 % infill, flat side down as shown (STL files are already oriented). No part needs supports. Total ≈ ${TOTAL} g per crane.</p><div class="parts">`;
  for (const p of PARTS.slice(i, i + 8)) {
    const r = rep[p.name] || {size: [0, 0, 0], petg_g: 0};
    const g = r.petg_g;
    html += `<div class="card"><img src="${img('part_' + p.name + '.png')}"><b>${p.name}</b> &nbsp;× ${p.qty}<br>
      <span class="k">${r.size.map(v => v.toFixed(0)).join(' × ')} mm · infill ${p.infill} % · ≈ ${g.toFixed(1)} g each${p.supports !== 'no' ? ' · <b>supports</b>' : ''}</span><br>${esc(p.use)}</div>`;
  }
  html += `</div></div>`;
}

// bought parts, assembly, calibration: from README.md sections 3-5
const md = fs.readFileSync(path.join(ROOT, 'README.md'), 'utf8');
const sec = md.slice(md.indexOf('## 2. Electronics'), md.indexOf('## 3. Printed parts')) + md.slice(md.indexOf('## 4. Bought parts'), md.indexOf('## 7. Regenerating files'));
html += `<div class="md">${marked.parse(sec)}</div>`;
html += `</body></html>`;

(async () => {
  const {chromium} = require('playwright');
  const b = await chromium.launch(); const pg = await b.newPage();
  await pg.setContent(html, {waitUntil: 'load'});
  const out = path.resolve(process.argv[2] || 'mechanical_design.pdf');
  await pg.pdf({path: out, format: 'A4', landscape: true, printBackground: true, margin: {top: '12mm', bottom: '14mm', left: '12mm', right: '12mm'},
    displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: '<div style="font-size:8px;color:#8a99a5;width:100%;text-align:right;padding-right:12mm">PORT-CRANE Rev B mechanical design · <span class="pageNumber"></span>/<span class="totalPages"></span></div>'});
  await b.close(); console.log('wrote', out);
})();

// Build the illustrated mechanical design PDF from the renders, the STL report and README.md.
// Usage (from a folder with playwright + marked): node make_pdf.js out.pdf
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../..');
const {marked} = require(require.resolve('marked', {paths: [process.cwd(), __dirname]}));
const PARTS = require('./parts_list.js');
const SHOTS = require('./shots.js');
const IMG = path.join(ROOT, 'docs/img');
const img = f => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(IMG, f.replace('.png', '.jpg'))).toString('base64');
const rep = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/stl_report.json')));
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

// what to say next to each close-up
const HOW = {
  gantry: ['Each rail has its own drive; the CNC shield sends both the same STEP/DIR (A slot cloned to X), so the crane cannot skew.',
    'The GT2 belt is clamped at both rail ends and never moves. The motor pulley, wrapped about 150° by the belt between two idlers, pulls the whole crane along it: no slip, no wheel creep.',
    '20 teeth × 2 mm = 40 mm per motor turn. At 1/8 step: 200 × 8 / 40 = 40 steps/mm (gSpm 4000).',
    'Tension: loosen the 4 NEMA screws, push the motor in its 3 mm slots, retighten.'],
  omega_top: ['When the pulley turns, belt is wound from one side of the loop to the other. As the two long runs are fixed, the loop, and the crane with it, moves.',
    'Idlers: smooth (toothless) 20T-size idlers on M3 × 25 axles, flanges keep the belt on.'],
  bogie: ['Mini V-wheels ride in the V-grooves of the side slots of a 2020 rail lying flat on the deck: the rail guides sideways and carries the weight.',
    'Inner wheels sit on plain 6.35 mm spacers; outer wheels on eccentric spacers. Turn the eccentrics with a spanner until all play is gone but the wheels still turn by hand.',
    'The sill (2020) sits in the U-channel and is bolted through the side walls with T-nuts.',
    'The land-side −Y bogie carries the gantry home switch; its roller hits the striker tab of the rail-end belt clamp.'],
  trolley: ['Four mini V-wheels in the top and bottom grooves of the 2040 boom, on the +Y face. Top wheels fixed, bottom wheels eccentric (preload).',
    'The two belt ends are gripped in toothed slots on the plate (plus a zip tie). The lower run goes to the motor at the boom root, the upper run returns over the trolley to the tip idler.',
    'The yoke bolts up into the plate\'s foot flange and hangs under the boom with the four rope sheaves.',
    'Trolley home switch on the plate\'s outer face; it trips on the edge of the hoist frame.'],
  trolley_drive: ['Motor face on the outer plate, shaft through it, pulley in the belt plane 25.5 mm from the boom centre.',
    'Pulley centre is one pitch radius above the clamp line, so the lower run is straight and level along the boom.',
    'Same ratio as the gantry: 40 steps/mm (tSpm 4000).'],
  tip: ['The tip idler runs on an M3 axle in a horizontal slot: pull it outwards to tension the trolley belt.',
    'Both hoist ropes end here, tied round M3 screws in the two posts (this is the "dead end" of the reeving).'],
  hoist: ['The hoist motor stays at the boom root, so the trolley stays light. Motor → steel worm (module 1) → 20-tooth brass worm wheel on the 8 mm drum shaft → Ø20 drum.',
    'A single-start worm with 20 teeth is self-locking: the load cannot turn the motor, so the spreader stays put with power off.',
    'One drum turn pays out 62.8 mm of each rope = 31.4 mm of lift (2 falls). hSpm = 200 × 2 × 20 × 2 / (π × 20) = 254.65 steps/mm (25465), Z driver at 1/2 step.',
    'Mesh: the motor plate has vertical slots. Slide the motor up until the worm just meshes with a hint of backlash.'],
  reeving: ['Each of the 2 ropes runs: drum → over trolley sheave A → down and round the spreader sheave → up over trolley sheave B → tied at the boom tip.',
    'When the trolley moves, the rope from the drum gets longer by exactly what the rope to the tip loses: the spreader does not rise or fall. Only the drum changes h.',
    'Spreader sheave pitch Ø25.6 = 42 mm sheave spacing − Ø16.4 trolley sheave, so all four falls are vertical and the spreader cannot drift sideways.',
    'With 4 rope parts each carries 1/4 of the load (≈ 0.4 N for a full container).'],
  spreader: ['The P20/15 electromagnet (12 V, 0.2 A, ≈ 2.5 kg) sits in a pocket flush with the underside, held by an M4 screw. It grips the steel washer glued in each container roof.',
    'The landed switch\'s roller reaches 1 mm below the plate: it closes as soon as the spreader rests on a box. The firmware only unlocks when landed.',
    'Four guide clips hang 2 mm outside the box and centre the spreader as it lands.'],
  hoist_top: ['When the spreader rises to h = hTop the striker post presses the switch on the yoke. This is the hoist\'s homing reference (h = hTop = 385) and the over-travel stop.',
    'There is about 9 mm between the spreader sheaves and the trolley sheaves at the trip point.']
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
.card{border:0.3mm solid #c9d3db;border-radius:2mm;padding:1.6mm;font-size:8pt;line-height:1.25}.card img{width:100%;border-radius:1.5mm}
.card b{font-size:10.5pt}.k{color:#56656f}
.cover img{max-height:148mm;max-width:100%;border-radius:2mm;display:block;margin:0 auto}
.md{columns:2;column-gap:8mm;font-size:9.4pt}.md h2,.md h3{break-after:avoid}.md table{break-inside:avoid}
.foot{position:absolute;bottom:-6mm;right:0;font-size:8pt;color:#8a99a5}
`;
let html = `<!doctype html><html><head><meta charset="utf-8"><style>${css}</style></head><body>`;
html += `<div class="page cover"><h1>PORT-CRANE: mechanical design for 3D printing</h1>
<p>Desktop remote-control ship-to-shore container crane, 1:87 containers. Every part on these pages is either a 3D-printed part
(STL in <code>mechanical/stl</code>, parametric source in <code>mechanical/cad</code>) or a standard bought part (V-slot, NEMA17, GT2, bearings, worm set).</p>
<img src="${img('overview.png')}"></div>`;

html += `<div class="page"><h2>How the crane moves</h2><table><tr><th>Motion</th><th>Mechanism</th><th>Ratio</th><th>Firmware</th></tr>
<tr><td><b>Gantry</b> along the quay</td><td>2 bogies per rail with 4 mini V-wheels each; GT2 belt fixed along each rail, NEMA17 omega drive on each side</td><td>40 mm/rev, 1/8 step</td><td><code>gSpm 4000</code></td></tr>
<tr><td><b>Trolley</b> across the quay</td><td>printed trolley on 4 V-wheels on the 2040 boom; belt loop: motor at the boom root, idler at the tip</td><td>40 mm/rev, 1/8 step</td><td><code>tSpm 4000</code></td></tr>
<tr><td><b>Hoist</b></td><td>NEMA17 + self-locking worm 1:20 + Ø20 drum; 2 ropes × 2 falls, full-rope trolley reeving</td><td>31.4 mm lift/drum rev, 1/2 step</td><td><code>hSpm 25465</code></td></tr>
<tr><td><b>Spreader</b></td><td>12 V electromagnet + steel washer in each box roof; landed switch; striker for the hoist-top switch</td><td>—</td><td><code>landSw 1</code>, <code>hTop 385</code></td></tr></table>
<h3>Working envelope (firmware coordinates)</h3>
<table><tr><th>Axis</th><th>Range</th><th>Home</th><th>World (CAD) relation</th></tr>
<tr><td>g (gantry)</td><td>5 … 500 mm</td><td>switch on the land-side bogie, striker on the rail-end clamp</td><td>crane centre Y = g − 23</td></tr>
<tr><td>t (trolley)</td><td>5 … 700 mm</td><td>switch on the trolley plate, striker = hoist frame</td><td>trolley centre X = t + 21</td></tr>
<tr><td>h (hoist)</td><td>20 … 380 mm</td><td>switch on the yoke, striker on the spreader (h = 385)</td><td>spreader underside above the desk</td></tr></table>
<p>Slots (t): backreach 30, 70 · truck lanes 250, 300, 350 · ship rows 550, 590, 630, 670. Bays (g): 100, 250, 400. Quay and ship deck at 40 mm, container 30 mm high.</p>
<p>The animation <code>docs/crane/PORT-CRANE_mechanisms.mp4</code> shows every mechanism below in motion.</p></div>`;

for (const s of SHOTS.filter(s => s.id !== 'overview')) {
  html += `<div class="page"><h2>${esc(s.title)}</h2><div class="mech"><img src="${img(s.id + '.png')}"><div class="txt"><ul>${(HOW[s.id] || []).map(l => `<li>${esc(l)}</li>`).join('')}</ul></div></div></div>`;
}

// printed part cards, 6 per page
for (let i = 0; i < PARTS.length; i += 8) {
  html += `<div class="page"><h2>Printed parts ${i ? '(continued)' : ''}</h2><p class="k">PETG, 0.2 mm layers, 4 walls, no supports, flat side down as shown (STL files are already oriented). Mass ≈ at the infill given.</p><div class="parts">`;
  for (const p of PARTS.slice(i, i + 8)) {
    const r = rep[p.name] || {size: [0, 0, 0], petg_g_40pct: 0};
    const g = p.infill >= 100 ? r.vol_cm3 * 1.27 : r.petg_g_40pct;
    html += `<div class="card"><img src="${img('part_' + p.name + '.png')}"><b>${p.name}</b> &nbsp;× ${p.qty}<br>
      <span class="k">${r.size.map(v => v.toFixed(0)).join(' × ')} mm · infill ${p.infill} % · ≈ ${g.toFixed(1)} g each</span><br>${esc(p.use)}</div>`;
  }
  html += `</div></div>`;
}

// bought parts, assembly, calibration: from README.md sections 3-5
const md = fs.readFileSync(path.join(ROOT, 'README.md'), 'utf8');
const sec = md.slice(md.indexOf('## 3. Bought parts'), md.indexOf('## 6. Regenerating files'));
html += `<div class="md">${marked.parse(sec)}</div>`;
html += `</body></html>`;

(async () => {
  const {chromium} = require('playwright');
  const b = await chromium.launch(); const pg = await b.newPage();
  await pg.setContent(html, {waitUntil: 'load'});
  const out = path.resolve(process.argv[2] || 'mechanical_design.pdf');
  await pg.pdf({path: out, format: 'A4', landscape: true, printBackground: true, margin: {top: '12mm', bottom: '14mm', left: '12mm', right: '12mm'},
    displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: '<div style="font-size:8px;color:#8a99a5;width:100%;text-align:right;padding-right:12mm">PORT-CRANE mechanical design · <span class="pageNumber"></span>/<span class="totalPages"></span></div>'});
  await b.close(); console.log('wrote', out);
})();

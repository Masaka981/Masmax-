// Rev B rectangular aluminium tube (19.5 x 21.6) cut list and drilling drawings -> PDF.
// Usage (from a folder with three@0.149 + playwright): node make_tube_pdf.js out.pdf
// Lengths and holes come from build/params.json (cad/params.scad), so re-run after changing the frame.
const fs = require('fs'), path = require('path');
const {openScene, ROOT} = require('./common.js');
const P = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/params.json')));
const r1 = v => Math.round(v * 10) / 10;
const KERF = 2, BAR = 3000;

// ---- the tubes (lengths and holes in mm from end "0") ----
const legLen = P.LEG_Z1 - P.LEG_Z0;
const legPin = P.RAIL_TOP + P.BG_PLATE[1] + P.TPH + P.JW + P.SOCK / 2 - P.LEG_Z0;
const TW = P.TUBE_W, TH = P.TUBE_H, TWALL = P.TUBE_WALL;
// face 'S' = one of the two 19.5 mm faces, face 'F' = one of the two 21.6 mm faces
const sadZ = P.GIRDER_Z - 5;
const TUBES = [
  {id: 'A', name: 'Rail', qty: 2, len: P.RAIL_Y[1] - P.RAIL_Y[0], end0: 'either end',
   where: 'Lies on the deck along Y, 21.6 side on top (flat on the deck, 19.5 high); the two rails are 300 mm apart (centres). Ends sit in the rail_end caps.', holes: []},
  {id: 'B', name: 'Sill', qty: 2, len: 2 * P.LEG_Y + 40, end0: 'either end (symmetric)',
   where: 'Runs along Y through the two bogies of one rail, 21.6 side on top; the gantry_drive clamps its middle.',
   holes: [10, 30, 2 * P.LEG_Y + 40 - 30, 2 * P.LEG_Y + 40 - 10].map(x => ({x, d: 4.2, face: 'S', note: 'M4 × 35 bogie pin, through both 19.5 side faces'}))},
  {id: 'C', name: 'Leg', qty: 4, len: legLen, end0: 'bottom end (goes into the bogie socket)',
   where: 'Vertical, from the bogie socket to the top tee; the 19.5 side runs across the quay (X), the 21.6 side along the rails (Y). Passes the portal tee at Z 160.',
   holes: [{x: legPin, d: 4.2, face: 'F', note: 'M4 × 35 bogie pin: drilled across the quay (X), through the two 21.6 faces'},
           {x: sadZ - P.LEG_Z0, d: 4.2, face: 'S', note: 'M4 × 60 girder pin: drilled along the rails (Y), through the two 19.5 faces'}]},
  {id: 'D', name: 'Portal beam', qty: 2, len: P.RAIL_X[1] - P.RAIL_X[0] - 2 * P.JBH, end0: 'either end',
   where: 'Along X between the legs at Z 160, in the lower tees.', holes: []},
  {id: 'E', name: 'Top tie', qty: 2, len: 2 * (P.LEG_Y + P.JBH), end0: 'either end',
   where: 'Along Y over the two legs of one rail at Z 645, through the top tees.', holes: []},
  {id: 'F', name: 'Girder', qty: 2, len: P.G_X1 - P.G_X0, end0: 'back (land, hoist) end',
   where: 'Boom along X at Z 560, 21.6 side on top, hung beside the legs in the girder saddles; the trolley wheels run on top. Mirror pair: drill both from the hoist end.',
   holes: [{x: P.HOIST_X - P.G_X0, d: 9, face: 'S', note: 'Ø9 drum-rod hole, on the centre line, through both 19.5 side faces'},
           ...P.RAIL_X.map(x => ({x: x - P.G_X0, d: 4.2, face: 'S', off: -5, note: 'M4 × 60 saddle pin, 5 mm below the centre line, through both 19.5 side faces'}))]},
  {id: 'G', name: 'End tie', qty: 2, len: 2 * (P.GY + P.JBH), end0: 'either end',
   where: 'Along Y under the girder ends (X −117 and +817) in the cross clamps; the boom-tip one carries the tip_bracket.', holes: []},
  {id: 'H', name: 'Trolley cross tube', qty: 2, len: P.CT_LEN, end0: 'either end',
   where: 'Along Y through the two trolley trucks; carries the 4 sheave hangers.', holes: []}
];
for (const t of TUBES) t.len = r1(t.len);
const total = TUBES.reduce((a, t) => a + t.qty * t.len, 0);

// ---- cutting plan: first-fit decreasing on 3 m bars ----
const pieces = TUBES.flatMap(t => Array.from({length: t.qty}, () => t)).sort((a, b) => b.len - a.len);
const bars = [];
for (const p of pieces) {
  let b = bars.find(b => b.used + p.len + KERF <= BAR);
  if (!b) { b = {used: 0, items: []}; bars.push(b); }
  b.items.push(p); b.used += p.len + KERF;
}

// ---- SVG drawings ----
const C = {line: '#10334f', dim: '#56656f', tube: '#dfe5ea', hole: '#c8231b'};
function tubeSvg(t, W = 980) {
  const x0 = 30, sc = Math.min((W - 80) / t.len, 1.6), L = t.len * sc, k = Math.max(sc, 1.2);
  const fw = f => (f === 'S' ? TH : TW) * k, two = t.holes.some(h => h.face === 'F');
  const yS = 50, yF = two ? yS + fw('S') + 26 + 16 * t.holes.filter(h => h.face === 'S').length + 30 : null;
  const H = (yF || yS) + fw(yF ? 'F' : 'S') + 30 + 16 * Math.max(1, t.holes.filter(h => h.face === (yF ? 'F' : 'S')).length) + 6;
  let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="DejaVu Sans" font-size="12">`;
  s += `<defs><marker id="a" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${C.dim}"/></marker></defs>`;
  const view = (y, label, face) => {
    const th = fw(face);
    s += `<text x="${x0}" y="${y - 8}" fill="${C.line}" font-weight="bold">${label}</text>`;
    s += `<rect x="${x0}" y="${y}" width="${L}" height="${th}" fill="${C.tube}" stroke="${C.line}" stroke-width="1.4"/>`;
    s += `<line x1="${x0 - 8}" y1="${y + th / 2}" x2="${x0 + L + 8}" y2="${y + th / 2}" stroke="${C.dim}" stroke-dasharray="10 3 2 3" stroke-width="0.7"/>`;
    s += `<text x="${x0 - 4}" y="${y + th + 16}" fill="${C.dim}" font-size="11" text-anchor="start">end 0</text>`;
    const hs = t.holes.filter(h => h.face === face);
    hs.forEach((h, i) => {
      const hx = x0 + h.x * sc, hy = y + th / 2 - (h.off || 0) * k, r = Math.max(h.d / 2 * k, 2.5);
      s += `<circle cx="${hx}" cy="${hy}" r="${r}" fill="#fff" stroke="${C.hole}" stroke-width="1.6"/>`;
      s += `<line x1="${hx - r - 3}" y1="${hy}" x2="${hx + r + 3}" y2="${hy}" stroke="${C.hole}" stroke-width="0.6"/><line x1="${hx}" y1="${hy - r - 3}" x2="${hx}" y2="${hy + r + 3}" stroke="${C.hole}" stroke-width="0.6"/>`;
      const dy = y + th + 26 + 16 * i;
      s += `<line x1="${hx}" y1="${y + th + 2}" x2="${hx}" y2="${dy + 2}" stroke="${C.dim}" stroke-width="0.6"/>`;
      s += `<line x1="${x0}" y1="${dy}" x2="${hx}" y2="${dy}" stroke="${C.dim}" stroke-width="0.8" marker-end="url(#a)"/>`;
      s += `<text x="${hx + 5}" y="${dy + 4}" fill="${C.line}">${r1(h.x)}  (Ø${h.d}${h.off ? ', ' + Math.abs(h.off) + ' below CL' : ''})</text>`;
    });
  };
  view(yS, (t.holes.length ? 'View on a 19.5 mm face (S)' : 'View on a 19.5 mm face (no holes)'), 'S');
  if (yF) view(yF, 'View on a 21.6 mm face (F), turned 90° about the tube axis', 'F');
  const yd = 22;
  s += `<line x1="${x0}" y1="${yd}" x2="${x0 + L}" y2="${yd}" stroke="${C.dim}" stroke-width="0.8" marker-start="url(#a)" marker-end="url(#a)"/>`;
  s += `<line x1="${x0}" y1="${yd - 6}" x2="${x0}" y2="${yS}" stroke="${C.dim}" stroke-width="0.5"/><line x1="${x0 + L}" y1="${yd - 6}" x2="${x0 + L}" y2="${yS}" stroke="${C.dim}" stroke-width="0.5"/>`;
  s += `<rect x="${x0 + L / 2 - 52}" y="${yd - 13}" width="104" height="18" fill="#fff"/><text x="${x0 + L / 2}" y="${yd + 1}" text-anchor="middle" fill="${C.line}" font-weight="bold" font-size="14">${t.len}</text>`;
  return s + '</svg>';
}
function sectionSvg() {
  const k = 8.5, a = TW * k, c = TH * k, w = TWALL * k, o = 62;
  let s = `<svg viewBox="0 0 340 300" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="DejaVu Sans" font-size="13">`;
  s += `<defs><marker id="b" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${C.dim}"/></marker></defs>`;
  s += `<path d="M${o} ${o}h${a}v${c}h${-a}z M${o + w} ${o + w}v${c - 2 * w}h${a - 2 * w}v${-(c - 2 * w)}z" fill="#b9c3cb" fill-rule="evenodd" stroke="${C.line}" stroke-width="1.4"/>`;
  s += `<line x1="${o}" y1="${o - 22}" x2="${o + a}" y2="${o - 22}" stroke="${C.dim}" marker-start="url(#b)" marker-end="url(#b)"/><text x="${o + a / 2}" y="${o - 28}" text-anchor="middle" fill="${C.line}" font-weight="bold">${TW}</text>`;
  s += `<line x1="${o + a + 22}" y1="${o}" x2="${o + a + 22}" y2="${o + c}" stroke="${C.dim}" marker-start="url(#b)" marker-end="url(#b)"/><text x="${o + a + 30}" y="${o + c / 2 + 4}" fill="${C.line}" font-weight="bold">${TH}</text>`;
  s += `<line x1="${o - 40}" y1="${o + c + 30}" x2="${o}" y2="${o + c + 30}" stroke="${C.dim}" marker-end="url(#b)"/><line x1="${o + w + 40}" y1="${o + c + 30}" x2="${o + w}" y2="${o + c + 30}" stroke="${C.dim}" marker-end="url(#b)"/>`;
  s += `<line x1="${o}" y1="${o + c}" x2="${o}" y2="${o + c + 36}" stroke="${C.dim}" stroke-width="0.5"/><line x1="${o + w}" y1="${o + c - w}" x2="${o + w}" y2="${o + c + 36}" stroke="${C.dim}" stroke-width="0.5"/>`;
  s += `<text x="${o + w + 44}" y="${o + c + 34}" fill="${C.line}" font-weight="bold">wall ${TWALL} (measure)</text>`;
  s += `<text x="${o + a / 2}" y="${o + c / 2 - 6}" text-anchor="middle" fill="${C.line}">inside</text><text x="${o + a / 2}" y="${o + c / 2 + 12}" text-anchor="middle" fill="${C.line}">${r1(TW - 2 * TWALL)} × ${r1(TH - 2 * TWALL)}</text>`;
  s += `<text x="${o - 50}" y="${o + c / 2 - 4}" fill="${C.dim}" font-size="11">face</text><text x="${o - 50}" y="${o + c / 2 + 10}" fill="${C.dim}" font-size="11">S</text>`;
  s += `<text x="${o + a / 2}" y="${o + c + 14}" text-anchor="middle" fill="${C.dim}" font-size="11">face F</text>`;
  return s + '</svg>';
}

// ---- 3D view with the tube letters ----
async function renderView(file) {
  const {browser, page} = await openScene(1600, 1000, {print: true});
  const L = (f, p, id, dx, dy) => ({f, p, text: id + ' ' + TUBES.find(t => t.id === id).name, dx, dy});
  const labels = [
    L('world', [200, 420, 49.5], 'A', -80, 120), L('crane', [500, 60, 35.75 + 0], 'B', 120, 100),
    L('crane', [500, -112, 380], 'C', 170, 40), L('crane', [350, -112, 160], 'D', 60, 150),
    L('crane', [200, 60, 645], 'E', -150, -110), L('crane', [700, -90, 560], 'F', 120, -120),
    L('crane', [817.25, 40, 538], 'G', 150, 30), L('crane', [334, -60, 612], 'H', -40, -170)];
  const title = `Aluminium tube frame: ${TW} × ${TH} mm rectangular tube (21.6 side on top, 19.5 high)`;
  await page.evaluate(([labels, title]) => {
    API.set({g: 250, t: 300, h: 420, carry: false, lk: 0});
    API.look(['tee', 'girder_saddle', 'cross_clamp', 'bogie', 'gantry_drive', 'trolley_truck', 'sheave_hanger', 'hoist_block', 'tip_bracket', 'trolley_drive', 'hoist_motor_mount', 'hoist_limit'], 'ghost');
    API.cam([1500, -1150, 1150], [340, 0, 330], 31, 'crane'); API.render();
    API.labels(labels, title, 'Printed joints ghosted. Letters match the cut list and the drilling drawings.');
  }, [labels, title]);
  await page.screenshot({path: file, type: 'jpeg', quality: 88});
  await browser.close();
}

(async () => {
  const out = path.resolve(process.argv[2] || 'tubes.pdf');
  const img = path.join(ROOT, 'docs/img/tubes.jpg');
  await renderView(img);
  const b64 = fs.readFileSync(img).toString('base64');
  const css = `@page{size:A4 landscape;margin:11mm}body{font-family:'DejaVu Sans',Arial,sans-serif;color:#1b2630;font-size:10pt;margin:0}
h1{font-size:21pt;margin:0 0 2mm}h2{font-size:14.5pt;margin:0 0 2mm;color:#10334f}.page{page-break-after:always}
table{border-collapse:collapse;width:100%;font-size:9.5pt;margin:2mm 0}th,td{border:0.3mm solid #c9d3db;padding:1.1mm 2mm;text-align:left;vertical-align:top}th{background:#e8eef3}
.r{text-align:right}.k{color:#56656f}.two{display:flex;gap:6mm}.box{border:0.3mm solid #c9d3db;border-radius:2mm;padding:3mm;margin-bottom:3mm;break-inside:avoid}
.tag{display:inline-block;background:#10334f;color:#fff;border-radius:1.5mm;padding:0 2.2mm;font-weight:bold;margin-right:2mm}
.bar{display:flex;height:9mm;border:0.3mm solid #10334f;margin:1mm 0 3mm}.bar div{border-right:0.3mm solid #10334f;font-size:7.5pt;display:flex;align-items:center;justify-content:center;overflow:hidden;background:#dfe5ea}`;
  let h = `<!doctype html><html><head><meta charset="utf-8"><style>${css}</style></head><body>`;
  // page 1: view + section + summary
  h += `<div class="page"><h1>PORT-CRANE Rev B: rectangular aluminium tube 19.5 × 21.6, dimensions and cut list</h1>
  <div class="two"><div style="flex:2.4"><img src="data:image/jpeg;base64,${b64}" style="width:100%;border-radius:2mm"></div>
  <div style="flex:1"><div class="box"><b>Profile</b> (all 8 tube types)${sectionSvg()}
  <table><tr><td>Outside</td><td>${TW} × ${TH} mm (≈ 0.85 × 0.75 in)</td></tr><tr><td>Wall</td><td>${TWALL} mm assumed: measure yours</td></tr><tr><td>Inside</td><td>${r1(TW - 2 * TWALL)} × ${r1(TH - 2 * TWALL)} mm</td></tr>
  <tr><td>Material</td><td>aluminium 6063-T5 / 6061, rectangular</td></tr><tr><td>Mass</td><td>≈ ${(2 * (TW + TH - 2 * TWALL) * TWALL * 2.7e-3).toFixed(2)} kg/m</td></tr>
  <tr><td>Printed joint pocket</td><td>${P.TPW.toFixed(2)} × ${P.TPH.toFixed(2)} mm (0.45 mm clearance)</td></tr>
  <tr><td>Orientation</td><td>21.6 side <b>on top</b> (19.5 high in side view) on every horizontal tube; legs: 19.5 side across the quay (X), 21.6 side along the rails (Y)</td></tr></table></div></div></div></div>`;
  // page 2: cut list + cutting plan
  h += `<div class="page"><h2>Cut list (16 pieces, ${r1(total / 1000)} m in all)</h2><table><tr><th>Ref</th><th>Tube</th><th class="r">Qty</th><th class="r">Length (mm)</th><th class="r">Holes per piece</th><th>Where it goes</th></tr>`;
  for (const t of TUBES) h += `<tr><td><span class="tag">${t.id}</span></td><td><b>${t.name}</b></td><td class="r">${t.qty}</td><td class="r"><b>${t.len}</b></td><td class="r">${t.holes.length || '–'}</td><td>${t.where}</td></tr>`;
  h += `<tr><td></td><td><b>Total</b></td><td class="r">16</td><td class="r"><b>${r1(total)}</b></td><td class="r">${TUBES.reduce((a, t) => a + t.qty * t.holes.length, 0)}</td><td>+ saw kerf</td></tr></table>
  <p class="k">Tolerances: length ±0.5 mm, ends cut square (±0.5°); deburr inside and out. Same-letter pieces must be the same length within 0.3 mm (cut them as a stack or against a stop).
  Check the leg length (C) on one assembled bogie + top tee before cutting all four.</p>
  <h2>Cutting plan: ${bars.length} bars of 3 m (${KERF} mm kerf)</h2>`;
  bars.forEach((b, i) => {
    h += `<div><b>Bar ${i + 1}</b> <span class="k">used ${r1(b.used)} mm, offcut ${r1(BAR - b.used)} mm</span><div class="bar">`;
    for (const it of b.items) h += `<div style="width:${it.len / BAR * 100}%">${it.id} ${it.len}</div>`;
    h += `<div style="flex:1;background:#fff"></div></div></div>`;
  });
  h += `<p class="k">If you buy 1 m lengths instead: the girders (F, 960) and rails (A, 880) need one 1 m piece each; everything else fits 3 legs or 3–4 short pieces per metre.</p>`;

  h += `</div>`;
  // drilling drawings: 2 per page
  const drawn = TUBES.filter(t => t.holes.length), plain = TUBES.filter(t => !t.holes.length);
  for (let i = 0; i < drawn.length; i++) {
    h += `<div class="page"><h2>Drilling drawing ${i + 1} of ${drawn.length}</h2>`;
    for (const t of [drawn[i]]) {
      h += `<div class="box"><span class="tag">${t.id}</span><b>${t.name}</b> × ${t.qty} &nbsp;·&nbsp; length <b>${t.len}</b> mm &nbsp;·&nbsp; dimensions from <b>${t.end0}</b>${tubeSvg(t)}
      <table><tr><th>From end 0</th><th>Hole</th><th>Face</th><th>For</th></tr>${t.holes.map(x => `<tr><td><b>${r1(x.x)}</b></td><td>Ø${x.d} through both walls</td><td>${x.face}</td><td>${x.note}</td></tr>`).join('')}</table></div>`;
    }
    h += `</div>`;
  }
  h += `<div class="page"><h2>Plain pieces (cut to length only)</h2><div style="display:grid;grid-template-columns:1fr 1fr;gap:3mm">`;
  for (const t of plain) h += `<div class="box" style="margin:0"><span class="tag">${t.id}</span><b>${t.name}</b> × ${t.qty} &nbsp;·&nbsp; <b>${t.len}</b> mm${tubeSvg(t, 560)}<span class="k">${t.where}</span></div>`;
  h += `<div class="box" style="margin:0"><b>Drilling tips</b><ul style="font-size:8.6pt;padding-left:5mm;margin:1mm 0">
  <li>Mark from end 0 with a square and a scribe; centre-punch lightly (the thin wall dents easily: put a hardwood plug that fills the inside, ≈ ${r1(TW - 2 * TWALL)} × ${r1(TH - 2 * TWALL)} mm, under the punch).</li>
  <li>Drill a Ø2 pilot, then Ø4.2 (Ø9: step up 4 → 6.5 → 9). Drill both walls in one pass with the tube clamped in a V-block or a square jig so the holes stay in line.</li>
  <li>Easier and always aligned: assemble the printed part on the tube first and drill through its hole as a guide (bogie pins, girder saddle pins, hoist block rod hole).</li>
  <li>The two girders (F) are a mirror pair: lay them side by side with the hoist ends together and mark both at once.</li>
  <li>The joints clamp with M3 set screws: no other holes are needed. Do not over-tighten on the thin wall.</li></ul></div>`;
  h += `</div></div>`;
  h += `</body></html>`;
  const {chromium} = require('playwright');
  const browser = await chromium.launch(); const page = await browser.newPage();
  await page.setContent(h, {waitUntil: 'load'});
  await page.pdf({path: out, format: 'A4', landscape: true, printBackground: true, displayHeaderFooter: true, headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:7pt;color:#8a99a5;width:100%;text-align:right;margin-right:11mm">PORT-CRANE Rev B · aluminium tube · <span class="pageNumber"></span>/<span class="totalPages"></span></div>', margin: {top: '11mm', bottom: '12mm', left: '11mm', right: '11mm'}});
  await browser.close();
  console.log('wrote', out, bars.length, 'bars', r1(total));
})();

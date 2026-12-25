// Writes drawings/demo-city.svg from core/city.js, so the drawing always matches the software.
import { writeFileSync } from 'node:fs';
import { CITY as C, ROUTE_POINTS } from '../core/city.js';
const y = (v) => C.height - v, w = C.roadWidth, o = [];
const rect = (x, yy, ww, h, f) => o.push(`<rect x="${x}" y="${y(yy + h)}" width="${ww}" height="${h}" fill="${f}"/>`);
const text = (x, yy, t, a = 'middle', s = 30) => o.push(`<text x="${x}" y="${y(yy)}" text-anchor="${a}" font-size="${s}">${t}</text>`);
rect(0, 0, C.width, C.height, '#eceadf');
for (const [x, yy, ww, h, k] of C.blocks) { rect(x, yy, ww, h, { house: '#d5ccb8', shop: '#e3c0a4', park: '#aacb99', hospital: '#b9cdf2' }[k]); text(x + ww / 2, yy + h / 2 - 10, k); }
for (const r of C.roads) r.axis === 'EW' ? rect(0, r.at - w / 2, C.width, w, '#a4aab4') : rect(r.at - w / 2, 0, w, C.height, '#a4aab4');
for (const c of C.crossings) {
  const x = c.axis === 'EW' ? [c.x - C.stopLineOffset, c.y - w / 2, c.x - C.stopLineOffset, c.y + w / 2] : [c.x - w / 2, c.y - C.stopLineOffset, c.x + w / 2, c.y - C.stopLineOffset];
  o.push(`<path d="M${x[0]} ${y(x[1])}L${x[2]} ${y(x[3])}" stroke="#fff" stroke-width="10"/>`);
}
o.push(`<path d="M${ROUTE_POINTS.map((p) => `${p.x.toFixed(1)} ${y(p.y).toFixed(1)}`).join('L')}" fill="none" stroke="#ffe800" stroke-width="16"/>`);
for (const c of C.crossings) {
  o.push(`<circle cx="${c.x + 200}" cy="${y(c.y - 200)}" r="26" fill="#0c1b38"/><text x="${c.x + 200}" y="${y(c.y - 200) + 11}" text-anchor="middle" font-size="32" fill="#fff">${c.id}</text>`);
  text(c.x, c.y + 185, `x ${c.x}`);
}
for (const p of [C.pickup, C.hospital]) o.push(`<circle cx="${p.x}" cy="${y(p.y)}" r="20" fill="#0a3d9c"/>`);
text(C.pickup.x + 30, C.pickup.y - 10, 'Pickup', 'start'); text(C.hospital.x - 10, C.hospital.y + 40, 'Drop-off');
text(20, 712, 'y 700', 'start'); text(C.width / 2, -50, `${C.width} mm`, 'middle', 36);
o.push(`<text transform="translate(-24 ${C.height / 2}) rotate(-90)" text-anchor="middle" font-size="36">${C.height} mm</text>`);
writeFileSync(new URL('drawings/demo-city.svg', import.meta.url), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-70 -20 ${C.width + 90} ${C.height + 90}" font-family="sans-serif" fill="#0c1b38"><rect x="-70" y="-20" width="${C.width + 90}" height="${C.height + 90}" fill="#fff"/>${o.join('\n')}</svg>\n`);

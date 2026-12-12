// Render the labelled mechanism close-ups and the printed-part sheets.
// Usage (from a folder that has three@0.149 and playwright): node render_stills.js [outDir] [only-id]
const fs = require('fs'), path = require('path');
const {openScene, ROOT} = require('./common.js');
const SHOTS = require('./shots.js');
const PARTS = require('./parts_list.js');
(async () => {
  const out = process.argv[2] || path.join(ROOT, 'docs/img'), only = process.argv[3];
  fs.mkdirSync(out, {recursive: true});
  const {browser, page} = await openScene(1600, 1000, {print: true});
  for (const s of SHOTS) {
    if (only && s.id !== only) continue;
    await page.evaluate(s => {
      API.set(s.set || {}); API.look(s.look, s.mode); API.cam(s.p, s.t, s.fov || 30, 'crane'); API.render();
      API.labels(s.labels, s.title, s.sub);
    }, s);
    await page.screenshot({path: path.join(out, s.id + '.jpg'), type: 'jpeg', quality: 88});
    console.log('shot', s.id);
  }
  const sizes = {};
  if (!only) for (const p of PARTS) {
    sizes[p.name] = await page.evaluate(p => { const sz = API.solo(p.name, p.color); API.render(); API.labels([], null, null, null); return sz; }, p);
    await page.screenshot({path: path.join(out, 'part_' + p.name + '.jpg'), type: 'jpeg', quality: 88, clip: {x: 200, y: 50, width: 1200, height: 900}});
  }
  if (!only) fs.writeFileSync(path.join(out, 'part_sizes.json'), JSON.stringify(sizes, null, 1));
  await browser.close();
})();

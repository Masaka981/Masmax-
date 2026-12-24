// Render the Rev B labelled mechanism close-ups and the printed-part sheets.
// Usage (from a folder that has three@0.149 and playwright): node render_stills.js [outDir] [shot-id | shots | parts]
const fs = require('fs'), path = require('path');
const {openScene, ROOT} = require('./common.js');
const SHOTS = require('./shots.js');
const PARTS = require('./parts_list.js');
const W = 1600, H = 1000;
(async () => {
  const out = process.argv[2] || path.join(ROOT, 'docs/img'), only = process.argv[3];
  fs.mkdirSync(out, {recursive: true});
  const {browser, page} = await openScene(W, H, {print: true});
  for (const s of SHOTS) {
    if (only === 'parts') break;
    if (only && only !== 'shots' && s.id !== only) continue;
    const draw = (st, labels, title, sub) => page.evaluate(([s, st, labels, title, sub]) => {
      API.set(Object.assign({}, s.set || {}, st)); API.look(s.look, s.mode); API.cam(s.p, s.t, s.fov || 30, 'crane'); API.render();
      API.labels(labels, title, sub);
    }, [s, st, labels, title, sub]);
    if (s.pair) {            // two states side by side: crop the middle of each and stitch with a canvas
      const shots = [];
      for (const [i, st] of s.pair.entries()) { await draw(st, s.labels, null, null); shots.push((await page.screenshot({type: 'png', clip: {x: W / 4, y: 0, width: W / 2, height: H}})).toString('base64')); }
      await page.evaluate(([a, b, title, sub, names]) => new Promise(res => {
        const c = document.createElement('canvas'); c.width = window.W; c.height = window.H; c.id = 'pair';
        c.style.cssText = 'position:absolute;left:0;top:0;z-index:5'; document.body.appendChild(c);
        const x = c.getContext('2d'), ia = new Image(), ib = new Image(); let n = 0;
        const done = () => { if (++n < 2) return; x.drawImage(ia, 0, 0); x.drawImage(ib, window.W / 2, 0);
          x.fillStyle = '#10202c'; x.fillRect(window.W / 2 - 2, 0, 4, window.H);
          x.font = 'bold 26px DejaVu Sans'; x.fillStyle = '#10202c';
          names.forEach((t, i) => { x.fillStyle = 'rgba(255,255,255,0.9)'; x.fillRect(i * window.W / 2 + 20, window.H - 70, 230, 46); x.fillStyle = '#10202c'; x.fillText(t, i * window.W / 2 + 34, window.H - 38); });
          res(); };
        ia.onload = done; ib.onload = done; ia.src = 'data:image/png;base64,' + a; ib.src = 'data:image/png;base64,' + b;
      }), [shots[0], shots[1], s.title, s.sub, ['OPEN (45 deg)', 'LOCKED (135 deg)']]);
      await page.evaluate(([t, sub]) => { const ov = document.getElementById('ov'); ov.style.zIndex = 6; API.labels([], t, sub); }, [s.title, s.sub]);
      await page.screenshot({path: path.join(out, s.id + '.jpg'), type: 'jpeg', quality: 88});
      await page.evaluate(() => { document.getElementById('pair').remove(); document.getElementById('ov').style.zIndex = ''; });
    } else {
      await draw({}, s.labels, s.title, s.sub);
      await page.screenshot({path: path.join(out, s.id + '.jpg'), type: 'jpeg', quality: 88});
    }
    console.log('shot', s.id);
  }
  const sizes = {};
  if (!only || only === 'parts') for (const p of PARTS) {
    sizes[p.name] = await page.evaluate(p => { const sz = API.solo(p.name, p.color); API.render(); API.labels([], null, null, null); return sz; }, p);
    await page.screenshot({path: path.join(out, 'part_' + p.name + '.jpg'), type: 'jpeg', quality: 88, clip: {x: 200, y: 50, width: 1200, height: 900}});
  }
  if (!only || only === 'parts') fs.writeFileSync(path.join(out, 'part_sizes.json'), JSON.stringify(sizes, null, 1));
  await browser.close();
})();

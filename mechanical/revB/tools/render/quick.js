// Quick test render: node quick.js out.jpg '{"g":250,...}' '[px,py,pz]' '[tx,ty,tz]' fov [look-json] [mode]
const {openScene} = require('./common.js');
(async () => {
  const [out, st, p, t, fov, look, mode] = process.argv.slice(2);
  const {browser, page} = await openScene(1400, 900);
  await page.evaluate(([st, p, t, fov, look, mode]) => { API.set(st); API.look(look, mode); API.cam(p, t, fov, 'crane'); API.render(); },
    [JSON.parse(st || '{}'), JSON.parse(p), JSON.parse(t), +(fov || 30), JSON.parse(look || '[]'), mode || 'hide']);
  await page.screenshot({path: out, type: 'jpeg', quality: 85});
  await browser.close();
})();
